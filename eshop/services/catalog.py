"""Product management and search."""
from bisect import bisect_left, bisect_right, insort
from typing import Any, Dict, List, Optional, Set, Tuple

from eshop.models.factory import ProductFactory
from eshop.models.product import Product
from eshop.models.user import User
from eshop.models.utils import generate_id
from eshop.services.auth import require_admin
from eshop.services.inventory import InventoryService
from eshop.storage import Repository


class CatalogService:
    """Manages the catalog and the indexes used for searching."""

    def __init__(self, inventory: InventoryService) -> None:
        """Index the products already in the inventory."""
        self._inventory = inventory
        self.rebuild_indexes()

    def rebuild_indexes(self) -> None:
        """Build every index from scratch."""
        self._by_category: Dict[str, Set[str]] = {}
        self._by_type: Dict[str, Set[str]] = {}
        self._by_price: List[Tuple[float, str]] = []

        for product in self._inventory.all_products():
            self._index(product)

    def add_product(self, admin: User, data: Dict[str, Any]) -> Product:
        """Create a new product."""
        require_admin(admin)

        record = {"product_id": generate_id("P")}
        record.update(data)

        product = ProductFactory.create(record)
        self._inventory.add_product(product)
        self._index(product)

        return product

    def update_product(self, admin: User, product_id: str, changes: Dict[str, Any]) -> Product:
        """Edit some fields of a product."""
        require_admin(admin)
        product = self._inventory.get_product(product_id)

        # Building a copy first validates all changes before any are applied.
        record = product.to_dict()
        record.update(changes)
        updated = ProductFactory.create(record)

        self._unindex(product)
        for field in changes:
            setattr(product, field, getattr(updated, field))
        self._index(product)

        return product

    def remove_product(self, admin: User, product_id: str) -> None:
        """Delete a product."""
        require_admin(admin)

        self._unindex(self._inventory.get_product(product_id))
        self._inventory.remove_product(product_id)

    def search(self, name: str = "", category: str = "", product_type: str = "",
               min_price: Optional[float] = None,
               max_price: Optional[float] = None) -> List[Product]:
        """Find products matching all given filters, cheapest first."""
        start, end = 0, len(self._by_price)

        # The price list is sorted, so binary search narrows the range.
        if min_price is not None:
            start = bisect_left(self._by_price, (min_price, ""))
        if max_price is not None:
            end = bisect_right(self._by_price, (max_price, "￿"))

        matches = [product_id for _, product_id in self._by_price[start:end]]

        if category:
            allowed = self._by_category.get(category.lower(), set())
            matches = [pid for pid in matches if pid in allowed]

        if product_type:
            allowed = self._by_type.get(product_type.lower(), set())
            matches = [pid for pid in matches if pid in allowed]

        results = []

        for product_id in matches:
            product = self._inventory.get_product(product_id)

            if name.lower() in product.name.lower():
                results.append(product)

        return results

    def categories(self) -> List[str]:
        """Categories that currently contain products."""
        return sorted(name for name, ids in self._by_category.items() if ids)

    def export_catalog(self, admin: User, repository: Repository[Product]) -> None:
        """Save the catalog elsewhere."""
        require_admin(admin)
        repository.save(self._inventory.all_products())

    def import_catalog(self, admin: User, repository: Repository[Product]) -> None:
        """Replace the catalog from another source."""
        require_admin(admin)

        self._inventory.replace_all(repository.load())
        self.rebuild_indexes()

    def _index(self, product: Product) -> None:
        """Add a product to the indexes."""
        self._by_category.setdefault(product.category, set()).add(product.product_id)
        self._by_type.setdefault(product.TYPE, set()).add(product.product_id)
        insort(self._by_price, (product.price, product.product_id))

    def _unindex(self, product: Product) -> None:
        """Take a product out of the indexes."""
        self._by_category[product.category].discard(product.product_id)
        self._by_type[product.TYPE].discard(product.product_id)
        self._by_price.remove((product.price, product.product_id))
