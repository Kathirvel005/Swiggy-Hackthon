"""Pytest fixtures using an isolated temporary SQLite test database."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).resolve().parent / "test_groupbite.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["ENVIRONMENT"] = "test"
os.environ["OPENAI_API_KEY"] = ""

from app.core.rate_limit import ai_rate_limiter, auth_rate_limiter  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.seed import seed_database  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield
    engine.dispose()
    for suffix in ("", "-wal", "-shm"):
        p = Path(f"{TEST_DB_PATH}{suffix}")
        if p.exists():
            p.unlink()


@pytest.fixture(autouse=True)
def reset_rate_limiters():
    auth_rate_limiter.reset()
    ai_rate_limiter.reset()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
