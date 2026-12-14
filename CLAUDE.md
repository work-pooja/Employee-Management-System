# Project Rules

## Git workflow (mandatory)

- Never commit or push directly to `main`.
- Every change starts on a branch named `feature/<short-kebab-description>` created from an up-to-date `main`.
- Commit messages follow Conventional Commits: `type(scope): imperative summary` (max 72 chars), blank line, body explaining what and why. Types: feat, fix, docs, style, refactor, test, chore.
- Push the branch with `git push -u origin <branch>` and open a PR against `main` with `gh pr create`. The description must have Summary, Changes, Testing sections.
- NEVER merge a PR on your own. Merging happens only after the user manually approves and says so explicitly.
- After approval, merge with `gh pr merge <n> --squash --delete-branch`, then `git checkout main && git pull` and delete the local branch.

Use the `git-workflow` skill (`.claude/skills/git-workflow/SKILL.md`) for the exact steps.
