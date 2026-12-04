"""Shopping cart."""
from dataclasses import dataclass
from typing import Dict, Iterator

from eshop.exceptions import NotFoundError
from eshop.models.product import Product


@dataclass
class CartItem:
    """One line of the cart."""

    product: Product
    quantity: int

    @property
    def subtotal(self) -> float:
        """Cost of this line at the current price."""
        return self.product.price * self.quantity


class Cart:
    """Collection of cart lines, keyed by product ID."""

    def __init__(self) -> None:
        """Start empty."""
        self._items: Dict[str, CartItem] = {}

    def add(self, product: Product, quantity: int = 1) -> None:
        """Add a product, or increase its quantity if already present."""
        product.ensure_available(quantity)
        existing = self._items.get(product.product_id)

        if existing:
            self.update(product.product_id, existing.quantity + quantity)
        else:
            self._items[product.product_id] = CartItem(product, quantity)

    def update(self, product_id: str, quantity: int) -> None:
        """Set a new quantity for a line."""
        item = self._find(product_id)
        item.product.ensure_available(quantity)
        item.quantity = quantity

    def remove(self, product_id: str) -> None:
        """Drop a line."""
        self._find(product_id)
        del self._items[product_id]

    def clear(self) -> None:
        """Remove everything."""
        self._items.clear()

    def total(self) -> float:
        """Total price of the cart."""
        return round(sum(item.subtotal for item in self), 2)

    def _find(self, product_id: str) -> CartItem:
        """Look up a line by product ID."""
        if product_id not in self._items:
            raise NotFoundError(f"Product '{product_id}' is not in the cart.")

        return self._items[product_id]

    def __iter__(self) -> Iterator[CartItem]:
        """Loop over the lines."""
        for item in self._items.values():
            yield item

    def __len__(self) -> int:
        """Number of lines."""
        return len(self._items)
