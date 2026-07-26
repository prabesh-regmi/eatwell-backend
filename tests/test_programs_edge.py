"""Program delete, recipe week patch, and assignment edge cases."""

from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import auth_header


def test_delete_program(client: TestClient, admin_user: User, program) -> None:
    admin = auth_header(client, "admin@example.com")
    deleted = client.delete(f"/api/v1/programs/{program.id}", headers=admin)
    assert deleted.status_code == 200, deleted.text
    assert client.get(f"/api/v1/programs/{program.id}", headers=admin).status_code == 404


def test_patch_program_recipe_week(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Week Patch"}
    ).json()["id"]
    assigned = client.post(
        f"/api/v1/programs/{program.id}/recipes",
        headers=admin,
        json={"recipe_id": recipe_id, "week": 1},
    )
    assert assigned.status_code == 200, assigned.text
    assignment_id = assigned.json()[0]["id"]

    patched = client.patch(
        f"/api/v1/programs/{program.id}/recipes/assignments/{assignment_id}",
        headers=admin,
        json={"week": 3},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["week"] == 3


def test_unassign_by_assignment_id(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Unassign By Id"}
    ).json()["id"]
    assigned = client.post(
        f"/api/v1/programs/{program.id}/recipes",
        headers=admin,
        json={"recipe_id": recipe_id, "week": 2},
    )
    assignment_id = assigned.json()[0]["id"]
    removed = client.delete(
        f"/api/v1/programs/{program.id}/recipes/assignments/{assignment_id}",
        headers=admin,
    )
    assert removed.status_code == 200, removed.text
    detail = client.get(f"/api/v1/programs/{program.id}", headers=admin)
    assert not any(r["id"] == assignment_id for r in detail.json().get("recipes", []))


def test_assign_unknown_recipe_404(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.post(
        f"/api/v1/programs/{program.id}/recipes",
        headers=admin,
        json={"recipe_id": "missing-recipe", "week": 1},
    )
    assert res.status_code == 404


def test_assign_unknown_client_404(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    res = client.post(
        f"/api/v1/programs/{program.id}/clients",
        headers=admin,
        json={"client_user_id": "missing-client"},
    )
    assert res.status_code == 404


def test_assign_week_exceeds_program_length(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Too Late"}
    ).json()["id"]
    res = client.post(
        f"/api/v1/programs/{program.id}/recipes",
        headers=admin,
        json={"recipe_id": recipe_id, "week": program.number_of_weeks + 1},
    )
    assert res.status_code == 400


def test_client_cannot_manage_programs(
    client: TestClient, client_org_user: User, program
) -> None:
    org = auth_header(client, "client@example.com")
    assert client.get("/api/v1/programs", headers=org).status_code == 403
    assert (
        client.post(
            "/api/v1/programs",
            headers=org,
            json={"name": "Nope", "number_of_weeks": 4},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/programs/{program.id}", headers=org).status_code == 403


def test_participant_cannot_manage_programs(
    client: TestClient, participant_user: User, program
) -> None:
    user = auth_header(client, "user@example.com")
    assert client.get(f"/api/v1/programs/{program.id}", headers=user).status_code == 403


def test_delete_missing_program_404(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    assert client.delete("/api/v1/programs/missing-prog", headers=admin).status_code == 404
