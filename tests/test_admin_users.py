"""Admin user search, role update, enroll, delete, and bulk-delete edges."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.core.security import hash_password
from app.models import User
from tests.conftest import auth_header


def test_admin_search_pagination(
    client: TestClient, admin_user: User, participant_user: User, client_org_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    page = client.get("/api/v1/admin/users?limit=1&offset=0", headers=admin)
    assert page.status_code == 200, page.text
    body = page.json()
    assert body["total"] >= 3
    assert len(body["items"]) == 1

    filtered = client.get("/api/v1/admin/users?q=client@", headers=admin)
    assert filtered.status_code == 200
    assert filtered.json()["total"] >= 1
    assert all("client@" in u["email"] for u in filtered.json()["items"])


def test_admin_delete_user(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    victim = User(
        email="victim@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    db_session.add(victim)
    db_session.commit()
    db_session.refresh(victim)

    admin = auth_header(client, "admin@example.com")
    deleted = client.delete(f"/api/v1/admin/users/{victim.id}", headers=admin)
    assert deleted.status_code == 200, deleted.text
    db_session.expire_all()
    assert db_session.get(User, victim.id) is None


def test_admin_cannot_delete_self(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.delete(f"/api/v1/admin/users/{admin_user.id}", headers=admin)
    assert res.status_code == 400
    assert "own" in res.json()["detail"].lower()


def test_bulk_delete_users(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    a = User(
        email="bulk-a@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    b = User(
        email="bulk-b@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.CLIENT,
        profile_completed=True,
    )
    db_session.add_all([a, b])
    db_session.commit()
    db_session.refresh(a)
    db_session.refresh(b)

    admin = auth_header(client, "admin@example.com")
    res = client.post(
        "/api/v1/admin/users/bulk-delete",
        headers=admin,
        json={"ids": [a.id, b.id, a.id]},
    )
    assert res.status_code == 200, res.text
    assert "2" in res.json()["message"]
    db_session.expire_all()
    assert db_session.get(User, a.id) is None
    assert db_session.get(User, b.id) is None


def test_bulk_delete_rejects_self(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.post(
        "/api/v1/admin/users/bulk-delete",
        headers=admin,
        json={"ids": [participant_user.id, admin_user.id]},
    )
    assert res.status_code == 400
    assert "own account" in res.json()["detail"].lower()


def test_bulk_delete_empty_selection(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.post(
        "/api/v1/admin/users/bulk-delete",
        headers=admin,
        json={"ids": []},
    )
    assert res.status_code in (400, 422)


def test_enroll_non_user_rejected(
    client: TestClient, admin_user: User, client_org_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.post(
        f"/api/v1/admin/users/{client_org_user.id}/enroll",
        headers=admin,
        json={"program_id": program.id},
    )
    assert res.status_code == 400


def test_enroll_twice_conflicts(
    client: TestClient, admin_user: User, participant_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    first = client.post(
        f"/api/v1/admin/users/{participant_user.id}/enroll",
        headers=admin,
        json={"program_id": program.id},
    )
    assert first.status_code == 200, first.text
    second = client.post(
        f"/api/v1/admin/users/{participant_user.id}/enroll",
        headers=admin,
        json={"program_id": program.id},
    )
    assert second.status_code == 409


def test_non_admin_forbidden_on_admin_user_routes(
    client: TestClient, participant_user: User, program
) -> None:
    user = auth_header(client, "user@example.com")
    assert client.get("/api/v1/admin/users", headers=user).status_code == 403
    assert (
        client.patch(
            f"/api/v1/admin/users/{participant_user.id}",
            headers=user,
            json={"role": "CLIENT"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/admin/users/{participant_user.id}/enroll",
            headers=user,
            json={"program_id": program.id},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/admin/users/{participant_user.id}",
            headers=user,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/admin/users/bulk-delete",
            headers=user,
            json={"ids": [participant_user.id]},
        ).status_code
        == 403
    )


def test_delete_missing_user_404(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    assert client.delete("/api/v1/admin/users/missing-user", headers=admin).status_code == 404
