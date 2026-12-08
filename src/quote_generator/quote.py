"""Quote model, numbering, validity and status."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import Enum

from .catalog import Catalog, Product
from .pricing import (
    AmountDiscountRule,
    PricingResult,
    QuantityDiscountRule,
    calculate_totals,
    quantize_money,
)


class QuoteStatus(Enum):
    DRAFT = "draft"
    SENT = "sent"
    EXPIRED = "expired"
    WON = "won"


@dataclass
class QuoteLine:
    sku: str
    name: str
    unit_price: Decimal
    quantity: int
    unit: str = "pcs"

    def __post_init__(self) -> None:
        if self.quantity < 1:
            raise ValueError("quantity must be >= 1")
        self.unit_price = self.unit_price if isinstance(self.unit_price, Decimal) else Decimal(str(self.unit_price))
        if self.unit_price < 0:
            raise ValueError("unit_price must not be negative")

    @property
    def line_total(self) -> Decimal:
        return quantize_money(Decimal(self.quantity) * self.unit_price)


class QuoteNumberGenerator:
    """Generates numbers like Q20261209-0001, sequence resets per day."""

    def __init__(self, prefix: str = "Q") -> None:
        self.prefix = prefix
        self._counters: dict[date, int] = {}

    def next(self, on: date | None = None) -> str:
        day = on or date.today()
        seq = self._counters.get(day, 0) + 1
        self._counters[day] = seq
        return f"{self.prefix}{day.strftime('%Y%m%d')}-{seq:04d}"


@dataclass
class Quote:
    number: str
    customer: str
    lines: list[QuoteLine] = field(default_factory=list)
    created_date: date = field(default_factory=date.today)
    validity_days: int = 15
    status: QuoteStatus = QuoteStatus.DRAFT
    sent_date: date | None = None
    version: int = 1
    tax_rate: Decimal = Decimal("0")
    tax_inclusive: bool = False
    quantity_rules: list[QuantityDiscountRule] = field(default_factory=list)
    amount_rules: list[AmountDiscountRule] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.customer.strip():
            raise ValueError("customer must not be empty")
        if self.validity_days < 1:
            raise ValueError("validity_days must be >= 1")
        if self.version < 1:
            raise ValueError("version must be >= 1")
        if not isinstance(self.tax_rate, Decimal):
            self.tax_rate = Decimal(str(self.tax_rate))
        if self.status is QuoteStatus.SENT and self.sent_date is None:
            self.sent_date = self.created_date

    @property
    def valid_until(self) -> date:
        return self.created_date + timedelta(days=self.validity_days)

    def is_expired(self, today: date | None = None) -> bool:
        if self.status is QuoteStatus.EXPIRED:
            return True
        if self.status is QuoteStatus.WON:
            return False
        return (today or date.today()) > self.valid_until

    def refresh_status(self, today: date | None = None) -> QuoteStatus:
        """Move a sent quote past its validity window to EXPIRED."""
        if self.status is QuoteStatus.SENT and self.is_expired(today):
            self.status = QuoteStatus.EXPIRED
        return self.status

    def add_line(self, product: Product, quantity: int) -> QuoteLine:
        line = QuoteLine(
            sku=product.sku, name=product.name,
            unit_price=product.unit_price, quantity=quantity, unit=product.unit,
        )
        self.lines.append(line)
        return line

    def add_line_by_sku(self, catalog: Catalog, sku: str, quantity: int) -> QuoteLine:
        return self.add_line(catalog.get(sku), quantity)

    def mark_sent(self, on: date | None = None) -> None:
        self.status = QuoteStatus.SENT
        self.sent_date = on or date.today()

    def mark_won(self) -> None:
        self.status = QuoteStatus.WON

    def totals(self) -> PricingResult:
        return calculate_totals(
            lines=[(line.quantity, line.unit_price) for line in self.lines],
            quantity_rules=self.quantity_rules,
            amount_rules=self.amount_rules,
            tax_rate=self.tax_rate,
            tax_inclusive=self.tax_inclusive,
        )

    def new_version(self, number: str, created_date: date | None = None) -> "Quote":
        """Clone this quote as the next version (draft, same lines/rules)."""
        return Quote(
            number=number,
            customer=self.customer,
            lines=[QuoteLine(l.sku, l.name, l.unit_price, l.quantity, l.unit) for l in self.lines],
            created_date=created_date or date.today(),
            validity_days=self.validity_days,
            status=QuoteStatus.DRAFT,
            version=self.version + 1,
            tax_rate=self.tax_rate,
            tax_inclusive=self.tax_inclusive,
            quantity_rules=list(self.quantity_rules),
            amount_rules=list(self.amount_rules),
            notes=self.notes,
        )


def create_quote(
    customer: str,
    catalog: Catalog,
    items: list[tuple[str, int]],
    number_generator: QuoteNumberGenerator | None = None,
    created_date: date | None = None,
    validity_days: int = 15,
    tax_rate: Decimal | str = Decimal("0"),
    tax_inclusive: bool = False,
    quantity_rules: list[QuantityDiscountRule] | None = None,
    amount_rules: list[AmountDiscountRule] | None = None,
    version: int = 1,
) -> Quote:
    day = created_date or date.today()
    generator = number_generator or QuoteNumberGenerator()
    quote = Quote(
        number=generator.next(day),
        customer=customer,
        created_date=day,
        validity_days=validity_days,
        tax_rate=tax_rate if isinstance(tax_rate, Decimal) else Decimal(str(tax_rate)),
        tax_inclusive=tax_inclusive,
        quantity_rules=list(quantity_rules or []),
        amount_rules=list(amount_rules or []),
        version=version,
    )
    for sku, quantity in items:
        quote.add_line_by_sku(catalog, sku, quantity)
    return quote
