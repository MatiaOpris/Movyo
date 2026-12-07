"""Unit tests for configuration loading, factory, and sample data seeding."""

import os
import tempfile
import unittest

from src.config import build_application, load_settings
from src.domain import ConfigurationError


class TestConfigAndBootstrap(unittest.TestCase):
    def test_build_application_with_textfiles_and_seed(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            movies_path = os.path.join(tmp_dir, "movies.txt")
            clients_path = os.path.join(tmp_dir, "clients.txt")
            rentals_path = os.path.join(tmp_dir, "rentals.txt")
            settings_path = os.path.join(tmp_dir, "settings.properties")
            with open(settings_path, "w", encoding="utf-8") as fh:
                fh.write(
                    "[repository]\n"
                    "repository = textfiles\n"
                    f"movies = {movies_path}\n"
                    f"clients = {clients_path}\n"
                    f"rentals = {rentals_path}\n"
                )

            service, undo_redo = build_application(settings_path)
            self.assertEqual(len(service.get_movies()), 20)
            self.assertEqual(len(service.get_clients()), 20)
            self.assertEqual(len(service.get_rentals()), 20)
            self.assertFalse(undo_redo.can_undo())

    def test_invalid_backend_raises_configuration_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            settings_path = os.path.join(tmp_dir, "settings.properties")
            with open(settings_path, "w", encoding="utf-8") as fh:
                fh.write("[repository]\nrepository = unknown\n")
            with self.assertRaises(ConfigurationError):
                load_settings(settings_path)


if __name__ == "__main__":
    unittest.main()
