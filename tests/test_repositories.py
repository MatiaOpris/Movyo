"""Unit tests covering repository backends (Memory, Text, Binary)."""

import os
import tempfile
import unittest

from src.domain import Client, DuplicateIdError, EntityNotFoundError, Movie, Rental
from src.repository import (
    ClientBinaryFileRepository,
    ClientMemoryRepository,
    ClientTextFileRepository,
    MovieBinaryFileRepository,
    MovieMemoryRepository,
    MovieTextFileRepository,
    RentalBinaryFileRepository,
    RentalMemoryRepository,
    RentalTextFileRepository,
)


class TestAllRepositoryBackends(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def _movie_repos(self):
        d = self.tmp_dir.name
        return [
            ("memory", lambda: MovieMemoryRepository()),
            ("text", lambda: MovieTextFileRepository(os.path.join(d, "movies.txt"))),
            ("binary", lambda: MovieBinaryFileRepository(os.path.join(d, "movies.bin"))),
        ]

    def _client_repos(self):
        d = self.tmp_dir.name
        return [
            ("memory", lambda: ClientMemoryRepository()),
            ("text", lambda: ClientTextFileRepository(os.path.join(d, "clients.txt"))),
            ("binary", lambda: ClientBinaryFileRepository(os.path.join(d, "clients.bin"))),
        ]

    def _rental_repos(self):
        d = self.tmp_dir.name
        return [
            ("memory", lambda: RentalMemoryRepository()),
            ("text", lambda: RentalTextFileRepository(os.path.join(d, "rentals.txt"))),
            ("binary", lambda: RentalBinaryFileRepository(os.path.join(d, "rentals.bin"))),
        ]

    def test_movie_repositories_crud_search_and_persistence(self):
        for name, factory in self._movie_repos():
            with self.subTest(backend=name):
                repo = factory()
                m1 = Movie(1, "Inception", "Dream heist", "Sci-Fi")
                m2 = Movie(2, "The Dark Knight", "Gotham vigilante", "Action")
                repo.add(m1)
                repo.add(m2)

                with self.assertRaises(DuplicateIdError):
                    repo.add(m1)

                self.assertEqual(repo.search("incep"), [m1])
                self.assertEqual(repo.search("gotham"), [m2])

                updated = Movie(1, "Inception (IMAX)", "Dream heist", "Sci-Fi, Thriller")
                repo.update(updated)
                self.assertEqual(repo.get_by_id(1), updated)

                if name != "memory":
                    reloaded = factory()
                    self.assertEqual(len(reloaded.get_all()), 2)
                    self.assertEqual(reloaded.get_by_id(1), updated)

                repo.remove(2)
                with self.assertRaises(EntityNotFoundError):
                    repo.get_by_id(2)

                repo.clear()
                self.assertEqual(repo.get_all(), [])

    def test_client_repositories_crud_search_and_persistence(self):
        for name, factory in self._client_repos():
            with self.subTest(backend=name):
                repo = factory()
                c1 = Client(1, "Alice Johnson")
                c2 = Client(2, "Bob Smith")
                repo.add(c1)
                repo.add(c2)

                self.assertEqual(repo.search("alice"), [c1])
                updated = Client(1, "Alice Cooper")
                repo.update(updated)

                if name != "memory":
                    reloaded = factory()
                    self.assertEqual(reloaded.get_by_id(1), updated)

                repo.remove(1)
                self.assertEqual(repo.get_all(), [c2])

    def test_rental_repositories_crud_and_persistence(self):
        for name, factory in self._rental_repos():
            with self.subTest(backend=name):
                repo = factory()
                r1 = Rental(1, 10, 20, "2026-01-01", "2026-01-05", None)
                repo.add(r1)
                self.assertEqual(repo.get_by_id(1), r1)

                r1_returned = Rental(1, 10, 20, "2026-01-01", "2026-01-05", "2026-01-04")
                repo.update(r1_returned)

                if name != "memory":
                    reloaded = factory()
                    self.assertEqual(reloaded.get_by_id(1), r1_returned)


if __name__ == "__main__":
    unittest.main()
