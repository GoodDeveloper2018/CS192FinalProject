"""Stock tracking."""
from typing import Dict, List

from eshop.exceptions import NotFoundError
from eshop.models.product import Product
from eshop.models.user import User
from eshop.services.auth import require_admin


class InventoryService:
    """Holds all products in a dictionary by ID."""

    def __init__(self) -> None:
        """Start empty."""
        self._products: Dict[str, Product] = {}

    def add_product(self, product: Product) -> None:
        """Store a product."""
        self._products[product.product_id] = product

    def get_product(self, product_id: str) -> Product:
        """Look up a product."""
        if product_id not in self._products:
            raise NotFoundError(f"No product with ID '{product_id}'.")

        return self._products[product_id]

    def remove_product(self, product_id: str) -> None:
        """Delete a product."""
        del self._products[product_id]

    def all_products(self) -> List[Product]:
        """Every product."""
        return list(self._products.values())

    def replace_all(self, products: List[Product]) -> None:
        """Load a new set of products."""
        self._products = {product.product_id: product for product in products}

    def restock(self, admin: User, product_id: str, quantity: int) -> None:
        """Add units to a product."""
        require_admin(admin)
        self.get_product(product_id).increase_stock(quantity)

    def set_stock(self, admin: User, product_id: str, quantity: int) -> None:
        """Overwrite a stock level."""
        require_admin(admin)
        self.get_product(product_id).stock_quantity = quantity

    def check_stock(self, quantities: Dict[str, int]) -> None:
        """Make sure every line of an order can be filled."""
        for product_id, quantity in quantities.items():
            self.get_product(product_id).ensure_available(quantity)

    def deduct_stock(self, quantities: Dict[str, int]) -> None:
        """Remove sold units."""
        for product_id, quantity in quantities.items():
            self.get_product(product_id).reduce_stock(quantity)
