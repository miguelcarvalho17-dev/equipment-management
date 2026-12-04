# Test codeunit

Lives in the test app. Confirm library codeunit and procedure names with `al_symbolsearch` — they differ between BC versions.

```al
codeunit 50150 "ABC Equipment Check Test"
{
    Subtype = Test;
    TestPermissions = Disabled;

    var
        Assert: Codeunit "Library Assert";
        Any: Codeunit Any;

    [Test]
    procedure BlockedEquipmentCannotBeUsed()
    var
        ABCEquipment: Record "ABC Equipment";
        ABCEquipmentCheck: Codeunit "ABC Equipment Check";
    begin
        // [SCENARIO] Using a blocked equipment raises an error that names it
        // [GIVEN] A blocked equipment
        CreateEquipment(ABCEquipment, true);

        // [WHEN] The equipment is checked
        asserterror ABCEquipmentCheck.CheckNotBlocked(ABCEquipment."No.");

        // [THEN] The error names the equipment
        // Assert on the specific error: a bare asserterror also passes when
        // the code fails for an unrelated reason (missing setup, permission).
        Assert.ExpectedError(ABCEquipment."No.");
    end;

    [Test]
    procedure UnblockedEquipmentPassesCheck()
    var
        ABCEquipment: Record "ABC Equipment";
        ABCEquipmentCheck: Codeunit "ABC Equipment Check";
    begin
        // [SCENARIO] An equipment that is not blocked passes the check
        // [GIVEN] An equipment that is not blocked
        CreateEquipment(ABCEquipment, false);

        // [WHEN] The equipment is checked
        ABCEquipmentCheck.CheckNotBlocked(ABCEquipment."No.");

        // [THEN] No error is raised (reaching this line is the assertion)
    end;

    // Each test builds its own data. Random keys keep tests independent of
    // each other and of whatever is in the database.
    local procedure CreateEquipment(var ABCEquipment: Record "ABC Equipment"; Blocked: Boolean)
    begin
        ABCEquipment.Init();
        ABCEquipment."No." := CopyStr(Any.AlphanumericText(MaxStrLen(ABCEquipment."No.")), 1, MaxStrLen(ABCEquipment."No."));
        ABCEquipment.Blocked := Blocked;
        ABCEquipment.Insert(true);
    end;
}
```

Why it is built this way:

- **Positive and negative test per rule.** The negative test alone does not prove the check lets valid data through.
- **Test the business codeunit directly**, not through a page or a full posting, unless the wiring itself is what you are testing. Add one integration test for the subscriber wiring.
- **Reusable creation helpers** go in an `ABC Library - ...` codeunit once a second test codeunit needs them.
- **UI in the code under test needs a handler**, declared on the test: `[HandlerFunctions('ConfirmYesHandler')]`. An unhandled dialog fails the test; an unused handler fails it too.
- **`TestPermissions = Disabled`** is the simple default. Add a dedicated permission test when the change is about permissions.
- **Internal objects** are reachable because the main app lists the test app in `internalsVisibleTo`.
- **Never** depend on demo data (`Customer.Get('10000')`), on test execution order, or on `WorkDate` being a particular date.
