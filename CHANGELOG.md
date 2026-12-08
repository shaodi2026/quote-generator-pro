# Changelog

## 1.0.0 - 2026-12-09

- Product catalog with SKU lookup and CSV import/export.
- Quote generation with auto numbering (Qyyyymmdd-nnnn), validity windows and status lifecycle (draft / sent / expired / won).
- Pricing engine with per-line quantity discount tiers, order amount discount tiers, and tax in exclusive and inclusive modes; all money handled with Decimal and a documented rounding contract.
- Multi-version quote comparison: totals, discount, tax, cheapest version, spread, and per-SKU line differences (added / removed / changed / same).
- Follow-up reminders: day 3 / 7 / 14 after sending, draft send reminders, and re-quote reminders for expired quotes.
- Markdown and CSV export of a full quote.
- Test suite including a 300-case randomized oracle test against an independent brute-force reference implementation.
