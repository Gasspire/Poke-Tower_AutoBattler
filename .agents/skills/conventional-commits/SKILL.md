---
name: conventional-commits
description: Write git commit messages in Conventional Commits format. Use when the user asks to commit.
---

# Conventional Commits

1. Run `git diff --staged` to see what is being committed.
2. Pick the type: feat, fix, docs, test, refactor, build, ci, chore.
3. Optionally add a scope in parentheses, e.g. `feat(engine):`.
4. Write `type(scope): summary` in English, imperative mood, max 72 characters, no final period.
5. If the change needs explaining, add a body after a blank line: what changed and why.
6. One logical change per commit: if the staged diff mixes unrelated changes, suggest splitting it.
