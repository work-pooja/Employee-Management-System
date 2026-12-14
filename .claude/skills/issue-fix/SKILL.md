---
name: issue-fix
description: Use when the user mentions a GitHub issue, asks to check assigned issues, or asks to analyse and fix an issue. Finds issues assigned to the user, analyses root cause, fixes on a separate feature/* branch, opens a PR that closes the issue, and enables auto-merge (after review/approval and passing checks) with branch deletion.
---

# Issue fix workflow

Builds on the `git-workflow` skill (branch naming, commit format, PR description).

## 1. Check assigned issues
```
gh issue list --assignee @me --state open
gh issue view <number> --comments
```
If several are open and the user did not name one, list them and ask which to take. If none are assigned, say so and stop.

## 2. Analyse
- Read the issue body, comments, labels, and linked PRs.
- Locate the relevant code (`src/`), reproduce the problem or identify the root cause.
- Summarise root cause and planned fix to the user before large or risky changes. Do not guess; if the issue is unclear, comment on it asking for details.

## 3. Branch (separate per issue)
```
git checkout main && git pull origin main
git checkout -b feature/issue-<number>-<short-kebab-slug>
```

## 4. Fix and verify
- Make the smallest change that fixes the root cause; add or update tests where the project has them.
- Run `npm test -- --watch=false` and `npm run build`; fix failures before continuing.

## 5. Commit and push
```
fix(scope): imperative summary

What was wrong and why this fixes it.

Fixes #<number>
```
`git push -u origin feature/issue-<number>-<slug>`

## 6. Pull request
```
gh pr create --base main --title "fix(scope): summary" --body "$(cat <<'BODY'
## Summary
Fixes #<number>. One or two sentences on the problem.

## Root cause
What was actually wrong.

## Changes
- Bullet list

## Testing
Commands run and results; manual steps if any.
BODY
)"
```
Request a reviewer if the user names one (`--reviewer`). Share the PR URL.

## 7. Auto-merge after review and passing checks
Only once the PR is reviewed/approved (by a reviewer, or the user telling you it is approved), enable auto-merge so GitHub merges it when all required checks pass:
```
gh pr merge <number> --auto --squash --delete-branch
```
- Never enable auto-merge before review/approval, and never bypass failing checks (`--admin` is forbidden).
- Requires "Allow auto-merge" in repo settings and branch protection on `main` with required status checks and required reviews; if `gh` reports auto-merge is unavailable, tell the user to enable those settings.
- Watch with `gh pr checks <number> --watch`. If a check fails, fix on the same branch and push.
- After merge: `git checkout main && git pull origin main && git branch -d <branch>`; confirm remote branch is gone with `git ls-remote --heads origin <branch>` and that the issue closed (`gh issue view <number>`).
