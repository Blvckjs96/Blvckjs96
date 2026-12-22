#!/bin/sh
# Write tools/profile-data.json: public repo count, the last year's contribution calendar, and the
# latest pushes of public, non-fork repos, and the language mix of all non-fork repos the token can read
# (private ones only with a read-only token; with the default GITHUB_TOKEN this falls back to public only).
# Private repos give only language byte totals: no names, counts or content leave this script.
# Needs GH_TOKEN. Usage: sh tools/fetch_profile_data.sh <login>
set -e
gh api graphql -f login="$1" -f query='query($login: String!) { user(login: $login) {
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    repos: repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false,
                        orderBy: {field: PUSHED_AT, direction: DESC}) { nodes { name
      primaryLanguage { name }
    } }
    all: repositories(first: 100, ownerAffiliations: OWNER, isFork: false) { nodes {
      languages(first: 20) { edges { size node { name color } } } } }
    contributionsCollection { restrictedContributionsCount contributionCalendar {
      totalContributions weeks { contributionDays { date contributionCount } } } } } }' \
  --jq '.data.user | {repositories: .repositories.totalCount,
    contributions: .contributionsCollection.contributionCalendar.totalContributions,
    private: .contributionsCollection.restrictedContributionsCount,
    weeks: [.contributionsCollection.contributionCalendar.weeks[] | [.contributionDays[] | [.date, .contributionCount]]],
    recent: [.repos.nodes[:4][] | .name],
    primary: [.repos.nodes[] | .primaryLanguage.name // empty],
    languages: ([.all.nodes[].languages.edges[] | {name: .node.name, color: .node.color, size}]
      | group_by(.name) | map({name: .[0].name, color: .[0].color, size: (map(.size) | add)}) | sort_by(-.size))}' \
  > "$(dirname "$0")/profile-data.json"
