---
name: handover
description: Write the pull request description for a finished change (Consolidate phase of RPAC). Use after self-review, before opening the pull request.
---

# Handover

Goal: one `HANDOVER.md`, ready to paste as the pull request description.

## Steps

1. Read the files in `.agents/plans/<task>/` and `git diff origin/main...HEAD`.
2. Compare plan and diff: what was planned but is missing, what is there but
   was not planned.
3. Write `.agents/plans/<task>/HANDOVER.md` in English, under 400 words:
   - **Title**: first line, the pull request title in Conventional Commits
     format (`conventional-commits` skill). It sums up the whole change;
     never use the branch name
   - **What and why**: 2-3 lines
   - **Decisions**: what was chosen, what changed from the plan, and why
   - **Review guide**: the files that need judgment, the rest is mechanical
   - **Known gaps**: at most 3, omit if none
4. Never invent a reason. If no source gives it, ask the user or flag it.
5. Do not link files in `.agents/plans/`: the reviewer cannot open them.
6. Show the text and **stop**. The user opens the pull request.
