"""Command line interface for the shop."""
import shutil
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from eshop.app import (PROJECT_DIR, SAMPLE_DIR, EShopApp, product_repository,
                       user_repository)
from eshop.exceptions import EShopError, ValidationError
from eshop.models.factory import ProductFactory
from eshop.models.payment import CreditCardPayment, Payment, PayPalPayment
from eshop.models.product import Product

DATA_DIR = PROJECT_DIR / "data"
EXPORT_DIR = DATA_DIR / "exports"
Menu = List[Tuple[str, Callable[[], None]]]


def ask(prompt: str) -> str:
    """Read one line of input."""
    return input(f"{prompt}: ").strip()


def convert(text: str, kind: type) -> Any:
    """Turn typed text into a number or leave it as a string."""
    try:
        return kind(text)
    except ValueError:
        raise ValidationError(f"'{text}' is not a valid number.")


def ask_int(prompt: str) -> int:
    """Read a whole number."""
    return convert(ask(prompt), int)


def ask_optional_price(prompt: str) -> Optional[float]:
    """Read a price, or None if left blank."""
    text = ask(prompt)

    return convert(text, float) if text else None


def ask_path(default_name: str) -> Path:
    """Read a file path; relative paths are inside the export folder."""
    text = ask(f"File path (blank for {default_name})")
    return EXPORT_DIR / (text or default_name)


def show(products: List[Product]) -> None:
    """Print a product list."""
    if not products:
        print("No products found.")
        return

    print("\n".join(str(product) for product in products))


class CLI:
    """Shows menus and passes requests to the services."""

    def __init__(self, app: EShopApp) -> None:
        """Use an already loaded application."""
        self._app = app
        self._running = True

    def run(self) -> None:
        """Show menus and carry out choices until the user quits."""
        while self._running:
            menu = self._menu()
            print(f"\n=== E-Shop | {self._app.auth.current_user or 'guest'} ===")

            for number, (label, _) in enumerate(menu, start=1):
                print(f"{number:>2}. {label}")
            print(" 0. Exit")

            try:
                choice = ask_int("Choose")

                if choice == 0:
                    self._running = False
                elif 1 <= choice <= len(menu):
                    _, action = menu[choice - 1]
                    action()
                else:
                    print("No such option.")

            except EShopError as error:
                print(f"Error: {error}")

    def _menu(self) -> Menu:
        """Build the options available to the current user."""
        browsing: Menu = [
            ("List products", self.list_products),
            ("Search products", self.search),
            ("Product details", self.details),
        ]
        user = self._app.auth.current_user

        if user is None:
            return [("Register", self.register), ("Log in", self.login), *browsing]

        if user.can_manage_store():
            actions: Menu = [
                ("Add product", self.add_product),
                ("Update product", self.update_product),
                ("Remove product", self.remove_product),
                ("Restock product", self.restock),
                ("Set stock level", self.set_stock),
                ("All orders", self.all_orders),
                ("Update order status", self.update_order_status),
                ("Export catalog", self.export_catalog),
                ("Export users", self.export_users),
                ("Import catalog", self.import_catalog),
                ("Import users", self.import_users),
            ]
        else:
            actions = [
                ("Add to cart", self.add_to_cart),
                ("View cart", self.view_cart),
                ("Update cart quantity", self.update_cart),
                ("Remove from cart", self.remove_from_cart),
                ("Clear cart", self.clear_cart),
                ("Check out", self.checkout),
                ("My orders", self.my_orders),
            ]

        return [*browsing, *actions, ("Log out", self.logout)]

    def register(self) -> None:
        """Create a customer account."""
        self._app.auth.register(ask("Username"), ask("Email"), ask("Password"))
        self._app.save()
        print("Registered. You can now log in.")

    def login(self) -> None:
        """Log in."""
        user = self._app.auth.login(ask("Username"), ask("Password"))
        print(f"Welcome, {user.username}.")

    def logout(self) -> None:
        """Log out."""
        self._app.auth.logout()
        print("Logged out.")

    def list_products(self) -> None:
        """Show the whole catalog."""
        show(self._app.catalog.search())

    def search(self) -> None:
        """Search with any combination of filters."""
        print("Leave a filter blank to skip it.")
        print("Categories:", ", ".join(self._app.catalog.categories()))
        show(self._app.catalog.search(
            name=ask("Name contains"), category=ask("Category"),
            product_type=ask(f"Type ({'/'.join(ProductFactory.TYPES)})"),
            min_price=ask_optional_price("Minimum price"),
            max_price=ask_optional_price("Maximum price")))

    def details(self) -> None:
        """Show one product in full."""
        print(self._app.inventory.get_product(ask("Product ID")).get_details())

    def add_to_cart(self) -> None:
        """Put a product in the cart."""
        product = self._app.inventory.get_product(ask("Product ID"))
        self._app.auth.current_user.cart.add(product, ask_int("Quantity"))
        print("Added to cart.")

    def view_cart(self) -> None:
        """Show cart lines and total."""
        cart = self._app.auth.current_user.cart

        if not cart:
            print("Your cart is empty.")
            return

        for item in cart:
            print(f"[{item.product.product_id}] {item.quantity} x "
                  f"{item.product.name} = ${item.subtotal:.2f}")
        print(f"Total: ${cart.total():.2f}")

    def update_cart(self) -> None:
        """Change a quantity."""
        self._app.auth.current_user.cart.update(
            ask("Product ID"), ask_int("New quantity"))
        print("Cart updated.")

    def remove_from_cart(self) -> None:
        """Remove a line."""
        self._app.auth.current_user.cart.remove(ask("Product ID"))
        print("Removed.")

    def clear_cart(self) -> None:
        """Empty the cart."""
        self._app.auth.current_user.cart.clear()
        print("Cart cleared.")

    def checkout(self) -> None:
        """Pay for the cart."""
        self.view_cart()

        if not self._app.auth.current_user.cart:
            return

        order = self._app.orders.checkout(
            self._app.auth.current_user, self._ask_payment())
        self._app.save()
        print(order)

    def my_orders(self) -> None:
        """Show the customer's history."""
        orders = self._app.orders.orders_for(self._app.auth.current_user)
        print("\n".join(str(order) for order in orders) or "No orders yet.")

    def all_orders(self) -> None:
        """Show every order."""
        orders = self._app.orders.orders_as_admin(self._app.auth.current_user)
        print("\n".join(str(order) for order in orders) or "No orders yet.")

    def update_order_status(self) -> None:
        """Change the status of an order."""
        order = self._app.orders.update_status(
            self._app.auth.current_user, ask("Order ID"),
            ask("New status (pending/paid/shipped/delivered)"))
        self._app.save()
        print(f"Order {order.order_id} is now {order.status.value}.")

    def add_product(self) -> None:
        """Create a product, asking for its type-specific fields."""
        product_type = ask(f"Type ({'/'.join(ProductFactory.TYPES)})").lower()
        product_class = ProductFactory.get_class(product_type)
        data: Dict[str, Any] = {
            "type": product_type,
            "name": ask("Name"),
            "price": convert(ask("Price"), float),
            "description": ask("Description"),
            "stock_quantity": ask_int("Stock"),
            "category": ask("Category"),
        }

        for field, kind in product_class.EXTRA_FIELDS.items():
            data[field] = convert(ask(field.replace("_", " ").title()), kind)
        product = self._app.catalog.add_product(self._app.auth.current_user, data)
        self._app.save()
        print(f"Added {product}")

    def update_product(self) -> None:
        """Edit a product; blank answers keep the current value."""
        product = self._app.inventory.get_product(ask("Product ID"))
        fields = {"name": str, "price": float, "description": str,
                  "category": str, **product.EXTRA_FIELDS}
        changes: Dict[str, Any] = {}

        for field, kind in fields.items():
            text = ask(f"{field} [{getattr(product, field)}]")
            if text:
                changes[field] = convert(text, kind)
        self._app.catalog.update_product(
            self._app.auth.current_user, product.product_id, changes)
        self._app.save()
        print("Updated.")

    def remove_product(self) -> None:
        """Delete a product."""
        self._app.catalog.remove_product(self._app.auth.current_user,
                                         ask("Product ID"))
        self._app.save()
        print("Removed.")

    def restock(self) -> None:
        """Add units to a product."""
        self._app.inventory.restock(self._app.auth.current_user,
                                    ask("Product ID"), ask_int("Units to add"))
        self._app.save()
        print("Restocked.")

    def set_stock(self) -> None:
        """Overwrite a stock level."""
        self._app.inventory.set_stock(self._app.auth.current_user,ask("Product ID"), ask_int("New stock level"))
        self._app.save()
        print("Stock updated.")

    def export_catalog(self) -> None:
        """Export products to a file."""
        path = ask_path("catalog.json")
        self._app.catalog.export_catalog(self._app.auth.current_user, product_repository(path))
        print(f"Exported to {path}")

    def export_users(self) -> None:
        """Export users to a file."""
        path = ask_path("users.json")
        self._app.auth.export_users(self._app.auth.current_user,user_repository(path))
        print(f"Exported to {path}")

    def import_catalog(self) -> None:
        """Replace the catalog from a file."""
        self._app.catalog.import_catalog(
            self._app.auth.current_user, product_repository(ask_path("catalog.json")))
        self._app.save()
        print("Catalog imported.")

    def import_users(self) -> None:
        """Replace all users from a file."""
        self._app.auth.import_users(self._app.auth.current_user,user_repository(ask_path("users.json")))
        self._app.save()
        print("Users imported. Please log in again.")

    def _ask_payment(self) -> Payment:
        """Build the chosen payment strategy."""
        choice = ask("Pay with 1) credit card or 2) PayPal")

        if choice == "1":
            return CreditCardPayment(ask("Card number (16 digits)"),
                                     ask("Expiry (MM/YY)"), ask("CVV"))

        if choice == "2":
            return PayPalPayment(ask("PayPal email"), ask("PayPal password"))

        raise ValidationError("Choose 1 or 2.")


def main() -> None:
    """Load the data and start the menus."""
    if not DATA_DIR.exists():
        shutil.copytree(SAMPLE_DIR, DATA_DIR)

    app = EShopApp(DATA_DIR)
    app.load()

    CLI(app).run()
    print("Goodbye.")


if __name__ == "__main__":
    main()
