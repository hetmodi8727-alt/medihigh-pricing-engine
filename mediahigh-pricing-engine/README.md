# Mediahigh — Config-driven Pricing Engine

A modular Python pricing engine for a regional Gujarati news portal. Discounts, coupon rules and GST slabs are stored in JSON so rule changes do not require Python code changes.

## Features
- Priority-based discount evaluation and exclusive groups
- Stackable discounts
- Coupon validation: date window, minimum amount and category
- GST slab selection by product category
- Exact monetary arithmetic with `Decimal` and half-up paise rounding
- Indian currency grouping (₹1,23,456.78)
- DD/MM/YYYY date input; date policy uses India-local calendar dates (IST)
- 30 automated unit tests

## Requirements
- Python 3.9 or newer
- No third-party packages required

## Setup
```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd mediahigh-pricing-engine
python -m unittest discover -s tests -v
```

## Run a pricing example
```bash
python -c "from pricing_engine import PricingEngine; from money import format_inr; e=PricingEngine('config/pricing_rules.json'); r=e.calculate('999.00', category='subscription', coupon_code='GUJARAT20'); print('Payable:', format_inr(r['total']))"
```

## Configure rules
Edit `config/pricing_rules.json`.

- `discounts`: `id`, `priority`, `percent`, `min_amount`, `categories`, optional `exclusive_group`, optional `exclusive`.
- `coupons`: `code`, `percent`, `min_amount`, `categories`, `valid_from`, `valid_to`.
- `gst_slabs`: `categories`, `rate`.

Higher `priority` runs first. Discounts in the same `exclusive_group` cannot both apply. A rule with `exclusive: true` stops further discount processing. Discounts are calculated sequentially against the remaining price.

## API
```python
result = engine.calculate(
    base_price="999.00",
    category="subscription",
    coupon_code="GUJARAT20",
    date="30/11/2026"
)
```
Returns Decimal values for base price, discounts, taxable amount, GST and total.

## Design note
The engine separates rule loading/validation, money handling and pricing orchestration. The rule data model is JSON with three collections: discounts, coupons and GST slabs. The algorithm validates inputs, sorts discounts by descending priority, applies category/minimum/exclusivity checks, validates an optional coupon, selects a GST slab, and returns a structured breakdown.

## Edge cases handled
Invalid amounts/configuration, non-finite numbers, negative prices, unknown/expired coupons, coupon minimum/category mismatch, invalid dates, missing GST slabs, zero prices and rounding to paise.

## India locale note
Money is represented internally as `Decimal` INR and formatted with Indian digit grouping. Dates are parsed in `DD/MM/YYYY`. The date field is a local calendar date interpreted under the portal's IST policy; no UTC conversion is performed.
