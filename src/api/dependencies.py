"""Dependency injection and database lifecycle management for FastAPI."""

import logging
import os
from typing import Optional
from pymongo import MongoClient

from src.config import seed_movies_if_empty
from src.domain.exceptions import RepositoryError
from src.repository import (
    ClientMemoryRepository,
    MovieMemoryRepository,
    MovieMongoRepository,
    RentalMemoryRepository,
)
from src.services import MovieRentalService, UndoRedoService

logger = logging.getLogger("movyo.api")


class AppContainer:
    """Holds the active service and optional MongoClient for clean shutdown."""

    def __init__(self) -> None:
        self.service: Optional[MovieRentalService] = None
        self.mongo_client: Optional[MongoClient] = None
        self.backend_name: str = "inmemory"

    def initialize(self, movie_service: Optional[MovieRentalService] = None) -> MovieRentalService:
        if movie_service is not None:
            self.service = movie_service
            self.backend_name = "injected"
            return self.service

        mongodb_uri = os.getenv("MONGODB_URI", "").strip()
        mongodb_db = os.getenv("MONGODB_DB_NAME", "movyo").strip() or "movyo"
        allow_fallback = os.getenv("MOVYO_ALLOW_MEMORY_FALLBACK", "true").lower() == "true"
        undo_redo = UndoRedoService()

        if mongodb_uri:
            try:
                movie_repo, client = MovieMongoRepository.from_uri(
                    uri=mongodb_uri,
                    db_name=mongodb_db,
                )
                self.mongo_client = client
                self.backend_name = "mongodb"
            except RepositoryError as exc:
                if not allow_fallback:
                    raise
                logger.warning(
                    "Could not connect to MongoDB (%s). Falling back to in-memory repository.",
                    exc,
                )
                movie_repo = MovieMemoryRepository()
                self.backend_name = "inmemory"
        else:
            movie_repo = MovieMemoryRepository()
            self.backend_name = "inmemory"

        self.service = MovieRentalService(
            movie_repository=movie_repo,
            client_repository=ClientMemoryRepository(),
            rental_repository=RentalMemoryRepository(),
            undo_redo_service=undo_redo,
        )
        if os.getenv("SEED_SAMPLE_MOVIES", "true").lower() == "true":
            seed_movies_if_empty(self.service, undo_redo)
        return self.service

    def shutdown(self) -> None:
        if self.mongo_client is not None:
            self.mongo_client.close()
            self.mongo_client = None


container = AppContainer()


def get_movie_service() -> MovieRentalService:
    """FastAPI dependency returning the active MovieRentalService."""
    if container.service is None:
        return container.initialize()
    return container.service
