"""Export quotes to Markdown and CSV."""
from __future__ import annotations

import csv
import io
from pathlib import Path

from .quote import Quote


def export_markdown(quote: Quote) -> str:
    totals = quote.totals()
    tax_mode = "inclusive" if quote.tax_inclusive else "exclusive"
    lines: list[str] = []
    lines.append(f"# Quote {quote.number}")
    lines.append("")
    lines.append(f"- Customer: {quote.customer}")
    lines.append(f"- Version: v{quote.version}")
    lines.append(f"- Status: {quote.status.value}")
    lines.append(f"- Created: {quote.created_date.isoformat()}")
    lines.append(f"- Valid until: {quote.valid_until.isoformat()}")
    if quote.sent_date:
        lines.append(f"- Sent: {quote.sent_date.isoformat()}")
    lines.append(f"- Tax: {quote.tax_rate} ({tax_mode})")
    lines.append("")
    lines.append("| SKU | Item | Unit price | Qty | Unit | Line total |")
    lines.append("|---|---|---|---|---|---|")
    for line in quote.lines:
        lines.append(
            f"| {line.sku} | {line.name} | {line.unit_price:.2f} | {line.quantity} | "
            f"{line.unit} | {line.line_total:.2f} |"
        )
    lines.append("")
    lines.append(f"- Subtotal: {totals.subtotal:.2f}")
    lines.append(f"- Quantity discount: {totals.quantity_discount:.2f}")
    lines.append(f"- Amount discount: {totals.amount_discount:.2f}")
    lines.append(f"- Total discount: {totals.total_discount:.2f}")
    lines.append(f"- Taxable amount: {totals.taxable_amount:.2f}")
    lines.append(f"- Tax: {totals.tax_amount:.2f}")
    lines.append(f"- Grand total: {totals.grand_total:.2f}")
    if quote.notes:
        lines.append("")
        lines.append(f"Notes: {quote.notes}")
    return "\n".join(lines) + "\n"


def export_csv(quote: Quote) -> str:
    totals = quote.totals()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["quote_number", "customer", "version", "status", "created", "valid_until"])
    writer.writerow([
        quote.number, quote.customer, quote.version, quote.status.value,
        quote.created_date.isoformat(), quote.valid_until.isoformat(),
    ])
    writer.writerow([])
    writer.writerow(["sku", "name", "unit_price", "quantity", "unit", "line_total"])
    for line in quote.lines:
        writer.writerow([line.sku, line.name, f"{line.unit_price:.2f}", line.quantity, line.unit, f"{line.line_total:.2f}"])
    writer.writerow([])
    writer.writerow(["subtotal", f"{totals.subtotal:.2f}"])
    writer.writerow(["quantity_discount", f"{totals.quantity_discount:.2f}"])
    writer.writerow(["amount_discount", f"{totals.amount_discount:.2f}"])
    writer.writerow(["total_discount", f"{totals.total_discount:.2f}"])
    writer.writerow(["taxable_amount", f"{totals.taxable_amount:.2f}"])
    writer.writerow(["tax_rate", str(totals.tax_rate)])
    writer.writerow(["tax_inclusive", str(totals.tax_inclusive).lower()])
    writer.writerow(["tax_amount", f"{totals.tax_amount:.2f}"])
    writer.writerow(["grand_total", f"{totals.grand_total:.2f}"])
    return buf.getvalue()


def export_markdown_to_file(quote: Quote, path: str | Path) -> Path:
    target = Path(path)
    target.write_text(export_markdown(quote), encoding="utf-8")
    return target


def export_csv_to_file(quote: Quote, path: str | Path) -> Path:
    target = Path(path)
    target.write_text(export_csv(quote), encoding="utf-8", newline="")
    return target
