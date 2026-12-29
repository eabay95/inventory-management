import unittest

from models.product import Product
from models.transaction import Transaction


class TestProduct(unittest.TestCase):

    def setUp(self):
        self.data = {
            "name": "Keyboard",
            "sku": "KB-001",
            "category": "Electronics",
            "price": 49.99,
            "quantity": 10
        }

    def test_create_product(self):
        product = Product(**self.data)

        self.assertEqual(product.name, "Keyboard")
        self.assertEqual(product.quantity, 10)
        self.assertEqual(product.reorder_level, 5)

    def test_normalization(self):
        self.data["sku"] = " kb-001 "
        self.data["name"] = " Keyboard "

        product = Product(**self.data)

        self.assertEqual(product.sku, "KB-001")
        self.assertEqual(product.name, "Keyboard")

    def test_empty_name(self):
        self.data["name"] = ""

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_empty_sku(self):
        self.data["sku"] = ""

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_empty_category(self):
        self.data["category"] = ""

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_negative_price(self):
        self.data["price"] = -10

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_nonfinite_price(self):
        self.data["price"] = float("inf")

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_negative_quantity(self):
        self.data["quantity"] = -1

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_fractional_quantity(self):
        self.data["quantity"] = 1.5

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_negative_reorder_level(self):
        self.data["reorder_level"] = -1

        with self.assertRaises(ValueError):
            Product(**self.data)

    def test_total_value(self):
        product = Product(**self.data)

        self.assertAlmostEqual(product.total_value, 499.90)

    def test_low_stock(self):
        self.data["quantity"] = 3

        product = Product(**self.data)

        self.assertTrue(product.low_stock)

    def test_reorder_threshold(self):
        self.data["quantity"] = 5

        self.assertTrue(Product(**self.data).low_stock)

    def test_normal_stock(self):
        self.assertFalse(Product(**self.data).low_stock)

    def test_to_dict(self):
        result = Product(**self.data).to_dict()

        self.assertEqual(result["sku"], "KB-001")
        self.assertIn("total_value", result)
        self.assertIn("low_stock", result)


class TestTransaction(unittest.TestCase):

    def test_stock_in(self):
        transaction = Transaction(1, "IN", 10)

        self.assertEqual(transaction.transaction_type, "IN")
        self.assertEqual(transaction.quantity, 10)

    def test_stock_out(self):
        transaction = Transaction(1, "OUT", 5)

        self.assertEqual(transaction.transaction_type, "OUT")

    def test_normalization(self):
        transaction = Transaction(1, " in ", 10, " Delivery ")

        self.assertEqual(transaction.transaction_type, "IN")
        self.assertEqual(transaction.note, "Delivery")

    def test_invalid_type(self):
        with self.assertRaises(ValueError):
            Transaction(1, "INVALID", 10)

    def test_invalid_product_id(self):
        with self.assertRaises(ValueError):
            Transaction(0, "IN", 10)

    def test_zero_quantity(self):
        with self.assertRaises(ValueError):
            Transaction(1, "IN", 0)

    def test_negative_quantity(self):
        with self.assertRaises(ValueError):
            Transaction(1, "OUT", -5)

    def test_fractional_quantity(self):
        with self.assertRaises(ValueError):
            Transaction(1, "IN", 1.5)

    def test_to_dict(self):
        transaction = Transaction(1, "IN", 10)
        result = transaction.to_dict()

        self.assertEqual(result["product_id"], 1)
        self.assertIn("timestamp", result)


if __name__ == "__main__":
    unittest.main()