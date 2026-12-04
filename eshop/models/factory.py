"""Factories that pick the right subclass for a saved record."""
from typing import Any, Dict, Type

from eshop.exceptions import ValidationError
from eshop.models.product import Book, Clothing, Electronics, Product
from eshop.models.user import Admin, Customer, User


class ProductFactory:
    """Builds products by type name."""

    TYPES: Dict[str, Type[Product]] = {
        cls.TYPE: cls for cls in (Electronics, Clothing, Book)
    }

    @classmethod
    def get_class(cls, product_type: str) -> Type[Product]:
        """Find the class for a type name."""
        if product_type not in cls.TYPES:
            raise ValidationError(f"Unknown product type: '{product_type}'.")

        return cls.TYPES[product_type]

    @classmethod
    def create(cls, data: Dict[str, Any]) -> Product:
        """Build a product from a dictionary."""
        fields = dict(data)
        product_class = cls.get_class(fields.pop("type"))

        return product_class(**fields)


def create_user(data: Dict[str, Any]) -> User:
    """Build a Customer or Admin, depending on the stored role."""
    roles = {cls.ROLE: cls for cls in (Customer, Admin)}
    fields = dict(data)

    return roles[fields.pop("role")](**fields)
