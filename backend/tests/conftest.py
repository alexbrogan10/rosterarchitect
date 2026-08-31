"""Pytest fixtures: a dedicated test database seeded once per session with
the same synthetic dataset the app ships with, plus a FastAPI TestClient
wired to it."""
import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:rosteriq_dev@localhost:5432/rosteriq_test",
)

from app.database import Base, get_db  # noqa: E402
from app.ingestion.load_csv import run_pipeline  # noqa: E402
from app.main import app  # noqa: E402

TEST_DATABASE_URL = os.environ["DATABASE_URL"]
engine = create_engine(TEST_DATABASE_URL)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def seeded_database():
    Base.metadata.create_all(bind=engine)
    run_pipeline(echo=False)
    yield


@pytest.fixture()
def db_session(seeded_database):
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(seeded_database):
    def _override_get_db():
        session = TestSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    from fastapi.testclient import TestClient
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
