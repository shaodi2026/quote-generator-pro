"""Random quotes checked against an independent brute-force reference.

The reference below re-derives totals with plain loops following the
rounding contract documented in pricing.py, without calling any
quote_generator pricing helpers.
"""
import random
import unittest
from decimal import ROUND_HALF_UP, Decimal

from quote_generator import AmountDiscountRule, QuantityDiscountRule, calculate_totals

CENT = Decimal("0.01")
D = Decimal


def q(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def brute_force(lines, q_rules, a_rules, tax_rate, tax_inclusive):
    subtotal = D("0.00")
    qty_discount = D("0.00")
    for quantity, unit_price in lines:
        line_total = q(D(quantity) * unit_price)
        subtotal += line_total
        best = D("0")
        for min_qty, rate in q_rules:
            if quantity >= min_qty and rate > best:
                best = rate
        qty_discount += q(line_total * best)
    subtotal = q(subtotal)
    qty_discount = q(qty_discount)
    after_qty = q(subtotal - qty_discount)
    best_amount = D("0")
    for threshold, rate in a_rules:
        if after_qty >= threshold and rate > best_amount:
            best_amount = rate
    amount_discount = q(after_qty * best_amount) if best_amount else D("0.00")
    after_discount = q(after_qty - amount_discount)
    if tax_inclusive:
        grand = after_discount
        tax = q(grand - grand / (D("1") + tax_rate)) if tax_rate else D("0.00")
        taxable = q(grand - tax)
    else:
        taxable = after_discount
        tax = q(taxable * tax_rate)
        grand = q(taxable + tax)
    return {
        "subtotal": subtotal,
        "quantity_discount": qty_discount,
        "amount_discount": amount_discount,
        "taxable_amount": taxable,
        "tax_amount": tax,
        "grand_total": grand,
    }


class RandomOracleTests(unittest.TestCase):
    def test_random_quotes_match_brute_force(self):
        rng = random.Random(20261209)
        for trial in range(300):
            line_count = rng.randint(0, 6)
            lines = [
                (rng.randint(1, 120), D(rng.randint(1, 200000)) / D(100))
                for _ in range(line_count)
            ]
            q_rules_raw = [
                (rng.choice([5, 10, 20, 50, 100]), D(rng.randint(0, 20)) / D(100))
                for _ in range(rng.randint(0, 3))
            ]
            a_rules_raw = [
                (D(rng.choice([500, 1000, 5000, 10000])), D(rng.randint(0, 15)) / D(100))
                for _ in range(rng.randint(0, 3))
            ]
            tax_rate = D(rng.choice([0, 3, 6, 9, 13])) / D(100)
            tax_inclusive = rng.random() < 0.5

            expected = brute_force(lines, q_rules_raw, a_rules_raw, tax_rate, tax_inclusive)
            result = calculate_totals(
                lines,
                quantity_rules=[QuantityDiscountRule(m, r) for m, r in q_rules_raw],
                amount_rules=[AmountDiscountRule(t, r) for t, r in a_rules_raw],
                tax_rate=tax_rate,
                tax_inclusive=tax_inclusive,
            )
            with self.subTest(trial=trial):
                self.assertEqual(result.subtotal, expected["subtotal"])
                self.assertEqual(result.quantity_discount, expected["quantity_discount"])
                self.assertEqual(result.amount_discount, expected["amount_discount"])
                self.assertEqual(result.taxable_amount, expected["taxable_amount"])
                self.assertEqual(result.tax_amount, expected["tax_amount"])
                self.assertEqual(result.grand_total, expected["grand_total"])
                self.assertEqual(
                    result.total_discount,
                    q(expected["quantity_discount"] + expected["amount_discount"]),
                )


if __name__ == "__main__":
    unittest.main()
