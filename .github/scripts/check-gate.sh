#!/usr/bin/env bash
set -euo pipefail
batch=$1 report=$2 db=$3

# Check the actual registry, not just the decision proposed by the training report.
registry=$(sqlite3 -readonly -json "$db" \
  "SELECT release_id, status, gate_decision FROM model_releases WHERE environment='demo'")
jq -e --arg batch "$batch" --argjson registry "$registry" '
  . as $run |
  .environment == "demo" and .batch_type == $batch and .gate.promoted == false and
  .integrity.status == "ok" and .integrity.integrity == 1 and
  ([$registry[] | select(.status == "active") | .release_id] == [.champion_release_id]) and
  any($registry[]; .release_id == $run.release_id and .gate_decision == $run.gate.verdict) and
  (if $batch == "poisoned" then .gate.verdict == "REJECT"
   else $batch == "clean" and (.gate.verdict == "WAIT" or .gate.verdict == "PROPOSE_PILOT")
   end)
' "$report" >/dev/null || { echo "::error::Demo gate or registry check failed"; exit 1; }
jq -r '"\(.batch_type): \(.gate.verdict); active champion: \(.champion_release_id)"' "$report"
