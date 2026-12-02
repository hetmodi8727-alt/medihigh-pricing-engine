import unittest
import tempfile
import json
from pathlib import Path
from decimal import Decimal
from pricing_engine import PricingEngine
from money import amount, format_inr, PricingError

CONFIG = Path(__file__).parents[1] / "config" / "pricing_rules.json"

class PricingEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = PricingEngine(CONFIG)

    def test_decimal_rounding_half_up(self): self.assertEqual(amount("1.005"), Decimal("1.01"))
    def test_indian_format_small(self): self.assertEqual(format_inr(Decimal("1234.5")), "₹1,234.50")
    def test_indian_format_lakh(self): self.assertEqual(format_inr(Decimal("1234567.89")), "₹12,34,567.89")
    def test_base_price_preserved(self): self.assertEqual(self.engine.calculate("100")["base_price"], Decimal("100.00"))
    def test_negative_price_rejected(self):
        with self.assertRaises(PricingError): self.engine.calculate("-1")
    def test_invalid_price_rejected(self):
        with self.assertRaises(PricingError): self.engine.calculate("abc")
    def test_non_finite_price_rejected(self):
        with self.assertRaises(PricingError): self.engine.calculate("NaN")
    def test_subscription_priority_first(self):
        r = self.engine.calculate("1000", category="subscription")
        self.assertEqual(r["discounts"][0]["id"], "annual-plan")
    def test_exclusive_group_blocks_second_offer(self):
        r = self.engine.calculate("1000", category="subscription")
        ids = [x["id"] for x in r["discounts"]]
        self.assertNotIn("loyal-reader", ids)
    def test_stacked_general_discount(self):
        r = self.engine.calculate("100", category="digital")
        self.assertEqual(r["discount_total"], Decimal("10.00"))
    def test_subscription_discount_amount(self):
        r = self.engine.calculate("1000", category="subscription")
        self.assertEqual(r["discount_total"], Decimal("235.00"))
    def test_coupon_applied(self):
        r = self.engine.calculate("100", category="digital", coupon_code="GUJARAT20")
        self.assertEqual(r["coupon_discount"], Decimal("18.00"))
    def test_coupon_case_insensitive(self):
        r = self.engine.calculate("100", category="digital", coupon_code="gujarat20")
        self.assertEqual(r["coupon_discount"], Decimal("18.00"))
    def test_unknown_coupon_rejected(self):
        with self.assertRaises(PricingError): self.engine.calculate("100", coupon_code="NOPE")
    def test_coupon_outside_validity_rejected(self):
        with self.assertRaises(PricingError):
            self.engine.calculate("100", coupon_code="GUJARAT20", date="01/01/2027")
    def test_coupon_valid_on_start_date(self):
        r = self.engine.calculate("100", category="digital", coupon_code="GUJARAT20", date="01/01/2026")
        self.assertEqual(r["coupon_discount"], Decimal("18.00"))
    def test_coupon_valid_on_end_date(self):
        r = self.engine.calculate("100", category="digital", coupon_code="GUJARAT20", date="31/12/2026")
        self.assertEqual(r["coupon_discount"], Decimal("18.00"))
    def test_bad_date_format_rejected(self):
        with self.assertRaises(PricingError): self.engine.calculate("100", date="2026-11-30")
    def test_gst_print_slab(self):
        r = self.engine.calculate("100", category="print")
        self.assertEqual(r["gst_rate"], Decimal("5"))
    def test_gst_digital_slab(self):
        r = self.engine.calculate("100", category="digital")
        self.assertEqual(r["gst_rate"], Decimal("18"))
    def test_gst_is_decimal(self):
        self.assertIsInstance(self.engine.calculate("100")["gst"], Decimal)
    def test_total_equals_taxable_plus_gst(self):
        r = self.engine.calculate("100", category="digital")
        self.assertEqual(r["total"], amount(r["taxable_amount"] + r["gst"]))
    def test_coupon_minimum_enforced(self):
        with self.assertRaises(PricingError): self.engine.calculate("50", category="digital", coupon_code="GUJARAT20")
    def test_coupon_category_enforced(self):
        with self.assertRaises(PricingError): self.engine.calculate("100", category="print", coupon_code="GUJARAT20")
    def test_unknown_category_without_gst_rejected(self):
        with self.assertRaises(PricingError): self.engine.calculate("100", category="audio")
    def test_zero_price(self):
        r = self.engine.calculate("0", category="digital")
        self.assertEqual(r["total"], Decimal("0.00"))
    def test_discount_never_negative(self):
        r = self.engine.calculate("1", category="digital")
        self.assertGreaterEqual(r["taxable_amount"], Decimal("0.00"))
    def test_rule_loader_missing_file(self):
        with self.assertRaises(PricingError): PricingEngine("missing-config.json")
    def test_invalid_json_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"; p.write_text("{broken", encoding="utf-8")
            with self.assertRaises(PricingError): PricingEngine(p)
    def test_invalid_rule_percentage_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text(json.dumps({"discounts":[{"id":"x","percent":101}],"coupons":[],"gst_slabs":[]}), encoding="utf-8")
            with self.assertRaises(PricingError): PricingEngine(p)
    def test_output_currency(self):
        self.assertEqual(self.engine.calculate("100")["currency"], "INR")

if __name__ == "__main__":
    unittest.main(verbosity=2)
