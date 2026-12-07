"""Repository layer exports for Movyo."""

from src.repository.base import (
    AbstractRepository,
    BinaryFileRepository,
    MemoryRepository,
    TextFileRepository,
)
from src.repository.client_repository import (
    ClientBinaryFileRepository,
    ClientMemoryRepository,
    ClientTextFileRepository,
)
from src.repository.movie_repository import (
    MovieBinaryFileRepository,
    MovieMemoryRepository,
    MovieTextFileRepository,
)
from src.repository.mongo_repository import MovieMongoRepository
from src.repository.rental_repository import (
    RentalBinaryFileRepository,
    RentalMemoryRepository,
    RentalTextFileRepository,
)

__all__ = [
    "AbstractRepository",
    "MemoryRepository",
    "TextFileRepository",
    "BinaryFileRepository",
    "MovieMemoryRepository",
    "MovieTextFileRepository",
    "MovieBinaryFileRepository",
    "MovieMongoRepository",
    "ClientMemoryRepository",
    "ClientTextFileRepository",
    "ClientBinaryFileRepository",
    "RentalMemoryRepository",
    "RentalTextFileRepository",
    "RentalBinaryFileRepository",
]
