import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import Database
from models.product import Product
from services.inventory_service import InventoryService


class TestInventoryService(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        db = Database(str(Path(temp.name) / "test.db"))
        self.service = InventoryService(db)

    def create_product(self, **kwargs):
        data = {
            "name": "Keyboard",
            "sku": "KB-001",
            "category": "Electronics",
            "price": 49.99,
            "quantity": 10
        }

        data.update(kwargs)

        return self.service.create_product(Product(**data))

    def test_create_product(self):
        product = self.create_product()

        self.assertIsNotNone(product["id"])
        self.assertEqual(product["quantity"], 10)

    def test_initial_stock_transaction(self):
        product = self.create_product()

        transactions = self.service.get_transactions(product["id"])

        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0]["quantity"], 10)

    def test_duplicate_sku(self):
        self.create_product()

        with self.assertRaises(ValueError):
            self.create_product()

    def test_get_product(self):
        product = self.create_product()
        result = self.service.get_product(product["id"])

        self.assertEqual(result["sku"], "KB-001")

    def test_get_missing_product(self):
        self.assertIsNone(self.service.get_product(999))

    def test_list_products(self):
        self.create_product()
        self.create_product(name="Mouse", sku="MS-001")

        self.assertEqual(len(self.service.get_products()), 2)

    def test_search_products(self):
        self.create_product()
        self.create_product(name="Mouse", sku="MS-001")

        results = self.service.get_products(search="mouse")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Mouse")

    def test_category_filter(self):
        self.create_product()

        self.create_product(
            name="Chair",
            sku="CH-001",
            category="Furniture"
        )

        results = self.service.get_products(category="Furniture")

        self.assertEqual(len(results), 1)

    def test_update_product(self):
        product = self.create_product()

        updated = self.service.update_product(
            product["id"], price=39.99
        )

        self.assertEqual(updated["price"], 39.99)

    def test_update_missing_product(self):
        with self.assertRaises(LookupError):
            self.service.update_product(999, price=10)

    def test_direct_quantity_update_rejected(self):
        product = self.create_product()

        with self.assertRaises(ValueError):
            self.service.update_product(
                product["id"], quantity=100
            )

    def test_delete_product(self):
        product = self.create_product(quantity=0)

        self.assertTrue(
            self.service.delete_product(product["id"])
        )

    def test_delete_product_with_history(self):
        product = self.create_product()

        with self.assertRaises(ValueError):
            self.service.delete_product(product["id"])

    def test_delete_missing_product(self):
        self.assertFalse(self.service.delete_product(999))

    def test_stock_in(self):
        product = self.create_product()

        result = self.service.adjust_stock(
            product["id"], "IN", 5
        )

        self.assertEqual(result["product"]["quantity"], 15)

    def test_stock_out(self):
        product = self.create_product()

        result = self.service.adjust_stock(
            product["id"], "OUT", 3
        )

        self.assertEqual(result["product"]["quantity"], 7)

    def test_insufficient_stock(self):
        product = self.create_product()

        with self.assertRaises(ValueError):
            self.service.adjust_stock(
                product["id"], "OUT", 100
            )

        current = self.service.get_product(product["id"])

        self.assertEqual(current["quantity"], 10)

        transactions = self.service.get_transactions(product["id"])

        self.assertEqual(len(transactions), 1)

    def test_adjust_missing_product(self):
        with self.assertRaises(LookupError):
            self.service.adjust_stock(999, "IN", 5)

    def test_atomic_stock_rollback(self):
        product = self.create_product()

        with patch.object(
            self.service,
            "_insert_transaction",
            side_effect=RuntimeError("Simulated database failure")
        ):
            with self.assertRaises(RuntimeError):
                self.service.adjust_stock(
                    product["id"], "IN", 5
                )

        current = self.service.get_product(product["id"])

        self.assertEqual(current["quantity"], 10)

    def test_transaction_history(self):
        product = self.create_product()

        self.service.adjust_stock(product["id"], "IN", 5)
        self.service.adjust_stock(product["id"], "OUT", 3)

        history = self.service.get_transactions(product["id"])

        self.assertEqual(len(history), 3)
        self.assertEqual(history[0]["transaction_type"], "OUT")

    def test_low_stock(self):
        self.create_product(quantity=3)

        self.assertEqual(len(self.service.get_low_stock()), 1)

    def test_categories(self):
        self.create_product()

        self.assertEqual(
            self.service.get_categories(),
            ["Electronics"]
        )

    def test_statistics(self):
        self.create_product()

        stats = self.service.get_statistics()

        self.assertEqual(stats["total_products"], 1)
        self.assertEqual(stats["total_units"], 10)
        self.assertAlmostEqual(stats["total_value"], 499.90)

    def test_empty_statistics(self):
        stats = self.service.get_statistics()

        self.assertEqual(stats["total_products"], 0)
        self.assertEqual(stats["total_value"], 0)

    def test_out_of_stock_statistics(self):
        self.create_product(quantity=0)

        stats = self.service.get_statistics()

        self.assertEqual(stats["out_of_stock_count"], 1)
        self.assertEqual(stats["low_stock_count"], 1)


if __name__ == "__main__":
    unittest.main()