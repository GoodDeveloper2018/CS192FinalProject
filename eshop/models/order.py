"""Orders and their line items."""
from dataclasses import dataclass
from typing import Any, Dict, List

from eshop.exceptions import ValidationError
from eshop.models.utils import Serializable, require_count, require_price


ORDER_STATUSES = ["pending", "paid", "shipped", "delivered"]


@dataclass(frozen=True)
class OrderItem:
    """Copy of a product as it was when bought."""

    product_id: str
    name: str
    unit_price: float
    quantity: int

    def __post_init__(self) -> None:
        """Reject impossible amounts."""
        require_price(self.unit_price)
        require_count(self.quantity, minimum=1)

    @property
    def subtotal(self) -> float:
        """Cost of this line."""
        return self.unit_price * self.quantity

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a JSON-ready dictionary."""
        return {
            "product_id": self.product_id,
            "name": self.name,
            "unit_price": self.unit_price,
            "quantity": self.quantity,
        }


class Order(Serializable):
    """A purchase made by a customer."""

    def __init__(self, order_id: str, customer_id: str, customer_name: str,
                 items: List[OrderItem], payment_method: str,
                 status: str = "pending",
                 transaction_id: str = "") -> None:
        """Create an order."""
        if status not in ORDER_STATUSES:
            raise ValidationError(f"Unknown status: '{status}'.")

        self.order_id = order_id
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.items = tuple(items)
        self.payment_method = payment_method

        self.status = status
        self.transaction_id = transaction_id

    @property
    def total_price(self) -> float:
        """Sum of all lines."""
        return round(sum(item.subtotal for item in self.items), 2)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a JSON-ready dictionary."""
        return {
            "order_id": self.order_id,
            "customer_id": self.customer_id,
            "customer_name": self.customer_name,
            "items": [item.to_dict() for item in self.items],
            "total_price": self.total_price,
            "payment_method": self.payment_method,
            "status": self.status,
            "transaction_id": self.transaction_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Order":
        """Build an order from saved data."""
        items = []

        for item in data["items"]:
            items.append(OrderItem(item["product_id"], item["name"], item["unit_price"], item["quantity"]))

        return cls(
            order_id=data["order_id"],
            customer_id=data["customer_id"],
            customer_name=data["customer_name"],
            items=items,
            payment_method=data["payment_method"],
            status=data["status"],
            transaction_id=data["transaction_id"],
        )

    def __str__(self) -> str:
        """Printable receipt."""
        lines = [f"Order {self.order_id} by {self.customer_name} "
                 f"[{self.status}] via {self.payment_method}"]

        for item in self.items:
            lines.append(f"    {item.quantity} x {item.name} @ ${item.unit_price:.2f}")

        lines.append(f"    Total: ${self.total_price:.2f}")
        return "\n".join(lines)
