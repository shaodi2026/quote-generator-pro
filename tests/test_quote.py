import unittest
from datetime import date
from decimal import Decimal

from quote_generator import (
    Catalog,
    QuoteNumberGenerator,
    QuoteStatus,
    create_quote,
)

D = Decimal


def make_catalog():
    catalog = Catalog()
    catalog.add_product("A-1", "Alpha", "10.00", "pcs")
    catalog.add_product("B-2", "Beta", "20.00", "box")
    return catalog


class QuoteTests(unittest.TestCase):
    def test_create_quote_lines_and_totals(self):
        quote = create_quote("Acme", make_catalog(), [("A-1", 2), ("B-2", 1)],
                             created_date=date(2026, 12, 9))
        self.assertEqual(len(quote.lines), 2)
        self.assertEqual(quote.totals().grand_total, D("40.00"))
        self.assertEqual(quote.status, QuoteStatus.DRAFT)

    def test_number_generation_sequence_and_daily_reset(self):
        gen = QuoteNumberGenerator()
        self.assertEqual(gen.next(date(2026, 12, 9)), "Q20261209-0001")
        self.assertEqual(gen.next(date(2026, 12, 9)), "Q20261209-0002")
        self.assertEqual(gen.next(date(2026, 12, 10)), "Q20261210-0001")

    def test_validity_and_expiry(self):
        quote = create_quote("Acme", make_catalog(), [("A-1", 1)],
                             created_date=date(2026, 12, 1), validity_days=15)
        self.assertEqual(quote.valid_until, date(2026, 12, 16))
        self.assertFalse(quote.is_expired(date(2026, 12, 16)))
        self.assertTrue(quote.is_expired(date(2026, 12, 17)))

    def test_sent_quote_refreshes_to_expired(self):
        quote = create_quote("Acme", make_catalog(), [("A-1", 1)],
                             created_date=date(2026, 12, 1), validity_days=5)
        quote.mark_sent(date(2026, 12, 2))
        self.assertEqual(quote.refresh_status(date(2026, 12, 6)), QuoteStatus.SENT)
        self.assertEqual(quote.refresh_status(date(2026, 12, 7)), QuoteStatus.EXPIRED)

    def test_won_quote_never_expires(self):
        quote = create_quote("Acme", make_catalog(), [("A-1", 1)],
                             created_date=date(2026, 12, 1), validity_days=5)
        quote.mark_won()
        self.assertFalse(quote.is_expired(date(2027, 1, 1)))

    def test_new_version_clones_and_bumps(self):
        quote = create_quote("Acme", make_catalog(), [("A-1", 3)],
                             created_date=date(2026, 12, 1))
        v2 = quote.new_version("Q20261205-0001", created_date=date(2026, 12, 5))
        self.assertEqual(v2.version, 2)
        self.assertEqual(v2.lines[0].quantity, 3)
        v2.lines[0].quantity = 9
        self.assertEqual(quote.lines[0].quantity, 3)

    def test_invalid_quantity_raises(self):
        with self.assertRaises(ValueError):
            create_quote("Acme", make_catalog(), [("A-1", 0)])


if __name__ == "__main__":
    unittest.main()
