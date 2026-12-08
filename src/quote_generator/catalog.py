"""Product catalog: SKU lookup and CSV import."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable, TextIO


def _to_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal value: {value!r}") from exc


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    unit_price: Decimal
    unit: str = "pcs"

    def __post_init__(self) -> None:
        if not self.sku.strip():
            raise ValueError("sku must not be empty")
        if not self.name.strip():
            raise ValueError("name must not be empty")
        price = _to_decimal(self.unit_price)
        if price < 0:
            raise ValueError("unit_price must not be negative")
        object.__setattr__(self, "unit_price", price)


class Catalog:
    """In-memory product catalog keyed by SKU."""

    def __init__(self, products: Iterable[Product] | None = None) -> None:
        self._products: dict[str, Product] = {}
        if products:
            for product in products:
                self.add(product)

    def add(self, product: Product) -> Product:
        if product.sku in self._products:
            raise ValueError(f"duplicate SKU: {product.sku}")
        self._products[product.sku] = product
        return product

    def add_product(self, sku: str, name: str, unit_price: Decimal | str, unit: str = "pcs") -> Product:
        return self.add(Product(sku=sku, name=name, unit_price=_to_decimal(unit_price), unit=unit))

    def get(self, sku: str) -> Product:
        try:
            return self._products[sku]
        except KeyError as exc:
            raise KeyError(f"unknown SKU: {sku}") from exc

    def __contains__(self, sku: object) -> bool:
        return sku in self._products

    def __len__(self) -> int:
        return len(self._products)

    def list_products(self) -> list[Product]:
        return [self._products[k] for k in sorted(self._products)]

    def search(self, keyword: str) -> list[Product]:
        needle = keyword.strip().lower()
        if not needle:
            return self.list_products()
        return [
            p for p in self.list_products()
            if needle in p.sku.lower() or needle in p.name.lower()
        ]

    def import_csv(self, source: str | Path | TextIO) -> int:
        """Import products from CSV with header sku,name,unit_price,unit.

        The unit column is optional. Returns number of imported rows.
        """
        if isinstance(source, (str, Path)):
            with open(source, newline="", encoding="utf-8") as fh:
                return self._import_from_handle(fh)
        return self._import_from_handle(source)

    def _import_from_handle(self, fh: TextIO) -> int:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row")
        required = {"sku", "name", "unit_price"}
        missing = required - {f.strip() for f in reader.fieldnames}
        if missing:
            raise ValueError(f"CSV missing required columns: {sorted(missing)}")
        count = 0
        for row in reader:
            sku = (row.get("sku") or "").strip()
            if not sku:
                continue
            self.add_product(
                sku=sku,
                name=(row.get("name") or "").strip(),
                unit_price=(row.get("unit_price") or "").strip(),
                unit=((row.get("unit") or "pcs").strip() or "pcs"),
            )
            count += 1
        return count

    @classmethod
    def from_csv(cls, source: str | Path | TextIO) -> "Catalog":
        catalog = cls()
        catalog.import_csv(source)
        return catalog

    def to_csv(self) -> str:
        import io
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["sku", "name", "unit_price", "unit"])
        for p in self.list_products():
            writer.writerow([p.sku, p.name, str(p.unit_price), p.unit])
        return buf.getvalue()
