"""Entrypoint for the Movyo Movie Rental CLI application."""

from src.config import build_application
from src.domain.exceptions import ConfigurationError
from src.ui import ConsoleUI


def main() -> None:
    try:
        service, _ = build_application("settings.properties")
        ConsoleUI(service).run()
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}")
    except KeyboardInterrupt:
        print("\nExiting Movyo...")


if __name__ == "__main__":
    main()
