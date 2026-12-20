---
name: conventional-commits
description: Suggest a git commit message in Conventional Commits format. Use when the user asks for a commit message. Never runs git commit.
---

# Conventional commits

Commits are made only by the human developers (Andrea or Davide). Never run `git commit`, `git add` or `git push`: only suggest the message.

1. Run `git diff --staged` to see what is staged. If nothing is staged, ask the user to stage the changes first.
2. Pick the type:
   - `feat`: new feature
   - `fix`: bug fix
   - `docs`: documentation
   - `refactor`: code reorganized without changing behaviour
   - `test`: tests added
   - `chore`: small maintenance
   - `build`: dependencies or build configuration (e.g. `pyproject.toml`, `uv.lock`)
   - `ci`: CI pipeline (`.github/workflows/`)
   - `perf`: performance improvement without changing behaviour
3. Write `type(scope): short description` in English, imperative mood, max 72 characters, no final period. The scope is optional.
4. If the staged diff mixes unrelated changes, suggest splitting it into separate commits.
5. Reply with the message only, ready to copy into `git commit -m "..."`.
