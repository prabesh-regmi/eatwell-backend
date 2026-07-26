"""Skills, tips, favorites, ratings, notes, and admin user management."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from tests.conftest import auth_header


def test_skill_crud_admin_and_list_for_user(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    created = client.post(
        "/api/v1/skills",
        headers=admin,
        json={"name": "Knife Skills", "description": "Basics", "vimeo_id": "111"},
    )
    assert created.status_code == 200, created.text
    skill_id = created.json()["id"]

    listed = client.get("/api/v1/skills", headers=auth_header(client, "user@example.com"))
    assert listed.status_code == 200
    assert any(s["id"] == skill_id for s in listed.json())

    patched = client.patch(
        f"/api/v1/skills/{skill_id}",
        headers=admin,
        json={"description": "Updated basics"},
    )
    assert patched.status_code == 200
    assert patched.json()["description"] == "Updated basics"

    deleted = client.delete(f"/api/v1/skills/{skill_id}", headers=admin)
    assert deleted.status_code == 200
    assert deleted.json()["deleted_at"] is not None

    listed_after = client.get("/api/v1/skills", headers=auth_header(client, "user@example.com"))
    assert not any(s["id"] == skill_id for s in listed_after.json())


def test_user_cannot_create_skill(client: TestClient, participant_user: User) -> None:
    headers = auth_header(client, "user@example.com")
    res = client.post("/api/v1/skills", headers=headers, json={"name": "Nope"})
    assert res.status_code == 403


def test_tip_crud(client: TestClient, admin_user: User) -> None:
    headers = auth_header(client, "admin@example.com")
    created = client.post(
        "/api/v1/tips",
        headers=headers,
        json={"name": "Seasonality", "description": "Shop local"},
    )
    assert created.status_code == 200, created.text
    tip_id = created.json()["id"]

    got = client.get(f"/api/v1/tips/{tip_id}", headers=headers)
    assert got.status_code == 200
    assert got.json()["name"] == "Seasonality"

    deleted = client.delete(f"/api/v1/tips/{tip_id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted_at"] is not None


def test_favorite_toggle_and_list(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe = client.post(
        "/api/v1/recipes",
        headers=admin,
        json={"name": "Fav Soup"},
    )
    assert recipe.status_code == 200
    recipe_id = recipe.json()["id"]

    user = auth_header(client, "user@example.com")
    on = client.post(
        "/api/v1/favorites/toggle",
        headers=user,
        json={"target_type": "recipe", "target_id": recipe_id},
    )
    assert on.status_code == 200, on.text
    assert on.json()["favorited"] is True

    listed = client.get("/api/v1/favorites", headers=user)
    assert listed.status_code == 200
    assert any(f["target_id"] == recipe_id for f in listed.json())

    off = client.post(
        "/api/v1/favorites/toggle",
        headers=user,
        json={"target_type": "recipe", "target_id": recipe_id},
    )
    assert off.status_code == 200
    assert off.json()["favorited"] is False


def test_rating_upsert(client: TestClient, admin_user: User, participant_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe = client.post(
        "/api/v1/recipes",
        headers=admin,
        json={"name": "Rated Bowl"},
    )
    recipe_id = recipe.json()["id"]
    user = auth_header(client, "user@example.com")

    r1 = client.put(
        "/api/v1/ratings",
        headers=user,
        json={"recipe_id": recipe_id, "stars": 4.0},
    )
    assert r1.status_code == 200, r1.text
    assert r1.json()["stars"] == 4.0

    r2 = client.put(
        "/api/v1/ratings",
        headers=user,
        json={"recipe_id": recipe_id, "stars": 5.0},
    )
    assert r2.status_code == 200
    assert r2.json()["stars"] == 5.0


def test_rating_rejects_out_of_range(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "X"})
    recipe_id = recipe.json()["id"]
    user = auth_header(client, "user@example.com")
    res = client.put(
        "/api/v1/ratings",
        headers=user,
        json={"recipe_id": recipe_id, "stars": 9.0},
    )
    assert res.status_code == 422


def test_notes_crud(client: TestClient, admin_user: User, participant_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Noteable"})
    recipe_id = recipe.json()["id"]
    user = auth_header(client, "user@example.com")

    created = client.post(
        "/api/v1/notes",
        headers=user,
        json={"recipe_id": recipe_id, "body": "Try less salt"},
    )
    assert created.status_code == 200, created.text
    note_id = created.json()["id"]

    listed = client.get(f"/api/v1/notes?recipe_id={recipe_id}", headers=user)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    updated = client.patch(
        f"/api/v1/notes/{note_id}",
        headers=user,
        json={"body": "Try more herbs"},
    )
    assert updated.status_code == 200
    assert updated.json()["body"] == "Try more herbs"

    deleted = client.delete(f"/api/v1/notes/{note_id}", headers=user)
    assert deleted.status_code == 200


def test_admin_users_search_and_role_update(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    search = client.get("/api/v1/admin/users?q=user@", headers=admin)
    assert search.status_code == 200, search.text
    assert search.json()["total"] >= 1

    patched = client.patch(
        f"/api/v1/admin/users/{participant_user.id}",
        headers=admin,
        json={"role": "CLIENT"},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["role"] == "CLIENT"


def test_non_admin_cannot_list_users(client: TestClient, participant_user: User) -> None:
    headers = auth_header(client, "user@example.com")
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403


def test_invite_public_get(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    invite = client.post(
        "/api/v1/invitations",
        headers=admin,
        json={"email": "newone@example.com", "role_hint": "USER", "program_id": program.id},
    )
    token = invite.json()["token"]
    pub = client.get(f"/api/v1/invitations/{token}")
    assert pub.status_code == 200
    assert pub.json()["email"] == "newone@example.com"
    assert pub.json()["accepted"] is False


def test_recipe_hard_delete(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    from app.models import Recipe

    admin = auth_header(client, "admin@example.com")
    created = client.post("/api/v1/recipes", headers=admin, json={"name": "Hard Delete Me"})
    recipe_id = created.json()["id"]
    client.delete(f"/api/v1/recipes/{recipe_id}", headers=admin)
    hard = client.delete(f"/api/v1/recipes/{recipe_id}/hard", headers=admin)
    assert hard.status_code == 200, hard.text
    db_session.expire_all()
    assert db_session.get(Recipe, recipe_id) is None


def test_recipe_duplicate_name_guard(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    first = client.post("/api/v1/recipes", headers=admin, json={"name": "Unique Name Soup"})
    assert first.status_code == 200
    second = client.post("/api/v1/recipes", headers=admin, json={"name": "Unique Name Soup"})
    assert second.status_code in (400, 409)


def test_program_assign_recipe(
    client: TestClient, admin_user: User, program
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Week One Salad"})
    recipe_id = recipe.json()["id"]
    assigned = client.post(
        f"/api/v1/programs/{program.id}/recipes",
        headers=admin,
        json={"recipe_id": recipe_id, "week": 1},
    )
    assert assigned.status_code == 200, assigned.text
    detail = client.get(f"/api/v1/programs/{program.id}", headers=admin)
    assert detail.status_code == 200
    assert any(r["recipe_id"] == recipe_id for r in detail.json().get("recipes", []))


def test_note_ownership_isolation(
    client: TestClient, admin_user: User, participant_user: User, db_session: Session
) -> None:
    from app.core.permissions import Role
    from app.core.security import hash_password

    other = User(
        email="other-noter@example.com",
        hashed_password=hash_password("Password123!"),
        role=Role.USER,
        profile_completed=True,
    )
    db_session.add(other)
    db_session.commit()

    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Private Notes"}
    ).json()["id"]
    owner = auth_header(client, "user@example.com")
    note_id = client.post(
        "/api/v1/notes",
        headers=owner,
        json={"recipe_id": recipe_id, "body": "mine only"},
    ).json()["id"]

    stranger = auth_header(client, "other-noter@example.com")
    assert (
        client.patch(
            f"/api/v1/notes/{note_id}",
            headers=stranger,
            json={"body": "hijack"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/notes/{note_id}", headers=stranger).status_code == 404
    # Owner still has the note
    listed = client.get(f"/api/v1/notes?recipe_id={recipe_id}", headers=owner)
    assert len(listed.json()) == 1


def test_favorite_toggle_idempotent_cycle(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Toggle Cycle"}
    ).json()["id"]
    user = auth_header(client, "user@example.com")
    payload = {"target_type": "recipe", "target_id": recipe_id}

    assert client.post("/api/v1/favorites/toggle", headers=user, json=payload).json()[
        "favorited"
    ] is True
    recipe_after_on = client.get(f"/api/v1/recipes/{recipe_id}", headers=admin).json()
    assert recipe_after_on["num_favorites"] == 1

    assert client.post("/api/v1/favorites/toggle", headers=user, json=payload).json()[
        "favorited"
    ] is False
    recipe_after_off = client.get(f"/api/v1/recipes/{recipe_id}", headers=admin).json()
    assert recipe_after_off["num_favorites"] == 0

    assert client.post("/api/v1/favorites/toggle", headers=user, json=payload).json()[
        "favorited"
    ] is True


def test_rating_half_star_and_reject_quarter(
    client: TestClient, admin_user: User, participant_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Half Stars"}
    ).json()["id"]
    user = auth_header(client, "user@example.com")

    ok = client.put(
        "/api/v1/ratings",
        headers=user,
        json={"recipe_id": recipe_id, "stars": 3.5},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["stars"] == 3.5

    bad = client.put(
        "/api/v1/ratings",
        headers=user,
        json={"recipe_id": recipe_id, "stars": 3.25},
    )
    assert bad.status_code == 400
