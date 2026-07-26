from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.core.security import hash_password
from app.models import Enrollment, EnrollmentStatus, User


def _auth_header(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client: TestClient) -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_invite_register_login_me(
    client: TestClient, admin_user: User, program, db_session: Session
) -> None:
    admin_headers = _auth_header(client, "admin@example.com", "Password123!")
    invite = client.post(
        "/api/v1/invitations",
        headers=admin_headers,
        json={
            "email": "user@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    assert invite.status_code == 200, invite.text
    token = invite.json()["token"]
    assert token

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "Password123!",
            "invite_token": token,
        },
    )
    assert reg.status_code == 200, reg.text
    access = reg.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "user@example.com"
    assert body["role"] == "USER"
    assert "home:participant" in body["permissions"]
    assert body["profile_completed"] is False

    enrollments = db_session.query(Enrollment).filter_by(user_id=body["id"]).all()
    assert len(enrollments) == 1
    assert enrollments[0].status == EnrollmentStatus.ACTIVE


def test_reject_second_active_enrollment(
    client: TestClient, admin_user: User, program, db_session: Session
) -> None:
    user = User(
        email="enrolled@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    db_session.add(user)
    db_session.flush()
    db_session.add(
        Enrollment(user_id=user.id, program_id=program.id, status=EnrollmentStatus.ACTIVE)
    )
    db_session.commit()

    admin_headers = _auth_header(client, "admin@example.com", "Password123!")
    invite = client.post(
        "/api/v1/invitations",
        headers=admin_headers,
        json={
            "email": "enrolled@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    assert invite.status_code == 200
    token = invite.json()["token"]

    headers = _auth_header(client, "enrolled@example.com", "Password123!")
    accept = client.post(f"/api/v1/invitations/{token}/accept", headers=headers)
    assert accept.status_code == 409


def test_non_admin_cannot_create_invite(
    client: TestClient, program, db_session: Session
) -> None:
    user = User(
        email="plain@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    db_session.add(user)
    db_session.commit()
    headers = _auth_header(client, "plain@example.com", "Password123!")
    res = client.post(
        "/api/v1/invitations",
        headers=headers,
        json={"email": "x@example.com", "role_hint": "USER", "program_id": program.id},
    )
    assert res.status_code == 403


def test_refresh_cookie(client: TestClient, admin_user: User) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "Password123!", "remember_me": True},
    )
    assert login.status_code == 200
    assert "eatwell_refresh" in login.cookies
    set_cookie = login.headers.get("set-cookie", "")
    assert "Max-Age=" in set_cookie
    refresh = client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 200
    assert "access_token" in refresh.json()


def test_login_without_remember_is_session_cookie(client: TestClient, admin_user: User) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "Password123!", "remember_me": False},
    )
    assert login.status_code == 200
    assert "eatwell_refresh" in login.cookies
    set_cookie = login.headers.get("set-cookie", "")
    assert "Max-Age=" not in set_cookie
    refresh = client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 200


def test_change_password(client: TestClient, admin_user: User) -> None:
    headers = _auth_header(client, "admin@example.com", "Password123!")
    bad = client.post(
        "/api/v1/auth/me/password",
        headers=headers,
        json={"current_password": "WrongPass1!", "new_password": "NewPassword1!"},
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/v1/auth/me/password",
        headers=headers,
        json={"current_password": "Password123!", "new_password": "NewPassword1!"},
    )
    assert ok.status_code == 200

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
            json={"email": "admin@example.com", "password": "NewPassword1!"},
        ).status_code
        == 200
    )


def test_guide_progress_upsert(client: TestClient, admin_user: User) -> None:
    headers = _auth_header(client, "admin@example.com", "Password123!")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json().get("guides") == {}

    put = client.put(
        "/api/v1/auth/me/guides/sidebar_nav",
        headers=headers,
        json={"status": "skipped", "version": 1},
    )
    assert put.status_code == 200, put.text
    guides = put.json()["guides"]
    assert guides["sidebar_nav"]["status"] == "skipped"
    assert guides["sidebar_nav"]["version"] == 1

    put2 = client.put(
        "/api/v1/auth/me/guides/upload_tabs",
        headers=headers,
        json={"status": "completed", "version": 1},
    )
    assert put2.status_code == 200, put2.text
    guides2 = put2.json()["guides"]
    assert guides2["sidebar_nav"]["status"] == "skipped"
    assert guides2["upload_tabs"]["status"] == "completed"

    bad = client.put(
        "/api/v1/auth/me/guides/Bad-Key!",
        headers=headers,
        json={"status": "completed", "version": 1},
    )
    assert bad.status_code == 422

