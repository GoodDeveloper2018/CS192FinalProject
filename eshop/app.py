"""Connects the services to their data files."""
from pathlib import Path

from eshop.models.factory import ProductFactory, create_user
from eshop.models.order import Order
from eshop.models.product import Product
from eshop.models.user import User
from eshop.services.auth import AuthenticationService
from eshop.services.catalog import CatalogService
from eshop.services.inventory import InventoryService
from eshop.services.order import OrderService
from eshop.storage import JsonRepository

PROJECT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_DIR = PROJECT_DIR / "sample_data"


def user_repository(path: Path) -> JsonRepository[User]:
    """Storage for a users file."""
    return JsonRepository(path, create_user, ("user_id", "username"))


def product_repository(path: Path) -> JsonRepository[Product]:
    """Storage for a products file."""
    return JsonRepository(path, ProductFactory.create, ("product_id",))


def copy_sample_data(target: Path) -> None:
    """Write a copy of each sample file into the target folder."""
    target.mkdir(parents=True, exist_ok=True)

    for source in SAMPLE_DIR.glob("*.json"):
        text = source.read_text(encoding="utf-8")
        (target / source.name).write_text(text, encoding="utf-8")


class EShopApp:
    """Top-level object that owns the services."""

    def __init__(self, data_dir: Path) -> None:
        """Create the services and repositories."""
        self.auth = AuthenticationService()
        self.inventory = InventoryService()
        self.catalog = CatalogService(self.inventory)
        self.orders = OrderService(self.inventory)

        self._users_repo = user_repository(data_dir / "users.json")
        self._products_repo = product_repository(data_dir / "products.json")
        self._orders_repo = JsonRepository(data_dir / "orders.json", Order.from_dict, ("order_id",))

    def load(self) -> None:
        """Read all data files."""
        # Read everything first so a bad file leaves the current data alone.
        users = self._users_repo.load()
        products = self._products_repo.load()
        orders = self._orders_repo.load()

        self.auth.replace_users(users)
        self.inventory.replace_all(products)
        self.catalog.rebuild_indexes()
        self.orders.history = orders

    def save(self) -> None:
        """Write all data files."""
        self._users_repo.save(self.auth.all_users())
        self._products_repo.save(self.inventory.all_products())
        self._orders_repo.save(self.orders.history)
