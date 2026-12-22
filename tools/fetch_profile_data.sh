#!/bin/sh
# Write tools/profile-data.json: public repo count, the last year's contribution calendar, and the
# language mix and latest pushes of public, non-fork repos (the workflow's GITHUB_TOKEN sees only public ones).
# Needs GH_TOKEN (the workflow passes its GITHUB_TOKEN). Usage: sh tools/fetch_profile_data.sh <login>
set -e
gh api graphql -f login="$1" -f query='query($login: String!) { user(login: $login) {
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    repos: repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false,
                        orderBy: {field: PUSHED_AT, direction: DESC}) { nodes { name
      primaryLanguage { name }
      languages(first: 20) { edges { size node { name color } } } } }
    contributionsCollection { restrictedContributionsCount contributionCalendar {
      totalContributions weeks { contributionDays { date contributionCount } } } } } }' \
  --jq '.data.user | {repositories: .repositories.totalCount,
    contributions: .contributionsCollection.contributionCalendar.totalContributions,
    private: .contributionsCollection.restrictedContributionsCount,
    weeks: [.contributionsCollection.contributionCalendar.weeks[] | [.contributionDays[] | [.date, .contributionCount]]],
    recent: [.repos.nodes[:4][] | .name],
    primary: [.repos.nodes[] | .primaryLanguage.name // empty],
    languages: ([.repos.nodes[].languages.edges[] | {name: .node.name, color: .node.color, size}]
      | group_by(.name) | map({name: .[0].name, color: .[0].color, size: (map(.size) | add)}) | sort_by(-.size))}' \
  > "$(dirname "$0")/profile-data.json"
