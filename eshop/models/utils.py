"""Shared base class and helpers for the models."""
import random
from abc import ABC, abstractmethod
from typing import Any, Dict

from eshop.exceptions import ValidationError


class Serializable(ABC):
    """Anything that can be written to JSON."""

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Convert to a JSON-ready dictionary."""


def require_text(value: str, field: str) -> str:
    """Strip a string and make sure something is left."""
    text = value.strip()

    if not text:
        raise ValidationError(f"{field} cannot be empty.")

    return text


def is_email(text: str) -> bool:
    """Check for the shape name@domain.ending with no spaces."""
    parts = text.split("@")

    if len(parts) != 2:
        return False

    for character in text:
        if character.isspace():
            return False

    name, domain = parts

    # The dot cannot be the first or last character of the domain.
    return name != "" and "." in domain[1:-1]


def require_price(value: float) -> float:
    """Round a price to cents, rejecting negative amounts."""
    if value < 0:
        raise ValidationError("Price cannot be negative.")

    return round(float(value), 2)


def require_count(value: int, minimum: int = 0) -> int:
    """Check that a value is a whole number no smaller than the minimum."""
    if not isinstance(value, int) or value < minimum:
        raise ValidationError(f"Expected a whole number of at least {minimum}.")

    return value


def generate_id(prefix: str) -> str:
    """Make a random ID such as P-48213077."""
    return f"{prefix}-{random.randint(10000000, 99999999)}"
