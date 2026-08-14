"""API tests for the one-request query-and-export workflow."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.database import get_session
from app.main import app
from app.models.database import ConnectionStatus, DatabaseConnection
from app.models.schemas import QueryColumn, QueryResult


@pytest.fixture
def test_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        connection = DatabaseConnection(
            name="test_db",
            url="postgresql://user:pass@localhost/testdb",
            description="Test database",
            status=ConnectionStatus.ACTIVE,
            last_connected_at=datetime.now(UTC).replace(tzinfo=None),
        )
        session.add(connection)
        session.commit()
        yield session
    engine.dispose()


@pytest.fixture
def client(test_session):
    def get_test_session():
        yield test_session

    app.dependency_overrides[get_session] = get_test_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def query_result() -> QueryResult:
    return QueryResult(
        columns=[
            QueryColumn(name="id", dataType="integer"),
            QueryColumn(name="name", dataType="text"),
        ],
        rows=[{"id": 1, "name": "张三"}, {"id": 2, "name": "Alice"}],
        rowCount=2,
        executionTimeMs=12,
        sql="SELECT id, name FROM users",
    )


@patch("app.api.v1.queries.execute_query_with_service", new_callable=AsyncMock)
def test_query_and_export_csv(mock_execute, client, query_result) -> None:
    mock_execute.return_value = query_result

    response = client.post(
        "/api/v1/dbs/test_db/query/export",
        json={"sql": "SELECT id, name FROM users", "format": "csv"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["content-disposition"].startswith("attachment;")
    assert response.headers["x-export-row-count"] == "2"
    assert "张三" in response.content.decode("utf-8-sig")
    mock_execute.assert_awaited_once()


@patch("app.api.v1.queries.execute_query_with_service", new_callable=AsyncMock)
def test_query_and_export_json(mock_execute, client, query_result) -> None:
    mock_execute.return_value = query_result

    response = client.post(
        "/api/v1/dbs/test_db/query/export",
        json={"sql": "SELECT id, name FROM users", "format": "json"},
    )

    assert response.status_code == 200
    assert response.json()["rows"][0]["name"] == "张三"
    assert response.json()["rowCount"] == 2


def test_query_and_export_validates_format(client) -> None:
    response = client.post(
        "/api/v1/dbs/test_db/query/export",
        json={"sql": "SELECT 1", "format": "xlsx"},
    )

    assert response.status_code == 422


def test_query_and_export_requires_database(client) -> None:
    response = client.post(
        "/api/v1/dbs/missing/query/export",
        json={"sql": "SELECT 1", "format": "csv"},
    )

    assert response.status_code == 404
