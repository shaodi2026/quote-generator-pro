"""Follow-up reminder scheduling by quote status and send date.

Rules:
- SENT: reminders on sent_date + 3, +7 and +14 days.
- DRAFT: one "send the draft" reminder on created_date + 1 day.
- EXPIRED: one "re-quote" reminder on valid_until + 1 day.
- WON: no reminders.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .quote import Quote, QuoteStatus

FOLLOWUP_OFFSETS = (3, 7, 14)


@dataclass(frozen=True)
class Reminder:
    quote_number: str
    customer: str
    due_date: date
    day_offset: int
    kind: str  # "follow_up" / "send_draft" / "re_quote"
    message: str


def schedule_reminders(quote: Quote) -> list[Reminder]:
    if quote.status is QuoteStatus.WON:
        return []
    if quote.status is QuoteStatus.DRAFT:
        due = quote.created_date + timedelta(days=1)
        return [Reminder(
            quote_number=quote.number, customer=quote.customer, due_date=due,
            day_offset=1, kind="send_draft",
            message=f"Send draft quote {quote.number} to {quote.customer}",
        )]
    if quote.status is QuoteStatus.EXPIRED:
        due = quote.valid_until + timedelta(days=1)
        return [Reminder(
            quote_number=quote.number, customer=quote.customer, due_date=due,
            day_offset=0, kind="re_quote",
            message=f"Quote {quote.number} for {quote.customer} expired; prepare a new quote",
        )]
    # SENT
    sent = quote.sent_date or quote.created_date
    return [
        Reminder(
            quote_number=quote.number, customer=quote.customer,
            due_date=sent + timedelta(days=offset), day_offset=offset,
            kind="follow_up",
            message=f"Follow up quote {quote.number} with {quote.customer} (day {offset})",
        )
        for offset in FOLLOWUP_OFFSETS
    ]


def due_reminders(quotes: list[Quote], today: date | None = None) -> list[Reminder]:
    """Reminders due on or before today, sorted by due date then quote number.

    Sent quotes past validity are first refreshed to EXPIRED, so their
    follow-ups are replaced by a re-quote reminder.
    """
    day = today or date.today()
    result: list[Reminder] = []
    for quote in quotes:
        quote.refresh_status(day)
        for reminder in schedule_reminders(quote):
            if reminder.due_date <= day:
                result.append(reminder)
    return sorted(result, key=lambda r: (r.due_date, r.quote_number, r.day_offset))


def next_reminder(quote: Quote, today: date | None = None) -> Reminder | None:
    day = today or date.today()
    quote.refresh_status(day)
    upcoming = [r for r in schedule_reminders(quote) if r.due_date >= day]
    if not upcoming:
        return None
    return min(upcoming, key=lambda r: r.due_date)
