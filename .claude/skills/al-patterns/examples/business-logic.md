# Business-logic codeunit

```al
codeunit 50101 "ABC Equipment Availability"
{
    Access = Internal;

    procedure IsReserved(EquipmentNo: Code[20]; FromDate: Date; ToDate: Date): Boolean
    var
        ABCEquipmentReservation: Record "ABC Equipment Reservation";
    begin
        // Fresh local record variable: no filters inherited from a caller.
        ABCEquipmentReservation.SetRange("Equipment No.", EquipmentNo);
        ABCEquipmentReservation.SetFilter("Starting Date", '<=%1', ToDate);
        ABCEquipmentReservation.SetFilter("Ending Date", '>=%1', FromDate);
        // Existence question -> IsEmpty. No rows are fetched.
        exit(not ABCEquipmentReservation.IsEmpty());
    end;

    procedure ReservedHours(EquipmentNo: Code[20]): Decimal
    var
        ABCEquipmentReservation: Record "ABC Equipment Reservation";
    begin
        ABCEquipmentReservation.SetRange("Equipment No.", EquipmentNo);
        // A total -> CalcSums. One SQL aggregate instead of a loop.
        ABCEquipmentReservation.CalcSums(Hours);
        exit(ABCEquipmentReservation.Hours);
    end;

    procedure ReleaseExpiredReservations(AsOfDate: Date)
    var
        ABCEquipmentReservation: Record "ABC Equipment Reservation";
    begin
        // Filter on Status is safe here only because we use ModifyAll.
        // In a FindSet loop, changing a filtered field makes rows skip or repeat.
        ABCEquipmentReservation.SetRange(Status, ABCEquipmentReservation.Status::Active);
        ABCEquipmentReservation.SetFilter("Ending Date", '<%1', AsOfDate);
        if ABCEquipmentReservation.IsEmpty() then
            exit;
        // Set-based update. Pass true only if OnModify logic must run per row.
        ABCEquipmentReservation.ModifyAll(Status, ABCEquipmentReservation.Status::Released, false);
    end;

    procedure CheckSalesDocument(SalesHeader: Record "Sales Header")
    var
        SalesLine: Record "Sales Line";
        CheckedEquipment: List of [Code[20]];
    begin
        SalesLine.SetRange("Document Type", SalesHeader."Document Type");
        SalesLine.SetRange("Document No.", SalesHeader."No.");
        SalesLine.SetFilter("ABC Equipment No.", '<>%1', '');
        // Only the fields this loop reads. Must come before FindSet.
        SalesLine.SetLoadFields("ABC Equipment No.", "Shipment Date");
        if SalesLine.FindSet() then
            repeat
                // Cache instead of repeating the same lookup for every line.
                if not CheckedEquipment.Contains(SalesLine."ABC Equipment No.") then begin
                    CheckedEquipment.Add(SalesLine."ABC Equipment No.");
                    CheckNotBlocked(SalesLine."ABC Equipment No.");
                end;
            until SalesLine.Next() = 0;
    end;

    local procedure CheckNotBlocked(EquipmentNo: Code[20])
    begin
        // See error-handling.md
    end;
}
```

Why it is built this way:

- **Public procedures are the unit under test.** They take simple parameters, so a test does not need to post a document to reach them.
- **Pick the cheapest data operation that answers the question:** `IsEmpty` < `CalcSums` < `FindFirst` < `FindSet`.
- **`SetLoadFields` is set per read.** Reading a field that was not loaded triggers an extra round trip per row, which is worse than not using it.
- **No `Commit`.** The caller owns the transaction.
