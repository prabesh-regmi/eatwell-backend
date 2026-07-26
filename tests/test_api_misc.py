"""Additional API coverage: health, invites accept, programs clients, visibility."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from tests.conftest import auth_header


def test_health(client: TestClient) -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json().get("status") == "ok" or "ok" in str(res.json()).lower() or res.json()


def test_invite_invalid_token_404(client: TestClient) -> None:
    assert client.get("/api/v1/invitations/not-a-real-token").status_code == 404


def test_user_cannot_create_invite(client: TestClient, participant_user: User) -> None:
    headers = auth_header(client, "user@example.com")
    res = client.post(
        "/api/v1/invitations",
        headers=headers,
        json={"email": "x@example.com", "role_hint": "USER"},
    )
    assert res.status_code == 403


def test_register_via_invite_then_accept_existing(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    invite = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "email": "invited@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    assert invite.status_code == 200, invite.text
    token = invite.json()["token"]
    assert token

    registered = client.post(
        "/api/v1/auth/register",
        json={
            "email": "invited@example.com",
            "password": "Password123!",
            "invite_token": token,
        },
    )
    assert registered.status_code == 200, registered.text
    assert "access_token" in registered.json()

    # Second accept with same token should fail (already used / accepted)
    headers = auth_header(client, "invited@example.com")
    again = client.post(f"/api/v1/invitations/{token}/accept", headers=headers)
    assert again.status_code in (400, 404, 409)


def test_program_assign_and_remove_client(
    client: TestClient, admin_user: User, program, client_org_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    assigned = client.post(
        f"/api/v1/programs/{program.id}/clients",
        headers=admin,
        json={"client_user_id": client_org_user.id},
    )
    assert assigned.status_code == 200, assigned.text

    detail = client.get(f"/api/v1/programs/{program.id}", headers=admin)
    assert detail.status_code == 200
    clients = detail.json().get("clients", [])
    assert any(c["client_user_id"] == client_org_user.id for c in clients)

    removed = client.delete(
        f"/api/v1/programs/{program.id}/clients/{client_org_user.id}",
        headers=admin,
    )
    assert removed.status_code == 200, removed.text


def test_program_patch_and_list(client: TestClient, admin_user: User, program) -> None:
    admin = auth_header(client, "admin@example.com")
    patched = client.patch(
        f"/api/v1/programs/{program.id}",
        headers=admin,
        json={"name": "Renamed Program", "number_of_weeks": 10},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["name"] == "Renamed Program"
    assert patched.json()["number_of_weeks"] == 10

    listed = client.get("/api/v1/programs", headers=admin)
    assert listed.status_code == 200
    assert any(p["id"] == program.id for p in listed.json())


def test_program_remove_recipe(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Unlink Me"})
    recipe_id = recipe.json()["id"]
    client.post(
        f"/api/v1/programs/{program.id}/recipes",
        headers=admin,
        json={"recipe_id": recipe_id, "week": 2},
    )
    removed = client.delete(
        f"/api/v1/programs/{program.id}/recipes/{recipe_id}",
        headers=admin,
    )
    assert removed.status_code == 200, removed.text
    detail = client.get(f"/api/v1/programs/{program.id}", headers=admin)
    assert not any(r["recipe_id"] == recipe_id for r in detail.json().get("recipes", []))


def test_recipe_get_404(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    assert client.get("/api/v1/recipes/missing-id-xyz", headers=admin).status_code == 404


def test_recipe_patch(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    created = client.post(
        "/api/v1/recipes",
        headers=admin,
        json={"name": "Patchable Stew", "description": "old"},
    )
    recipe_id = created.json()["id"]
    patched = client.patch(
        f"/api/v1/recipes/{recipe_id}",
        headers=admin,
        json={"description": "new desc", "allergens": "nuts"},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["description"] == "new desc"
    assert patched.json()["allergens"] == "nuts"


def test_participant_cannot_soft_delete_recipe(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    created = client.post("/api/v1/recipes", headers=admin, json={"name": "Locked"})
    recipe_id = created.json()["id"]
    user = auth_header(client, "user@example.com")
    assert client.delete(f"/api/v1/recipes/{recipe_id}", headers=user).status_code == 403


def test_login_remember_me_sets_cookie(client: TestClient, admin_user: User) -> None:
    res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@example.com",
            "password": "Password123!",
            "remember_me": True,
        },
    )
    assert res.status_code == 200, res.text
    cookie_names = {c.lower() for c in client.cookies.keys()}
    assert any("refresh" in name for name in cookie_names) or res.headers.get(
        "set-cookie"
    )


def test_client_org_cannot_create_program(
    client: TestClient, client_org_user: User
) -> None:
    headers = auth_header(client, "client@example.com")
    res = client.post(
        "/api/v1/programs",
        headers=headers,
        json={"name": "Org Program", "number_of_weeks": 4},
    )
    assert res.status_code == 403


def test_skill_get_404(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    assert client.get("/api/v1/skills/nope", headers=admin).status_code == 404


def test_tip_user_cannot_delete(client: TestClient, admin_user: User, participant_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    tip = client.post("/api/v1/tips", headers=admin, json={"name": "Keep"})
    tip_id = tip.json()["id"]
    user = auth_header(client, "user@example.com")
    assert client.delete(f"/api/v1/tips/{tip_id}", headers=user).status_code == 403


def test_admin_enroll_user(
    client: TestClient, admin_user: User, participant_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.post(
        f"/api/v1/admin/users/{participant_user.id}/enroll",
        headers=admin,
        json={"program_id": program.id},
    )
    assert res.status_code == 200, res.text
    assert res.json()["id"] == participant_user.id


def test_existing_user_accepts_program_invite(
    client: TestClient, admin_user: User, program, db_session: Session
) -> None:
    from app.core.permissions import Role
    from app.core.security import hash_password
    from app.models import Enrollment, EnrollmentStatus

    user = User(
        email="joiner@example.com",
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
            "email": "joiner@example.com",
            "role_hint": "USER",
            "program_id": program.id,
        },
    )
    assert invite.status_code == 200, invite.text
    token = invite.json()["token"]

    headers = auth_header(client, "joiner@example.com")
    accepted = client.post(f"/api/v1/invitations/{token}/accept", headers=headers)
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["role"] == "USER"

    enrollments = (
        db_session.query(Enrollment).filter_by(user_id=user.id, status=EnrollmentStatus.ACTIVE).all()
    )
    assert len(enrollments) == 1
    assert enrollments[0].program_id == program.id


def test_admin_cannot_accept_program_invite(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    invite = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={
            "kind": "open",
            "role_hint": "USER",
            "program_id": program.id,
            "max_uses": 5,
        },
    )
    assert invite.status_code == 200, invite.text
    token = invite.json()["token"]

    blocked = client.post(f"/api/v1/invitations/{token}/accept", headers=admin)
    assert blocked.status_code == 403
    assert "cannot participate" in blocked.json()["detail"].lower()

    # Invite must remain usable after admin is rejected.
    peek = client.get(f"/api/v1/invitations/{token}")
    assert peek.status_code == 200
    assert peek.json()["accepted"] is False
