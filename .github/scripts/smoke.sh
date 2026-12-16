#!/usr/bin/env bash
set -euo pipefail

api=${API_URL%/}
web=${WEB_URL%/}
for origin in "$api" "$web"; do
  [[ $origin =~ ^https://[a-zA-Z0-9.-]+$ ]] || { echo "::error::Expected an HTTPS origin"; exit 1; }
done
tmp=$(mktemp -d)
trap 'rm -f "$tmp"/{health,index,pwa,model}; rmdir "$tmp"' EXIT

fetch() {
  local stats auth=()
  # Staged Vercel deployments sit behind Deployment Protection; the bypass goes only to the PWA.
  if [[ -n ${VERCEL_AUTOMATION_BYPASS_SECRET:-} && $2 == "$web"/* ]]; then
    auth=(--header "x-vercel-protection-bypass: $VERCEL_AUTOMATION_BYPASS_SECRET")
  fi
  stats=$(curl --silent --show-error --proto '=https' --max-time 3 ${auth[@]+"${auth[@]}"} \
    --output "$tmp/$1" --write-out '%{http_code} %{time_total}' "$2")
  echo "$1: $stats (HTTP status, seconds)"
  awk 'NF != 2 || $1 != 200 || $2 >= 3 {exit 1}' <<<"$stats"
}

fetch health "$api/api/health"
jq -e '.status == "ok" and .db_ok == true and
  ([.active_release, .catalog_version] | all(type == "string" and length > 0))' "$tmp/health" >/dev/null
fetch index "$web/"
awk '/manifest\.webmanifest/ {found=1} END {exit !found}' "$tmp/index"
fetch pwa "$web/manifest.webmanifest"
jq -e '.name and .start_url' "$tmp/pwa" >/dev/null

# Go through the PWA's API rewrite to detect a deployment pointing at a different release.
version=$(jq -er '.version' frontend/package.json)
fetch model "$web/api/manifest/latest?client_version=$version&env=prod"
jq -e --slurpfile health "$tmp/health" '
  .release_id == $health[0].active_release and .catalog_version == $health[0].catalog_version
  and .compatible == true' "$tmp/model" >/dev/null
