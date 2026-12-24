"""Small, dependency-light input validation utilities."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path


class InputValidationError(ValueError):
    """Raised when an input fails a basic ADReg validation check."""


def validate_file_exists(path: str | Path, *, label: str = "Input file") -> Path:
    """Return a resolved path if it points to an existing regular file."""
    candidate = Path(path).expanduser()
    if not candidate.exists():
        raise InputValidationError(f"{label} does not exist: {candidate}")
    if not candidate.is_file():
        raise InputValidationError(f"{label} is not a regular file: {candidate}")
    return candidate.resolve()


def validate_required_columns(
    observed: Iterable[str],
    required: Iterable[str],
    *,
    table_name: str = "Input table",
) -> None:
    """Raise an error if any required column names are absent."""
    missing = sorted(set(required) - set(observed))
    if missing:
        raise InputValidationError(
            f"{table_name} is missing required columns: {', '.join(missing)}"
        )
