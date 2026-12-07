"""Menu-driven console user interface for Movyo."""

from src.domain.exceptions import MovyoError
from src.services.movie_rental_service import MovieRentalService


class ConsoleUI:
    """Interactive CLI for managing movies, clients, rentals, statistics, and undo/redo."""

    def __init__(self, service: MovieRentalService) -> None:
        self._service = service

    @staticmethod
    def _prompt_int(label: str) -> int:
        while True:
            raw = input(f"Enter {label}: ").strip()
            try:
                return int(raw)
            except ValueError:
                print(f"Invalid integer for {label}. Please try again.")

    @staticmethod
    def _prompt_str(label: str, allow_empty: bool = False) -> str:
        while True:
            raw = input(f"Enter {label}: ").strip()
            if raw or allow_empty:
                return raw
            print(f"{label} cannot be empty. Please try again.")

    @staticmethod
    def _prompt_choice(min_val: int, max_val: int) -> int:
        while True:
            raw = input("Enter option: ").strip()
            try:
                choice = int(raw)
                if min_val <= choice <= max_val:
                    return choice
            except ValueError:
                pass
            print(f"Please enter a number between {min_val} and {max_val}.")

    def run(self) -> None:
        """Start the main menu loop."""
        while True:
            print("\n=== Movyo Movie Rental ===")
            print("1. Manage clients and movies")
            print("2. Rent or return a movie")
            print("3. Search clients or movies")
            print("4. Statistics")
            print("5. Undo / Redo")
            print("0. Exit")

            choice = self._prompt_choice(0, 5)
            try:
                if choice == 0:
                    print("Goodbye!")
                    break
                elif choice == 1:
                    self._menu_manage()
                elif choice == 2:
                    self._menu_rentals()
                elif choice == 3:
                    self._menu_search()
                elif choice == 4:
                    self._menu_statistics()
                elif choice == 5:
                    self._menu_undo_redo()
            except MovyoError as exc:
                print(f"Error: {exc}")

    def _menu_manage(self) -> None:
        print("\n--- Manage Clients & Movies ---")
        print("1. Add client")
        print("2. Remove client")
        print("3. Update client")
        print("4. List clients")
        print("5. Add movie")
        print("6. Remove movie")
        print("7. Update movie")
        print("8. List movies")
        print("0. Back")

        choice = self._prompt_choice(0, 8)
        if choice == 1:
            cid = self._prompt_int("client ID")
            name = self._prompt_str("client name")
            print("Added:", self._service.add_client(cid, name))
        elif choice == 2:
            cid = self._prompt_int("client ID")
            print("Removed:", self._service.remove_client(cid))
        elif choice == 3:
            cid = self._prompt_int("client ID")
            name = self._prompt_str("new client name")
            print("Updated:", self._service.update_client(cid, name))
        elif choice == 4:
            clients = self._service.get_clients()
            if not clients:
                print("No clients found.")
            for idx, client in enumerate(clients, 1):
                print(f"{idx}. {client}")
        elif choice == 5:
            mid = self._prompt_int("movie ID")
            title = self._prompt_str("title")
            desc = self._prompt_str("description")
            genre = self._prompt_str("genre")
            print("Added:", self._service.add_movie(mid, title, desc, genre))
        elif choice == 6:
            mid = self._prompt_int("movie ID")
            print("Removed:", self._service.remove_movie(mid))
        elif choice == 7:
            mid = self._prompt_int("movie ID")
            title = self._prompt_str("new title")
            desc = self._prompt_str("new description")
            genre = self._prompt_str("new genre")
            print("Updated:", self._service.update_movie(mid, title, desc, genre))
        elif choice == 8:
            movies = self._service.get_movies()
            if not movies:
                print("No movies found.")
            for idx, movie in enumerate(movies, 1):
                print(f"{idx}. {movie}")

    def _menu_rentals(self) -> None:
        print("\n--- Rent / Return ---")
        print("1. Rent movie")
        print("2. Return movie")
        print("3. List rentals")
        print("0. Back")

        choice = self._prompt_choice(0, 3)
        if choice == 1:
            rid = self._prompt_int("rental ID")
            mid = self._prompt_int("movie ID")
            cid = self._prompt_int("client ID")
            rented = self._prompt_str("rented date (YYYY-MM-DD)")
            due = self._prompt_str("due date (YYYY-MM-DD)")
            print("Rented:", self._service.rent_movie(rid, mid, cid, rented, due))
        elif choice == 2:
            rid = self._prompt_int("rental ID")
            returned = self._prompt_str("returned date (YYYY-MM-DD)")
            print("Returned:", self._service.return_movie(rid, returned))
        elif choice == 3:
            rentals = self._service.get_rentals()
            if not rentals:
                print("No rentals found.")
            for idx, rental in enumerate(rentals, 1):
                print(f"{idx}. {rental}")

    def _menu_search(self) -> None:
        print("\n--- Search ---")
        print("1. Search clients (by ID or name)")
        print("2. Search movies (by ID, title, description, or genre)")
        print("0. Back")

        choice = self._prompt_choice(0, 2)
        if choice == 1:
            query = self._prompt_str("search query")
            matches = self._service.search_clients(query)
            if not matches:
                print("No matching clients found.")
            for client in matches:
                print(client)
        elif choice == 2:
            query = self._prompt_str("search query")
            matches = self._service.search_movies(query)
            if not matches:
                print("No matching movies found.")
            for movie in matches:
                print(movie)

    def _menu_statistics(self) -> None:
        print("\n--- Statistics ---")
        print("1. Most rented movies (by total rental days)")
        print("2. Most active clients (by total rental days)")
        print("3. Late rentals (sorted by delay days)")
        print("0. Back")

        choice = self._prompt_choice(0, 3)
        if choice == 1:
            for movie, days in self._service.get_most_rented_movies():
                print(f"{days} days - {movie}")
        elif choice == 2:
            for client, days in self._service.get_most_active_clients():
                print(f"{days} days - {client}")
        elif choice == 3:
            late = self._service.get_late_rentals()
            if not late:
                print("No late rentals.")
            for rental, delay in late:
                print(f"{delay} days overdue - {rental}")

    def _menu_undo_redo(self) -> None:
        print("\n--- Undo / Redo ---")
        print("1. Undo")
        print("2. Redo")
        print("0. Back")

        choice = self._prompt_choice(0, 2)
        if choice == 1:
            self._service.undo()
            print("Undo successful.")
        elif choice == 2:
            self._service.redo()
            print("Redo successful.")
