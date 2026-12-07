"""Generic repository abstractions and file/memory implementations."""

from abc import ABC, abstractmethod
import os
import pickle
from typing import Callable, Generic, List, TypeVar

from src.domain.exceptions import DuplicateIdError, EntityNotFoundError, RepositoryError

T = TypeVar("T")


class AbstractRepository(ABC, Generic[T]):
    """Abstract repository interface for domain entities."""

    @abstractmethod
    def add(self, entity: T) -> T:
        """Persist a new entity; raises DuplicateIdError if its ID already exists."""

    @abstractmethod
    def remove(self, entity_id: int) -> T:
        """Delete and return the entity with entity_id; raises EntityNotFoundError if missing."""

    @abstractmethod
    def update(self, entity: T) -> T:
        """Replace an existing entity with the same ID; raises EntityNotFoundError if missing."""

    @abstractmethod
    def get_by_id(self, entity_id: int) -> T:
        """Return the entity with entity_id; raises EntityNotFoundError if missing."""

    @abstractmethod
    def get_all(self) -> List[T]:
        """Return all stored entities."""

    @abstractmethod
    def search(self, query: str | int) -> List[T]:
        """Return all entities matching query (case-insensitive partial match)."""

    @abstractmethod
    def clear(self) -> None:
        """Remove all entities from the repository."""


class MemoryRepository(AbstractRepository[T], Generic[T]):
    """In-memory repository storing entities keyed by integer ID."""

    def __init__(
        self,
        id_getter: Callable[[T], int],
        matcher: Callable[[T, str], bool],
        entity_name: str = "Entity",
    ) -> None:
        self._id_getter = id_getter
        self._matcher = matcher
        self._entity_name = entity_name
        self._items: dict[int, T] = {}

    def add(self, entity: T) -> T:
        entity_id = self._id_getter(entity)
        if entity_id in self._items:
            raise DuplicateIdError(f"{self._entity_name} with id {entity_id} already exists.")
        self._items[entity_id] = entity
        return entity

    def remove(self, entity_id: int) -> T:
        if entity_id not in self._items:
            raise EntityNotFoundError(f"{self._entity_name} with id {entity_id} not found.")
        return self._items.pop(entity_id)

    def update(self, entity: T) -> T:
        entity_id = self._id_getter(entity)
        if entity_id not in self._items:
            raise EntityNotFoundError(f"{self._entity_name} with id {entity_id} not found.")
        self._items[entity_id] = entity
        return entity

    def get_by_id(self, entity_id: int) -> T:
        if entity_id not in self._items:
            raise EntityNotFoundError(f"{self._entity_name} with id {entity_id} not found.")
        return self._items[entity_id]

    def get_all(self) -> List[T]:
        return list(self._items.values())

    def search(self, query: str | int) -> List[T]:
        needle = str(query).strip().lower()
        if not needle:
            return []
        return [item for item in self._items.values() if self._matcher(item, needle)]

    def clear(self) -> None:
        self._items.clear()


class _FileBackedRepository(MemoryRepository[T], Generic[T]):
    """Base class for repositories that persist in-memory state to a file on every mutation."""

    def __init__(
        self,
        file_path: str,
        id_getter: Callable[[T], int],
        matcher: Callable[[T, str], bool],
        entity_name: str = "Entity",
    ) -> None:
        super().__init__(id_getter=id_getter, matcher=matcher, entity_name=entity_name)
        self._file_path = file_path
        self._load()

    def _ensure_parent_dir(self) -> None:
        parent = os.path.dirname(self._file_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    @abstractmethod
    def _load(self) -> None:
        """Load entities from disk into self._items."""

    @abstractmethod
    def _save(self) -> None:
        """Persist self._items to disk."""

    def add(self, entity: T) -> T:
        result = super().add(entity)
        self._save()
        return result

    def remove(self, entity_id: int) -> T:
        result = super().remove(entity_id)
        self._save()
        return result

    def update(self, entity: T) -> T:
        result = super().update(entity)
        self._save()
        return result

    def clear(self) -> None:
        super().clear()
        self._save()


class TextFileRepository(_FileBackedRepository[T], Generic[T]):
    """Semicolon-delimited plain-text file repository."""

    def __init__(
        self,
        file_path: str,
        id_getter: Callable[[T], int],
        matcher: Callable[[T, str], bool],
        serializer: Callable[[T], str],
        deserializer: Callable[[str], T],
        entity_name: str = "Entity",
    ) -> None:
        self._serializer = serializer
        self._deserializer = deserializer
        super().__init__(
            file_path=file_path,
            id_getter=id_getter,
            matcher=matcher,
            entity_name=entity_name,
        )

    def _load(self) -> None:
        if not os.path.exists(self._file_path):
            return
        try:
            with open(self._file_path, "r", encoding="utf-8") as fh:
                for line in fh:
                    stripped = line.strip()
                    if stripped:
                        entity = self._deserializer(stripped)
                        self._items[self._id_getter(entity)] = entity
        except OSError as exc:
            raise RepositoryError(f"Failed to read text repository {self._file_path}: {exc}") from exc

    def _save(self) -> None:
        self._ensure_parent_dir()
        try:
            with open(self._file_path, "w", encoding="utf-8") as fh:
                for entity in self._items.values():
                    fh.write(self._serializer(entity) + "\n")
        except OSError as exc:
            raise RepositoryError(f"Failed to write text repository {self._file_path}: {exc}") from exc


class BinaryFileRepository(_FileBackedRepository[T], Generic[T]):
    """Pickle-serialized binary file repository."""

    def _load(self) -> None:
        if not os.path.exists(self._file_path) or os.path.getsize(self._file_path) == 0:
            return
        try:
            with open(self._file_path, "rb") as fh:
                loaded = pickle.load(fh)
            for entity in loaded:
                self._items[self._id_getter(entity)] = entity
        except (OSError, pickle.UnpicklingError, EOFError) as exc:
            raise RepositoryError(f"Failed to read binary repository {self._file_path}: {exc}") from exc

    def _save(self) -> None:
        self._ensure_parent_dir()
        try:
            with open(self._file_path, "wb") as fh:
                pickle.dump(list(self._items.values()), fh)
        except OSError as exc:
            raise RepositoryError(f"Failed to write binary repository {self._file_path}: {exc}") from exc
