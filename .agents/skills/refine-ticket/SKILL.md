---
name: refine-ticket
description: Turn a rough task into clear requirements with verifiable acceptance criteria (Refine phase of RPAC). Use before planning or coding any non-trivial task.
---

# Refine ticket

Goal: one `REQUIREMENTS.md` that says what to build and how to check it.
Do not write code or an implementation plan.

## Steps

1. Read the task. If `.agents/plans/<task>/TICKET.md` exists, start from it.
2. Read `AGENTS.md`, `docs/game-rules.md` and the related files in
   `docs/game-design/`, then the code the task touches.
3. Compare the task with the docs and code. List contradictions and gaps.
4. Ask the user about anything unclear, one question at a time.
   Never invent a game rule or a number.
5. Write `.agents/plans/<task>/REQUIREMENTS.md` in English:
   - **Goal**: 2-3 lines, what and why
   - **In scope** / **Out of scope**
   - **Acceptance criteria**: numbered, each verifiable by a test
   - **Open questions**: at most 3
6. Show it to the user and **stop**. Planning starts only after approval.

## Acceptance criteria

Good: "With seed 7, burn deals 3 ticks of 4 HP."
Bad: "Burn works correctly."
