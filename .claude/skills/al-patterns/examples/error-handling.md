# Actionable error with ErrorInfo

```al
codeunit 50102 "ABC Equipment Check"
{
    Access = Internal;

    var
        // Suffix tells the analyzer and the translator what kind of text this is.
        EquipmentBlockedTitleLbl: Label 'Equipment is blocked';
        // Comment explains every placeholder: the translator sees only this line.
        EquipmentBlockedErr: Label 'Equipment %1 is blocked and cannot be used on a sales document. Clear the %2 field on the equipment card, or choose another equipment.', Comment = '%1 = Equipment No., %2 = caption of the Blocked field';
        ShowEquipmentLbl: Label 'Show equipment';

    procedure CheckNotBlocked(EquipmentNo: Code[20])
    var
        ABCEquipment: Record "ABC Equipment";
        BlockedErrorInfo: ErrorInfo;
    begin
        ABCEquipment.SetLoadFields(Blocked);
        // Get without "if": a missing record is a real error and the platform
        // message for it is already good.
        ABCEquipment.Get(EquipmentNo);
        if not ABCEquipment.Blocked then
            exit;

        BlockedErrorInfo.Title := EquipmentBlockedTitleLbl;
        // FieldCaption, not a hardcoded field name: stays correct when translated.
        BlockedErrorInfo.Message := StrSubstNo(EquipmentBlockedErr, ABCEquipment."No.", ABCEquipment.FieldCaption(Blocked));
        // Tells the client which record the error is about...
        BlockedErrorInfo.RecordId := ABCEquipment.RecordId();
        // ...and gives the user a one-click way to go and fix it.
        BlockedErrorInfo.PageNo := Page::"ABC Equipment Card";
        BlockedErrorInfo.AddNavigationAction(ShowEquipmentLbl);
        Error(BlockedErrorInfo);
    end;
}
```

Why it is built this way:

- **The message answers three questions:** what is wrong, on which record, what can I do. "Equipment is blocked." alone fails the third.
- **Simple field validation** can stay with `TestField` / `FieldError` — the platform builds a good message. Use `ErrorInfo` when you can offer context or an action.
- **No string concatenation of translated fragments.** One label, placeholders, `StrSubstNo`.
- **No personal or sensitive data in error text** — it ends up in telemetry.
- **Tests assert on a stable part of the message** (here the equipment number), see `test-codeunit.md`.
