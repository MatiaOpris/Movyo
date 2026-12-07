"""MongoDB repository implementation for Movie entities using PyMongo."""

import re
from typing import Any, Dict, List, Optional, Tuple

from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError, PyMongoError

from src.domain.exceptions import DuplicateIdError, EntityNotFoundError, RepositoryError
from src.domain.movie import Movie
from src.repository.base import AbstractRepository

_ALLOWED_SORT_FIELDS = {"movie_id", "title", "genre"}


class MovieMongoRepository(AbstractRepository[Movie]):
    """PyMongo-backed repository for Movie entities.

    Internal MongoDB `_id` (ObjectId) fields are never exposed outside this class;
    `movie_id` is used as the public unique integer identifier.
    """

    def __init__(self, collection: Collection) -> None:
        self._collection = collection
        self._ensure_indexes()

    @classmethod
    def from_uri(
        cls,
        uri: str,
        db_name: str = "movyo",
        collection_name: str = "movies",
        server_selection_timeout_ms: int = 5000,
    ) -> Tuple["MovieMongoRepository", MongoClient]:
        """Create a MovieMongoRepository and return (repo, client) for lifecycle management."""
        client = MongoClient(uri, serverSelectionTimeoutMS=server_selection_timeout_ms)
        collection = client[db_name][collection_name]
        return cls(collection), client

    def _ensure_indexes(self) -> None:
        try:
            self._collection.create_index([("movie_id", ASCENDING)], unique=True)
            self._collection.create_index([("title", ASCENDING)])
            self._collection.create_index([("genre", ASCENDING)])
        except PyMongoError as exc:
            raise RepositoryError(f"Failed to initialize MongoDB indexes: {exc}") from exc

    @staticmethod
    def _doc_to_movie(doc: Dict[str, Any]) -> Movie:
        return Movie(
            movie_id=int(doc["movie_id"]),
            title=str(doc["title"]),
            description=str(doc["description"]),
            genre=str(doc["genre"]),
        )

    @staticmethod
    def _movie_to_doc(movie: Movie) -> Dict[str, Any]:
        return {
            "movie_id": int(movie.movie_id),
            "title": movie.title,
            "description": movie.description,
            "genre": movie.genre,
        }

    def add(self, entity: Movie) -> Movie:
        try:
            self._collection.insert_one(self._movie_to_doc(entity))
            return entity
        except DuplicateKeyError as exc:
            raise DuplicateIdError(f"Movie with id {entity.movie_id} already exists.") from exc
        except PyMongoError as exc:
            raise RepositoryError("Database error while adding movie.") from exc

    def remove(self, entity_id: int) -> Movie:
        try:
            deleted = self._collection.find_one_and_delete(
                {"movie_id": int(entity_id)},
                projection={"_id": 0},
            )
        except PyMongoError as exc:
            raise RepositoryError("Database error while removing movie.") from exc
        if deleted is None:
            raise EntityNotFoundError(f"Movie with id {entity_id} not found.")
        return self._doc_to_movie(deleted)

    def update(self, entity: Movie) -> Movie:
        try:
            updated = self._collection.find_one_and_update(
                {"movie_id": int(entity.movie_id)},
                {
                    "$set": {
                        "title": entity.title,
                        "description": entity.description,
                        "genre": entity.genre,
                    }
                },
                projection={"_id": 0},
                return_document=ReturnDocument.AFTER,
            )
        except PyMongoError as exc:
            raise RepositoryError("Database error while updating movie.") from exc
        if updated is None:
            raise EntityNotFoundError(f"Movie with id {entity.movie_id} not found.")
        return self._doc_to_movie(updated)

    def get_by_id(self, entity_id: int) -> Movie:
        try:
            doc = self._collection.find_one(
                {"movie_id": int(entity_id)},
                projection={"_id": 0},
            )
        except PyMongoError as exc:
            raise RepositoryError("Database error while fetching movie.") from exc
        if doc is None:
            raise EntityNotFoundError(f"Movie with id {entity_id} not found.")
        return self._doc_to_movie(doc)

    def get_all(self) -> List[Movie]:
        try:
            cursor = self._collection.find({}, projection={"_id": 0}).sort("movie_id", ASCENDING)
            return [self._doc_to_movie(doc) for doc in cursor]
        except PyMongoError as exc:
            raise RepositoryError("Database error while listing movies.") from exc

    @staticmethod
    def _build_search_filter(query: Optional[str], genre: Optional[str]) -> Dict[str, Any]:
        """Build a safe MongoDB filter from validated string parameters (prevents NoSQL injection)."""
        clauses: List[Dict[str, Any]] = []

        if query is not None:
            needle = str(query).strip()
            if needle:
                safe_regex = {"$regex": re.escape(needle), "$options": "i"}
                or_clauses: List[Dict[str, Any]] = [
                    {"title": safe_regex},
                    {"description": safe_regex},
                    {"genre": safe_regex},
                ]
                if needle.isdigit():
                    or_clauses.append({"movie_id": int(needle)})
                clauses.append({"$or": or_clauses})

        if genre is not None:
            clean_genre = str(genre).strip()
            if clean_genre:
                clauses.append({"genre": {"$regex": re.escape(clean_genre), "$options": "i"}})

        if not clauses:
            return {}
        if len(clauses) == 1:
            return clauses[0]
        return {"$and": clauses}

    def search(self, query: str | int) -> List[Movie]:
        needle = str(query).strip()
        if not needle:
            return []
        mongo_filter = self._build_search_filter(needle, None)
        try:
            cursor = self._collection.find(mongo_filter, projection={"_id": 0}).sort("movie_id", ASCENDING)
            return [self._doc_to_movie(doc) for doc in cursor]
        except PyMongoError as exc:
            raise RepositoryError("Database error while searching movies.") from exc

    def list_paginated(
        self,
        q: Optional[str] = None,
        genre: Optional[str] = None,
        sort_by: str = "movie_id",
        sort_order: str = "asc",
        page: int = 1,
        page_size: int = 12,
    ) -> Tuple[List[Movie], int, List[str]]:
        """Return (movies, total_count, available_genres) for the requested page."""
        safe_sort = sort_by if sort_by in _ALLOWED_SORT_FIELDS else "movie_id"
        direction = DESCENDING if str(sort_order).lower() == "desc" else ASCENDING
        mongo_filter = self._build_search_filter(q, genre)
        skip = max(0, (page - 1) * page_size)

        try:
            total = self._collection.count_documents(mongo_filter)
            cursor = (
                self._collection.find(mongo_filter, projection={"_id": 0})
                .sort([(safe_sort, direction), ("movie_id", ASCENDING)])
                .skip(skip)
                .limit(page_size)
            )
            items = [self._doc_to_movie(doc) for doc in cursor]
            raw_genres = self._collection.distinct("genre")
            genres = sorted(
                {
                    part.strip()
                    for g in raw_genres
                    for part in str(g).split(",")
                    if part.strip()
                }
            )
            return items, total, genres
        except PyMongoError as exc:
            raise RepositoryError("Database error while querying paginated movies.") from exc

    def next_id(self) -> int:
        try:
            doc = self._collection.find_one(
                {},
                projection={"_id": 0, "movie_id": 1},
                sort=[("movie_id", DESCENDING)],
            )
            return int(doc["movie_id"]) + 1 if doc else 1
        except PyMongoError as exc:
            raise RepositoryError("Database error while generating next movie_id.") from exc

    def clear(self) -> None:
        try:
            self._collection.delete_many({})
        except PyMongoError as exc:
            raise RepositoryError("Database error while clearing movies.") from exc
