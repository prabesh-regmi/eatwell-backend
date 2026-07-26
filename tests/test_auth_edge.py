"""Auth edge cases: login, profile, logout, forgot/reset, me without token."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.core.security import hash_password
from app.models import PasswordResetToken, User
from tests.conftest import auth_header


def test_login_rejects_unknown_email(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Password123!"},
    )
    assert res.status_code == 401


def test_login_rejects_wrong_password(client: TestClient, admin_user: User) -> None:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "WrongPass99!"},
    )
    assert res.status_code == 401


def test_login_rejects_short_password_validation(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "short"},
    )
    assert res.status_code == 422


def test_me_requires_auth(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_rejects_garbage_bearer(client: TestClient) -> None:
    res = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert res.status_code == 401


def test_refresh_without_cookie(client: TestClient) -> None:
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_logout_clears_refresh_cookie(client: TestClient, admin_user: User) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "Password123!", "remember_me": True},
    )
    assert login.status_code == 200
    assert "eatwell_refresh" in login.cookies

    out = client.post("/api/v1/auth/logout")
    assert out.status_code == 200
    refresh = client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 401


def test_complete_profile(client: TestClient, participant_user: User) -> None:
    headers = auth_header(client, "user@example.com")
    res = client.patch(
        "/api/v1/auth/me/profile",
        headers=headers,
        json={
            "first_name": "Pat",
            "last_name": "Updated",
            "phone": "+14155552671",
            "delivery_address": "123 Main St",
            "photo_url": "users/abc/avatar.png",
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["last_name"] == "Updated"
    assert body["profile_completed"] is True
    assert body["phone"] == "+14155552671"
    assert body["photo_url"] == "users/abc/avatar.png"


def test_complete_profile_validation(client: TestClient, participant_user: User) -> None:
    headers = auth_header(client, "user@example.com")
    res = client.patch(
        "/api/v1/auth/me/profile",
        headers=headers,
        json={"first_name": "", "last_name": "X", "phone": "123", "delivery_address": "a"},
    )
    assert res.status_code == 422


def test_change_password_requires_different_new(
    client: TestClient, admin_user: User
) -> None:
    headers = auth_header(client, "admin@example.com")
    res = client.post(
        "/api/v1/auth/me/password",
        headers=headers,
        json={"current_password": "Password123!", "new_password": "Password123!"},
    )
    assert res.status_code == 400


def test_forgot_password_always_succeeds(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "missing@example.com"},
    )
    assert res.status_code == 200


def test_forgot_and_reset_password_flow(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "admin@example.com"},
    )
    assert forgot.status_code == 200

    rows = db_session.query(PasswordResetToken).filter_by(user_id=admin_user.id).all()
    assert len(rows) >= 1

    # Use service token creation path: register a known raw token via repository is hard;
    # instead reset with invalid token and assert 400, then plant a valid one.
    bad = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "invalid-token-value", "password": "NewerPass1!"},
    )
    assert bad.status_code == 400

    # Plant a reset token using AuthService internals through forgot again after hashing raw
    from app.services.auth import AuthService, _hash_token
    import secrets
    from datetime import UTC, datetime, timedelta

    raw = secrets.token_urlsafe(32)
    row = PasswordResetToken(
        user_id=admin_user.id,
        token_hash=_hash_token(raw),
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    db_session.add(row)
    db_session.commit()

    ok = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw, "password": "ResetPass99!"},
    )
    assert ok.status_code == 200, ok.text

    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "admin@example.com", "password": "Password123!"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "admin@example.com", "password": "ResetPass99!"},
        ).status_code
        == 200
    )


def test_register_rejects_email_mismatch(
    client: TestClient, admin_user: User, program
) -> None:
    headers = auth_header(client, "admin@example.com")
    invite = client.post(
        "/api/v1/invitations",
        headers=headers,
        json={"email": "invitee@example.com", "role_hint": "USER", "program_id": program.id},
    )
    assert invite.status_code == 200
    token = invite.json()["token"]

    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "other@example.com",
            "password": "Password123!",
            "invite_token": token,
        },
    )
    assert res.status_code == 400


def test_register_rejects_duplicate_email(
    client: TestClient, admin_user: User, program, db_session: Session
) -> None:
    existing = User(
        email="dup@example.com",
        hashed_password=hash_password("Password123!"),
        role="USER",
        profile_completed=False,
    )
    # role must be Role enum
    existing.role = Role.USER
    db_session.add(existing)
    db_session.commit()

    headers = auth_header(client, "admin@example.com")
    invite = client.post(
        "/api/v1/invitations",
        headers=headers,
        json={"email": "dup@example.com", "role_hint": "USER", "program_id": program.id},
    )
    assert invite.status_code == 200
    token = invite.json()["token"]

    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@example.com",
            "password": "Password123!",
            "invite_token": token,
        },
    )
    assert res.status_code == 409


def test_delete_account_participant(
    client: TestClient, participant_user: User, db_session: Session
) -> None:
    headers = auth_header(client, "user@example.com")
    res = client.delete("/api/v1/auth/me", headers=headers)
    assert res.status_code == 200
    assert res.json()["message"] == "Account deleted"
    db_session.expire_all()
    assert db_session.get(User, participant_user.id) is None
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "Password123!"},
        ).status_code
        == 401
    )


def test_delete_account_blocks_last_admin(client: TestClient, admin_user: User) -> None:
    headers = auth_header(client, "admin@example.com")
    res = client.delete("/api/v1/auth/me", headers=headers)
    assert res.status_code == 409
    assert "last admin" in res.json()["detail"].lower()


def test_delete_account_admin_when_another_exists(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    other = User(
        email="admin2@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.ADMIN,
        profile_completed=True,
    )
    db_session.add(other)
    db_session.commit()

    headers = auth_header(client, "admin@example.com")
    res = client.delete("/api/v1/auth/me", headers=headers)
    assert res.status_code == 200
    db_session.expire_all()
    assert db_session.get(User, admin_user.id) is None


def test_refresh_fails_after_logout(client: TestClient, admin_user: User) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    assert client.post("/api/v1/auth/refresh").status_code == 200

    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 200
    assert client.post("/api/v1/auth/refresh").status_code in (401, 403)


def test_refresh_rotates_access_token(client: TestClient, admin_user: User) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "Password123!"},
    )
    first = login.json()["access_token"]
    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200, refreshed.text
    second = refreshed.json()["access_token"]
    assert second
    # New access token should authenticate /me
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {second}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "admin@example.com"
    assert first  # login issued a token (may equal or differ depending on timing)


def test_reset_password_rejects_expired_token(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    import secrets
    from datetime import UTC, datetime, timedelta

    from app.models import PasswordResetToken
    from app.services.auth import _hash_token

    raw = secrets.token_urlsafe(32)
    row = PasswordResetToken(
        user_id=admin_user.id,
        token_hash=_hash_token(raw),
        expires_at=datetime.now(UTC) - timedelta(hours=1),
    )
    db_session.add(row)
    db_session.commit()

    res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw, "password": "ExpiredPass1!"},
    )
    assert res.status_code == 400


def test_reset_password_rejects_used_token(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    import secrets
    from datetime import UTC, datetime, timedelta

    from app.models import PasswordResetToken
    from app.services.auth import _hash_token

    raw = secrets.token_urlsafe(32)
    row = PasswordResetToken(
        user_id=admin_user.id,
        token_hash=_hash_token(raw),
        expires_at=datetime.now(UTC) + timedelta(hours=1),
        used_at=datetime.now(UTC),
    )
    db_session.add(row)
    db_session.commit()

    res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw, "password": "UsedPass1!!"},
    )
    assert res.status_code == 400
