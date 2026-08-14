"""Tests for CSV and JSON query-result serialization."""

import csv
import io
import json
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.models.schemas import QueryColumn, QueryResult
from app.services.export import build_export_file


@pytest.fixture
def query_result() -> QueryResult:
    return QueryResult(
        columns=[
            QueryColumn(name="id", dataType="integer"),
            QueryColumn(name="name", dataType="text"),
            QueryColumn(name="note", dataType="text"),
            QueryColumn(name="amount", dataType="decimal"),
        ],
        rows=[
            {
                "id": 1,
                "name": "张三",
                "note": 'comma, quote " and newline\nkept',
                "amount": Decimal("12.50"),
            },
            {"id": 2, "name": "Alice", "note": None, "amount": Decimal("0")},
        ],
        rowCount=2,
        executionTimeMs=18,
        sql="SELECT * FROM users",
    )


def test_csv_export_is_excel_friendly_and_escaped(query_result: QueryResult) -> None:
    exported = build_export_file(
        query_result,
        "training database",
        "csv",
        exported_at=datetime(2026, 8, 14, 3, 4, 5, tzinfo=UTC),
    )

    assert exported.filename == "training_database_20260814_030405.csv"
    assert exported.content.startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig"))))
    assert rows[0]["name"] == "张三"
    assert rows[0]["note"] == 'comma, quote " and newline\nkept'
    assert rows[0]["amount"] == "12.50"
    assert rows[1]["note"] == ""


def test_json_export_includes_metadata_and_normalizes_values(query_result: QueryResult) -> None:
    exported = build_export_file(
        query_result,
        "demo",
        "json",
        exported_at=datetime(2026, 8, 14, 3, 4, 5, tzinfo=UTC),
    )
    payload = json.loads(exported.content)

    assert exported.filename == "demo_20260814_030405.json"
    assert payload["rowCount"] == 2
    assert payload["executionTimeMs"] == 18
    assert payload["columns"][0] == {"name": "id", "dataType": "integer"}
    assert payload["rows"][0]["name"] == "张三"
    assert payload["rows"][0]["amount"] == "12.50"


def test_export_rejects_unknown_format(query_result: QueryResult) -> None:
    with pytest.raises(ValueError, match="Unsupported export format"):
        build_export_file(query_result, "demo", "xlsx")  # type: ignore[arg-type]
