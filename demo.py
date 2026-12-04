"""Walkthrough of the main shop features."""
import shutil
from typing import Callable

from eshop.app import (PROJECT_DIR, SAMPLE_DIR, EShopApp, product_repository,user_repository)
from eshop.exceptions import EShopError
from eshop.models.payment import CreditCardPayment, PayPalPayment

OUTPUT_DIR = PROJECT_DIR / "output"
DATA_DIR = OUTPUT_DIR / "demo_data"


def heading(title: str) -> None:
    """Print a section title."""
    print(f"\n--- {title} ---")


def expect_error(label: str, action: Callable[[], object]) -> None:
    """Run an action that should fail and print why."""
    try:
        action()
    except EShopError as error:
        print(f"{label}: {error}")


def main() -> None:
    """Run the example workflow, error cases, then save and reload."""
    # Work on a fresh copy so the sample files are never modified.
    shutil.rmtree(DATA_DIR, ignore_errors=True)
    shutil.copytree(SAMPLE_DIR, DATA_DIR)

    app = EShopApp(DATA_DIR)
    app.load()

    heading("Admin logs in and adds products")
    admin = app.auth.login("admin", "admin123")
    tablet = app.catalog.add_product(admin, {
        "type": "electronics", "name": "Drawing Tablet", "price": 199.99,
        "description": "10-inch pen tablet", "stock_quantity": 5,
        "category": "computers", "brand": "Inkwell", "warranty_years": 2})
    scarf = app.catalog.add_product(admin, {
        "type": "clothing", "name": "Wool Scarf", "price": 24.50,
        "description": "Warm winter scarf", "stock_quantity": 10,
        "category": "accessories", "size": "One Size", "material": "Wool"})

    print(tablet.get_details())
    print(scarf.get_details())
    app.auth.logout()

    heading("Customer registers, logs in and searches")
    app.auth.register("jordan", "jordan@example.com", "secret123")
    customer = app.auth.login("jordan", "secret123")
    print("Name contains 'tablet':")
    for product in app.catalog.search(name="tablet"):
        print(" ", product)
    print("Books under $20:")
    for product in app.catalog.search(product_type="book", max_price=20):
        print(" ", product)
    print("Category 'accessories':")
    for product in app.catalog.search(category="accessories"):
        print(" ", product)

    heading("Cart and checkout by credit card")
    customer.cart.add(tablet, 1)
    customer.cart.add(scarf, 1)
    customer.cart.update(scarf.product_id, 3)
    print(f"Cart total: ${customer.cart.total():.2f}")
    card = CreditCardPayment("4111111111111111", "12/30", "123")
    order = app.orders.checkout(customer, card)
    print(order)
    print(f"Stock now: tablet={tablet.stock_quantity}, scarf={scarf.stock_quantity}")

    heading("Checkout by PayPal")
    customer.cart.add(scarf, 1)
    print(app.orders.checkout(
        customer, PayPalPayment("jordan@example.com", "paypalpass")))

    heading("Error cases")
    expect_error("Duplicate username", lambda: app.auth.register(
        "jordan", "other@example.com", "secret123"))
    expect_error("Bad login", lambda: app.auth.login("jordan", "wrongpass"))
    expect_error("Out of stock", lambda: customer.cart.add(tablet, 100))
    customer.cart.add(tablet, 1)
    expect_error("Declined payment", lambda: app.orders.checkout(
        customer, CreditCardPayment("4111111111110000", "12/30", "123")))
    print(f"After decline: stock={tablet.stock_quantity}, "
          f"cart lines={len(customer.cart)}")
    expect_error("Customer doing admin work",
                 lambda: app.catalog.remove_product(customer, tablet.product_id))

    heading("Admin updates the order status")
    admin = app.auth.login("admin", "admin123")
    app.orders.update_status(admin, order.order_id, "shipped")
    print(f"Order {order.order_id} is now {order.status.value}.")

    heading("Save, export and reload")
    app.save()
    app.catalog.export_catalog(admin, product_repository(OUTPUT_DIR / "catalog.json"))
    app.auth.export_users(admin, user_repository(OUTPUT_DIR / "users.json"))

    reloaded = EShopApp(DATA_DIR)
    reloaded.load()
    returning = reloaded.auth.login("jordan", "secret123")
    print(f"Reloaded {len(reloaded.inventory.all_products())} products and "
          f"{len(reloaded.orders.orders_for(returning))} orders for jordan.")
    print(f"Tablet stock after reload: "
          f"{reloaded.inventory.get_product(tablet.product_id).stock_quantity}")


if __name__ == "__main__":
    main()
