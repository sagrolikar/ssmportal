"""Read-only FeeDesk fee totals and receipt numbers for the portal report."""

from decimal import Decimal, InvalidOperation


def _money(value):
    try:
        amount = Decimal(str(value or 0).replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        raise ValueError("Invalid FeeDesk fee amount")
    if not amount.is_finite() or amount < 0:
        raise ValueError("Invalid FeeDesk fee amount")
    return amount.quantize(Decimal("0.01"))


def _fee_bucket(category):
    label = str(category or "").strip().casefold()
    if any(token in label for token in ("पॅकेज", "कौशल्य", "package", "skill")):
        return "skill"
    if any(token in label for token in ("नियमित", "शैक्षणिक", "regular")):
        return "regular"
    return None


def build_student_fee_payload(assignments, receipts, payments, is_rte, rte_net_amount):
    """Build a sender snapshot without changing any FeeDesk records.

    Category totals are emitted only when assignment, payment, and receipt
    amounts can be reconciled exactly. Aggregate totals always use the same
    assignments and receipts as FeeDesk's existing sync.
    """
    categories = {
        "regular": {"total": Decimal("0.00"), "paid": Decimal("0.00")},
        "skill": {"total": Decimal("0.00"), "paid": Decimal("0.00")},
    }
    category_data_complete = True
    assigned_amounts = []
    items = {}

    def regular_item(fee_type):
        key = str(getattr(fee_type, "id", "") or getattr(fee_type, "name", "") or "").strip()
        if not key:
            return None
        if key not in items:
            items[key] = {
                "key": key, "name": str(getattr(fee_type, "name", "") or key),
                "total": Decimal("0.00"), "paid": Decimal("0.00"),
            }
        return items[key]

    for assignment in assignments:
        amount = _money(rte_net_amount(assignment.assigned_amount, is_rte))
        assigned_amounts.append(amount)
        bucket = _fee_bucket(getattr(getattr(assignment, "fee_type", None), "category", None))
        if bucket is None:
            category_data_complete = False
        else:
            categories[bucket]["total"] += amount
            if bucket == "regular":
                item = regular_item(assignment.fee_type)
                if item is not None:
                    item["total"] += amount

    receipt_rows = list(receipts or [])
    total_assigned = sum(assigned_amounts, Decimal("0.00")).quantize(Decimal("0.01"))
    total_paid = sum(
        (_money(receipt.total_amount) for receipt in receipt_rows),
        Decimal("0.00"),
    ).quantize(Decimal("0.01"))
    total_remaining = max(Decimal("0.00"), total_assigned - total_paid).quantize(Decimal("0.01"))

    for payment in payments or []:
        amount = _money(payment.amount)
        bucket = _fee_bucket(getattr(getattr(payment, "fee_type", None), "category", None))
        if bucket is None:
            category_data_complete = False
        else:
            categories[bucket]["paid"] += amount
            if bucket == "regular":
                item = regular_item(payment.fee_type)
                if item is not None:
                    item["paid"] += amount

    breakdown = None
    if category_data_complete:
        normalized = {}
        for bucket, values in categories.items():
            fee_total = values["total"].quantize(Decimal("0.01"))
            fee_paid = values["paid"].quantize(Decimal("0.01"))
            normalized[bucket] = {
                "total": fee_total,
                "paid": fee_paid,
                "remaining": max(Decimal("0.00"), fee_total - fee_paid).quantize(Decimal("0.01")),
            }
        if (
            abs(sum((row["total"] for row in normalized.values()), Decimal("0.00"))
                - total_assigned) <= Decimal("0.01")
            and abs(sum((row["paid"] for row in normalized.values()), Decimal("0.00"))
                    - total_paid) <= Decimal("0.01")
            and abs(sum((row["remaining"] for row in normalized.values()), Decimal("0.00"))
                    - total_remaining) <= Decimal("0.01")
        ):
            breakdown = {
                bucket: {key: f"{value:.2f}" for key, value in values.items()}
                for bucket, values in normalized.items()
            }

    receipt_numbers = []
    for receipt in receipt_rows:
        number = str(getattr(receipt, "receipt_number", "") or "").strip()
        if number and number not in receipt_numbers:
            receipt_numbers.append(number)

    fee_items = None
    if breakdown is not None and (
        sum((item["total"] for item in items.values()), Decimal("0.00")) == categories["regular"]["total"]
        and sum((item["paid"] for item in items.values()), Decimal("0.00")) == categories["regular"]["paid"]
    ):
        fee_items = [
            {
                "key": item["key"], "name": item["name"],
                "total": f'{item["total"]:.2f}',
                "paid": f'{item["paid"]:.2f}',
                "remaining": f'{max(Decimal("0.00"), item["total"] - item["paid"]):.2f}',
            }
            for item in items.values()
        ]
    return {
        "fee_total": f"{total_assigned:.2f}",
        "fee_paid": f"{total_paid:.2f}",
        "fee_remaining": f"{total_remaining:.2f}",
        "fee_breakdown": breakdown,
        "fee_items": fee_items,
        "receipt_numbers": receipt_numbers,
    }
