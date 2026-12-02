from datetime import datetime
from decimal import Decimal
from money import amount, PricingError
from rule_loader import load_rules

ZERO = Decimal("0.00")

def parse_ist_date(value):
    """Parse DD/MM/YYYY as an India-local calendar date (IST policy)."""
    try:
        return datetime.strptime(value, "%d/%m/%Y").date()
    except (TypeError, ValueError) as exc:
        raise PricingError("Date must use DD/MM/YYYY") from exc

class PricingEngine:
    def __init__(self, config_path):
        self.rules = load_rules(config_path)

    def calculate(self, base_price, category="digital", coupon_code=None, date="30/11/2026"):
        original = amount(base_price)
        if original < ZERO:
            raise PricingError("Base price cannot be negative")
        today = parse_ist_date(date)
        current = original
        applied, blocked_groups = [], set()

        candidates = sorted(
            (r for r in self.rules["discounts"]
             if category in r.get("categories", ["*"]) or "*" in r.get("categories", [])),
            key=lambda r: (-int(r.get("priority", 0)), r["id"])
        )
        for rule in candidates:
            group = rule.get("exclusive_group")
            if group and group in blocked_groups:
                continue
            minimum = amount(rule.get("min_amount", "0"))
            if current < minimum:
                continue
            discount = (current * Decimal(str(rule["percent"])) / Decimal("100"))
            discount = amount(discount)
            if discount <= ZERO:
                continue
            current = max(ZERO, amount(current - discount))
            applied.append({"id": rule["id"], "discount": discount})
            if group:
                blocked_groups.add(group)
            if rule.get("exclusive", False):
                break

        coupon_discount = ZERO
        if coupon_code:
            coupon = next((c for c in self.rules["coupons"]
                           if c["code"].casefold() == coupon_code.casefold()), None)
            if coupon is None:
                raise PricingError("Unknown coupon code")
            start = parse_ist_date(coupon["valid_from"])
            end = parse_ist_date(coupon["valid_to"])
            if not start <= today <= end:
                raise PricingError("Coupon is not valid on this date")
            if original < amount(coupon.get("min_amount", "0")):
                raise PricingError("Order does not meet coupon minimum")
            allowed = coupon.get("categories", ["*"])
            if category not in allowed and "*" not in allowed:
                raise PricingError("Coupon is not valid for this category")
            coupon_discount = amount(current * Decimal(str(coupon["percent"])) / Decimal("100"))
            current = max(ZERO, amount(current - coupon_discount))

        gst_rate = self._gst_rate(category)
        gst = amount(current * gst_rate / Decimal("100"))
        total_discount = amount(original - (current + coupon_discount))
        # total_discount is the pre-coupon discount amount; coupon is returned separately.
        return {
            "currency": "INR",
            "base_price": original,
            "discounts": applied,
            "discount_total": amount(sum((x["discount"] for x in applied), ZERO)),
            "coupon_code": coupon_code,
            "coupon_discount": coupon_discount,
            "taxable_amount": current,
            "gst_rate": gst_rate,
            "gst": gst,
            "total": amount(current + gst),
        }

    def _gst_rate(self, category):
        matches = [s for s in self.rules["gst_slabs"]
                   if category in s.get("categories", ["*"]) or "*" in s.get("categories", [])]
        if not matches:
            raise PricingError(f"No GST slab configured for category: {category}")
        return Decimal(str(matches[0]["rate"]))
