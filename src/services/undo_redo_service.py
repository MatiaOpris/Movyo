"""Command-pattern undo/redo service supporting single and cascading operations."""

from typing import Callable, List
from src.domain.exceptions import UndoRedoError


class FunctionCall:
    """Encapsulates a callable and its positional arguments."""

    def __init__(self, func: Callable, *args) -> None:
        self._func = func
        self._args = args

    def call(self) -> None:
        self._func(*self._args)


class Operation:
    """A reversible operation pairing an undo FunctionCall with a redo FunctionCall."""

    def __init__(self, undo_call: FunctionCall, redo_call: FunctionCall) -> None:
        self._undo_call = undo_call
        self._redo_call = redo_call

    def undo(self) -> None:
        self._undo_call.call()

    def redo(self) -> None:
        self._redo_call.call()


class CascadingOperation:
    """A composite operation whose sub-operations undo in reverse and redo in order."""

    def __init__(self, *operations: Operation) -> None:
        self._operations: List[Operation] = list(operations)

    def add(self, operation: Operation) -> None:
        self._operations.append(operation)

    def undo(self) -> None:
        for operation in reversed(self._operations):
            operation.undo()

    def redo(self) -> None:
        for operation in self._operations:
            operation.redo()


class UndoRedoService:
    """Maintains an unlimited undo/redo history stack."""

    def __init__(self) -> None:
        self._history: List[Operation | CascadingOperation] = []
        self._index: int = 0

    def record(self, operation: Operation | CascadingOperation) -> None:
        """Record a new operation, discarding any redo branch ahead of the cursor."""
        self._history = self._history[: self._index]
        self._history.append(operation)
        self._index = len(self._history)

    def can_undo(self) -> bool:
        return self._index > 0

    def can_redo(self) -> bool:
        return self._index < len(self._history)

    def undo(self) -> None:
        if not self.can_undo():
            raise UndoRedoError("Nothing to undo.")
        self._index -= 1
        self._history[self._index].undo()

    def redo(self) -> None:
        if not self.can_redo():
            raise UndoRedoError("Nothing to redo.")
        self._history[self._index].redo()
        self._index += 1

    def clear(self) -> None:
        self._history.clear()
        self._index = 0
