import csv
import io
import unittest
from datetime import date
from decimal import Decimal

from quote_generator import (
    Catalog,
    QuantityDiscountRule,
    create_quote,
    export_csv,
    export_markdown,
)

D = Decimal


def make_quote():
    catalog = Catalog()
    catalog.add_product("A-1", "Alpha", "100.00", "pcs")
    quote = create_quote(
        "Acme", catalog, [("A-1", 10)], created_date=date(2026, 12, 9),
        tax_rate=D("0.10"),
        quantity_rules=[QuantityDiscountRule(10, D("0.10"))],
    )
    quote.mark_sent(date(2026, 12, 9))
    return quote


class ExportTests(unittest.TestCase):
    def test_markdown_contains_header_lines_and_totals(self):
        text = export_markdown(make_quote())
        self.assertIn("# Quote Q20261209-0001", text)
        self.assertIn("Customer: Acme", text)
        self.assertIn("| A-1 | Alpha | 100.00 | 10 | pcs | 1000.00 |", text)
        self.assertIn("Grand total: 990.00", text)
        self.assertIn("Valid until: 2026-12-24", text)

    def test_csv_is_parseable_and_totals_match(self):
        rows = list(csv.reader(io.StringIO(export_csv(make_quote()))))
        flat = {row[0]: row[1] for row in rows if len(row) == 2}
        self.assertEqual(flat["grand_total"], "990.00")
        self.assertEqual(flat["subtotal"], "1000.00")
        self.assertEqual(flat["tax_amount"], "90.00")

    def test_csv_line_rows(self):
        rows = list(csv.reader(io.StringIO(export_csv(make_quote()))))
        line_rows = [r for r in rows if r and r[0] == "A-1"]
        self.assertEqual(line_rows[0][5], "1000.00")


if __name__ == "__main__":
    unittest.main()
