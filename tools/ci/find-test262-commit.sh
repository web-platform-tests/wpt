#!/bin/bash
set -e

# Finds the latest Test262 commit with a published web-features manifest, for
# update-test262.sh to sync. Sets one of these GitHub Actions step outputs:
#   sha: the commit to sync
#   skip: "true" if there's nothing new to sync
# If neither is set, Test262's main branch should be synced.

SCRIPT_DIR=$(cd $(dirname "$0") && pwd -P)
WPT_ROOT=$SCRIPT_DIR/../..
cd $WPT_ROOT

VENDORED_SHA=$(sed -n 's/^rev = "\(.*\)"$/\1/p' third_party/test262/vendored.toml)
TAGS=$(gh api "repos/tc39/test262/releases?per_page=100" --jq '.[].tag_name')
COMMITS=$(gh api "repos/tc39/test262/commits?sha=main&per_page=100" --jq '.[] | "\(.sha) \(.commit.committer.date | fromdate)"')

OLDEST_UNPUBLISHED=
while read -r SHA DATE; do
    # Never sync a commit older than the vendored one. The vendored commit itself
    # is only synced again to add a missing manifest.
    if [ "$SHA" = "$VENDORED_SHA" ] && [ -f third_party/test262/WEB_FEATURES_MANIFEST.json ]; then
        break
    fi
    if grep -qx "web-features-manifest-for-$SHA" <<< "$TAGS"; then
        echo "sha=$SHA" >> "$GITHUB_OUTPUT"
        exit 0
    fi
    if [ "$SHA" = "$VENDORED_SHA" ]; then
        break
    fi
    OLDEST_UNPUBLISHED=$DATE
done <<< "$COMMITS"

# Test262 publishes a manifest shortly after each push, so give new commits a day.
if [ -z "$OLDEST_UNPUBLISHED" ] || [ $(($(date +%s) - OLDEST_UNPUBLISHED)) -lt 86400 ]; then
    echo "No new Test262 commit is ready to sync"
    echo "skip=true" >> "$GITHUB_OUTPUT"
    exit 0
fi

echo "Warning: No new Test262 commit has a published web-features manifest, syncing main"
