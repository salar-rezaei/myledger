import os
import pytest_asyncio
import asyncio
import pytest
from uuid import uuid4

# os.environ["APP_ENV"] = "test"
# os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
# os.environ["APP_NAME"] = "ebcom-test"
# os.environ["APP_DEBUG"] = "True"
# os.environ["APP_HOST"] = "127.0.0.1"
# os.environ["APP_PORT"] = "8001"
#
# os.environ["REDIS_HOST"] = "127.0.0.1"
# os.environ["REDIS_PORT"] = "6379"
# os.environ["REDIS_DB"] = "0"
# os.environ["IDEMPOTENCY_TTL_SECONDS"] = "30"
# os.environ["SECRET_KEY"] = "supersecret"


from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from src.ebcom.adapters.db.orm.orm_models import Base
from src.ebcom.main import app


@pytest_asyncio.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    if os.path.exists("test_db.sqlite"):
        os.remove("test_db.sqlite")
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=True,
        future=True,
        connect_args={"check_same_thread": False},
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(test_engine):
    async_session = sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with async_session() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()


@pytest_asyncio.fixture
async def async_client(db_session):
    from httpx import AsyncClient
    from src.ebcom.application.auth_services import AuthService
    from src.ebcom.adapters.db.repo.auth_repo import SqlAuthRepo
    from src.ebcom.adapters.db.repo.services_repo import SqlAccountRepo
    from src.ebcom.adapters.db.repo.refresh_repo import RefreshTokenRepo

    import src.ebcom.db.session as session_module

    original_get_async_session = None
    if hasattr(session_module, "get_async_session"):
        original_get_async_session = session_module.get_async_session

    async def override_get_async_session():
        return db_session

    session_module.get_async_session = override_get_async_session
    session_module.AsyncSessionLocal = lambda: db_session

    from src.ebcom.db.session import get_async_session

    auth_repo = SqlAuthRepo(db_session)
    account_repo = SqlAccountRepo(db_session)
    refresh_repo = RefreshTokenRepo(db_session)

    auth_service = AuthService(account_repo, auth_repo, refresh_repo)

    async def override_get_auth_service():
        return auth_service

    async def override_get_account_service():
        from src.ebcom.application.account_services import AccountService
        from src.ebcom.adapters.db.repo.services_repo import SqlLedgerRepo
        from src.ebcom.adapters.cache.sql_idempotency_repo import SqlIdempotencyRepo

        ledger_repo = SqlLedgerRepo(db_session)
        idem_repo = SqlIdempotencyRepo(db_session)

        return AccountService(account_repo, ledger_repo, idem_repo)

    async def override_get_ledger_service():
        from src.ebcom.application.ledger_services import LedgerService
        from src.ebcom.adapters.db.repo.services_repo import SqlLedgerRepo

        ledger_repo = SqlLedgerRepo(db_session)
        return LedgerService(account_repo, ledger_repo)

    app.dependency_overrides.clear()
    app.dependency_overrides[get_async_session] = override_get_async_session

    try:
        from ebcom.api.api_helpers import (
            get_auth_service,
            get_account_service,
            get_ledger_service,
        )

        app.dependency_overrides[get_auth_service] = override_get_auth_service
        app.dependency_overrides[get_account_service] = override_get_account_service
        app.dependency_overrides[get_ledger_service] = override_get_ledger_service
    except ImportError as e:
        print(f"Warning: Could not import dependencies: {e}")

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()
    if original_get_async_session:
        session_module.get_async_session = original_get_async_session

    app.dependency_overrides.clear()


@pytest.fixture
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def user_headers(user_token):
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def admin_token():
    from src.ebcom.core.token import create_access_token

    admin_user_id = uuid4()
    return create_access_token(str(admin_user_id))


@pytest.fixture
def user_token():
    from src.ebcom.core.token import create_access_token

    user_id = uuid4()
    return create_access_token(str(user_id))
