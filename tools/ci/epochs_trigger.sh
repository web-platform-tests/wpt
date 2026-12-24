#!/bin/bash
# Dispatches epochs.yml once the manifest workflow has finished in the window
# after each 3-hour boundary. Run by .github/workflows/epochs-trigger.yml;
# needs GITHUB_TOKEN in the environment.
set -eux -o pipefail

# The latest 3-hour boundary (00:00, 03:00, ... UTC), the same one
# ./wpt rev-list picks for. Its offset is a multiple of 3 hours, so plain
# flooring gives the same boundary.
now=$(date -u +%s)
boundary=$(( now / 10800 * 10800 ))
boundary_iso=$(date -u -d "@$boundary" +%Y-%m-%dT%H:%M:%SZ)

# Only dispatch once the grace period is over. A build that finishes earlier
# leaves the boundary to a later build, or to the :40 cron in epochs.yml.
if (( now < boundary + 600 )); then
  echo "Before 10 minutes past $boundary_iso; leaving it to a later manifest build or the cron."
  exit 0
fi

# Has an epochs run created since the boundary already succeeded, or is it
# queued or running? Failed runs don't count, so a failure is retried on the
# next manifest completion.
active_or_succeeded=$(gh run list --workflow epochs.yml --created ">=$boundary_iso" \
  --json status,conclusion \
  --jq '[.[] | select(.status != "completed" or .conclusion == "success")] | length')
if (( active_or_succeeded > 0 )); then
  echo "Epochs already run (or running) since $boundary_iso; nothing to do."
  exit 0
fi

echo "Dispatching epochs for $boundary_iso."
gh workflow run epochs.yml --ref master
