"""Unit tests for MovieRentalService, statistics, and cascading undo/redo."""

from datetime import date
import unittest

from src.domain import EntityNotFoundError, RentalRuleError, UndoRedoError
from src.repository import (
    ClientMemoryRepository,
    MovieMemoryRepository,
    RentalMemoryRepository,
)
from src.services import MovieRentalService, UndoRedoService


class TestMovieRentalService(unittest.TestCase):
    def setUp(self):
        self.undo_redo = UndoRedoService()
        self.service = MovieRentalService(
            MovieMemoryRepository(),
            ClientMemoryRepository(),
            RentalMemoryRepository(),
            self.undo_redo,
        )
        self.service.add_movie(1, "Inception", "Dreams", "Sci-Fi")
        self.service.add_movie(2, "Gladiator", "Rome", "Action")
        self.service.add_client(1, "Alice")
        self.service.add_client(2, "Bob")
        self.undo_redo.clear()

    def test_rent_and_return_rules(self):
        today = date(2026, 2, 10)
        self.service.rent_movie(1, 1, 1, "2026-02-01", "2026-02-05", reference_date=today)

        # Movie 1 is already rented
        with self.assertRaises(RentalRuleError):
            self.service.rent_movie(2, 1, 2, "2026-02-06", "2026-02-12", reference_date=today)

        # Client 1 has an overdue rental (due 2026-02-05 < 2026-02-10)
        with self.assertRaises(RentalRuleError):
            self.service.rent_movie(3, 2, 1, "2026-02-09", "2026-02-15", reference_date=today)

        # Return movie 1 and verify double-return is blocked
        returned = self.service.return_movie(1, "2026-02-09")
        self.assertTrue(returned.is_returned)
        with self.assertRaises(RentalRuleError):
            self.service.return_movie(1, "2026-02-10")

    def test_statistics(self):
        ref = date(2026, 2, 15)
        # Movie 1 rented for 8 days by Alice; Movie 2 rented for 3 days by Bob (late by 5 days)
        self.service.rent_movie(1, 1, 1, "2026-02-01", "2026-02-10", "2026-02-09", reference_date=ref)
        self.service.rent_movie(2, 2, 2, "2026-02-12", "2026-02-10" if False else "2026-02-13", None, reference_date=date(2026, 2, 12))

        most_rented = self.service.get_most_rented_movies(reference_date=ref)
        self.assertEqual(most_rented[0][0].movie_id, 1)
        self.assertEqual(most_rented[0][1], 8)

        most_active = self.service.get_most_active_clients(reference_date=ref)
        self.assertEqual(most_active[0][0].client_id, 1)
        self.assertEqual(most_active[0][1], 8)

        late = self.service.get_late_rentals(reference_date=ref)
        self.assertEqual(len(late), 1)
        self.assertEqual(late[0][0].rental_id, 2)
        self.assertEqual(late[0][1], 2)

    def test_cascading_undo_redo_on_remove_client_and_movie(self):
        self.service.rent_movie(1, 1, 1, "2026-02-01", "2026-02-10", "2026-02-03")
        self.service.remove_client(1)

        with self.assertRaises(EntityNotFoundError):
            self.service.get_client(1)
        self.assertEqual(self.service.get_rentals(), [])

        # Undo restores both client and their rental
        self.service.undo()
        self.assertEqual(self.service.get_client(1).name, "Alice")
        self.assertEqual(len(self.service.get_rentals()), 1)

        # Redo removes both again
        self.service.redo()
        with self.assertRaises(EntityNotFoundError):
            self.service.get_client(1)
        self.assertEqual(self.service.get_rentals(), [])

    def test_undo_redo_boundaries_and_branch_truncation(self):
        with self.assertRaises(UndoRedoError):
            self.service.undo()

        self.service.add_client(3, "Charlie")
        self.service.undo()
        self.service.add_client(4, "Diana")

        # Redo branch from Charlie should be discarded
        with self.assertRaises(UndoRedoError):
            self.service.redo()
        self.assertEqual(self.service.get_client(4).name, "Diana")


if __name__ == "__main__":
    unittest.main()
