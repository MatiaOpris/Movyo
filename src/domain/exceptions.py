"""Custom exceptions for the Movyo application."""


class MovyoError(Exception):
    """Base exception for all Movyo domain, repository, service, and config errors."""


class ValidationError(MovyoError):
    """Raised when domain entity data fails validation."""


class RepositoryError(MovyoError):
    """Raised when a repository operation fails (duplicate ID, not found, I/O)."""


class DuplicateIdError(RepositoryError):
    """Raised when attempting to add an entity with an ID that already exists."""


class EntityNotFoundError(RepositoryError):
    """Raised when a requested entity cannot be found."""


class RentalRuleError(MovyoError):
    """Raised when a business rule for renting or returning a movie is violated."""


class UndoRedoError(MovyoError):
    """Raised when undo or redo cannot be performed."""


class ConfigurationError(MovyoError):
    """Raised when settings.properties is missing or invalid."""
