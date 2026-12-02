import json
from pathlib import Path
from money import PricingError

def load_rules(path):
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise PricingError(f"Could not load pricing rules: {exc}") from exc
    validate_rules(data)
    return data

def validate_rules(data):
    if not isinstance(data, dict):
        raise PricingError("Configuration root must be an object")
    for section in ("discounts", "coupons", "gst_slabs"):
        if not isinstance(data.get(section), list):
            raise PricingError(f"'{section}' must be a list")
    ids = set()
    for rule in data["discounts"]:
        if not rule.get("id") or rule["id"] in ids:
            raise PricingError("Discount rule IDs must be present and unique")
        ids.add(rule["id"])
        if not 0 <= float(rule.get("percent", -1)) <= 100:
            raise PricingError(f"Invalid discount percentage in {rule['id']}")
    for coupon in data["coupons"]:
        if not coupon.get("code"):
            raise PricingError("Every coupon needs a code")
        if not 0 <= float(coupon.get("percent", -1)) <= 100:
            raise PricingError(f"Invalid coupon percentage: {coupon['code']}")
    for slab in data["gst_slabs"]:
        if not 0 <= float(slab.get("rate", -1)) <= 100:
            raise PricingError("GST rate must be between 0 and 100")
