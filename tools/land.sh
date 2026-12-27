#!/bin/bash
# Merges one deal-scrape pull request, if it changes deals.json and nothing
# else and the list passes the check as it is on main. Run from a checkout of
# main: tools/land.sh BRANCH HEAD_SHA
set -euo pipefail
cd "$(dirname "$0")/.."
branch=$1 sha=$2
[[ "$branch" =~ ^deal-scrape-20[0-9a-z-]+$ && "$sha" =~ ^[0-9a-f]{40}$ ]] || { echo "usage: land.sh BRANCH HEAD_SHA"; exit 2; }
pr=$(gh pr list --head "$branch" --base main --state open --json number,headRefOid,isCrossRepository \
  -q ".[] | select(.headRefOid == \"$sha\" and (.isCrossRepository | not)) | .number")
[[ "$pr" =~ ^[0-9]+$ ]] || { echo "No open pull request for $branch at $sha"; exit 1; }
files=$(gh pr view "$pr" --json files -q '.files[].path')
if [ "$files" != "deals.json" ]; then echo "This changes more than the list, so it waits:"; echo "$files"; exit 1; fi
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
gh api "repos/{owner}/{repo}/contents/deals.json?ref=$sha" -H "Accept: application/vnd.github.raw+json" > "$tmp/new.json"
python3 -I tools/check_deals.py "$tmp/new.json" --old deals.json
# Only the exact version that was checked can merge.
gh pr merge "$pr" --squash --delete-branch --match-head-commit "$sha"
