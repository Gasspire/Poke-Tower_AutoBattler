---
name: self-review
description: Review the current branch with a clean-context reviewer before opening a pull request (Consolidate phase of RPAC). Use when all plan tasks are done.
---

# Self-review

Goal: find what would block the merge, before the other developer reads it.

## Steps

1. Run `git fetch origin`, then take the diff `git diff origin/main...HEAD`.
   If there are uncommitted changes, stop and tell the user.
2. Start a subagent with a clean context. Give it only the diff, the goal in
   1-2 sentences and access to the code. Never give it the plan, the
   requirements or your reasoning.
3. Ask it to look for bugs, broken rules from `AGENTS.md` or
   `docs/game-rules.md`, missing tests or docs, and leftovers. Each finding
   needs `file:line` and a concrete failure. Zero findings is fine.
4. Check each finding against the code, then show them to the user one at a
   time with a recommendation: fix, dismiss or defer. The user decides.
5. If something was fixed, review the new changes once more, after the user
   commits them.
6. Write `.agents/plans/<task>/SELF-REVIEW.md`: the commit reviewed and one
   line per finding with its outcome and reason.

Never commit, push or post on GitHub.
