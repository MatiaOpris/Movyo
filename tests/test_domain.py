"""Unit tests for Movyo domain entities."""

from datetime import date
import unittest

from src.domain import Client, Movie, Rental, ValidationError, parse_date


class TestDomainEntities(unittest.TestCase):
    def test_movie_validation_and_serialization(self):
        movie = Movie(1, "  Inception  ", "Dream heist", "Sci-Fi")
        self.assertEqual(movie.title, "Inception")
        reconstructed = Movie.from_dict(movie.to_dict())
        self.assertEqual(movie, reconstructed)

        with self.assertRaises(ValidationError):
            Movie(0, "Title", "Desc", "Genre")
        with self.assertRaises(ValidationError):
            Movie(1, "   ", "Desc", "Genre")

    def test_client_validation_and_serialization(self):
        client = Client(10, "  Alice  ")
        self.assertEqual(client.name, "Alice")
        self.assertEqual(client, Client.from_dict(client.to_dict()))

        with self.assertRaises(ValidationError):
            Client(-1, "Alice")
        with self.assertRaises(ValidationError):
            Client(1, "")

    def test_rental_dates_and_metrics(self):
        rental = Rental(1, 2, 3, "2026-01-01", "2026-01-05", None)
        self.assertFalse(rental.is_returned)
        self.assertTrue(rental.is_late(date(2026, 1, 8)))
        self.assertEqual(rental.delay_days(date(2026, 1, 8)), 3)
        self.assertEqual(rental.rental_days(date(2026, 1, 8)), 7)

        returned = Rental(2, 2, 3, "2026-01-01", "2026-01-05", "2026-01-04")
        self.assertTrue(returned.is_returned)
        self.assertFalse(returned.is_late(date(2026, 1, 20)))
        self.assertEqual(returned.delay_days(date(2026, 1, 20)), 0)
        self.assertEqual(returned.rental_days(), 3)
        self.assertEqual(returned, Rental.from_dict(returned.to_dict()))

    def test_rental_invalid_dates(self):
        with self.assertRaises(ValidationError):
            Rental(1, 1, 1, "2026-01-10", "2026-01-05", None)
        with self.assertRaises(ValidationError):
            Rental(1, 1, 1, "2026-01-10", "2026-01-15", "2026-01-09")
        self.assertIsNone(parse_date("NULL"))
        with self.assertRaises(ValidationError):
            parse_date("not-a-date")


if __name__ == "__main__":
    unittest.main()
