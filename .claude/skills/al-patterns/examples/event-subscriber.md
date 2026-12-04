# Event subscriber

Shape only. Confirm the event name and parameters with `al_symbolsearch` before use.

```al
codeunit 50100 "ABC Sales Post Subscribers"
{
    Access = Internal;

    // A subscriber may declare only the parameters it needs, but names and
    // types must match the publisher exactly - a typo fails at compile time
    // at best, and silently receives nothing at worst.
    [EventSubscriber(ObjectType::Codeunit, Codeunit::"Sales-Post", 'OnBeforePostSalesDoc', '', false, false)]
    local procedure CheckEquipmentOnBeforePostSalesDoc(var SalesHeader: Record "Sales Header"; PreviewMode: Boolean)
    var
        ABCEquipmentAvailability: Codeunit "ABC Equipment Availability";
    begin
        // Preview must not have side effects, and usually should not block.
        if PreviewMode then
            exit;

        // The subscriber only delegates. Logic lives in a codeunit that tests
        // can call directly without posting a document.
        ABCEquipmentAvailability.CheckSalesDocument(SalesHeader);
    end;

    [EventSubscriber(ObjectType::Table, Database::Customer, 'OnAfterDeleteEvent', '', false, false)]
    local procedure RemoveReservationsOnAfterDeleteCustomer(var Rec: Record Customer; RunTrigger: Boolean)
    var
        ABCEquipmentReservation: Record "ABC Equipment Reservation";
    begin
        // Table events also fire for temporary records (buffers, lookups).
        // Without this check the code deletes real data for a temp delete.
        if Rec.IsTemporary() then
            exit;
        // Respect callers that deliberately skipped triggers (data upgrade, import).
        if not RunTrigger then
            exit;

        ABCEquipmentReservation.SetRange("Customer No.", Rec."No.");
        if not ABCEquipmentReservation.IsEmpty() then
            ABCEquipmentReservation.DeleteAll(true);
    end;
}
```

Why it is built this way:

- **Dedicated subscribers codeunit** — one place to see everything the extension hooks into.
- **Procedure name = what it does + the event** — readable in the call stack and in the event subscriptions page.
- **No `Commit`, no `Message`/`Confirm`** — the subscriber runs inside someone else's transaction, possibly in a background session or a web service call.
- **No `IsHandled := true`** unless the plan explicitly replaces standard behaviour; it disables standard code and every other subscriber's expectation of it.
- **Last two attribute arguments stay `false, false`** (`SkipOnMissingLicense`, `SkipOnMissingPermission`) so that problems surface as errors instead of the subscriber silently not running.
