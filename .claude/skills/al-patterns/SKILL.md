---
name: al-patterns
description: AL coding conventions and annotated examples for this Business Central extension (AppSource or per-tenant) — event subscribers, business-logic codeunits, ErrorInfo errors, upgrade code, tests and anti-patterns. Use when planning, writing or reviewing AL code.
---

# AL patterns

Coding knowledge for this extension. Project facts (affix, ID range, how tests run) and autonomy rules are in `CLAUDE.md`, not here.

These conventions hold for both targets. Where AppSource and per-tenant extensions differ (analyzers, ID range, affix, obsoleting, translations), the "Target profile" table in `CLAUDE.md` decides.

The examples use the affix `ABC` and invented objects. Replace the affix with the project's, and verify every standard symbol with `al_symbolsearch` — an example is a shape, not a source of signatures.

## Conventions

**Extending standard**
- Event subscriber first, table/page extension second, new object third. Never copy standard code.
- One codeunit per business responsibility. Subscribers live in a dedicated `<PREFIX> ... Subscribers` codeunit and only delegate: no business logic in the subscriber body.
- Subscribers on table triggers exit on `Rec.IsTemporary()`. Subscribers never `Commit`, and never show UI without a `GuiAllowed()` check.
- When you publish an event, it is `[IntegrationEvent(false, false)]` and becomes public API: its signature can never change.

**Objects and fields**
- Affix on every new object and on every member added to a standard object (fields, actions, procedures in extensions). Mandatory for AppSource; for PTE see the target profile.
- IDs only from `al_getnextobjectid`.
- `Access = Internal` unless the object is deliberately public API. Enums are `Extensible = false` unless extension by others is intended.
- `DataClassification` on every field (never `ToBeClassified`). `Caption` on every field, `ToolTip` on every page field and action, `ApplicationArea` and (for list/worksheet pages reachable from search) `UsageCategory` on pages.
- Never delete or rename published objects, fields, or public procedures. Obsolete them: `ObsoleteState = Pending` + `ObsoleteReason` + `ObsoleteTag`.

**Text and errors**
- All user-facing text in Labels with the right suffix (`Err`, `Msg`, `Qst`, `Lbl`, `Tok`, `Txt`), and a `Comment` for every placeholder. `Tok` labels are `Locked = true`.
- Errors via `Error(ErrorInfo)`: say what is wrong, on which record, and what the user can do about it. Offer a navigation or fix action when one exists.
- Use `FieldCaption`/`TableCaption` in messages, never hardcoded field names.

**Data access and performance**
- `SetLoadFields` before `Get`/`Find*` when you read few fields.
- Existence check → `IsEmpty()`. Totals → `CalcSums`. One record → `FindFirst`. A loop → filtered `FindSet`.
- No `Get`/`FindFirst`/`CalcFields` inside a loop over many records: filter once, use a query, or cache in a Dictionary.
- Loop that modifies → `FindSet(true)`. Do not modify a field that is part of the current key or filter while looping.
- Prefer `ReadIsolation` over `LockTable` when the runtime supports it; lock late, hold briefly.
- No `Commit` in business logic unless the plan justifies it.
- Reset or use a fresh record variable; do not inherit filters from a caller's `var` record by accident.

**Tests**
- Every codeunit with business logic gets a test codeunit in the test app. Internal objects are reached through `internalsVisibleTo`.
- `[SCENARIO]` / `[GIVEN]` / `[WHEN]` / `[THEN]` comments. One behaviour per test. At least one negative test per rule.
- Data from library codeunits and random values; no hardcoded numbers, no dependency on demo data or on another test's leftovers.
- Every UI interaction has a handler (`ConfirmHandler`, `MessageHandler`, ...). A negative test asserts the specific error, not just that one occurred.

**Build hygiene**
- The analyzers of the target profile stay on (AppSourceCop for AppSource, PerTenantExtensionCop for PTE, plus CodeCop and UICop). Never suppress a rule, with pragma or ruleset, to get a clean build.
- No `.al` files outside the app folders — the compiler picks up every `.al` file in the project. That is why the examples here are Markdown.

## Examples — read the one that matches the task

| Task | File |
|---|---|
| Subscribing to a standard event | `examples/event-subscriber.md` |
| Business logic, data access, loops | `examples/business-logic.md` |
| Raising an actionable error | `examples/error-handling.md` |
| Upgrade code and upgrade tags (escalation item — only when planned) | `examples/upgrade.md` |
| Test codeunit | `examples/test-codeunit.md` |
| Looks right, is wrong | `examples/anti-patterns.md` |

## Sources, in order of trust

1. Microsoft Learn (via MCP) and symbols (via `al_symbolsearch`)
2. Microsoft's public BCApps / System Application repository
3. alguidelines.dev

Never use code from clients or former employers.
