---
name: close-feature
description: Closes a merged feature in this repository - posts the three closing comments on its GitHub issue (delivery summary, full technical plan, full feature doc and user help), in order, with the close_feature.py script. Use when the user reports that a feature PR was merged or asks to close or comment on a feature issue. Invoke as /close-feature <FR-0NN>.
---

# Close a merged feature

Posting on the issue is posting on the user's behalf. Run this only when the user reported the merge or asked for it.

The comments are built and posted by `close_feature.py` (next to this file). Do not post them with your own `gh issue comment` calls: the script fixes the order, the headings, the `<details>` blocks and the split at GitHub's 65,536-character limit.

## 1. Gather the facts

- Find the feature stem (e.g. `FR-066-demo-data`): the file name shared by `docs/plans/`, `docs/features/` and `docs/help/`.
- PR and merge commit: `gh pr list --state merged --search "<FR-0NN>" --json number,mergeCommit,body`. The issue number is the `Closes #<n>` in the PR body.
- CI result of the PR build: `gh pr checks <pr>`, then `gh run view <run-id> --log | grep -E "tests,|passed"` for the test counts.
- Review verdict and rounds, open MINOR findings and what is not verified: from the plan, the feature doc and this session.
- Update local `main` and delete the merged branch (see "Git branching" in `CLAUDE.md`), so the doc links point at what is on `main`.

## 2. Write the delivery summary

Read the summary of the most recent closed feature issue and match its structure: `gh issue list --state closed --limit 5`, then `gh issue view <n> --json comments -q '.comments[0].body'`.

Write it to `<scratchpad>/<FR-0NN>/summary.md`. It starts with `## Delivery summary` and has, in this order:

1. One paragraph: merged via the PR link, the merge commit, the CI result with the test counts as AL-Go printed them, and the local compile result.
2. **What was built**: behaviour, short bullets; object IDs are fine here.
3. **Documents (on `main`)**: links to the plan, feature doc, user help and `CHANGELOG.md` as `https://github.com/<owner>/<repo>/blob/main/<path>`.
4. Events report line ("No events report." when `docs/plans/<feature>-events.md` does not exist), and "No separate AppSource validation was run; the reviewer checked the AppSource rules."
5. "The full text of the plan follows in the next comment, and the feature doc and user help in the one after it."
6. **Workflow:** branch, plan (approved), development, review (rounds and verdicts), documentation, merge.
7. **Open items**: requirements not met, open MINOR findings, what is not verified (sandbox, CI), reused IDs.

Never claim tests passed without the CI log.

## 3. Build, check, post

```bash
python3 .claude/skills/close-feature/close_feature.py <feature> --summary <scratchpad>/<FR-0NN>/summary.md --out <scratchpad>/<FR-0NN>
```

This is a dry run. Check that it lists three comments (more only when a part is over the limit) and the expected docs. Then post with the same command plus `--post <issue>`. The script posts one comment per file in order and stops at the first failure. If it stops, tell the user which comments were posted. Do not re-post those.

## 4. Confirm

- `gh issue view <issue> --json comments -q '.comments[-3:][].body[0:60]'`: the last three comments start with `## Delivery summary`, `## Technical plan (full text)` and `## Feature documentation and user help (full text)`.
- Tell the user the issue link, and that the issue is closed (`gh issue view <issue> --json state`). Do not close or reopen the issue yourself unless the user asks.
