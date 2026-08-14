"""Serialize query results into downloadable CSV or JSON files."""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from enum import Enum
from typing import Any, Literal
from uuid import UUID

from app.models.schemas import QueryResult

ExportFormat = Literal["csv", "json"]


@dataclass(frozen=True)
class ExportedFile:
    """A serialized query result ready to return or save."""

    content: bytes
    filename: str
    media_type: str
    row_count: int


def _json_value(value: Any) -> Any:
    """Convert common database values to JSON-compatible values."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, (Decimal, UUID, Enum)):
        return str(value.value if isinstance(value, Enum) else value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_value(item) for item in value]
    return str(value)


def _csv_value(value: Any) -> Any:
    """Convert a database value into one CSV cell."""
    normalized = _json_value(value)
    if normalized is None:
        return ""
    if isinstance(normalized, (dict, list)):
        return json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))
    return normalized


def _serialize_csv(result: QueryResult) -> bytes:
    """Serialize a query result as Excel-friendly UTF-8 CSV."""
    output = io.StringIO(newline="")
    column_names = [column.name for column in result.columns]
    writer = csv.DictWriter(
        output,
        fieldnames=column_names,
        extrasaction="ignore",
        lineterminator="\r\n",
    )
    writer.writeheader()
    for row in result.rows:
        writer.writerow({name: _csv_value(row.get(name)) for name in column_names})

    # utf-8-sig adds a BOM so Microsoft Excel recognizes Chinese text correctly.
    return output.getvalue().encode("utf-8-sig")


def _serialize_json(result: QueryResult) -> bytes:
    """Serialize rows and useful query metadata as readable JSON."""
    payload = {
        "sql": result.sql,
        "rowCount": result.row_count,
        "executionTimeMs": result.execution_time_ms,
        "columns": [
            {"name": column.name, "dataType": column.data_type}
            for column in result.columns
        ],
        "rows": [_json_value(row) for row in result.rows],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def _safe_filename_part(value: str) -> str:
    """Create a filesystem-safe filename segment."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_-")
    return cleaned or "query"


def build_export_file(
    result: QueryResult,
    database_name: str,
    export_format: ExportFormat,
    *,
    exported_at: datetime | None = None,
) -> ExportedFile:
    """Build a CSV or JSON download from an executed query result."""
    if export_format not in ("csv", "json"):
        raise ValueError(f"Unsupported export format: {export_format}")

    timestamp = (exported_at or datetime.now(UTC)).strftime("%Y%m%d_%H%M%S")
    filename = f"{_safe_filename_part(database_name)}_{timestamp}.{export_format}"

    if export_format == "csv":
        content = _serialize_csv(result)
        media_type = "text/csv; charset=utf-8"
    else:
        content = _serialize_json(result)
        media_type = "application/json; charset=utf-8"

    return ExportedFile(
        content=content,
        filename=filename,
        media_type=media_type,
        row_count=result.row_count,
    )
