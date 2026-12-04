"""Checkout and order history."""
from typing import List

from eshop.exceptions import (NotFoundError, PaymentError,
                              PermissionDeniedError, ValidationError)
from eshop.models.order import Order, OrderItem, OrderStatus
from eshop.models.payment import Payment
from eshop.models.user import Customer, User
from eshop.models.utils import generate_id
from eshop.services.auth import require_admin
from eshop.services.inventory import InventoryService


class OrderService:
    """Turns carts into orders and tracks them."""

    def __init__(self, inventory: InventoryService) -> None:
        """Work against the given inventory."""
        self._inventory = inventory
        self.history: List[Order] = []

    def checkout(self, customer: User, payment: Payment) -> Order:
        """Charge the customer for their cart and record the order."""
        if not (isinstance(customer, Customer) and customer.is_logged_in):
            raise PermissionDeniedError("Only a logged-in customer can check out.")

        if not customer.cart:
            raise ValidationError("Your cart is empty.")

        # Stock may have changed since the items were added.
        quantities = {line.product.product_id: line.quantity
                      for line in customer.cart}
        self._inventory.check_stock(quantities)

        items = []
        for product_id, quantity in quantities.items():
            product = self._inventory.get_product(product_id)
            items.append(OrderItem(product_id, product.name, product.price, quantity))

        order = Order(
            order_id=generate_id("O"),
            customer_id=customer.user_id,
            customer_name=customer.username,
            items=items,
            payment_method=payment.METHOD_NAME,
        )

        result = payment.process(order.total_price)

        if not result.success:
            raise PaymentError(result.message)

        self._inventory.deduct_stock(quantities)
        order.status = OrderStatus.PAID
        order.transaction_id = result.transaction_id

        self.history.append(order)
        customer.cart.clear()

        return order

    def orders_for(self, customer: User) -> List[Order]:
        """Order history of one customer."""
        return [o for o in self.history if o.customer_id == customer.user_id]

    def orders_as_admin(self, admin: User) -> List[Order]:
        """Every order, for staff."""
        require_admin(admin)
        return list(self.history)

    def update_status(self, admin: User, order_id: str, status: str) -> Order:
        """Move an order to a new status."""
        require_admin(admin)
        statuses = {s.value: s for s in OrderStatus}

        if status.lower() not in statuses:
            raise ValidationError(f"Unknown status: '{status}'.")

        for order in self.history:
            if order.order_id == order_id:
                order.status = statuses[status.lower()]
                return order

        raise NotFoundError(f"No order with ID '{order_id}'.")
