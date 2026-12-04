---
name: al-review-checklist
description: Review checklist for AL changes in this Business Central extension (AppSource or per-tenant) — correctness, target rules and upgradeability, conventions, performance, tests. Use when reviewing an AL diff.
---

# AL review checklist

Work through every section against the diff. A box you cannot check becomes a finding with file, line, what breaks, and a concrete fix. The conventions themselves are in the `al-patterns` skill; known traps are in `al-patterns/examples/anti-patterns.md` — check the diff against that file explicitly.

## 1. Does it do what was asked

- [ ] Every item in the plan's Definition of done is met, and you can point to the code or test that proves it
- [ ] Nothing outside the plan's scope changed (no drive-by refactors, no reformatting)
- [ ] Deviations the developer listed are sensible; unlisted deviations are findings
- [ ] No stop-list item from `CLAUDE.md` was touched without the plan authorising it

## 2. Correctness and edge cases

- [ ] Empty record sets, blank keys, zero quantities
- [ ] Filters: none leaked from or into a `var` record; no leftover filters from an earlier lookup on the same variable
- [ ] Temporary records handled in table-event subscribers
- [ ] Multi-company and per-company data: nothing assumes one company
- [ ] Transactions: no `Commit` that breaks rollback; errors leave data consistent
- [ ] Locking: no long-held or early locks; no lock taken in a read-only path
- [ ] Runs without UI (job queue, API): no unguarded `Message`/`Confirm`/`Page.Run`
- [ ] Every subscribed event and called standard procedure exists with that exact signature (`al_symbolsearch`)

## 3. Target rules and upgradeability

Read the Target in `CLAUDE.md` first. Apply the common items and the block for that target only.

Common:
- [ ] No breaking change: nothing published was deleted, renamed, retyped, shortened or had its signature or key changed, unless the plan records the user's approval
- [ ] Obsoleted members carry `ObsoleteState`, `ObsoleteReason`, `ObsoleteTag`
- [ ] Object and field IDs inside the range in `app.json`
- [ ] `DataClassification` on every new field, none `ToBeClassified`
- [ ] New objects are in the permission set
- [ ] Captions and ToolTips present; `ApplicationArea` set

Target `AppSource`:
- [ ] AppSourceCop is clean, including the breaking-change comparison with the baseline
- [ ] Registered affix on every new object and extension member
- [ ] Translation file updated for every new caption, ToolTip and label
- [ ] Tests are in the separate test app, none in the main app

Target `PTE`:
- [ ] PerTenantExtensionCop is clean
- [ ] IDs are in 50000–99999
- [ ] Project affix used if `CLAUDE.md` defines one
- [ ] Translation file updated only if the project uses one
- [ ] A removed or changed field would not destroy data in a tenant where the extension is already deployed

Both:
- [ ] No analyzer rule suppressed (search the diff for `#pragma`, ruleset and `AppSourceCop.json` changes)
- [ ] `app.json` unchanged unless planned
- [ ] Upgrade code, if any: tagged, idempotent, set-based, registered for new companies

## 4. Conventions

- [ ] Subscribers in the subscribers codeunit and only delegating
- [ ] One responsibility per codeunit; `Access = Internal` unless public API was planned
- [ ] All user-facing text in Labels with correct suffix and placeholder `Comment`
- [ ] Errors are actionable (`ErrorInfo`, or `TestField`/`FieldError` for simple validation)
- [ ] No commented-out code, TODOs, debug messages or stray files; no `.al` file outside the app folders

## 5. Performance

- [ ] No `Get`/`FindFirst`/`CalcFields` inside a loop over many records
- [ ] `IsEmpty` for existence, `CalcSums` for totals, `FindSet` only for real loops
- [ ] `SetLoadFields` where few fields are read, and it lists every field the path reads
- [ ] Loops are filtered; filters can use a key
- [ ] No per-row work in a subscriber that fires on every insert/modify of a high-volume table

## 6. Tests

- [ ] You ran the full suite yourself and it is green
- [ ] Each business rule has a positive and a negative test
- [ ] Negative tests assert the specific error
- [ ] Tests create their own data via libraries; no demo data, no order dependence
- [ ] UI handlers present where needed
- [ ] No existing test was edited, skipped or deleted (check the diff of the test app)
- [ ] The tests would fail if the new logic were removed (read them; a test that cannot fail is a MAJOR)

## Severity reminder

BLOCKER: build, tests, target validation, upgrade, data loss, unmet Definition of done, unauthorised stop-list change.
MAJOR: edge-case bug, convention violation, missing or weak test, realistic performance problem.
MINOR: everything else; never blocks.
