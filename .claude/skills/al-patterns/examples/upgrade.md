# Upgrade codeunit with upgrade tags

Upgrade code is an escalation item. Write it only when the plan says the user approved it. Check the current guidance in Microsoft Learn ("Upgrading extensions", "Upgrade tags") before writing.

```al
codeunit 50110 "ABC Upgrade"
{
    Subtype = Upgrade;
    Access = Internal;

    trigger OnUpgradePerCompany()
    begin
        // One procedure per data change, each guarded by its own tag.
        UpgradeReservationStatus();
    end;

    local procedure UpgradeReservationStatus()
    var
        ABCEquipmentReservation: Record "ABC Equipment Reservation";
        UpgradeTag: Codeunit "Upgrade Tag";
    begin
        // The tag makes the step run exactly once per company, however many
        // times the upgrade is retried or versions are skipped.
        if UpgradeTag.HasUpgradeTag(GetReservationStatusTag()) then
            exit;

        // Set-based, no triggers: upgrade runs on full production data volume
        // inside the upgrade time window. Row-by-row loops are what make
        // upgrades time out.
        ABCEquipmentReservation.SetRange(Status, ABCEquipmentReservation.Status::" ");
        ABCEquipmentReservation.ModifyAll(Status, ABCEquipmentReservation.Status::Active, false);

        UpgradeTag.SetUpgradeTag(GetReservationStatusTag());
    end;

    internal procedure GetReservationStatusTag(): Code[250]
    begin
        // Affix + what + date. Never reuse or edit a tag once shipped.
        exit('ABC-ReservationStatusDefault-20260101');
    end;

    // Registers the tag so a company created after the upgrade is marked as
    // already upgraded instead of running old upgrade code on new data.
    [EventSubscriber(ObjectType::Codeunit, Codeunit::"Upgrade Tag", 'OnGetPerCompanyUpgradeTags', '', false, false)]
    local procedure RegisterPerCompanyTags(var PerCompanyUpgradeTags: List of [Code[250]])
    begin
        PerCompanyUpgradeTags.Add(GetReservationStatusTag());
    end;
}
```

The install codeunit must mark a fresh install as up to date, otherwise the first upgrade runs every old step against a tenant that never had the old data:

```al
codeunit 50111 "ABC Install"
{
    Subtype = Install;
    Access = Internal;

    trigger OnInstallAppPerCompany()
    var
        UpgradeTag: Codeunit "Upgrade Tag";
        ABCUpgrade: Codeunit "ABC Upgrade";
    begin
        if not UpgradeTag.HasUpgradeTag(ABCUpgrade.GetReservationStatusTag()) then
            UpgradeTag.SetUpgradeTag(ABCUpgrade.GetReservationStatusTag());
    end;
}
```

Rules:

- **Idempotent.** Running the upgrade twice gives the same result as once.
- **No UI, no HTTP, no assumptions about setup data existing.**
- **Errors abort the whole upgrade** for the tenant. Guard reads (`if Get`) and decide deliberately what must fail.
- **Moving data out of an obsoleted field** — consider `DataTransfer` (upgrade codeunits only) for large tables.
- **Never use version checks** (`ModuleInfo.DataVersion`) to decide whether a step runs; use tags.
