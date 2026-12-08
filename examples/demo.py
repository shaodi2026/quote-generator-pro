"""End-to-end demo: catalog -> quotes -> comparison -> follow-ups -> export."""
import io
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from quote_generator import (  # noqa: E402
    AmountDiscountRule,
    Catalog,
    QuantityDiscountRule,
    QuoteNumberGenerator,
    compare_quotes,
    create_quote,
    due_reminders,
    export_csv,
    export_markdown,
    format_comparison_table,
)

PRICE_CSV = """sku,name,unit_price,unit
NB-14,Business Laptop 14 inch,4599.00,pcs
MN-27,Monitor 27 inch 4K,1899.00,pcs
KB-01,Wireless Keyboard,249.00,pcs
MS-02,Wireless Mouse,129.00,pcs
DK-03,USB-C Dock,399.00,pcs
"""


def main() -> None:
    catalog = Catalog.from_csv(io.StringIO(PRICE_CSV))
    print(f"Catalog loaded: {len(catalog)} products")
    print(f"Lookup MN-27: {catalog.get('MN-27').name} @ {catalog.get('MN-27').unit_price:.2f}")
    print()

    generator = QuoteNumberGenerator()
    quantity_rules = [
        QuantityDiscountRule(10, "0.05"),
        QuantityDiscountRule(50, "0.10"),
    ]
    amount_rules = [
        AmountDiscountRule("50000.00", "0.03"),
        AmountDiscountRule("100000.00", "0.06"),
    ]

    v1 = create_quote(
        "Hangzhou Cloud Studio", catalog,
        [("NB-14", 12), ("MN-27", 12), ("KB-01", 12), ("MS-02", 12)],
        number_generator=generator, created_date=date(2026, 12, 9),
        validity_days=15, tax_rate="0.13", tax_inclusive=False,
        quantity_rules=quantity_rules, amount_rules=amount_rules, version=1,
    )
    v1.mark_sent(date(2026, 12, 9))
    v1_totals = v1.totals()
    print(f"Quote v1 {v1.number}: subtotal={v1_totals.subtotal:.2f} "
          f"discount={v1_totals.total_discount:.2f} tax={v1_totals.tax_amount:.2f} "
          f"grand_total={v1_totals.grand_total:.2f} valid_until={v1.valid_until.isoformat()}")
    print()

    v2 = v1.new_version(generator.next(date(2026, 12, 11)), created_date=date(2026, 12, 11))
    v2.lines = [line for line in v2.lines if line.sku != "MS-02"]
    for line in v2.lines:
        if line.sku == "NB-14":
            line.quantity = 20
    v2.add_line_by_sku(catalog, "DK-03", 20)
    v2.mark_sent(date(2026, 12, 11))
    v2_totals = v2.totals()
    print(f"Quote v2 {v2.number}: subtotal={v2_totals.subtotal:.2f} "
          f"discount={v2_totals.total_discount:.2f} tax={v2_totals.tax_amount:.2f} "
          f"grand_total={v2_totals.grand_total:.2f} valid_until={v2.valid_until.isoformat()}")
    print()

    print(format_comparison_table(compare_quotes([v1, v2])))
    print()

    print("Follow-up reminders due by 2026-12-16:")
    for reminder in due_reminders([v1, v2], today=date(2026, 12, 16)):
        print(f"- {reminder.due_date.isoformat()} [{reminder.kind}] {reminder.message}")
    print()

    print("Markdown export of v2:")
    print(export_markdown(v2))
    print("CSV export of v2:")
    print(export_csv(v2))


if __name__ == "__main__":
    main()
