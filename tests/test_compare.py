import unittest
from datetime import date
from decimal import Decimal

from quote_generator import Catalog, compare_quotes, create_quote, format_comparison_table

D = Decimal


def make_catalog():
    catalog = Catalog()
    catalog.add_product("A-1", "Alpha", "10.00", "pcs")
    catalog.add_product("B-2", "Beta", "20.00", "box")
    catalog.add_product("C-3", "Gamma", "30.00", "pcs")
    return catalog


class CompareTests(unittest.TestCase):
    def setUp(self):
        catalog = make_catalog()
        self.v1 = create_quote("Acme", catalog, [("A-1", 2), ("B-2", 1)],
                               created_date=date(2026, 12, 1), version=1)
        self.v2 = create_quote("Acme", catalog, [("A-1", 5), ("C-3", 1)],
                               created_date=date(2026, 12, 3), version=2)

    def test_summaries_and_cheapest(self):
        comparison = compare_quotes([self.v1, self.v2])
        self.assertEqual(comparison.summaries[0].grand_total, D("40.00"))
        self.assertEqual(comparison.summaries[1].grand_total, D("80.00"))
        self.assertEqual(comparison.cheapest.number, self.v1.number)
        self.assertEqual(comparison.total_spread, D("40.00"))

    def test_line_difference_kinds(self):
        comparison = compare_quotes([self.v1, self.v2])
        kinds = {d.sku: d.kind for d in comparison.line_differences}
        self.assertEqual(kinds["A-1"], "changed")
        self.assertEqual(kinds["B-2"], "removed")
        self.assertEqual(kinds["C-3"], "added")

    def test_identical_quotes_are_same(self):
        twin = create_quote("Acme", make_catalog(), [("A-1", 2), ("B-2", 1)],
                            created_date=date(2026, 12, 2), version=2)
        comparison = compare_quotes([self.v1, twin])
        self.assertTrue(all(d.kind == "same" for d in comparison.line_differences))
        self.assertEqual(comparison.total_spread, D("0.00"))

    def test_requires_two_quotes_same_customer(self):
        with self.assertRaises(ValueError):
            compare_quotes([self.v1])
        other = create_quote("OtherCo", make_catalog(), [("A-1", 1)])
        with self.assertRaises(ValueError):
            compare_quotes([self.v1, other])

    def test_format_table_contains_totals(self):
        text = format_comparison_table(compare_quotes([self.v1, self.v2]))
        self.assertIn("40.00", text)
        self.assertIn("80.00", text)
        self.assertIn("changed", text)
        self.assertIn("Cheapest:", text)


if __name__ == "__main__":
    unittest.main()
