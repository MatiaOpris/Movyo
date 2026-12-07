"""Movie repository implementations across storage backends."""

from src.domain.movie import Movie
from src.repository.base import (
    BinaryFileRepository,
    MemoryRepository,
    TextFileRepository,
)


def _movie_id(movie: Movie) -> int:
    return movie.movie_id


def _movie_matches(movie: Movie, needle: str) -> bool:
    return (
        needle in str(movie.movie_id).lower()
        or needle in movie.title.lower()
        or needle in movie.description.lower()
        or needle in movie.genre.lower()
    )


def _serialize_movie_line(movie: Movie) -> str:
    return f"{movie.movie_id};{movie.title};{movie.description};{movie.genre}"


def _deserialize_movie_line(line: str) -> Movie:
    movie_id, title, description, genre = line.split(";", 3)
    return Movie(int(movie_id), title, description, genre)


class MovieMemoryRepository(MemoryRepository[Movie]):
    def __init__(self) -> None:
        super().__init__(id_getter=_movie_id, matcher=_movie_matches, entity_name="Movie")


class MovieTextFileRepository(TextFileRepository[Movie]):
    def __init__(self, file_path: str) -> None:
        super().__init__(
            file_path=file_path,
            id_getter=_movie_id,
            matcher=_movie_matches,
            serializer=_serialize_movie_line,
            deserializer=_deserialize_movie_line,
            entity_name="Movie",
        )


class MovieBinaryFileRepository(BinaryFileRepository[Movie]):
    def __init__(self, file_path: str) -> None:
        super().__init__(
            file_path=file_path,
            id_getter=_movie_id,
            matcher=_movie_matches,
            entity_name="Movie",
        )
