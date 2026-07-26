"""Invitation list, delete, expiry, and reuse edge cases."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Invitation, User
from tests.conftest import auth_header


def test_list_invitations_admin(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    created = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "email": "listed@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    assert created.status_code == 200, created.text
    invite_id = created.json()["id"]

    listed = client.get("/api/v1/invitations", headers=admin)
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert any(i["id"] == invite_id for i in items)


def test_non_admin_cannot_list_invitations(
    client: TestClient, participant_user: User
) -> None:
    user = auth_header(client, "user@example.com")
    assert client.get("/api/v1/invitations", headers=user).status_code == 403


def test_delete_open_invitation_then_token_404(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    created = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "kind": "open",
            "role_hint": "USER",
            "program_id": program.id,
            "max_uses": 3,
        },
    )
    assert created.status_code == 200, created.text
    invite_id = created.json()["id"]
    token = created.json()["token"]

    assert client.get(f"/api/v1/invitations/{token}").status_code == 200

    deleted = client.delete(f"/api/v1/invitations/manage/{invite_id}", headers=admin)
    assert deleted.status_code == 200, deleted.text
    assert client.get(f"/api/v1/invitations/{token}").status_code == 404


def test_cannot_delete_email_invitation(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    created = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "email": "locked@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    invite_id = created.json()["id"]
    blocked = client.delete(f"/api/v1/invitations/manage/{invite_id}", headers=admin)
    assert blocked.status_code == 403


def test_expired_invitation_gone(
    client: TestClient, admin_user: User, program, db_session: Session
) -> None:
    admin = auth_header(client, "admin@example.com")
    created = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "email": "expired@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    assert created.status_code == 200, created.text
    token = created.json()["token"]
    invite_id = created.json()["id"]

    db_session.expire_all()
    row = db_session.get(Invitation, invite_id)
    assert row is not None
    row.expires_at = datetime.now(UTC) - timedelta(hours=1)
    db_session.commit()

    assert client.get(f"/api/v1/invitations/{token}").status_code == 410
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": "expired@example.com",
            "password": "Password123!",
            "invite_token": token,
        },
    )
    assert register.status_code == 410


def test_double_accept_email_invite_conflicts(
    client: TestClient, admin_user: User, program, db_session: Session
) -> None:
    from app.core.permissions import Role
    from app.core.security import hash_password

    user = User(
        email="once@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    db_session.add(user)
    db_session.commit()

    admin = auth_header(client, "admin@example.com")
    invite = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "email": "once@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    token = invite.json()["token"]
    headers = auth_header(client, "once@example.com")
    first = client.post(f"/api/v1/invitations/{token}/accept", headers=headers)
    assert first.status_code == 200, first.text

    second = client.post(f"/api/v1/invitations/{token}/accept", headers=headers)
    assert second.status_code == 409


def test_open_invite_exhausted_max_uses(
    client: TestClient, admin_user: User, program, db_session: Session
) -> None:
    from app.core.permissions import Role
    from app.core.security import hash_password

    admin = auth_header(client, "admin@example.com")
    invite = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "kind": "open",
            "role_hint": "USER",
            "program_id": program.id,
            "max_uses": 1,
        },
    )
    assert invite.status_code == 200, invite.text
    token = invite.json()["token"]

    u1 = User(
        email="open1@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    u2 = User(
        email="open2@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    db_session.add_all([u1, u2])
    db_session.commit()

    first = client.post(
        f"/api/v1/invitations/{token}/accept",
        headers=auth_header(client, "open1@example.com"),
    )
    assert first.status_code == 200, first.text

    second = client.post(
        f"/api/v1/invitations/{token}/accept",
        headers=auth_header(client, "open2@example.com"),
    )
    assert second.status_code == 409


def test_delete_missing_invitation_404(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    assert (
        client.delete("/api/v1/invitations/manage/missing-id", headers=admin).status_code
        == 404
    )


def test_user_invite_requires_program(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={"email": "noprog@example.com", "role_hint": "USER"},
    )
    assert res.status_code == 400
