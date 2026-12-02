from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

PAISE = Decimal("0.01")

class PricingError(ValueError):
    """Raised when pricing input or configuration is invalid."""

def amount(value) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise PricingError(f"Invalid monetary value: {value!r}")
    if not result.is_finite():
        raise PricingError("Money must be a finite number")
    return result.quantize(PAISE, rounding=ROUND_HALF_UP)

def format_inr(value: Decimal) -> str:
    """Format a Decimal in Indian grouping style (e.g. ₹1,23,456.78)."""
    value = amount(value)
    sign = "-" if value < 0 else ""
    whole, fraction = f"{abs(value):.2f}".split(".")
    if len(whole) > 3:
        last_three, rest = whole[-3:], whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        whole = ",".join(groups + [last_three])
    return f"{sign}₹{whole}.{fraction}"

print(amount("1234.567"))
print(format_inr(Decimal("123456.78")))
print(format_inr(Decimal("5000")))