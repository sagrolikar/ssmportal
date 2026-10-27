"""Read-only fee summaries for FeeDesk's legacy and category-wise payloads."""

from decimal import Decimal, InvalidOperation


def _amount(value):
    if value is None or str(value).strip() == '':
        return Decimal('0')
    try:
        result = Decimal(str(value).replace(',', '').strip())
    except InvalidOperation as exc:
        raise ValueError('Invalid FeeDesk amount') from exc
    if not result.is_finite() or result < 0:
        raise ValueError('Invalid FeeDesk amount')
    return result


def normalized_fee_metadata(student):
    """Keep only reconciled category amounts; never invent a missing split.

    Legacy FeeDesk labels the combined regular+package balance as "package" if
    any package assignment exists. Its category label is NOT a fee breakdown.
    Explicit None values invalidate an older split when a legacy sender syncs.
    """
    paid = _amount(student.get('fee_paid'))
    remaining = _amount(student.get('fee_remaining'))
    raw_total = student.get('fee_total')
    total = _amount(raw_total) if raw_total not in (None, '') else paid + remaining
    metadata = {
        'fee_total': str(total) if raw_total not in (None, '') else None,
        'fee_breakdown': None,
    }
    breakdown = student.get('fee_breakdown')
    if not isinstance(breakdown, dict):
        return metadata
    normalized = {}
    try:
        for category in ('regular', 'package'):
            row = breakdown.get(category)
            if not isinstance(row, dict) or any(
                    row.get(key) in (None, '') for key in ('total', 'paid', 'remaining')):
                return metadata
            values = {key: _amount(row[key]) for key in ('total', 'paid', 'remaining')}
            if abs(values['remaining'] - max(
                    Decimal('0'), values['total'] - values['paid'])) > Decimal('0.01'):
                return metadata
            normalized[category] = values
    except ValueError:
        return metadata
    for key, expected in (('total', total), ('paid', paid), ('remaining', remaining)):
        if abs(sum(row[key] for row in normalized.values()) - expected) > Decimal('0.01'):
            return metadata
    metadata['fee_breakdown'] = {
        category: {key: str(value) for key, value in row.items()}
        for category, row in normalized.items()
    }
    return metadata


def student_fee_summary(student):
    """Return totals from the roster, with unknown category totals left None."""
    metadata = normalized_fee_metadata(student)
    paid = float(_amount(student.get('fee_paid')))
    remaining = float(_amount(student.get('fee_remaining')))
    total = float(_amount(metadata['fee_total'])) if metadata['fee_total'] is not None else paid + remaining
    breakdown = metadata['fee_breakdown']
    regular_total = package_total = None
    if breakdown:
        regular_total = float(_amount(breakdown['regular']['total']))
        package_total = float(_amount(breakdown['package']['total']))
    else:
        # The legacy sender chooses regular only when NO package is assigned.
        category = str(student.get('fee_category') or '').casefold()
        if (any(label in category for label in ('नियमित', 'regular', 'शैक्षणिक'))
                and not any(label in category for label in ('पॅकेज', 'package'))):
            regular_total, package_total = total, 0.0
    return {
        'regular_total': regular_total,
        'package_total': package_total,
        'total_fee': total,
        'total': total,
        'paid': paid,
        'remaining': remaining,
        'is_fully_paid': total > 0 and remaining <= 0,
        'breakdown_available': regular_total is not None and package_total is not None,
    }
