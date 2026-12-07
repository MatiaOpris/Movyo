"""Client domain entity."""

from dataclasses import dataclass
from src.domain.exceptions import ValidationError


@dataclass
class Client:
    """Represents a movie rental client."""

    client_id: int
    name: str

    def __post_init__(self) -> None:
        if not isinstance(self.client_id, int) or isinstance(self.client_id, bool) or self.client_id <= 0:
            raise ValidationError("client_id must be a positive integer.")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValidationError("name must be a non-empty string.")
        self.name = self.name.strip()

    def to_dict(self) -> dict:
        """Serialize the client to a JSON-compatible dictionary."""
        return {
            "client_id": self.client_id,
            "name": self.name,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Client":
        """Deserialize a client from a dictionary."""
        return cls(
            client_id=int(data["client_id"]),
            name=data["name"],
        )

    def __str__(self) -> str:
        return f"Client(id={self.client_id}, name={self.name!r})"
