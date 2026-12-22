#!/bin/sh
# Write tools/profile-data.json: public repo count and the last year's contribution calendar.
# Needs GH_TOKEN (the workflow passes its GITHUB_TOKEN). Usage: sh tools/fetch_profile_data.sh <login>
set -e
gh api graphql -f login="$1" -f query='query($login: String!) { user(login: $login) {
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    contributionsCollection { restrictedContributionsCount contributionCalendar {
      totalContributions weeks { contributionDays { date contributionCount } } } } } }' \
  --jq '.data.user | {repositories: .repositories.totalCount,
    contributions: .contributionsCollection.contributionCalendar.totalContributions,
    private: .contributionsCollection.restrictedContributionsCount,
    weeks: [.contributionsCollection.contributionCalendar.weeks[] | [.contributionDays[] | [.date, .contributionCount]]]}' \
  > "$(dirname "$0")/profile-data.json"
