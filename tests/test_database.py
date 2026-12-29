import sqlite3
import tempfile
import unittest
from pathlib import Path

from database import Database


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.db_path = Path(self.temp.name) / "test.db"
        self.db = Database(str(self.db_path))

    def insert_product(self):
        return self.db.execute("""
            INSERT INTO products
            (name, sku, category, price, quantity)
            VALUES (?, ?, ?, ?, ?)
        """, ("Keyboard", "KB-001", "Electronics", 49.99, 10))

    def test_database_created(self):
        self.assertTrue(self.db_path.exists())

    def test_tables_created(self):
        tables = self.db.fetch_all("""
            SELECT name FROM sqlite_master
            WHERE type = 'table'
        """)

        names = [table["name"] for table in tables]

        self.assertIn("products", names)
        self.assertIn("transactions", names)

    def test_insert_and_fetch(self):
        product_id = self.insert_product()

        result = self.db.fetch_one(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        )

        self.assertEqual(result["name"], "Keyboard")

    def test_fetch_all(self):
        self.insert_product()

        products = self.db.fetch_all("SELECT * FROM products")

        self.assertEqual(len(products), 1)

    def test_fetch_missing(self):
        result = self.db.fetch_one(
            "SELECT * FROM products WHERE id = ?",
            (999,)
        )

        self.assertIsNone(result)

    def test_duplicate_sku(self):
        self.insert_product()

        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_product()

    def test_foreign_key_constraint(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""
                INSERT INTO transactions
                (product_id, transaction_type, quantity, timestamp)
                VALUES (?, ?, ?, ?)
            """, (999, "IN", 5, "2026-12-29"))

    def test_rollback(self):
        product_id = self.insert_product()

        with self.assertRaises(RuntimeError):
            with self.db.connection() as conn:
                conn.execute("""
                    UPDATE products SET quantity = 50
                    WHERE id = ?
                """, (product_id,))

                raise RuntimeError("Simulated failure")

        result = self.db.fetch_one(
            "SELECT quantity FROM products WHERE id = ?",
            (product_id,)
        )

        self.assertEqual(result["quantity"], 10)

    def test_persistence(self):
        self.insert_product()

        reopened = Database(str(self.db_path))
        products = reopened.fetch_all("SELECT * FROM products")

        self.assertEqual(len(products), 1)


if __name__ == "__main__":
    unittest.main()