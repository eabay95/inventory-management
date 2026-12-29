import sqlite3

from database import Database
from models.product import Product
from models.transaction import Transaction


class InventoryService:
    def __init__(self, db=None):
        self.db = db if db is not None else Database()

    # -------------------------
    # Product CRUD
    # -------------------------

    def create_product(self, product: Product):
        try:
            with self.db.connection() as conn:
                cursor = conn.execute("""
                    INSERT INTO products
                    (name, sku, category, price, quantity, reorder_level)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    product.name,
                    product.sku,
                    product.category,
                    product.price,
                    product.quantity,
                    product.reorder_level
                ))

                product.id = cursor.lastrowid

                if product.quantity > 0:
                    transaction = Transaction(
                        product_id=product.id,
                        transaction_type="IN",
                        quantity=product.quantity,
                        note="Initial stock"
                    )
                    self._insert_transaction(conn, transaction)

            return product.to_dict()

        except sqlite3.IntegrityError as error:
            raise ValueError(
                "Unable to create product. SKU must be unique."
            ) from error

    def get_product(self, product_id):
        row = self.db.fetch_one(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        )

        return Product(**row).to_dict() if row else None

    def get_products(self, search=None, category=None):
        query = "SELECT * FROM products WHERE 1=1"
        params = []

        if search:
            query += " AND (name LIKE ? OR sku LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY name"

        rows = self.db.fetch_all(query, params)

        return [Product(**row).to_dict() for row in rows]

    def update_product(self, product_id, **kwargs):
        with self.db.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            row = conn.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,)
            ).fetchone()

            if row is None:
                raise LookupError("Product not found")

            allowed_fields = {
                "name", "sku", "category",
                "price", "reorder_level"
            }

            if not set(kwargs).issubset(allowed_fields):
                raise ValueError("Invalid update fields")

            data = dict(row)
            data.update(kwargs)

            product = Product(**data)

            try:
                conn.execute("""
                    UPDATE products
                    SET name = ?, sku = ?, category = ?,
                        price = ?, reorder_level = ?
                    WHERE id = ?
                """, (
                    product.name,
                    product.sku,
                    product.category,
                    product.price,
                    product.reorder_level,
                    product_id
                ))
            except sqlite3.IntegrityError as error:
                raise ValueError("SKU must be unique") from error

        return product.to_dict()

    def delete_product(self, product_id):
        with self.db.connection() as conn:
            try:
                cursor = conn.execute(
                    "DELETE FROM products WHERE id = ?",
                    (product_id,)
                )
                return cursor.rowcount > 0

            except sqlite3.IntegrityError as error:
                raise ValueError(
                    "Cannot delete a product with transaction history"
                ) from error

    # -------------------------
    # Inventory transactions
    # -------------------------

    def _insert_transaction(self, conn, transaction):
        cursor = conn.execute("""
            INSERT INTO transactions
            (product_id, transaction_type, quantity, note, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            transaction.product_id,
            transaction.transaction_type,
            transaction.quantity,
            transaction.note,
            transaction.timestamp
        ))

        transaction.id = cursor.lastrowid

    def adjust_stock(self, product_id, transaction_type,
                     quantity, note=""):

        transaction = Transaction(
            product_id=product_id,
            transaction_type=transaction_type,
            quantity=quantity,
            note=note
        )

        with self.db.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            row = conn.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,)
            ).fetchone()

            if row is None:
                raise LookupError("Product not found")

            current_quantity = row["quantity"]

            if transaction.transaction_type == "IN":
                new_quantity = current_quantity + quantity
            else:
                if quantity > current_quantity:
                    raise ValueError("Insufficient stock")

                new_quantity = current_quantity - quantity

            conn.execute("""
                UPDATE products
                SET quantity = ?
                WHERE id = ?
            """, (new_quantity, product_id))

            self._insert_transaction(conn, transaction)

            data = dict(row)
            data["quantity"] = new_quantity

        return {
            "product": Product(**data).to_dict(),
            "transaction": transaction.to_dict()
        }

    def get_transactions(self, product_id=None):
        query = """
            SELECT t.*, p.name AS product_name, p.sku
            FROM transactions t
            JOIN products p ON t.product_id = p.id
        """

        params = []

        if product_id is not None:
            query += " WHERE t.product_id = ?"
            params.append(product_id)

        query += " ORDER BY t.timestamp DESC, t.id DESC"

        return self.db.fetch_all(query, params)

    # -------------------------
    # Inventory analytics
    # -------------------------

    def get_low_stock(self):
        rows = self.db.fetch_all("""
            SELECT * FROM products
            WHERE quantity <= reorder_level
            ORDER BY quantity ASC
        """)

        return [Product(**row).to_dict() for row in rows]

    def get_categories(self):
        rows = self.db.fetch_all("""
            SELECT DISTINCT category
            FROM products
            ORDER BY category
        """)

        return [row["category"] for row in rows]

    def get_statistics(self):
        stats = self.db.fetch_one("""
            SELECT
                COUNT(*) AS total_products,
                COALESCE(SUM(quantity), 0) AS total_units,
                COALESCE(SUM(price * quantity), 0) AS total_value,
                COALESCE(SUM(
                    CASE WHEN quantity <= reorder_level
                    THEN 1 ELSE 0 END
                ), 0) AS low_stock_count,
                COALESCE(SUM(
                    CASE WHEN quantity = 0
                    THEN 1 ELSE 0 END
                ), 0) AS out_of_stock_count
            FROM products
        """)

        stats["total_value"] = round(stats["total_value"], 2)

        return stats