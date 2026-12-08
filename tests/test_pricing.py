import unittest
from decimal import Decimal

from quote_generator import AmountDiscountRule, QuantityDiscountRule, calculate_totals

D = Decimal


class PricingTests(unittest.TestCase):
    def test_plain_subtotal_no_discount_no_tax(self):
        result = calculate_totals([(2, D("10.00")), (3, D("5.00"))])
        self.assertEqual(result.subtotal, D("35.00"))
        self.assertEqual(result.grand_total, D("35.00"))

    def test_quantity_discount_applies_per_line(self):
        rules = [QuantityDiscountRule(10, D("0.10"))]
        result = calculate_totals([(10, D("20.00")), (5, D("20.00"))], quantity_rules=rules)
        # line1: 200 -> 20 off; line2: 100 -> no discount
        self.assertEqual(result.quantity_discount, D("20.00"))
        self.assertEqual(result.grand_total, D("280.00"))

    def test_quantity_discount_boundary_exact_minimum(self):
        rules = [QuantityDiscountRule(10, D("0.10"))]
        below = calculate_totals([(9, D("10.00"))], quantity_rules=rules)
        at = calculate_totals([(10, D("10.00"))], quantity_rules=rules)
        self.assertEqual(below.quantity_discount, D("0.00"))
        self.assertEqual(at.quantity_discount, D("10.00"))

    def test_quantity_discount_picks_highest_rate(self):
        rules = [QuantityDiscountRule(10, D("0.05")), QuantityDiscountRule(50, D("0.15"))]
        result = calculate_totals([(50, D("10.00"))], quantity_rules=rules)
        self.assertEqual(result.quantity_discount, D("75.00"))

    def test_amount_discount_boundary(self):
        rules = [AmountDiscountRule(D("1000.00"), D("0.05"))]
        below = calculate_totals([(1, D("999.99"))], amount_rules=rules)
        at = calculate_totals([(1, D("1000.00"))], amount_rules=rules)
        self.assertEqual(below.amount_discount, D("0.00"))
        self.assertEqual(at.amount_discount, D("50.00"))

    def test_amount_discount_uses_after_quantity_subtotal(self):
        # subtotal 1000, qty discount 100 -> after_qty 900 < 1000 threshold
        result = calculate_totals(
            [(10, D("100.00"))],
            quantity_rules=[QuantityDiscountRule(10, D("0.10"))],
            amount_rules=[AmountDiscountRule(D("1000.00"), D("0.05"))],
        )
        self.assertEqual(result.quantity_discount, D("100.00"))
        self.assertEqual(result.amount_discount, D("0.00"))
        self.assertEqual(result.grand_total, D("900.00"))

    def test_tax_exclusive(self):
        result = calculate_totals([(1, D("100.00"))], tax_rate=D("0.13"), tax_inclusive=False)
        self.assertEqual(result.taxable_amount, D("100.00"))
        self.assertEqual(result.tax_amount, D("13.00"))
        self.assertEqual(result.grand_total, D("113.00"))

    def test_tax_inclusive(self):
        result = calculate_totals([(1, D("113.00"))], tax_rate=D("0.13"), tax_inclusive=True)
        self.assertEqual(result.grand_total, D("113.00"))
        self.assertEqual(result.tax_amount, D("13.00"))
        self.assertEqual(result.taxable_amount, D("100.00"))

    def test_tax_inclusive_and_exclusive_round_trip(self):
        exclusive = calculate_totals([(4, D("25.00"))], tax_rate=D("0.06"))
        inclusive = calculate_totals(
            [(1, exclusive.grand_total)], tax_rate=D("0.06"), tax_inclusive=True
        )
        self.assertEqual(inclusive.tax_amount, exclusive.tax_amount)
        self.assertEqual(inclusive.taxable_amount, D("100.00"))

    def test_zero_tax_rate_both_modes(self):
        for inclusive in (False, True):
            result = calculate_totals([(2, D("10.00"))], tax_rate=D("0"), tax_inclusive=inclusive)
            self.assertEqual(result.tax_amount, D("0.00"))
            self.assertEqual(result.grand_total, D("20.00"))

    def test_discount_then_tax_exclusive(self):
        result = calculate_totals(
            [(10, D("100.00"))],
            quantity_rules=[QuantityDiscountRule(10, D("0.10"))],
            tax_rate=D("0.10"),
        )
        self.assertEqual(result.taxable_amount, D("900.00"))
        self.assertEqual(result.tax_amount, D("90.00"))
        self.assertEqual(result.grand_total, D("990.00"))

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            calculate_totals([(-1, D("10.00"))])
        with self.assertRaises(ValueError):
            calculate_totals([(1, D("10.00"))], tax_rate=D("-0.01"))
        with self.assertRaises(ValueError):
            QuantityDiscountRule(0, D("0.10"))
        with self.assertRaises(ValueError):
            AmountDiscountRule(D("100"), D("1.50"))

    def test_empty_lines(self):
        result = calculate_totals([], tax_rate=D("0.13"))
        self.assertEqual(result.grand_total, D("0.00"))


if __name__ == "__main__":
    unittest.main()
