"""Configuration loader, repository factory, and sample data seeder for Movyo."""

import configparser
from dataclasses import dataclass
from datetime import date, timedelta
import os
import random
from typing import Optional, Tuple

from src.domain.exceptions import ConfigurationError
from src.repository import (
    AbstractRepository,
    ClientBinaryFileRepository,
    ClientMemoryRepository,
    ClientTextFileRepository,
    MovieBinaryFileRepository,
    MovieMemoryRepository,
    MovieMongoRepository,
    MovieTextFileRepository,
    RentalBinaryFileRepository,
    RentalMemoryRepository,
    RentalTextFileRepository,
)
from src.services import MovieRentalService, UndoRedoService


@dataclass(frozen=True)
class RepositorySettings:
    """Parsed configuration from settings.properties."""

    backend: str
    movies_path: str = ""
    clients_path: str = ""
    rentals_path: str = ""
    mongodb_uri: str = ""
    mongodb_db_name: str = "movyo"


SUPPORTED_BACKENDS = {"inmemory", "textfiles", "binaryfiles", "mongo", "mongodb"}


def load_settings(settings_path: str = "settings.properties") -> RepositorySettings:
    """Read and validate repository settings from settings.properties."""
    if not os.path.exists(settings_path):
        raise ConfigurationError(
            f"Configuration file {settings_path!r} not found."
        )

    config = configparser.ConfigParser()
    config.read(settings_path, encoding="utf-8")

    if "repository" not in config:
        raise ConfigurationError("Missing [repository] section in settings.properties.")

    section = config["repository"]
    backend = section.get("repository", "").strip().lower()
    if backend not in SUPPORTED_BACKENDS:
        raise ConfigurationError(
            f"Unsupported repository backend {backend!r}. "
            f"Choose one of: {', '.join(sorted(SUPPORTED_BACKENDS))}."
        )

    return RepositorySettings(
        backend=backend,
        movies_path=section.get("movies", "").strip(),
        clients_path=section.get("clients", "").strip(),
        rentals_path=section.get("rentals", "").strip(),
    )


def create_repositories(
    settings: RepositorySettings,
) -> Tuple[AbstractRepository, AbstractRepository, AbstractRepository]:
    """Instantiate movie, client, and rental repositories for the configured backend."""
    backend = settings.backend

    if backend == "inmemory":
        return MovieMemoryRepository(), ClientMemoryRepository(), RentalMemoryRepository()

    if backend == "textfiles":
        return (
            MovieTextFileRepository(settings.movies_path or "data/movies.txt"),
            ClientTextFileRepository(settings.clients_path or "data/clients.txt"),
            RentalTextFileRepository(settings.rentals_path or "data/rentals.txt"),
        )

    if backend == "binaryfiles":
        return (
            MovieBinaryFileRepository(settings.movies_path or "data/movies.bin"),
            ClientBinaryFileRepository(settings.clients_path or "data/clients.bin"),
            RentalBinaryFileRepository(settings.rentals_path or "data/rentals.bin"),
        )

    if backend in {"mongo", "mongodb"}:
        uri = settings.mongodb_uri or os.getenv("MONGODB_URI", "")
        if not uri:
            raise ConfigurationError("MONGODB_URI must be set when using the MongoDB backend.")
        db_name = settings.mongodb_db_name or os.getenv("MONGODB_DB_NAME", "movyo")
        movie_repo, _ = MovieMongoRepository.from_uri(uri=uri, db_name=db_name)
        return movie_repo, ClientMemoryRepository(), RentalMemoryRepository()

    raise ConfigurationError(f"Unsupported repository backend: {backend!r}")


_SAMPLE_MOVIES = [
    ("The Shawshank Redemption", "Two imprisoned men bond over years, finding solace and redemption.", "Drama, Crime"),
    ("Inception", "A thief who steals corporate secrets through dream-sharing technology.", "Sci-Fi, Action, Thriller"),
    ("The Dark Knight", "Batman faces the Joker, an anarchist mastermind wreaking havoc on Gotham.", "Action, Crime, Drama"),
    ("Forrest Gump", "The life story of a kind-hearted man who witnesses defining historical moments.", "Drama, Romance"),
    ("Gladiator", "A betrayed Roman general seeks vengeance against the corrupt emperor.", "Action, Adventure, Drama"),
    ("Interstellar", "Explorers travel through a wormhole in space to ensure humanity's survival.", "Sci-Fi, Drama"),
    ("Parasite", "Greed and class discrimination threaten a symbiotic relationship between two families.", "Thriller, Drama"),
    ("Spirited Away", "A young girl wanders into a world ruled by gods, witches, and spirits.", "Animation, Fantasy"),
    ("The Matrix", "A hacker learns the true nature of reality and his role in the war against its controllers.", "Sci-Fi, Action"),
    ("Whiplash", "A promising young drummer enrolls at a cut-throat music conservatory.", "Drama, Music"),
]

_SAMPLE_CLIENTS = [
    "Jeremy Albert",
    "Jessica Longbottom",
    "Percival Jackson",
    "John Burton",
    "James Ford",
    "Elena Vance",
    "Marcus Sterling",
    "Clara Oswald",
    "Arthur Pendelton",
    "Nora Lindqvist",
]


def seed_sample_data(service: MovieRentalService, undo_redo: UndoRedoService, count: int = 20) -> None:
    """Populate initial sample movies, clients, and rentals when repositories are empty."""
    if service.get_movies() or service.get_clients() or service.get_rentals():
        return

    rng = random.Random(42)
    today = date.today()

    for idx in range(1, count + 1):
        title, desc, genre = _SAMPLE_MOVIES[(idx - 1) % len(_SAMPLE_MOVIES)]
        suffix = "" if idx <= len(_SAMPLE_MOVIES) else f" (Part {(idx - 1) // len(_SAMPLE_MOVIES) + 1})"
        service.add_movie(idx, f"{title}{suffix}", desc, genre)

        client_name = _SAMPLE_CLIENTS[(idx - 1) % len(_SAMPLE_CLIENTS)]
        if idx > len(_SAMPLE_CLIENTS):
            client_name = f"{client_name} #{(idx - 1) // len(_SAMPLE_CLIENTS) + 1}"
        service.add_client(idx, client_name)

    for idx in range(1, count + 1):
        rented_offset = rng.randint(5, 30)
        rented_date = today - timedelta(days=rented_offset)
        due_date = rented_date + timedelta(days=rng.randint(3, 10))
        if idx % 3 == 0:
            # Active rental (some overdue, some not)
            returned_date = None
        else:
            returned_date = rented_date + timedelta(days=rng.randint(1, 7))
        service.rent_movie(
            rental_id=idx,
            movie_id=idx,
            client_id=idx,
            rented_date=rented_date,
            due_date=due_date,
            returned_date=returned_date,
            reference_date=today,
        )

    undo_redo.clear()


def build_application(settings_path: str = "settings.properties") -> Tuple[MovieRentalService, UndoRedoService]:
    """Create a fully wired MovieRentalService from settings.properties."""
    settings = load_settings(settings_path)
    movie_repo, client_repo, rental_repo = create_repositories(settings)
    undo_redo = UndoRedoService()
    service = MovieRentalService(movie_repo, client_repo, rental_repo, undo_redo)
    seed_sample_data(service, undo_redo)
    return service, undo_redo


def seed_movies_if_empty(service: MovieRentalService, undo_redo: UndoRedoService, count: int = 10) -> None:
    """Seed initial movie catalog entries when the movie repository is empty."""
    if service.get_movies():
        return
    for idx in range(1, count + 1):
        title, desc, genre = _SAMPLE_MOVIES[(idx - 1) % len(_SAMPLE_MOVIES)]
        service.add_movie(idx, title, desc, genre)
    undo_redo.clear()
