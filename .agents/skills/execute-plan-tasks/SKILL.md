---
name: execute-plan-tasks
description: Implement an approved plan one task at a time, test first (Act phase of RPAC). Use when PLAN.md is approved and the user asks to start or continue coding.
---

# Execute plan tasks

Goal: code and tests for **one** task of `PLAN.md`, then stop for review.

## Steps

1. Read `AGENTS.md` and `.agents/plans/<task>/PLAN.md`. If the plan is
   missing, stop. The user starting this skill on it means it is approved.
2. Take the first unchecked task. Say in one line what you will do.
3. Follow the `tdd` skill: failing test, minimum code, refactor.
4. Touch only the files listed for the task. If you need others, or the
   plan is wrong, stop and ask the user before going on. Write each agreed
   change and its reason under `## Decisions` in `PLAN.md`.
5. Run the checks listed in `AGENTS.md` (lint, types, tests, coverage).
   Fix the cause of a failure. Never weaken a test or a threshold.
   After two failed attempts, stop and propose to revise the plan.
6. Tick the task in `PLAN.md`.
7. Show what changed, the check results and a suggested commit message
   (`conventional-commits` skill). Then **stop**.

Never commit or push: the user does it. Start the next task only when
the user asks.
