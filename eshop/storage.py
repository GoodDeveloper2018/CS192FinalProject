"""Repository interface and its JSON file implementation."""
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Callable, Dict, Generic, List, Sequence, TypeVar

from eshop.exceptions import StorageError, ValidationError
from eshop.models.utils import Serializable

T = TypeVar("T", bound=Serializable)


class Repository(ABC, Generic[T]):
    """Somewhere a collection of objects can be kept."""

    @abstractmethod
    def load(self) -> List[T]:
        """Read all objects."""

    @abstractmethod
    def save(self, items: List[T]) -> None:
        """Overwrite the stored objects."""


class JsonRepository(Repository[T]):
    """Keeps objects as a list in a single JSON file."""

    def __init__(self, path: Path, from_dict: Callable[[Dict[str, Any]], T],
                 unique_fields: Sequence[str]) -> None:
        """Set the file, the object builder and the fields that must be unique."""
        self._path = path
        self._from_dict = from_dict
        self._unique_fields = unique_fields

    def load(self) -> List[T]:
        """Read the file and rebuild the objects."""
        try:
            with self._path.open(encoding="utf-8") as file:
                return self._build(json.load(file))

        except (OSError, ValueError, KeyError, TypeError, ValidationError) as error:
            raise StorageError(f"Could not load {self._path.name}: {error}")

    def save(self, items: List[T]) -> None:
        """Validate the records, then write them out."""
        records = [item.to_dict() for item in items]
        self._build(records)

        self._path.parent.mkdir(parents=True, exist_ok=True)

        with self._path.open("w", encoding="utf-8") as file:
            json.dump(records, file, indent=2)

    def _build(self, records: List[Dict[str, Any]]) -> List[T]:
        """Check uniqueness and turn records into objects."""
        for field in self._unique_fields:
            values = {record[field] for record in records}

            if len(values) < len(records):
                raise ValidationError(f"Duplicate {field} found.")

        return [self._from_dict(record) for record in records]
