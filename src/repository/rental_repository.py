"""Rental repository implementations across storage backends."""

from src.domain.rental import Rental
from src.repository.base import (
    BinaryFileRepository,
    MemoryRepository,
    TextFileRepository,
)


def _rental_id(rental: Rental) -> int:
    return rental.rental_id


def _rental_matches(rental: Rental, needle: str) -> bool:
    return (
        needle in str(rental.rental_id).lower()
        or needle in str(rental.movie_id).lower()
        or needle in str(rental.client_id).lower()
    )


def _serialize_rental_line(rental: Rental) -> str:
    returned = rental.returned_date.isoformat() if rental.returned_date else "NULL"
    return (
        f"{rental.rental_id};{rental.movie_id};{rental.client_id};"
        f"{rental.rented_date.isoformat()};{rental.due_date.isoformat()};{returned}"
    )


def _deserialize_rental_line(line: str) -> Rental:
    rental_id, movie_id, client_id, rented_date, due_date, returned_date = line.split(";", 5)
    return Rental(
        int(rental_id),
        int(movie_id),
        int(client_id),
        rented_date,
        due_date,
        returned_date,
    )


class RentalMemoryRepository(MemoryRepository[Rental]):
    def __init__(self) -> None:
        super().__init__(id_getter=_rental_id, matcher=_rental_matches, entity_name="Rental")


class RentalTextFileRepository(TextFileRepository[Rental]):
    def __init__(self, file_path: str) -> None:
        super().__init__(
            file_path=file_path,
            id_getter=_rental_id,
            matcher=_rental_matches,
            serializer=_serialize_rental_line,
            deserializer=_deserialize_rental_line,
            entity_name="Rental",
        )


class RentalBinaryFileRepository(BinaryFileRepository[Rental]):
    def __init__(self, file_path: str) -> None:
        super().__init__(
            file_path=file_path,
            id_getter=_rental_id,
            matcher=_rental_matches,
            entity_name="Rental",
        )
