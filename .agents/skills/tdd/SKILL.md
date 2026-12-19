---
name: tdd
description: Implement features and fixes with test-driven development (red, green, refactor). Use when adding or changing game logic in backend/.
---

# Test-driven development

1. Read the relevant rule in `docs/game-rules.md` or `docs/game-design/`. If it is missing or unclear, ask before coding.
2. Red: write one small failing test in `backend/tests/` that describes the expected behaviour.
3. Run `uv run pytest` from `backend/` and confirm it fails for the right reason.
4. Green: write the minimum code in `src/poketower/` to make it pass.
5. Refactor: clean up code and tests while keeping them green.
6. Run `uv run ruff check .`, `uv run ruff format .` and `uv run mypy src`.
7. Repeat with the next small behaviour. Never edit a test just to make it pass.
