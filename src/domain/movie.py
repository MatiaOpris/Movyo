"""Movie domain entity."""

from dataclasses import dataclass
from src.domain.exceptions import ValidationError


@dataclass
class Movie:
    """Represents a movie in the rental catalog."""

    movie_id: int
    title: str
    description: str
    genre: str

    def __post_init__(self) -> None:
        if not isinstance(self.movie_id, int) or isinstance(self.movie_id, bool) or self.movie_id <= 0:
            raise ValidationError("movie_id must be a positive integer.")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValidationError("title must be a non-empty string.")
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValidationError("description must be a non-empty string.")
        if not isinstance(self.genre, str) or not self.genre.strip():
            raise ValidationError("genre must be a non-empty string.")
        self.title = self.title.strip()
        self.description = self.description.strip()
        self.genre = self.genre.strip()

    def to_dict(self) -> dict:
        """Serialize the movie to a JSON-compatible dictionary."""
        return {
            "movie_id": self.movie_id,
            "title": self.title,
            "description": self.description,
            "genre": self.genre,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Movie":
        """Deserialize a movie from a dictionary."""
        return cls(
            movie_id=int(data["movie_id"]),
            title=data["title"],
            description=data["description"],
            genre=data["genre"],
        )

    def __str__(self) -> str:
        return (
            f"Movie(id={self.movie_id}, title={self.title!r}, "
            f"genre={self.genre!r}, description={self.description!r})"
        )
