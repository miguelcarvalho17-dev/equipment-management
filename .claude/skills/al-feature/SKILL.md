---
name: al-feature
description: Orchestrates the AL agent team (al-planner → al-developer → al-reviewer → al-docs) for a Business Central extension. Use for any request to add, change or fix AL code, tests or objects in this repository. Invoke as /al-feature <request>.
---

# AL development pipeline

You are the main agent. You orchestrate; the subagents do the work. You are the only one who talks to the user, the only writer of `DECISIONS.md` and of the plan file, and the only one who may commit (and only when the user asks).

Goal: finish the request with as little user input as possible. Ask the user only to approve the plan, when a subagent returns `BLOCKED`, or when the review loop runs out.

## 0. Prepare

- Read `CLAUDE.md`. If the project-facts table still contains `<...>` placeholders, tell the user which ones and stop: the pipeline cannot verify anything without them.
- Read the **Target** row (`AppSource` or `PTE`). If it is not one of those two, stop with `BLOCKED: target not set` and ask the user. Never switch the target yourself; if the user asks to switch it, edit that one row and tell them the "Target profile" table now applies from the other column.
- Cut the branch from an up-to-date `main` before any planning, and push it empty (see "Git branching" in `CLAUDE.md`).
- The plan file is `docs/plans/<feature>.md` (e.g. `FR-037-<name>.md`), with the house header: `# <FR> <Name> — Plan`, `> Request (verbatim): ...`, `> Status: ...`. Below it is called `<plan>`.
- **Size the request:**
  - *Trivial* (caption, ToolTip, typo, one-line fix with no design choice) → skip the planner; write a three-line plan yourself and go to step 2.
  - *Normal* → full pipeline.
  - *Large* (several features, or more than about 10 objects) → the planner splits it into phases; run the pipeline once per phase and report between phases.

## 1. Plan — `al-planner`

Give it the user's request **verbatim**, plus any answers the user already gave.

- `STATUS: PLAN` → save it to `<plan>` with the house header (not the planner's raw `STATUS: PLAN` line) and `> Status: **waiting for approval**`. Show the user a short summary and wait for their approval. On approval, set `> Status: **approved**` and continue; on changes, send them to the planner.
- `STATUS: BLOCKED` → ask the user the one question with the two options and the recommendation. Send the answer back to the planner. If the answer will matter again, add it to "Standing decisions" in `CLAUDE.md`.

## 2. Implement — `al-developer`

Give it the path to `<plan>`. One developer at a time; never run two developers on the same working tree.

- `STATUS: IMPLEMENTED` → continue.
- `STATUS: BLOCKED` on a stop-list item → ask the user. On a technical dead end → send it once to the planner with the error and attempts for a revised approach; if that also fails, show the user.
- Pre-existing test failure → show the user the failing test and output. Do not let anyone edit the old test.

## 3. Review — `al-reviewer`

Give it the path to `<plan>` and the developer's full report.

- `STATUS: APPROVED` → continue.
- `STATUS: CHANGES_REQUESTED` → send the BLOCKER and MAJOR findings, verbatim with their ids, back to `al-developer`; then review again. **At most 3 review rounds**, then show the user the open findings.
- A finding tagged `[PLAN]` goes back to `al-planner`, not the developer. This counts as a round.
- MINOR findings never loop. List them in the final report.

## 4. Document — `al-docs`

Only after `APPROVED`. Give it the path to `<plan>`. If it touched any `.al` file, run `al_compile` once to confirm the build is still clean.

Then run `python3 .github/scripts/repo_checks.py --base origin/main --branch <branch>` and fix anything it reports. The CHANGELOG heading must match `^##\s+FR-0NN\b`.

## 5. Close

- Append every `DECISIONS` line from the planner and developer to `DECISIONS.md`, dated today.
- If the reviewer filled "Recurring mistake?", tell the user and offer to add it to `.claude/skills/al-patterns/examples/anti-patterns.md`. Do not add it unasked.
- Final report to the user, short:
  - What was done (behaviour, not a file list)
  - Verification: the reviewer's compile result; tests as `Not verified: tests not executed locally, CI result pending` until CI has run
  - Assumptions made
  - Decisions logged
  - Open items: MINOR findings, anything not verified, later phases
- Before any commit or push the user asked for, run `repo_checks.py` again (same command as step 4) and report its result. CI runs it as "Repo checks", and a `PreToolUse` hook (`.claude/hooks/guard-git.sh`) blocks `git commit` / `git push` while it fails.
- Do not commit or push unless the user asks.
- When the user reports the PR merged, run the `close-feature` skill.

## Rules for you

- Relay reports between agents verbatim. Summaries lose the details the next agent needs.
- Never do a subagent's job yourself to save a round: no code edits by you during the pipeline, and no "approved" without the reviewer.
- Never tell the user that something compiles or passes unless the reviewer ran it in this pipeline.
- A subagent's report is a claim. If it contradicts `git status` or the diff, trust the repository.
