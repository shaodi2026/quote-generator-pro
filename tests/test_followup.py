import unittest
from datetime import date

from quote_generator import (
    Catalog,
    QuoteStatus,
    create_quote,
    due_reminders,
    next_reminder,
    schedule_reminders,
)


def make_quote(created=date(2026, 12, 1), validity=30):
    catalog = Catalog()
    catalog.add_product("A-1", "Alpha", "10.00")
    return create_quote("Acme", catalog, [("A-1", 1)], created_date=created, validity_days=validity)


class FollowupTests(unittest.TestCase):
    def test_sent_schedule_is_day_3_7_14(self):
        quote = make_quote()
        quote.mark_sent(date(2026, 12, 2))
        reminders = schedule_reminders(quote)
        self.assertEqual([r.day_offset for r in reminders], [3, 7, 14])
        self.assertEqual(
            [r.due_date for r in reminders],
            [date(2026, 12, 5), date(2026, 12, 9), date(2026, 12, 16)],
        )
        self.assertTrue(all(r.kind == "follow_up" for r in reminders))

    def test_draft_gets_send_reminder(self):
        reminders = schedule_reminders(make_quote())
        self.assertEqual(len(reminders), 1)
        self.assertEqual(reminders[0].kind, "send_draft")
        self.assertEqual(reminders[0].due_date, date(2026, 12, 2))

    def test_won_gets_no_reminders(self):
        quote = make_quote()
        quote.mark_won()
        self.assertEqual(schedule_reminders(quote), [])

    def test_expired_gets_requote_reminder(self):
        quote = make_quote(validity=5)
        quote.mark_sent(date(2026, 12, 2))
        quote.refresh_status(date(2026, 12, 10))
        self.assertEqual(quote.status, QuoteStatus.EXPIRED)
        reminders = schedule_reminders(quote)
        self.assertEqual(reminders[0].kind, "re_quote")
        self.assertEqual(reminders[0].due_date, date(2026, 12, 7))

    def test_due_reminders_filters_and_sorts(self):
        q1 = make_quote()
        q1.mark_sent(date(2026, 12, 2))
        q2 = make_quote()
        due = due_reminders([q1, q2], today=date(2026, 12, 5))
        kinds = [(r.quote_number, r.kind, r.day_offset) for r in due]
        self.assertIn((q1.number, "follow_up", 3), kinds)
        self.assertIn((q2.number, "send_draft", 1), kinds)
        self.assertEqual(due, sorted(due, key=lambda r: (r.due_date, r.quote_number, r.day_offset)))

    def test_due_reminders_refreshes_expired_sent_quote(self):
        quote = make_quote(validity=5)
        quote.mark_sent(date(2026, 12, 2))
        due = due_reminders([quote], today=date(2026, 12, 20))
        self.assertEqual([r.kind for r in due], ["re_quote"])

    def test_next_reminder(self):
        quote = make_quote()
        quote.mark_sent(date(2026, 12, 2))
        nxt = next_reminder(quote, today=date(2026, 12, 6))
        self.assertIsNotNone(nxt)
        self.assertEqual(nxt.day_offset, 7)
        self.assertIsNone(next_reminder(quote, today=date(2026, 12, 17)))


if __name__ == "__main__":
    unittest.main()
