---
name: create-implementation-plan
description: Turn approved requirements into a step-by-step plan of small tasks (Plan phase of RPAC). Use after refine-ticket and before writing any code.
---

# Create implementation plan

Goal: one `PLAN.md` that says how to build what `REQUIREMENTS.md` asks for.
Do not write source code or tests.

## Steps

1. Read `.agents/plans/<task>/REQUIREMENTS.md`. If it is missing or not
   approved by the user, stop and suggest `refine-ticket`.
2. Read `AGENTS.md` and the code and tests the task touches.
3. If a requirement is unclear or contradicts the code, ask the user.
   Do not change the requirements on your own.
4. Write `.agents/plans/<task>/PLAN.md` in English:
   - **Approach**: 3-5 lines, with the main design choice and why
   - **Files**: created or changed, one line each
   - **Tasks**: a checklist of small ordered tasks, `- [ ] 1. ...`
   - **Risks**: only real ones
5. For each task write the test to add first, the files it touches and
   the acceptance criteria it covers.
6. Check that every acceptance criterion is covered by at least one task.
7. Show the plan to the user and **stop**. Coding starts only after approval.

## Task size

Good: "Add burn damage per tick. Test: seed 7 deals 3 ticks of 4 HP."
Bad: "Implement status effects."
