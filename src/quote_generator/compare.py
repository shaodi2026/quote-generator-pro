"""Multi-version quote comparison for the same customer."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .quote import Quote


@dataclass
class QuoteSummary:
    number: str
    version: int
    status: str
    line_count: int
    subtotal: Decimal
    total_discount: Decimal
    tax_amount: Decimal
    grand_total: Decimal


@dataclass
class LineDifference:
    sku: str
    name: str
    # quote number -> (quantity, unit_price, line_total) or None when absent
    per_quote: dict[str, tuple[int, Decimal, Decimal] | None]
    kind: str  # "added" / "removed" / "changed" / "same"


@dataclass
class Comparison:
    customer: str
    summaries: list[QuoteSummary]
    line_differences: list[LineDifference]

    @property
    def cheapest(self) -> QuoteSummary:
        return min(self.summaries, key=lambda s: s.grand_total)

    @property
    def total_spread(self) -> Decimal:
        totals = [s.grand_total for s in self.summaries]
        return max(totals) - min(totals)


def compare_quotes(quotes: list[Quote]) -> Comparison:
    if len(quotes) < 2:
        raise ValueError("comparison requires at least two quotes")
    customers = {q.customer for q in quotes}
    if len(customers) != 1:
        raise ValueError("all quotes must belong to the same customer")
    summaries: list[QuoteSummary] = []
    for q in quotes:
        t = q.totals()
        summaries.append(QuoteSummary(
            number=q.number, version=q.version, status=q.status.value,
            line_count=len(q.lines), subtotal=t.subtotal,
            total_discount=t.total_discount, tax_amount=t.tax_amount,
            grand_total=t.grand_total,
        ))
    # Line differences keyed by SKU, in first-seen order.
    sku_order: list[str] = []
    names: dict[str, str] = {}
    for q in quotes:
        for line in q.lines:
            if line.sku not in names:
                names[line.sku] = line.name
                sku_order.append(line.sku)
    differences: list[LineDifference] = []
    for sku in sku_order:
        per_quote: dict[str, tuple[int, Decimal, Decimal] | None] = {}
        for q in quotes:
            match = next((l for l in q.lines if l.sku == sku), None)
            per_quote[q.number] = None if match is None else (
                match.quantity, match.unit_price, match.line_total,
            )
        present = [v for v in per_quote.values() if v is not None]
        if len(present) == len(quotes) and len(set(present)) == 1:
            kind = "same"
        elif per_quote[quotes[0].number] is None:
            kind = "added"
        elif per_quote[quotes[-1].number] is None:
            kind = "removed"
        else:
            kind = "changed"
        differences.append(LineDifference(sku=sku, name=names[sku], per_quote=per_quote, kind=kind))
    return Comparison(customer=quotes[0].customer, summaries=summaries, line_differences=differences)


def format_comparison_table(comparison: Comparison) -> str:
    lines: list[str] = []
    lines.append(f"Comparison for customer: {comparison.customer}")
    lines.append("")
    lines.append("| Quote | Version | Status | Lines | Subtotal | Discount | Tax | Grand total |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for s in comparison.summaries:
        lines.append(
            f"| {s.number} | v{s.version} | {s.status} | {s.line_count} | "
            f"{s.subtotal:.2f} | {s.total_discount:.2f} | {s.tax_amount:.2f} | {s.grand_total:.2f} |"
        )
    lines.append("")
    lines.append(f"Cheapest: {comparison.cheapest.number} ({comparison.cheapest.grand_total:.2f})")
    lines.append(f"Total spread: {comparison.total_spread:.2f}")
    lines.append("")
    header = "| SKU | Name | Change | " + " | ".join(s.number for s in comparison.summaries) + " |"
    lines.append(header)
    lines.append("|---|---|---|" + "---|" * len(comparison.summaries))
    for diff in comparison.line_differences:
        cells = []
        for s in comparison.summaries:
            value = diff.per_quote[s.number]
            cells.append("-" if value is None else f"{value[0]} x {value[1]:.2f} = {value[2]:.2f}")
        lines.append(f"| {diff.sku} | {diff.name} | {diff.kind} | " + " | ".join(cells) + " |")
    return "\n".join(lines)
