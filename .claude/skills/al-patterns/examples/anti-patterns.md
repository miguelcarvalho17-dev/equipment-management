# Anti-patterns — looks right, is wrong

Add an entry when the reviewer catches the same mistake twice. Keep each entry to the wrong shape, why it is wrong, and the fix. Prune entries that no longer happen.

## Data access

**`Get` or `FindFirst` inside a loop**
```al
repeat
    Item.Get(SalesLine."No.");   // one SQL round trip per line
until SalesLine.Next() = 0;
```
Wrong because cost grows with the number of lines. Fix: cache in a `Dictionary`, filter once, or use a query.

**`FindSet` + `Count` or `FindFirst` to test existence**
`if Rec.FindFirst() then` or `if Rec.Count() > 0 then` when only existence matters fetches or counts rows for nothing. Fix: `if not Rec.IsEmpty() then`.

**`FindFirst` followed by `repeat ... until Next() = 0`**
`FindFirst` fetches one row; the loop then issues new queries. Fix: `FindSet`.

**Modifying the field you filter or sort on, inside the loop**
```al
Rec.SetRange(Status, Rec.Status::Open);
if Rec.FindSet(true) then
    repeat
        Rec.Status := Rec.Status::Closed;
        Rec.Modify();              // the row leaves the filter mid-iteration
    until Rec.Next() = 0;
```
Wrong because rows are skipped or the loop ends early. Fix: `ModifyAll`, or loop a second record variable and modify through another.

**`SetLoadFields` and then reading another field**
Reading a field that was not loaded makes the platform fetch the row again. Fix: list every field the code path reads, or drop `SetLoadFields`.

**Reusing a `var` record parameter for your own lookup**
Setting filters on the caller's record changes what the caller sees afterwards. Fix: a local record variable.

**`Rec.Modify()` after `Rec.Get()` in a subscriber that received `Rec` by `var`**
The `Get` discards changes the publisher has not written yet. Fix: work on the passed `Rec`; do not re-read it.

## Events

**Subscriber on a table event without `IsTemporary` check**
Runs for temporary buffers too and writes real data. Fix: `if Rec.IsTemporary() then exit;`.

**`Commit` in a subscriber**
Splits the publisher's transaction; a later error can no longer roll back. Fix: remove it; if truly required it is a design question for the planner.

**`Message` / `Confirm` in posting or background code**
Fails or hangs in job queue, API and web service sessions. Fix: no UI; if unavoidable, guard with `GuiAllowed()`.

**Setting `IsHandled := true` to "add" behaviour**
It switches standard behaviour off. Fix: use an `OnAfter...` event, or leave `IsHandled` alone.

**Subscribing to an event that was not verified**
An event name remembered from another BC version. Fix: `al_symbolsearch`, exact signature.

## Errors and text

**`Error('Customer ' + Customer."No." + ' is blocked')`**
Not translatable, fails CodeCop. Fix: Label + `StrSubstNo`, or `ErrorInfo`.

**Label without `Comment` for placeholders**
The translator cannot know what `%1` is. Fix: `Comment = '%1 = ...'`.

**`if not Rec.Get(...) then exit;` hiding a real problem**
Silently does nothing when the record should exist. Fix: plain `Get` when absence is an error; `if not Get` only when absence is a valid state.

## Target validation and upgrade

**Deleting or renaming a field/object that already shipped**
Breaking change: AppSourceCop rejects it (AppSource), and in either target customer data is lost. Fix: `ObsoleteState = Pending`, new field alongside, upgrade code to move data (escalate).

**Changing a field's type or shortening its length**
Same as above. Fix: new field + obsolete the old one.

**`#pragma warning disable` or a ruleset entry to silence an analyzer**
Hides the problem until validation or deployment. Fix: fix the code; if the rule is truly wrong for the project, escalate.

**Hardcoded object ID or an ID copied from an example**
Collides or falls outside the range. Fix: `al_getnextobjectid`.

**New table or page not added to the permission set**
Works for SUPER in tests, fails for every real user. Fix: add the object to the existing permission set in the same change.

**`DataClassification = ToBeClassified`**
Rejected by AppSource validation, and wrong for a PTE too. Fix: classify the field.

**Adding captions, ToolTips or labels and checking only `al_compile`**
A new `Caption`, `ToolTip` or translatable label compiles clean, but `al_compile` does not write `app/Translations/Equipment Management.g.xlf`. The change then ships without its translation units, and AppSource validation expects them (FR-056 round 1: BLOCKER). Fix: run `al_build` on `app/`, check the new trans-units in the diff, and include the regenerated `.g.xlf` in the change.

## Interfaces

**`internal` or `local` on a method that implements an interface**
```al
codeunit 50147 "EQM BC Notification Provider" implements "EQM INotification Provider"
{
    Access = Internal;

    internal procedure Send(var NotificationPayload: Codeunit "EQM Notification Payload")   // not allowed
```
Wrong because an implementing method must be public (AL0920, an error as AL0921 from runtime 17), even inside an `Access = Internal` codeunit or a test spy. Microsoft Learn says a non-public implementation is not dispatched correctly at runtime. The local compiler may not report it, so a clean local build proves nothing (FR-064: the developer and the first review both missed it; a docs check caught it). Fix: declare the method as plain `procedure`. The codeunit's `Access = Internal` still keeps the type out of the public surface. Helpers on the same codeunit that are not part of the interface can stay `internal`.

## Tests

**Editing an old test so the new code passes**
The old test was the specification. Fix: stop and report; the plan or the code is wrong.

**`asserterror` without `Assert.ExpectedError`**
Passes for any error, including the wrong one. Fix: assert the message or error code.

**Test relies on demo data or on another test's records**
Passes locally, fails in the pipeline. Fix: create everything in the test.

**Only the happy path is tested**
The business rule is the negative case. Fix: one test per rule that proves it blocks.

**`StrSubstNo` placeholder directly before digits in a label**
```al
RequestStartNoTok: Label 'EQMPITR%11001', Locked = true;   // %1 + 1001, or placeholder 11001?
```
Wrong because the text after the placeholder starts with digits, so the result depends on how the runtime reads multi-digit placeholders (`%10` exists). A No. Series starting number built this way can lose its number or keep a literal `%`. Fix: put letters before and the placeholder last (`'EQMPITR%1'`), and let the counter supply the digits.

**Comparing a logged decimal with `Format` of a plain `Decimal` variable**
```al
Assert.AreEqual(Format(FirstCost, 0, 9), LogEntry."Old Value", '...');   // "474" vs "474.00"
```
Wrong because the app logged `Format(Rec.Cost, 0, 9)`, and formatting a record field adds its decimal places ("474.00"), while a plain variable gives "474". The test fails on text, not on the value. Fix: parse the logged text back with `Evaluate(Dec, Text, 9)` and compare the numbers.

**Merging repeated rule sites when keying a coverage register by (member, label)**
```python
sites = {(member, label) for member, label in matches}   # two Error(AlreadyPostedErr) in one member become one
```
Wrong because two `Error(` or `TestField(` sites with the same label in one procedure collapse into a single register entry. One covered site then hides an untested one, and Critical Process coverage is overstated against its 100% target (FR-047: `OnRun / AlreadyPostedErr` had a second, untested site). Fix: scan in source order and number repeats (`key`, `key#2`, `key#3`), so each site needs its own entry in `.github/coverage/coverage-register.json`.

**Region test on a decimal below 1000**
```al
OldCost := 1 + Random(1000) + 0.5;   // en-US Format(501.5) = '501.5', same as the XML text
Assert.AreEqual(Format(OldCost), LogEntry.GetLocalOldValue(), '...');
```
Wrong because the regional format only differs from the stored XML format once a thousands separator (or a different decimal separator) shows up. Under en-US a small value formats identically, so the test passes even if the conversion is removed (FR-056 round 1: MAJOR). Fix: use values of 1000 or more with a fraction (`1000 + Random(1000) + 0.5`), and add an `AreNotEqual` against the stored text so the test can fail.
