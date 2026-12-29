import tempfile
import unittest
from pathlib import Path

from app import create_app


class TestInventoryAPI(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.app = create_app(
            str(Path(temp.name) / "test.db")
        )

        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def create_product(self, **kwargs):
        data = {
            "name": "Keyboard",
            "sku": "KB-001",
            "category": "Electronics",
            "price": 49.99,
            "quantity": 10
        }

        data.update(kwargs)

        return self.client.post("/api/products", json=data)

    def test_homepage(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

    def test_health(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "healthy")

    def test_create_product(self):
        response = self.create_product()

        self.assertEqual(response.status_code, 201)

    def test_missing_fields(self):
        response = self.client.post(
            "/api/products", json={"name": "Keyboard"}
        )

        self.assertEqual(response.status_code, 400)

    def test_unknown_fields(self):
        response = self.create_product(invalid_field=True)

        self.assertEqual(response.status_code, 400)

    def test_invalid_price(self):
        response = self.create_product(price=-10)

        self.assertEqual(response.status_code, 400)

    def test_invalid_json(self):
        response = self.client.post(
            "/api/products",
            data="invalid",
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_sku(self):
        self.create_product()
        response = self.create_product()

        self.assertEqual(response.status_code, 400)

    def test_list_products(self):
        self.create_product()

        response = self.client.get("/api/products")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)

    def test_get_product(self):
        product = self.create_product().json

        response = self.client.get(
            f"/api/products/{product['id']}"
        )

        self.assertEqual(response.status_code, 200)

    def test_get_missing_product(self):
        response = self.client.get("/api/products/999")

        self.assertEqual(response.status_code, 404)

    def test_search(self):
        self.create_product()

        response = self.client.get(
            "/api/products?search=keyboard"
        )

        self.assertEqual(len(response.json), 1)

    def test_update_product(self):
        product = self.create_product().json

        response = self.client.put(
            f"/api/products/{product['id']}",
            json={"price": 29.99}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["price"], 29.99)

    def test_delete_product(self):
        product = self.create_product(quantity=0).json

        response = self.client.delete(
            f"/api/products/{product['id']}"
        )

        self.assertEqual(response.status_code, 200)

    def test_delete_with_history(self):
        product = self.create_product().json

        response = self.client.delete(
            f"/api/products/{product['id']}"
        )

        self.assertEqual(response.status_code, 400)

    def test_delete_missing(self):
        response = self.client.delete("/api/products/999")

        self.assertEqual(response.status_code, 404)

    def test_stock_in(self):
        product = self.create_product().json

        response = self.client.post(
            f"/api/products/{product['id']}/stock",
            json={"transaction_type": "IN", "quantity": 5}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json["product"]["quantity"], 15
        )

    def test_stock_out(self):
        product = self.create_product().json

        response = self.client.post(
            f"/api/products/{product['id']}/stock",
            json={"transaction_type": "OUT", "quantity": 3}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json["product"]["quantity"], 7
        )

    def test_insufficient_stock(self):
        product = self.create_product().json

        response = self.client.post(
            f"/api/products/{product['id']}/stock",
            json={"transaction_type": "OUT", "quantity": 100}
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_transaction_type(self):
        product = self.create_product().json

        response = self.client.post(
            f"/api/products/{product['id']}/stock",
            json={"quantity": 5}
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_stock_quantity(self):
        product = self.create_product().json

        response = self.client.post(
            f"/api/products/{product['id']}/stock",
            json={"transaction_type": "IN"}
        )

        self.assertEqual(response.status_code, 400)

    def test_transactions(self):
        self.create_product()

        response = self.client.get("/api/transactions")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)

    def test_filtered_transactions(self):
        product = self.create_product().json

        response = self.client.get(
            f"/api/transactions?product_id={product['id']}"
        )

        self.assertEqual(len(response.json), 1)

    def test_invalid_transaction_filter(self):
        response = self.client.get(
            "/api/transactions?product_id=0"
        )

        self.assertEqual(response.status_code, 400)

    def test_low_stock(self):
        self.create_product(quantity=2)

        response = self.client.get("/api/low-stock")

        self.assertEqual(len(response.json), 1)

    def test_categories(self):
        self.create_product()

        response = self.client.get("/api/categories")

        self.assertEqual(response.json, ["Electronics"])

    def test_statistics(self):
        self.create_product()

        response = self.client.get("/api/statistics")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["total_units"], 10)


if __name__ == "__main__":
    unittest.main()