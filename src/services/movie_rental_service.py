"""Core business logic for the Movyo movie rental application."""

from collections import defaultdict
from datetime import date
from typing import List, Optional, Tuple

from src.domain.client import Client
from src.domain.exceptions import RentalRuleError
from src.domain.movie import Movie
from src.domain.rental import Rental, parse_date
from src.repository.base import AbstractRepository
from src.services.undo_redo_service import (
    CascadingOperation,
    FunctionCall,
    Operation,
    UndoRedoService,
)


class MovieRentalService:
    """Coordinates movies, clients, rentals, statistics, and cascading undo/redo."""

    def __init__(
        self,
        movie_repository: AbstractRepository[Movie],
        client_repository: AbstractRepository[Client],
        rental_repository: AbstractRepository[Rental],
        undo_redo_service: Optional[UndoRedoService] = None,
    ) -> None:
        self._movies = movie_repository
        self._clients = client_repository
        self._rentals = rental_repository
        self._undo_redo = undo_redo_service or UndoRedoService()

    # --- Client operations ---

    def add_client(self, client_id: int, name: str) -> Client:
        client = Client(client_id, name)
        self._clients.add(client)
        self._undo_redo.record(
            Operation(
                FunctionCall(self._clients.remove, client.client_id),
                FunctionCall(self._clients.add, client),
            )
        )
        return client

    def remove_client(self, client_id: int) -> Client:
        client = self._clients.get_by_id(client_id)
        cascade = CascadingOperation()

        related_rentals = [r for r in self._rentals.get_all() if r.client_id == client_id]
        for rental in related_rentals:
            self._rentals.remove(rental.rental_id)
            cascade.add(
                Operation(
                    FunctionCall(self._rentals.add, rental),
                    FunctionCall(self._rentals.remove, rental.rental_id),
                )
            )

        self._clients.remove(client_id)
        cascade.add(
            Operation(
                FunctionCall(self._clients.add, client),
                FunctionCall(self._clients.remove, client_id),
            )
        )
        self._undo_redo.record(cascade)
        return client

    def update_client(self, client_id: int, name: str) -> Client:
        old_client = self._clients.get_by_id(client_id)
        new_client = Client(client_id, name)
        self._clients.update(new_client)
        self._undo_redo.record(
            Operation(
                FunctionCall(self._clients.update, old_client),
                FunctionCall(self._clients.update, new_client),
            )
        )
        return new_client

    def get_client(self, client_id: int) -> Client:
        return self._clients.get_by_id(client_id)

    def get_clients(self) -> List[Client]:
        return self._clients.get_all()

    def search_clients(self, query: str | int) -> List[Client]:
        return self._clients.search(query)

    # --- Movie operations ---

    def add_movie(self, movie_id: int, title: str, description: str, genre: str) -> Movie:
        movie = Movie(movie_id, title, description, genre)
        self._movies.add(movie)
        self._undo_redo.record(
            Operation(
                FunctionCall(self._movies.remove, movie.movie_id),
                FunctionCall(self._movies.add, movie),
            )
        )
        return movie

    def remove_movie(self, movie_id: int) -> Movie:
        movie = self._movies.get_by_id(movie_id)
        cascade = CascadingOperation()

        related_rentals = [r for r in self._rentals.get_all() if r.movie_id == movie_id]
        for rental in related_rentals:
            self._rentals.remove(rental.rental_id)
            cascade.add(
                Operation(
                    FunctionCall(self._rentals.add, rental),
                    FunctionCall(self._rentals.remove, rental.rental_id),
                )
            )

        self._movies.remove(movie_id)
        cascade.add(
            Operation(
                FunctionCall(self._movies.add, movie),
                FunctionCall(self._movies.remove, movie_id),
            )
        )
        self._undo_redo.record(cascade)
        return movie

    def update_movie(self, movie_id: int, title: str, description: str, genre: str) -> Movie:
        old_movie = self._movies.get_by_id(movie_id)
        new_movie = Movie(movie_id, title, description, genre)
        self._movies.update(new_movie)
        self._undo_redo.record(
            Operation(
                FunctionCall(self._movies.update, old_movie),
                FunctionCall(self._movies.update, new_movie),
            )
        )
        return new_movie

    def get_movie(self, movie_id: int) -> Movie:
        return self._movies.get_by_id(movie_id)

    def get_movies(self) -> List[Movie]:
        return self._movies.get_all()

    def search_movies(self, query: str | int) -> List[Movie]:
        return self._movies.search(query)

    def get_next_movie_id(self) -> int:
        """Return the next available sequential movie_id."""
        if hasattr(self._movies, "next_id"):
            return int(self._movies.next_id())
        movies = self._movies.get_all()
        return max((m.movie_id for m in movies), default=0) + 1

    def list_movies_paginated(
        self,
        q: Optional[str] = None,
        genre: Optional[str] = None,
        sort_by: str = "movie_id",
        sort_order: str = "asc",
        page: int = 1,
        page_size: int = 12,
    ) -> Tuple[List[Movie], int, List[str]]:
        """Return paginated, filtered, and sorted movies along with total count and genres."""
        if hasattr(self._movies, "list_paginated"):
            return self._movies.list_paginated(
                q=q,
                genre=genre,
                sort_by=sort_by,
                sort_order=sort_order,
                page=page,
                page_size=page_size,
            )

        items = self._movies.search(q) if (q and q.strip()) else self._movies.get_all()
        if genre and genre.strip():
            genre_needle = genre.strip().lower()
            items = [m for m in items if genre_needle in m.genre.lower()]

        allowed_sort = {"movie_id", "title", "genre"}
        key_field = sort_by if sort_by in allowed_sort else "movie_id"
        reverse = str(sort_order).lower() == "desc"

        if key_field == "movie_id":
            items = sorted(items, key=lambda m: m.movie_id, reverse=reverse)
        else:
            items = sorted(items, key=lambda m: getattr(m, key_field).lower(), reverse=reverse)

        total = len(items)
        start = max(0, (page - 1) * page_size)
        paged = items[start : start + page_size]
        genres = sorted(
            {
                part.strip()
                for m in self._movies.get_all()
                for part in m.genre.split(",")
                if part.strip()
            }
        )
        return paged, total, genres

    # --- Rental operations ---

    def rent_movie(
        self,
        rental_id: int,
        movie_id: int,
        client_id: int,
        rented_date: date | str,
        due_date: date | str,
        returned_date: Optional[date | str] = None,
        reference_date: Optional[date] = None,
    ) -> Rental:
        self._movies.get_by_id(movie_id)
        self._clients.get_by_id(client_id)

        check_date = reference_date or date.today()
        for existing in self._rentals.get_all():
            if existing.client_id == client_id and existing.is_late(check_date):
                raise RentalRuleError(
                    f"Client {client_id} has overdue rental {existing.rental_id} and cannot rent new movies."
                )
            if existing.movie_id == movie_id and not existing.is_returned and returned_date is None:
                raise RentalRuleError(
                    f"Movie {movie_id} is currently rented out (rental {existing.rental_id})."
                )

        rental = Rental(rental_id, movie_id, client_id, rented_date, due_date, returned_date)
        self._rentals.add(rental)
        self._undo_redo.record(
            Operation(
                FunctionCall(self._rentals.remove, rental.rental_id),
                FunctionCall(self._rentals.add, rental),
            )
        )
        return rental

    def return_movie(self, rental_id: int, returned_date: date | str) -> Rental:
        old_rental = self._rentals.get_by_id(rental_id)
        if old_rental.is_returned:
            raise RentalRuleError(f"Rental {rental_id} has already been returned.")

        parsed_return = parse_date(returned_date)
        if parsed_return is None:
            raise RentalRuleError("A valid returned_date is required to return a movie.")

        updated_rental = Rental(
            rental_id=old_rental.rental_id,
            movie_id=old_rental.movie_id,
            client_id=old_rental.client_id,
            rented_date=old_rental.rented_date,
            due_date=old_rental.due_date,
            returned_date=parsed_return,
        )
        self._rentals.update(updated_rental)
        self._undo_redo.record(
            Operation(
                FunctionCall(self._rentals.update, old_rental),
                FunctionCall(self._rentals.update, updated_rental),
            )
        )
        return updated_rental

    def get_rental(self, rental_id: int) -> Rental:
        return self._rentals.get_by_id(rental_id)

    def get_rentals(self) -> List[Rental]:
        return self._rentals.get_all()

    # --- Statistics (from a9 specification) ---

    def get_most_rented_movies(
        self, reference_date: Optional[date] = None
    ) -> List[Tuple[Movie, int]]:
        """Return movies sorted descending by total number of days rented."""
        days_by_movie: dict[int, int] = defaultdict(int)
        for rental in self._rentals.get_all():
            days_by_movie[rental.movie_id] += rental.rental_days(reference_date)

        movies_by_id = {m.movie_id: m for m in self._movies.get_all()}
        results = [
            (movies_by_id[mid], days_by_movie.get(mid, 0))
            for mid in movies_by_id
        ]
        results.sort(key=lambda item: (-item[1], item[0].movie_id))
        return results

    def get_most_active_clients(
        self, reference_date: Optional[date] = None
    ) -> List[Tuple[Client, int]]:
        """Return clients sorted descending by total movie rental days."""
        days_by_client: dict[int, int] = defaultdict(int)
        for rental in self._rentals.get_all():
            days_by_client[rental.client_id] += rental.rental_days(reference_date)

        clients_by_id = {c.client_id: c for c in self._clients.get_all()}
        results = [
            (clients_by_id[cid], days_by_client.get(cid, 0))
            for cid in clients_by_id
        ]
        results.sort(key=lambda item: (-item[1], item[0].client_id))
        return results

    def get_late_rentals(
        self, reference_date: Optional[date] = None
    ) -> List[Tuple[Rental, int]]:
        """Return unreturned overdue rentals sorted descending by delay days."""
        late: List[Tuple[Rental, int]] = []
        for rental in self._rentals.get_all():
            delay = rental.delay_days(reference_date)
            if delay > 0:
                late.append((rental, delay))
        late.sort(key=lambda item: (-item[1], item[0].rental_id))
        return late

    # --- Undo / Redo ---

    def undo(self) -> None:
        self._undo_redo.undo()

    def redo(self) -> None:
        self._undo_redo.redo()

    def can_undo(self) -> bool:
        return self._undo_redo.can_undo()

    def can_redo(self) -> bool:
        return self._undo_redo.can_redo()
