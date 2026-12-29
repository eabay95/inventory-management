from flask import Flask, jsonify, request, render_template
from werkzeug.exceptions import BadRequest, HTTPException

from database import Database
from models.product import Product
from services.inventory_service import InventoryService


def create_app(db_path="inventory.db"):
    app = Flask(__name__)

    service = InventoryService(Database(db_path))

    def get_json_body():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            raise BadRequest("A JSON object is required")

        return data

    # -------------------------
    # Error handlers
    # -------------------------

    @app.errorhandler(ValueError)
    @app.errorhandler(TypeError)
    @app.errorhandler(AttributeError)
    def validation_error(error):
        return jsonify({"error": str(error)}), 400

    @app.errorhandler(LookupError)
    def not_found(error):
        return jsonify({"error": str(error)}), 404

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify({
            "error": error.description
        }), error.code

    # -------------------------
    # Homepage and health
    # -------------------------

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "healthy"})

    # -------------------------
    # Product endpoints
    # -------------------------

    @app.get("/api/products")
    def get_products():
        search = request.args.get("search")
        category = request.args.get("category")

        products = service.get_products(
            search=search,
            category=category
        )

        return jsonify(products)

    @app.post("/api/products")
    def create_product():
        data = get_json_body()

        required = {"name", "sku", "category", "price"}
        allowed = required | {"quantity", "reorder_level"}

        missing = required - data.keys()

        if missing:
            raise ValueError(
                f"Missing fields: {', '.join(sorted(missing))}"
            )

        if not data.keys() <= allowed:
            raise ValueError("Unknown product fields")

        product = Product(**data)
        result = service.create_product(product)

        return jsonify(result), 201

    @app.get("/api/products/<int:product_id>")
    def get_product(product_id):
        product = service.get_product(product_id)

        if product is None:
            raise LookupError("Product not found")

        return jsonify(product)

    @app.put("/api/products/<int:product_id>")
    def update_product(product_id):
        data = get_json_body()

        product = service.update_product(
            product_id,
            **data
        )

        return jsonify(product)

    @app.delete("/api/products/<int:product_id>")
    def delete_product(product_id):
        deleted = service.delete_product(product_id)

        if not deleted:
            raise LookupError("Product not found")

        return jsonify({
            "message": "Product deleted successfully"
        })

    # -------------------------
    # Stock adjustments
    # -------------------------

    @app.post("/api/products/<int:product_id>/stock")
    def adjust_stock(product_id):
        data = get_json_body()

        if "transaction_type" not in data:
            raise ValueError("Transaction type is required")

        if "quantity" not in data:
            raise ValueError("Quantity is required")

        result = service.adjust_stock(
            product_id=product_id,
            transaction_type=data["transaction_type"],
            quantity=data["quantity"],
            note=data.get("note", "")
        )

        return jsonify(result), 201

    # -------------------------
    # Inventory endpoints
    # -------------------------

    @app.get("/api/transactions")
    def get_transactions():
        product_id = request.args.get("product_id")

        if product_id is not None:
            product_id = int(product_id)

            if product_id <= 0:
                raise ValueError("Invalid product ID")

        return jsonify(
            service.get_transactions(product_id)
        )

    @app.get("/api/low-stock")
    def get_low_stock():
        return jsonify(service.get_low_stock())

    @app.get("/api/categories")
    def get_categories():
        return jsonify(service.get_categories())

    @app.get("/api/statistics")
    def get_statistics():
        return jsonify(service.get_statistics())

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)