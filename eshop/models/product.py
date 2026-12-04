"""Product class hierarchy."""
from abc import abstractmethod
from typing import Any, Dict

from eshop.exceptions import OutOfStockError
from eshop.models.utils import Serializable, require_count, require_price, require_text


class Product(Serializable):
    """Base class for everything sold in the shop."""

    TYPE = ""

    # Attributes added by a subclass, mapped to their types.
    EXTRA_FIELDS: Dict[str, type] = {}

    def __init__(self, product_id: str, name: str, price: float,
                 description: str, stock_quantity: int, category: str) -> None:
        """Set the attributes shared by all products."""
        self._product_id = product_id
        self.name = require_text(name, "Name")
        self.description = require_text(description, "Description")
        self.category = require_text(category, "Category").lower()

        self.price = price
        self.stock_quantity = stock_quantity

    @property
    def product_id(self) -> str:
        """Read-only identifier."""
        return self._product_id

    @property
    def price(self) -> float:
        """Price of one unit."""
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        """Change the price."""
        self._price = require_price(value)

    @property
    def stock_quantity(self) -> int:
        """Units on hand."""
        return self._stock_quantity

    @stock_quantity.setter
    def stock_quantity(self, value: int) -> None:
        """Change the stock level."""
        self._stock_quantity = require_count(value)

    def ensure_available(self, quantity: int) -> None:
        """Check that an order of this size can be filled."""
        require_count(quantity, minimum=1)

        if quantity > self.stock_quantity:
            raise OutOfStockError(f"Only {self.stock_quantity} of '{self.name}' in stock.")

    def increase_stock(self, quantity: int) -> None:
        """Receive new units."""
        self.stock_quantity += require_count(quantity, minimum=1)

    def reduce_stock(self, quantity: int) -> None:
        """Take sold units out of stock."""
        self.ensure_available(quantity)
        self.stock_quantity -= quantity

    @abstractmethod
    def get_details(self) -> str:
        """Describe the product. Subclasses append their own line."""
        return (f"{self}\n    Category: {self.category}\n    {self.description}")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a JSON-ready dictionary."""
        data = {
            "type": self.TYPE,
            "product_id": self.product_id,
            "name": self.name,
            "price": self.price,
            "description": self.description,
            "stock_quantity": self.stock_quantity,
            "category": self.category,
        }

        for field in self.EXTRA_FIELDS:
            data[field] = getattr(self, field)

        return data

    def __str__(self) -> str:
        """One-line listing."""
        return (f"[{self.product_id}] {self.name} - ${self.price:.2f} ({self.stock_quantity} in stock)")


class Electronics(Product):
    """An electronic device with a brand and warranty."""

    TYPE = "electronics"
    EXTRA_FIELDS = {"brand": str, "warranty_years": int}

    def __init__(self, product_id: str, name: str, price: float, description: str,
                 stock_quantity: int, category: str, brand: str, warranty_years: int) -> None:
        """Create an electronics item."""
        super().__init__(product_id, name, price, description, stock_quantity, category)
        self.brand = require_text(brand, "Brand")
        self.warranty_years = require_count(warranty_years)

    def get_details(self) -> str:
        """Add brand and warranty."""
        return (f"{super().get_details()}\n    Brand: {self.brand}, warranty: {self.warranty_years} year(s)")


class Clothing(Product):
    """A garment with a size and material."""

    TYPE = "clothing"
    EXTRA_FIELDS = {"size": str, "material": str}

    def __init__(self, product_id: str, name: str, price: float, description: str,
                 stock_quantity: int, category: str, size: str, material: str) -> None:
        """Create a clothing item."""
        super().__init__(product_id, name, price, description, stock_quantity, category)
        self.size = require_text(size, "Size")
        self.material = require_text(material, "Material")

    def get_details(self) -> str:
        """Add size and material."""
        return (f"{super().get_details()}\n    Size: {self.size}, material: {self.material}")


class Book(Product):
    """A book with an author and ISBN."""

    TYPE = "book"
    EXTRA_FIELDS = {"author": str, "isbn": str}

    def __init__(self, product_id: str, name: str, price: float, description: str,
                 stock_quantity: int, category: str, author: str, isbn: str) -> None:
        """Create a book."""
        super().__init__(product_id, name, price, description, stock_quantity, category)
        self.author = require_text(author, "Author")
        self.isbn = require_text(isbn, "ISBN")

    def get_details(self) -> str:
        """Add author and ISBN."""
        return (f"{super().get_details()}\n    Author: {self.author}, ISBN: {self.isbn}")
