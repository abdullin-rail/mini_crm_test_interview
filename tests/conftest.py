from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.app.main import create_app
from app.app.core.config import Settings
from app.app.db.base import Base


class TestSettings(Settings):
    database_url: str = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(autouse=True)
def override_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    def get_test_settings() -> Settings:
        return TestSettings()

    monkeypatch.setattr("app.app.core.config.get_settings", get_test_settings)


@pytest_asyncio.fixture
async def async_engine() -> AsyncIterator[AsyncEngine]:
    settings = TestSettings()
    engine = create_async_engine(
        settings.database_url,
        future=True,
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def db(async_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    session_maker = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with session_maker() as session:
        yield session


@pytest_asyncio.fixture
async def client(
    async_engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[AsyncClient]:
    session_maker = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_maker() as session:
            yield session

    monkeypatch.setattr("app.app.core.deps.get_session", override_get_session)

    app = create_app()

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
