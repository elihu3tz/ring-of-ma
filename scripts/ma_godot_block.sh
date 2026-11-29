#!/usr/bin/env bash
set -euo pipefail
# Read-only GitHub observation; no workflow dispatch, retries, or status changes.
repo=elihu3tz/ring-of-ma
run_id=${1:?run ID required}
[[ "$run_id" =~ ^[0-9]+$ ]]
run=$(gh run view "$run_id" -R "$repo" --json databaseId,headSha,status,conclusion,jobs)
annotations=$(jq -r '.jobs[] | select(.conclusion == "failure" and (.steps | length) == 0) | .databaseId' <<< "$run" | while read -r job; do gh api "repos/$repo/check-runs/$job/annotations" --jq '.[].message'; done)
blocked=false
if grep -qiE 'job was not started.*(payments|spending limit)' <<< "$annotations"; then blocked=true; fi
mkdir -p LOCAL/godot
jq -n --argjson run "$run" --argjson blocked "$blocked" --arg annotations "$annotations" --argjson V "${MA_TOTAL_VOLUME:-3.141592653589793}" '
if ($V|type) != "number" or $V < 0 then error("invalid volume") else {schema:"ma/godot-block/1",run_id:$run.databaseId,head_sha:$run.headSha,actual_status:$run.status,actual_conclusion:$run.conclusion,total_volume:$V,godot_volume:($V/4),earth_allocated_volume:($V*3/4),block:{state:(if $blocked then "BLOCKED_BEFORE_RUNTIME" else "UNCONFIRMED" end),allocation:(if $blocked then $V/4 else null end),evidence:$annotations},fuse_changed:false,github_status_changed:false} end' > "LOCAL/godot/run-$run_id.json"
cat "LOCAL/godot/run-$run_id.json"
