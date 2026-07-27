import asyncio
import os
import tempfile

# Point the app at a throwaway test database and neutralise external dependencies BEFORE
# any askdocs module is imported (settings are read and cached on first import).
os.environ["ASKDOCS_ENV"] = "dev"
os.environ["ASKDOCS_DATABASE_URL"] = (
    "postgresql+asyncpg://askdocs:askdocs@localhost:5433/askdocs_test"
)
os.environ["ASKDOCS_RATE_LIMIT_ENABLED"] = "false"
os.environ["ASKDOCS_EMBEDDING_PROVIDER"] = "fake"
os.environ["ASKDOCS_CHAT_PROVIDER"] = "fake"
os.environ["ASKDOCS_STORAGE_DIR"] = tempfile.mkdtemp(prefix="askdocs-test-")

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

TEST_DB_URL = os.environ["ASKDOCS_DATABASE_URL"]
ADMIN_URL = "postgresql+asyncpg://askdocs:askdocs@localhost:5433/askdocs"


async def _create_test_database() -> None:
    engine = create_async_engine(ADMIN_URL, poolclass=NullPool, isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        exists = await conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = 'askdocs_test'"))
        if not exists:
            await conn.execute(text("CREATE DATABASE askdocs_test"))
    await engine.dispose()


async def _create_schema() -> None:
    from askdocs.models import Base

    engine = create_async_engine(TEST_DB_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()


async def _truncate() -> None:
    engine = create_async_engine(TEST_DB_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.execute(
            text("TRUNCATE users, collections, documents, chunks RESTART IDENTITY CASCADE")
        )
    await engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def _database():
    asyncio.run(_create_test_database())
    asyncio.run(_create_schema())
    yield


@pytest.fixture(autouse=True)
def _clean_tables(_database):
    asyncio.run(_truncate())
    yield


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from askdocs.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client) -> dict[str, str]:
    """Register a fresh user and return an Authorization header for it."""
    email = "user@example.com"
    client.post("/v1/auth/register", json={"email": email, "password": "secret-pass-1"})
    token = client.post(
        "/v1/auth/login", json={"email": email, "password": "secret-pass-1"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
