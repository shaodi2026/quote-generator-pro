# Quote Generator Pro

A zero-dependency Python 3.11+ library for sales teams that send quotes in volume: product catalog management, quote generation with tiered discounts and tax, multi-version comparison, follow-up reminders, and Markdown/CSV export. All money math uses `Decimal` with a documented rounding contract, so totals are exact and reproducible.

## Use cases

- A sales rep maintains a price list (SKU, name, unit price, unit) and imports it from CSV exported by a spreadsheet or ERP.
- For each customer inquiry, generate a numbered quote with line items, quantity-tier discounts, order-amount discounts, and tax in either exclusive or inclusive mode, plus a validity window.
- When a customer asks for revisions, clone the quote into a new version and produce a comparison table showing totals, discounts, and per-SKU differences (added / removed / changed).
- Every morning, list follow-up reminders due that day: day 3 / 7 / 14 after sending, drafts not yet sent, and expired quotes that need re-quoting.
- Export any quote as Markdown (for email/chat) or CSV (for spreadsheets and downstream systems).

## Installation

No third-party dependencies. Use it directly from source:

```bash
git clone <this-repo>
cd quote-generator-pro
PYTHONPATH=src python3 examples/demo.py
```

Or install in editable mode:

```bash
pip install -e .
```

## Quick start

```python
import io
from datetime import date
from quote_generator import (
    AmountDiscountRule, Catalog, QuantityDiscountRule,
    QuoteNumberGenerator, create_quote, due_reminders, export_markdown,
)

catalog = Catalog.from_csv(io.StringIO(
    "sku,name,unit_price,unit\nNB-14,Business Laptop 14 inch,4599.00,pcs\n"
))
quote = create_quote(
    "Hangzhou Cloud Studio", catalog, [("NB-14", 12)],
    number_generator=QuoteNumberGenerator(), created_date=date(2026, 12, 9),
    validity_days=15, tax_rate="0.13",
    quantity_rules=[QuantityDiscountRule(10, "0.05")],
    amount_rules=[AmountDiscountRule("50000.00", "0.03")],
)
quote.mark_sent(date(2026, 12, 9))
print(quote.totals().grand_total)
print(export_markdown(quote))
print(due_reminders([quote], today=date(2026, 12, 16)))
```

Pricing rules (see `src/quote_generator/pricing.py` for the full contract):

- Quantity discount is per line: the highest rate whose minimum quantity the line reaches.
- Amount discount applies to the subtotal after quantity discounts: the highest rate whose threshold is reached.
- Tax exclusive adds tax on top; tax inclusive backs the tax out of the total. Both quantize to cents with `ROUND_HALF_UP`.

## Demo output

Real output of `python3 examples/demo.py`:

```text
Catalog loaded: 5 products
Lookup MN-27: Monitor 27 inch 4K @ 1899.00

Quote v1 Q20261209-0001: subtotal=82512.00 discount=6477.19 tax=9884.53 grand_total=85919.34 valid_until=2026-12-24

Quote v2 Q20261211-0001: subtotal=125736.00 discount=13453.75 tax=14596.69 grand_total=126878.94 valid_until=2026-12-26

Comparison for customer: Hangzhou Cloud Studio

| Quote | Version | Status | Lines | Subtotal | Discount | Tax | Grand total |
|---|---|---|---|---|---|---|---|
| Q20261209-0001 | v1 | sent | 4 | 82512.00 | 6477.19 | 9884.53 | 85919.34 |
| Q20261211-0001 | v2 | sent | 4 | 125736.00 | 13453.75 | 14596.69 | 126878.94 |

Cheapest: Q20261209-0001 (85919.34)
Total spread: 40959.60

| SKU | Name | Change | Q20261209-0001 | Q20261211-0001 |
|---|---|---|---|---|
| NB-14 | Business Laptop 14 inch | changed | 12 x 4599.00 = 55188.00 | 20 x 4599.00 = 91980.00 |
| MN-27 | Monitor 27 inch 4K | same | 12 x 1899.00 = 22788.00 | 12 x 1899.00 = 22788.00 |
| KB-01 | Wireless Keyboard | same | 12 x 249.00 = 2988.00 | 12 x 249.00 = 2988.00 |
| MS-02 | Wireless Mouse | removed | 12 x 129.00 = 1548.00 | - |
| DK-03 | USB-C Dock | added | - | 20 x 399.00 = 7980.00 |

Follow-up reminders due by 2026-12-16:
- 2026-12-12 [follow_up] Follow up quote Q20261209-0001 with Hangzhou Cloud Studio (day 3)
- 2026-12-14 [follow_up] Follow up quote Q20261211-0001 with Hangzhou Cloud Studio (day 3)
- 2026-12-16 [follow_up] Follow up quote Q20261209-0001 with Hangzhou Cloud Studio (day 7)

Markdown export of v2:
# Quote Q20261211-0001

- Customer: Hangzhou Cloud Studio
- Version: v2
- Status: sent
- Created: 2026-12-11
- Valid until: 2026-12-26
- Sent: 2026-12-11
- Tax: 0.13 (exclusive)

| SKU | Item | Unit price | Qty | Unit | Line total |
|---|---|---|---|---|---|
| NB-14 | Business Laptop 14 inch | 4599.00 | 20 | pcs | 91980.00 |
| MN-27 | Monitor 27 inch 4K | 1899.00 | 12 | pcs | 22788.00 |
| KB-01 | Wireless Keyboard | 249.00 | 12 | pcs | 2988.00 |
| DK-03 | USB-C Dock | 399.00 | 20 | pcs | 7980.00 |

- Subtotal: 125736.00
- Quantity discount: 6286.80
- Amount discount: 7166.95
- Total discount: 13453.75
- Taxable amount: 112282.25
- Tax: 14596.69
- Grand total: 126878.94

CSV export of v2:
quote_number,customer,version,status,created,valid_until
Q20261211-0001,Hangzhou Cloud Studio,2,sent,2026-12-11,2026-12-26

sku,name,unit_price,quantity,unit,line_total
NB-14,Business Laptop 14 inch,4599.00,20,pcs,91980.00
MN-27,Monitor 27 inch 4K,1899.00,12,pcs,22788.00
KB-01,Wireless Keyboard,249.00,12,pcs,2988.00
DK-03,USB-C Dock,399.00,20,pcs,7980.00

subtotal,125736.00
quantity_discount,6286.80
amount_discount,7166.95
total_discount,13453.75
taxable_amount,112282.25
tax_rate,0.13
tax_inclusive,false
tax_amount,14596.69
grand_total,126878.94

```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The suite covers catalog CSV import and SKU lookup, discount boundaries (exact minimum quantity and exact amount threshold), both tax modes, quote numbering and expiry, version comparison, follow-up scheduling, export formats, and a 300-case randomized oracle test that checks totals against an independent brute-force reference implementation.

## Limitations

- In-memory only: catalogs and quotes are Python objects; persistence (database, files) is left to the integrating application. CSV import/export covers the common spreadsheet hand-off.
- One currency per quote; no currency conversion and no per-line tax rates.
- Discount rules are rate-based tiers (quantity and amount). Fixed-amount coupons, buy-X-get-Y, and customer-specific negotiated prices are not modeled; encode negotiated prices as catalog variants or per-quote line prices.
- Reminder scheduling is computed on demand from quote status and dates; sending the actual email/message is the caller's job.
- Quote numbering is a per-process daily sequence (`Qyyyymmdd-nnnn`); multi-process deployments should supply their own numbering or persist the generator state.

## Monetization integration (sales automation service)

This library is the pricing core of a sales-automation service offering:

- **Quote automation setup**: import a client's price list, encode their discount tiers and tax settings, and wire quote generation into their inquiry flow (form, chat, or CRM webhook). Charge a one-time setup fee plus a monthly retainer for price-list updates.
- **Follow-up automation**: run `due_reminders` daily and deliver the list to the sales team (email, Feishu/DingTalk/Slack) or trigger templated follow-up messages. Sell as a recurring "no quote left behind" service tier.
- **Revision handling**: when customers request changes, version comparison tables make negotiation transparent; offer it as part of a managed quoting desk service.
- **Reporting**: CSV exports feed win/loss and discount analysis; package monthly reports on discount leakage and quote-to-order conversion.
- **Upsell path**: PDF rendering, e-signature, CRM sync, and multi-currency support are natural paid extensions on top of this core (see Roadmap).

## Roadmap

- PDF export with company branding and logo.
- Per-line tax rates and multi-currency quotes with exchange-rate snapshots.
- Fixed-amount coupons and buy-X-get-Y promotions.
- Persistence adapters (SQLite, JSON file store) and a small CLI.
- CRM sync hooks (create/update deal on quote sent/won) and webhook delivery of reminders.
- Approval workflow: quotes above a discount threshold require manager sign-off before sending.

## License

MIT. See [LICENSE](LICENSE).
