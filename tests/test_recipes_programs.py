from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.core.security import hash_password
from app.models import Recipe, User


def _auth_header(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_recipe_soft_delete_and_restore(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    headers = _auth_header(client, "admin@example.com", "Password123!")
    created = client.post(
        "/api/v1/recipes",
        headers=headers,
        json={"name": "Restore Me Soup", "description": "temp"},
    )
    assert created.status_code == 200, created.text
    recipe_id = created.json()["id"]

    deleted = client.delete(f"/api/v1/recipes/{recipe_id}", headers=headers)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted_at"] is not None

    db_session.expire_all()
    row = db_session.get(Recipe, recipe_id)
    assert row is not None
    assert row.deleted_at is not None

    trash = client.get("/api/v1/recipes?scope=trash", headers=headers)
    assert trash.status_code == 200
    assert any(r["id"] == recipe_id for r in trash.json())

    restored = client.post(f"/api/v1/recipes/{recipe_id}/restore", headers=headers)
    assert restored.status_code == 200, restored.text
    assert restored.json()["deleted_at"] is None

    db_session.expire_all()
    row = db_session.get(Recipe, recipe_id)
    assert row is not None
    assert row.deleted_at is None


def test_admin_can_create_program(client: TestClient, admin_user: User) -> None:
    headers = _auth_header(client, "admin@example.com", "Password123!")
    res = client.post(
        "/api/v1/programs",
        headers=headers,
        json={
            "name": "Admin Program",
            "number_of_weeks": 6,
            "start_at": "2026-03-01T00:00:00Z",
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["name"] == "Admin Program"
    assert body["number_of_weeks"] == 6
    assert body["start_at"] is not None
    assert body["recipe_count"] == 0
    assert body["client_count"] == 0

    listed = client.get("/api/v1/programs", headers=headers)
    assert listed.status_code == 200
    match = next(p for p in listed.json() if p["id"] == body["id"])
    assert match["number_of_weeks"] == 6
    assert match["start_at"] is not None
    assert "recipe_count" in match
    assert "client_count" in match


def test_user_cannot_create_program(client: TestClient, db_session: Session) -> None:
    user = User(
        email="plain-user@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    db_session.add(user)
    db_session.commit()

    headers = _auth_header(client, "plain-user@example.com", "Password123!")
    res = client.post(
        "/api/v1/programs",
        headers=headers,
        json={"name": "Nope", "number_of_weeks": 4},
    )
    assert res.status_code == 403
