from pathlib import Path

import pytest

from adreg.validation import (
    InputValidationError,
    validate_file_exists,
    validate_required_columns,
)


def test_validate_file_exists_returns_resolved_path(tmp_path: Path) -> None:
    path = tmp_path / "metadata.tsv"
    path.write_text("sample_id\\nS1\\n", encoding="utf-8")
    assert validate_file_exists(path) == path.resolve()


def test_validate_file_exists_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InputValidationError, match="does not exist"):
        validate_file_exists(tmp_path / "missing.tsv")


def test_validate_file_exists_rejects_directory(tmp_path: Path) -> None:
    with pytest.raises(InputValidationError, match="not a regular file"):
        validate_file_exists(tmp_path)


def test_required_columns_passes_when_schema_is_complete() -> None:
    validate_required_columns(["variant_id", "p_value"], ["variant_id"])


def test_required_columns_reports_missing_fields() -> None:
    with pytest.raises(InputValidationError, match="p_value"):
        validate_required_columns(["variant_id"], ["variant_id", "p_value"])
