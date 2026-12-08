"""Pricing engine: tiered discounts and tax (inclusive / exclusive).

Rounding contract (relied on by tests and the random oracle):
- All money is Decimal quantized to cents (0.01) with ROUND_HALF_UP.
- Line total = quantize(quantity * unit_price).
- Quantity discount per line = quantize(line_total * best_quantity_rate),
  where best_quantity_rate is the highest rate among quantity rules whose
  min_quantity <= line quantity. Rates are fractions (0.10 means 10% off).
- Amount discount = quantize(after_quantity_discount_subtotal * best_amount_rate),
  where best_amount_rate is the highest rate among amount rules whose
  threshold <= after_quantity_discount_subtotal.
- Tax exclusive: tax = quantize(taxable * tax_rate); grand = taxable + tax.
- Tax inclusive: grand = after_discount; tax = quantize(grand - grand/(1+rate));
  taxable = grand - tax.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def quantize_money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _dec(value: object) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


@dataclass(frozen=True)
class QuantityDiscountRule:
    min_quantity: int
    rate: Decimal

    def __post_init__(self) -> None:
        if self.min_quantity < 1:
            raise ValueError("min_quantity must be >= 1")
        rate = _dec(self.rate)
        if not (Decimal("0") <= rate < Decimal("1")):
            raise ValueError("rate must be in [0, 1)")
        object.__setattr__(self, "rate", rate)


@dataclass(frozen=True)
class AmountDiscountRule:
    threshold: Decimal
    rate: Decimal

    def __post_init__(self) -> None:
        threshold = _dec(self.threshold)
        rate = _dec(self.rate)
        if threshold < 0:
            raise ValueError("threshold must not be negative")
        if not (Decimal("0") <= rate < Decimal("1")):
            raise ValueError("rate must be in [0, 1)")
        object.__setattr__(self, "threshold", threshold)
        object.__setattr__(self, "rate", rate)


@dataclass(frozen=True)
class PricingResult:
    subtotal: Decimal
    quantity_discount: Decimal
    amount_discount: Decimal
    total_discount: Decimal
    taxable_amount: Decimal
    tax_amount: Decimal
    grand_total: Decimal
    tax_rate: Decimal
    tax_inclusive: bool


def best_quantity_rate(quantity: int, rules: list[QuantityDiscountRule]) -> Decimal:
    best = Decimal("0")
    for rule in rules:
        if quantity >= rule.min_quantity and rule.rate > best:
            best = rule.rate
    return best


def best_amount_rate(amount: Decimal, rules: list[AmountDiscountRule]) -> Decimal:
    best = Decimal("0")
    for rule in rules:
        if amount >= rule.threshold and rule.rate > best:
            best = rule.rate
    return best


def calculate_totals(
    lines: list[tuple[int, Decimal]],
    quantity_rules: list[QuantityDiscountRule] | None = None,
    amount_rules: list[AmountDiscountRule] | None = None,
    tax_rate: Decimal | str = Decimal("0"),
    tax_inclusive: bool = False,
) -> PricingResult:
    """Calculate totals for (quantity, unit_price) lines."""
    q_rules = list(quantity_rules or [])
    a_rules = list(amount_rules or [])
    rate = _dec(tax_rate)
    if rate < 0:
        raise ValueError("tax_rate must not be negative")

    subtotal = ZERO
    quantity_discount = ZERO
    for quantity, unit_price in lines:
        if quantity < 0:
            raise ValueError("quantity must not be negative")
        price = _dec(unit_price)
        if price < 0:
            raise ValueError("unit_price must not be negative")
        line_total = quantize_money(Decimal(quantity) * price)
        subtotal += line_total
        q_rate = best_quantity_rate(quantity, q_rules)
        if q_rate:
            quantity_discount += quantize_money(line_total * q_rate)
    subtotal = quantize_money(subtotal)
    quantity_discount = quantize_money(quantity_discount)

    after_qty = quantize_money(subtotal - quantity_discount)
    a_rate = best_amount_rate(after_qty, a_rules)
    amount_discount = quantize_money(after_qty * a_rate) if a_rate else ZERO
    after_discount = quantize_money(after_qty - amount_discount)
    total_discount = quantize_money(quantity_discount + amount_discount)

    if tax_inclusive:
        grand = after_discount
        if rate == 0:
            tax = ZERO
            taxable = grand
        else:
            tax = quantize_money(grand - grand / (Decimal("1") + rate))
            taxable = quantize_money(grand - tax)
    else:
        taxable = after_discount
        tax = quantize_money(taxable * rate)
        grand = quantize_money(taxable + tax)

    return PricingResult(
        subtotal=subtotal,
        quantity_discount=quantity_discount,
        amount_discount=amount_discount,
        total_discount=total_discount,
        taxable_amount=taxable,
        tax_amount=tax,
        grand_total=grand,
        tax_rate=rate,
        tax_inclusive=tax_inclusive,
    )
