import sqlite3
from contextlib import contextmanager


class Database:
    def __init__(self, db_path="inventory.db"):
        self.db_path = db_path
        self.initialize()

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self):
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    sku TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL,
                    price REAL NOT NULL CHECK(price >= 0),
                    quantity INTEGER NOT NULL DEFAULT 0
                        CHECK(quantity >= 0),
                    reorder_level INTEGER NOT NULL DEFAULT 5
                        CHECK(reorder_level >= 0)
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER NOT NULL,
                    transaction_type TEXT NOT NULL
                        CHECK(transaction_type IN ('IN', 'OUT')),
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    note TEXT NOT NULL DEFAULT '',
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (product_id)
                        REFERENCES products(id)
                        ON DELETE RESTRICT
                );

                CREATE INDEX IF NOT EXISTS idx_products_category
                    ON products(category);

                CREATE INDEX IF NOT EXISTS idx_transactions_product
                    ON transactions(product_id);

                CREATE INDEX IF NOT EXISTS idx_transactions_timestamp
                    ON transactions(timestamp);
            """)

    def execute(self, query, params=()):
        with self.connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.lastrowid

    def fetch_one(self, query, params=()):
        with self.connection() as conn:
            row = conn.execute(query, params).fetchone()
            return dict(row) if row is not None else None

    def fetch_all(self, query, params=()):
        with self.connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]