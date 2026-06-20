"""Pytest fixtures.

Integration/API tests run against a disposable Postgres database (set
``TEST_DATABASE_URL`` or rely on the default local DSN). Everything is
function-scoped and bound to each test's event loop; asyncpg connection pools
cannot cross loops, so we also point the app's *global* engine at the test DB
(the onboarding pipeline opens its own session via that engine) and dispose
both engines after every test.
"""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator

# Must be set before any `app.*` import so settings + the global engine bind to
# the test database.
TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://futurehire:futurehire@127.0.0.1:5433/futurehire_test",
)
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ.setdefault("SECRET_KEY", "test-secret")

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

import app.core.database as db_module  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.models import Base  # noqa: E402


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(TEST_DB_URL)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()
    # The pipeline uses the global engine's sessionmaker; reset its pool so the
    # next test re-binds to a fresh event loop.
    await db_module.engine.dispose()


@pytest_asyncio.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    from app.main import app

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
