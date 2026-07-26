import os
from collections.abc import Generator

# Must set env before importing app modules that cache settings/engine.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-must-be-at-least-32b"
os.environ["EMAIL_DRY_RUN"] = "true"
os.environ["DEBUG"] = "true"
os.environ["REFRESH_COOKIE_SECURE"] = "false"

from app.core.config import get_settings

get_settings.cache_clear()

import app.core.database as database
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, get_db
from app.core.permissions import Role
from app.core.security import hash_password
from app.main import create_app
from app.models import Program, User
import app.models  # noqa: F401


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    database.engine = engine
    database.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = database.SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_user(db_session: Session) -> User:
    user = User(
        email="admin@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.ADMIN,
        profile_completed=True,
        first_name="Admin",
        last_name="User",
        times_visited=0,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def program(db_session: Session) -> Program:
    prog = Program(name="Test Program", number_of_weeks=8)
    db_session.add(prog)
    db_session.commit()
    db_session.refresh(prog)
    return prog


@pytest.fixture()
def participant_user(db_session: Session) -> User:
    user = User(
        email="user@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
        first_name="Pat",
        last_name="User",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def client_org_user(db_session: Session) -> User:
    user = User(
        email="client@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.CLIENT,
        profile_completed=True,
        first_name="Org",
        last_name="Client",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def auth_header(client: TestClient, email: str, password: str = "Password123!") -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}
