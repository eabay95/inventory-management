from dataclasses import dataclass
from math import isfinite
from typing import Optional


@dataclass
class Product:
    name: str
    sku: str
    category: str
    price: float
    quantity: int = 0
    reorder_level: int = 5
    id: Optional[int] = None

    def __post_init__(self):
        self.name = self.name.strip()
        self.sku = self.sku.strip().upper()
        self.category = self.category.strip()

        if not self.name:
            raise ValueError("Product name cannot be empty")

        if not self.sku:
            raise ValueError("SKU cannot be empty")

        if not self.category:
            raise ValueError("Category cannot be empty")

        if not isfinite(self.price) or self.price < 0:
            raise ValueError("Price must be finite and nonnegative")

        if type(self.quantity) is not int or self.quantity < 0:
            raise ValueError("Quantity must be a nonnegative integer")

        if type(self.reorder_level) is not int or self.reorder_level < 0:
            raise ValueError("Reorder level must be a nonnegative integer")

    @property
    def total_value(self):
        return round(self.price * self.quantity, 2)

    @property
    def low_stock(self):
        return self.quantity <= self.reorder_level

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "sku": self.sku,
            "category": self.category,
            "price": self.price,
            "quantity": self.quantity,
            "reorder_level": self.reorder_level,
            "total_value": self.total_value,
            "low_stock": self.low_stock
        }