import io
import unittest
from decimal import Decimal

from quote_generator import Catalog, Product


class CatalogTests(unittest.TestCase):
    def test_add_and_get_by_sku(self):
        catalog = Catalog()
        catalog.add_product("SKU-1", "Widget", "9.99", "pcs")
        product = catalog.get("SKU-1")
        self.assertEqual(product.name, "Widget")
        self.assertEqual(product.unit_price, Decimal("9.99"))
        self.assertIn("SKU-1", catalog)
        self.assertEqual(len(catalog), 1)

    def test_unknown_sku_raises(self):
        with self.assertRaises(KeyError):
            Catalog().get("NOPE")

    def test_duplicate_sku_raises(self):
        catalog = Catalog([Product("A", "One", Decimal("1.00"))])
        with self.assertRaises(ValueError):
            catalog.add_product("A", "Two", "2.00")

    def test_negative_price_raises(self):
        with self.assertRaises(ValueError):
            Product("A", "One", Decimal("-1"))

    def test_csv_import(self):
        csv_text = "sku,name,unit_price,unit\nA-1,Alpha,10.50,box\nB-2,Beta,3.25,pcs\n"
        catalog = Catalog.from_csv(io.StringIO(csv_text))
        self.assertEqual(len(catalog), 2)
        self.assertEqual(catalog.get("B-2").unit_price, Decimal("3.25"))
        self.assertEqual(catalog.get("A-1").unit, "box")

    def test_csv_missing_column_raises(self):
        with self.assertRaises(ValueError):
            Catalog.from_csv(io.StringIO("sku,name\nA,Alpha\n"))

    def test_csv_import_returns_count_and_skips_blank(self):
        catalog = Catalog()
        count = catalog.import_csv(io.StringIO("sku,name,unit_price\nA,Alpha,1.00\n,,\nB,Beta,2.00\n"))
        self.assertEqual(count, 2)

    def test_search(self):
        catalog = Catalog.from_csv(io.StringIO("sku,name,unit_price\nA-1,Red Widget,1.00\nB-2,Blue Gadget,2.00\n"))
        self.assertEqual([p.sku for p in catalog.search("widget")], ["A-1"])
        self.assertEqual(len(catalog.search("")), 2)

    def test_to_csv_round_trip(self):
        catalog = Catalog([Product("A", "Alpha", Decimal("1.50"), "pcs")])
        restored = Catalog.from_csv(io.StringIO(catalog.to_csv()))
        self.assertEqual(restored.get("A").unit_price, Decimal("1.50"))


if __name__ == "__main__":
    unittest.main()
