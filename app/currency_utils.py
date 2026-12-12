import re
from decimal import Decimal, InvalidOperation


AMOUNT_PATTERN = re.compile(r"^(?:0|[1-9]\d*)\.\d{2}$")


def parse_amount(value):
    if not isinstance(value, str):
        raise ValueError("amount")
    value = value.strip()
    if not AMOUNT_PATTERN.fullmatch(value):
        raise ValueError("amount")
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise ValueError("amount")
    if amount <= 0:
        raise ValueError("amount")
    return amount


def to_paise(value):
    amount = parse_amount(value) if isinstance(value, str) else Decimal(str(value))
    paise = amount * 100
    if paise != paise.to_integral_value():
        raise ValueError("amount")
    return int(paise)


def to_float(value):
    if isinstance(value, str):
        return float(parse_amount(value))
    return float(value)


def round_rupees(value):
    return float(parse_amount(value)) if isinstance(value, str) else round(float(value), 2)


def as_money(value):
    if isinstance(value, str):
        amount = parse_amount(value)
    else:
        amount = Decimal(str(value))
    return f"{amount:.2f}"
