from pathlib import Path

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.database.connection import Base, get_db
import app.database.models

from app.main import app
from app.services.dependencies import get_current_admin, get_current_user
from sqlalchemy.engine import URL

from types import SimpleNamespace

TEST_DB_PATH = Path(__file__).resolve().parent / "test.db"

TEST_DATABASE_URL = URL.create(
    drivername="sqlite+aiosqlite",
    database=str(TEST_DB_PATH)  
)

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    expire_on_commit=False,
)

@pytest_asyncio.fixture
async def setup_database():
    # Создаём таблицы перед тестом
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    yield

@pytest_asyncio.fixture
async def db_session(setup_database):
    async with TestSessionLocal() as session:
        yield session

    # Удаляем таблицы после теста
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

async def override_get_db():
    async with TestSessionLocal() as session:
        yield session

async def override_get_current_admin():
    return SimpleNamespace(
        id=1,
        email="admin@example.com",
        is_admin=True,
    )

async def override_get_current_user():
    return SimpleNamespace(
        id=1,
        email="payment@example.com",
        is_admin=False,
    )

@pytest_asyncio.fixture
async def client(setup_database):
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_admin] = override_get_current_admin

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_admin, None)

@pytest_asyncio.fixture
async def auth_client(setup_database):
    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)

@pytest_asyncio.fixture
async def payment_client(setup_database):
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)