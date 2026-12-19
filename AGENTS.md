# AGENTS.md

## Project overview

PokéTower is a single-player autobattler. The player climbs a 50-floor tower with a team of up to 6 Gen I Pokémon; each floor is a 6 vs 6 battle that plays out automatically. The run ends when floor 50 is cleared or all 3 lives are lost.
The backend (Python, `backend/`) holds the game engine; the frontend will live in `frontend/`.
Gameplay rules: `docs/game-rules.md` is the source of truth, with details in `docs/game-design/`.

## Repository structure

- `backend/`: Python game engine (uv project, `src/poketower/`, tests in `backend/tests/`)
- `frontend/`: web client (not created yet)
- `docs/`: game rules and design specs
- `.github/workflows/`: CI pipeline

## Commands

Run from `backend/`:

- `uv sync`: install dependencies from `uv.lock`
- `uv run pytest`: run tests with coverage
- `uv run ruff check .`: lint
- `uv run ruff format .`: format code
- `uv run mypy src`: type check (strict)

CI runs the same checks on every pull request; run them locally before pushing.

## Git workflow

- `main` is protected: never push to it directly.
- One branch per change, named `<type>/<short-description>` (e.g. `feat/type-chart`, `docs/agents-md`).
- Commits follow Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `build:`, `ci:`, `chore:`.
- Open a pull request to `main`; it needs green CI and 1 approving review before merge.

## Code quality

- Python 3.13, fully type-annotated; `mypy --strict` must pass.
- `ruff check` and `ruff format --check` must pass.
- Every new feature or bug fix comes with tests in `backend/tests/`.
- Game logic follows `docs/game-rules.md`; never invent numbers or rules. If something is missing or unclear, ask instead of guessing.
- Keep functions small and focused (SOLID); prefer pure functions for game logic.

## Never do

- Push directly to `main`, or use `git push --force` on shared branches.
- Commit secrets, `.env` files, `.venv/` or tool caches.
- Add official Pokémon sprites or copyrighted assets to the repository.
- Disable or skip failing tests, lint or type checks to make CI pass.
- Change game rules in code without updating `docs/game-rules.md` first.
- Run git commit or git push: commits are made only by andreafazzina or Gassspire.
