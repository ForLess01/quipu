#!/usr/bin/env bash
set -euo pipefail

# Only HTTP is replaced. Exercise the same status, timing and JSON checks as production.
curl() {
  local out
  while [[ $1 != --output ]]; do shift; done
  out=$2
  case "${!#}" in
    https://api.test/api/health)
      printf '{"status":"ok","db_ok":%s,"active_release":"r1","catalog_version":"c1"}' "$db" > "$out" ;;
    https://web.test/) cp frontend/dist/index.html "$out" ;;
    https://web.test/manifest.webmanifest) cp frontend/dist/manifest.webmanifest "$out" ;;
    https://web.test/api/manifest/latest\?client_version=*\&env=prod)
      printf '{"release_id":"%s","catalog_version":"c1","compatible":true}' "$release" > "$out" ;;
    *) return 1 ;;
  esac
  echo "$status $latency"
}
export -f curl
export API_URL=https://api.test WEB_URL=https://web.test db=true release=r1 status=200 latency=2.999
bash .github/scripts/smoke.sh
for failure in db=false latency=3.000 status=503 release=wrong; do
  if env "$failure" bash .github/scripts/smoke.sh >/dev/null; then
    echo "Expected rejection for $failure" >&2
    exit 1
  fi
done
