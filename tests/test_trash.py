"""Trash soft-delete, restore, purge, and unified trash API tests."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Recipe, Skill, Tip, User
from tests.conftest import auth_header


def _admin(client: TestClient) -> dict[str, str]:
    return auth_header(client, "admin@example.com")


def test_skill_soft_delete_and_restore(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    created = client.post(
        "/api/v1/skills", headers=admin,
        json={"name": "Chopping", "description": "Basics"},
    )
    skill_id = created.json()["id"]

    deleted = client.delete(f"/api/v1/skills/{skill_id}", headers=admin)
    assert deleted.status_code == 200
    assert deleted.json()["deleted_at"] is not None
    assert deleted.json()["deleted_by_user_id"] == admin_user.id

    get_active = client.get(f"/api/v1/skills/{skill_id}", headers=admin)
    assert get_active.status_code == 404

    restored = client.post(f"/api/v1/skills/{skill_id}/restore", headers=admin)
    assert restored.status_code == 200
    assert restored.json()["deleted_at"] is None
    assert restored.json()["deleted_by_user_id"] is None

    get_back = client.get(f"/api/v1/skills/{skill_id}", headers=admin)
    assert get_back.status_code == 200


def test_tip_soft_delete_and_restore(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    created = client.post(
        "/api/v1/tips", headers=admin,
        json={"name": "Seasonal Eating"},
    )
    tip_id = created.json()["id"]

    deleted = client.delete(f"/api/v1/tips/{tip_id}", headers=admin)
    assert deleted.status_code == 200
    assert deleted.json()["deleted_at"] is not None

    restored = client.post(f"/api/v1/tips/{tip_id}/restore", headers=admin)
    assert restored.status_code == 200
    assert restored.json()["deleted_at"] is None


def test_skill_hard_delete(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    admin = _admin(client)
    created = client.post(
        "/api/v1/skills", headers=admin,
        json={"name": "To Be Purged"},
    )
    skill_id = created.json()["id"]
    client.delete(f"/api/v1/skills/{skill_id}", headers=admin)

    hard = client.delete(f"/api/v1/skills/{skill_id}/hard", headers=admin)
    assert hard.status_code == 200
    db_session.expire_all()
    assert db_session.get(Skill, skill_id) is None


def test_tip_hard_delete(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    admin = _admin(client)
    created = client.post(
        "/api/v1/tips", headers=admin,
        json={"name": "To Be Purged Tip"},
    )
    tip_id = created.json()["id"]
    client.delete(f"/api/v1/tips/{tip_id}", headers=admin)

    hard = client.delete(f"/api/v1/tips/{tip_id}/hard", headers=admin)
    assert hard.status_code == 200
    db_session.expire_all()
    assert db_session.get(Tip, tip_id) is None


def test_trash_list_unified(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)

    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Trash Soup"})
    recipe_id = recipe.json()["id"]
    client.delete(f"/api/v1/recipes/{recipe_id}", headers=admin)

    skill = client.post("/api/v1/skills", headers=admin, json={"name": "Trash Skill"})
    skill_id = skill.json()["id"]
    client.delete(f"/api/v1/skills/{skill_id}", headers=admin)

    tip = client.post("/api/v1/tips", headers=admin, json={"name": "Trash Tip"})
    tip_id = tip.json()["id"]
    client.delete(f"/api/v1/tips/{tip_id}", headers=admin)

    resp = client.get("/api/v1/trash", headers=admin)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) >= 3
    types = {item["type"] for item in data["items"]}
    assert types == {"recipe", "skill", "tip"}
    assert len(data["deleters"]) >= 1

    resp_recipe = client.get("/api/v1/trash?type=recipe", headers=admin)
    assert resp_recipe.status_code == 200
    assert all(i["type"] == "recipe" for i in resp_recipe.json()["items"])

    resp_skill = client.get("/api/v1/trash?type=skill", headers=admin)
    assert all(i["type"] == "skill" for i in resp_skill.json()["items"])


def test_trash_get_detail(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Detail Soup"})
    recipe_id = recipe.json()["id"]
    client.delete(f"/api/v1/recipes/{recipe_id}", headers=admin)

    detail = client.get(f"/api/v1/trash/recipe/{recipe_id}", headers=admin)
    assert detail.status_code == 200
    assert detail.json()["id"] == recipe_id
    assert detail.json()["type"] == "recipe"
    assert detail.json()["purge_after"] is not None


def test_trash_restore_single_endpoint(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    skill = client.post("/api/v1/skills", headers=admin, json={"name": "Restore Me Skill"})
    skill_id = skill.json()["id"]
    client.delete(f"/api/v1/skills/{skill_id}", headers=admin)

    restored = client.post(f"/api/v1/trash/skill/{skill_id}/restore", headers=admin)
    assert restored.status_code == 200
    assert restored.json()["type"] == "skill"


def test_trash_bulk_restore(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    r = client.post("/api/v1/recipes", headers=admin, json={"name": "Bulk R"})
    rid = r.json()["id"]
    client.delete(f"/api/v1/recipes/{rid}", headers=admin)

    s = client.post("/api/v1/skills", headers=admin, json={"name": "Bulk S"})
    sid = s.json()["id"]
    client.delete(f"/api/v1/skills/{sid}", headers=admin)

    resp = client.post(
        "/api/v1/trash/restore", headers=admin,
        json={"items": [{"type": "recipe", "id": rid}, {"type": "skill", "id": sid}]},
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_trash_hard_delete_endpoint(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    admin = _admin(client)
    tip = client.post("/api/v1/tips", headers=admin, json={"name": "Hard Delete Via Trash"})
    tip_id = tip.json()["id"]
    client.delete(f"/api/v1/tips/{tip_id}", headers=admin)

    hard = client.delete(f"/api/v1/trash/tip/{tip_id}", headers=admin)
    assert hard.status_code == 200
    db_session.expire_all()
    assert db_session.get(Tip, tip_id) is None


def test_trash_hard_delete_protected_recipe_blocked(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    recipe = client.post(
        "/api/v1/recipes", headers=admin,
        json={"name": "Protected One", "is_protected": True},
    )
    recipe_id = recipe.json()["id"]
    client.delete(f"/api/v1/recipes/{recipe_id}", headers=admin)

    hard = client.delete(f"/api/v1/trash/recipe/{recipe_id}", headers=admin)
    assert hard.status_code == 403


def test_recipe_soft_delete_sets_deleted_by(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Track Deleter"})
    recipe_id = recipe.json()["id"]

    deleted = client.delete(f"/api/v1/recipes/{recipe_id}", headers=admin)
    assert deleted.status_code == 200
    assert deleted.json()["deleted_by_user_id"] == admin_user.id
    assert deleted.json()["deleted_by_name"] is not None

    restored = client.post(f"/api/v1/recipes/{recipe_id}/restore", headers=admin)
    assert restored.json()["deleted_by_user_id"] is None


def test_trash_search_by_name(
    client: TestClient, admin_user: User
) -> None:
    admin = _admin(client)
    client.post("/api/v1/skills", headers=admin, json={"name": "Searchable Skill ABC"})
    skill = client.get("/api/v1/skills", headers=admin)
    skill_id = [s for s in skill.json() if "Searchable" in s["name"]][0]["id"]
    client.delete(f"/api/v1/skills/{skill_id}", headers=admin)

    resp = client.get("/api/v1/trash?q=Searchable", headers=admin)
    assert resp.status_code == 200
    assert any(i["name"] == "Searchable Skill ABC" for i in resp.json()["items"])

    resp_miss = client.get("/api/v1/trash?q=ZZZMISSZZZ", headers=admin)
    assert len(resp_miss.json()["items"]) == 0


def test_purge_expired_items(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    admin = _admin(client)

    old_recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Old Purge Recipe"})
    old_rid = old_recipe.json()["id"]
    client.delete(f"/api/v1/recipes/{old_rid}", headers=admin)
    db_session.execute(
        Recipe.__table__.update()
        .where(Recipe.id == old_rid)
        .values(deleted_at=datetime.now(UTC) - timedelta(days=31))
    )

    old_skill = client.post("/api/v1/skills", headers=admin, json={"name": "Old Purge Skill"})
    old_sid = old_skill.json()["id"]
    client.delete(f"/api/v1/skills/{old_sid}", headers=admin)
    db_session.execute(
        Skill.__table__.update()
        .where(Skill.id == old_sid)
        .values(deleted_at=datetime.now(UTC) - timedelta(days=31))
    )

    recent_tip = client.post("/api/v1/tips", headers=admin, json={"name": "Recent Tip"})
    recent_tid = recent_tip.json()["id"]
    client.delete(f"/api/v1/tips/{recent_tid}", headers=admin)

    db_session.commit()

    from app.services.trash import TrashService
    purged = TrashService(db_session).purge_expired()
    assert purged >= 2

    db_session.expire_all()
    assert db_session.get(Recipe, old_rid) is None
    assert db_session.get(Skill, old_sid) is None
    assert db_session.get(Tip, recent_tid) is not None


def test_purge_skips_protected_recipes(
    client: TestClient, admin_user: User, db_session: Session
) -> None:
    admin = _admin(client)
    recipe = client.post(
        "/api/v1/recipes", headers=admin,
        json={"name": "Protected Old", "is_protected": True},
    )
    rid = recipe.json()["id"]
    client.delete(f"/api/v1/recipes/{rid}", headers=admin)
    db_session.execute(
        Recipe.__table__.update()
        .where(Recipe.id == rid)
        .values(deleted_at=datetime.now(UTC) - timedelta(days=31))
    )
    db_session.commit()

    from app.services.trash import TrashService
    TrashService(db_session).purge_expired()

    db_session.expire_all()
    assert db_session.get(Recipe, rid) is not None
