"""Rental domain entity."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional
from src.domain.exceptions import ValidationError


def parse_date(value: date | datetime | str | None) -> Optional[date]:
    """Parse a date from a date, datetime, ISO string ('YYYY-MM-DD'), or None/'NULL'."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned or cleaned.upper() in {"NULL", "NONE"}:
            return None
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(cleaned, fmt).date()
            except ValueError:
                continue
    raise ValidationError(f"Invalid date value: {value!r}. Expected YYYY-MM-DD.")


@dataclass
class Rental:
    """Represents a movie rental transaction."""

    rental_id: int
    movie_id: int
    client_id: int
    rented_date: date | str
    due_date: date | str
    returned_date: Optional[date | str] = None

    def __post_init__(self) -> None:
        for field_name, val in (
            ("rental_id", self.rental_id),
            ("movie_id", self.movie_id),
            ("client_id", self.client_id),
        ):
            if not isinstance(val, int) or isinstance(val, bool) or val <= 0:
                raise ValidationError(f"{field_name} must be a positive integer.")

        self.rented_date = parse_date(self.rented_date)
        self.due_date = parse_date(self.due_date)
        self.returned_date = parse_date(self.returned_date)

        if self.rented_date is None:
            raise ValidationError("rented_date is required.")
        if self.due_date is None:
            raise ValidationError("due_date is required.")
        if self.due_date < self.rented_date:
            raise ValidationError("due_date cannot be earlier than rented_date.")
        if self.returned_date is not None and self.returned_date < self.rented_date:
            raise ValidationError("returned_date cannot be earlier than rented_date.")

    @property
    def is_returned(self) -> bool:
        return self.returned_date is not None

    def rental_days(self, reference_date: Optional[date] = None) -> int:
        """Total days the movie has been rented (up to returned_date or reference_date)."""
        end_date = self.returned_date or reference_date or date.today()
        return max(1, (end_date - self.rented_date).days)

    def delay_days(self, reference_date: Optional[date] = None) -> int:
        """Number of days past due_date for an unreturned rental (0 if not late)."""
        if self.is_returned:
            return 0
        today = reference_date or date.today()
        return max(0, (today - self.due_date).days)

    def is_late(self, reference_date: Optional[date] = None) -> bool:
        """Return True if the rental is unreturned and past its due_date."""
        return self.delay_days(reference_date) > 0

    def to_dict(self) -> dict:
        """Serialize the rental to a JSON-compatible dictionary."""
        return {
            "rental_id": self.rental_id,
            "movie_id": self.movie_id,
            "client_id": self.client_id,
            "rented_date": self.rented_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "returned_date": self.returned_date.isoformat() if self.returned_date else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Rental":
        """Deserialize a rental from a dictionary."""
        return cls(
            rental_id=int(data["rental_id"]),
            movie_id=int(data["movie_id"]),
            client_id=int(data["client_id"]),
            rented_date=data["rented_date"],
            due_date=data["due_date"],
            returned_date=data.get("returned_date"),
        )

    def __str__(self) -> str:
        returned = self.returned_date.isoformat() if self.returned_date else "Not returned"
        return (
            f"Rental(id={self.rental_id}, movie_id={self.movie_id}, client_id={self.client_id}, "
            f"rented={self.rented_date.isoformat()}, due={self.due_date.isoformat()}, returned={returned})"
        )
