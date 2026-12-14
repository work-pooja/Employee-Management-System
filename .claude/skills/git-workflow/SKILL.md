---
name: git-workflow
description: Use for any request to commit, push, create a branch, open a PR, or merge. Enforces feature/* branches, conventional commit messages, PRs with proper descriptions, and merge-only-after-manual-approval with branch cleanup.
---

# Git workflow

## 1. Branch
```
git checkout main && git pull origin main
git checkout -b feature/<short-kebab-description>
```
Branch must match `feature/*`. If currently on `main` with changes, create the branch first (changes carry over). Never commit on `main`.

## 2. Commit
Stage specific files (no secrets, no `node_modules`, no `.DS_Store`). Message format:
```
type(scope): imperative summary under 72 chars

Body: what changed and why.
```
Types: feat, fix, docs, style, refactor, test, chore. Add any attribution trailer required by the session.

## 3. Push
```
git push -u origin feature/<name>
```

## 4. Pull request
```
gh pr create --base main --title "type(scope): summary" --body "$(cat <<'BODY'
## Summary
Why this change exists.

## Changes
- Bullet list of notable changes

## Testing
How it was verified.
BODY
)"
```
Share the PR URL with the user, then STOP.

## 5. Merge (only after manual approval)
Do not merge until the user explicitly says the PR is approved/merge it. Then:
```
gh pr merge <number> --squash --delete-branch
git checkout main && git pull origin main
git branch -d feature/<name>   # if the local branch still exists
```
Confirm the remote branch is gone: `git ls-remote --heads origin feature/<name>`.
