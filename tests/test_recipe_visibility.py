"""API coverage for week-gated (USER) and program-full (CLIENT) recipe visibility."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Enrollment, User
from tests.conftest import auth_header


def _create_recipe(client: TestClient, admin: dict[str, str], name: str) -> str:
    res = client.post("/api/v1/recipes", headers=admin, json={"name": name})
    assert res.status_code == 200, res.text
    return res.json()["id"]


def _assign_recipe(
    client: TestClient, admin: dict[str, str], program_id: str, recipe_id: str, week: int
) -> None:
    res = client.post(
        f"/api/v1/programs/{program_id}/recipes",
        headers=admin,
        json={"recipe_id": recipe_id, "week": week},
    )
    assert res.status_code == 200, res.text


def _enroll_and_set_joined(
    client: TestClient,
    db_session: Session,
    admin: dict[str, str],
    user: User,
    program_id: str,
    joined_at: datetime,
) -> None:
    res = client.post(
        f"/api/v1/admin/users/{user.id}/enroll",
        headers=admin,
        json={"program_id": program_id},
    )
    assert res.status_code == 200, res.text
    db_session.expire_all()
    enrollment = (
        db_session.query(Enrollment)
        .filter_by(user_id=user.id, program_id=program_id)
        .one()
    )
    enrollment.joined_at = joined_at
    db_session.commit()


def test_user_visible_only_past_and_current_weeks(
    client: TestClient,
    admin_user: User,
    participant_user: User,
    program,
    db_session: Session,
) -> None:
    admin = auth_header(client, "admin@example.com")
    # Program fixture is 8 weeks; join so we are in week 2 (day 8 of program).
    joined = datetime.now(UTC).date() - timedelta(days=7)
    joined_at = datetime(joined.year, joined.month, joined.day, tzinfo=UTC)

    w1 = _create_recipe(client, admin, "Vis Week1")
    w2 = _create_recipe(client, admin, "Vis Week2")
    w3 = _create_recipe(client, admin, "Vis Week3")
    w0 = _create_recipe(client, admin, "Vis Unassigned")

    _assign_recipe(client, admin, program.id, w1, 1)
    _assign_recipe(client, admin, program.id, w2, 2)
    _assign_recipe(client, admin, program.id, w3, 3)
    _assign_recipe(client, admin, program.id, w0, 0)

    _enroll_and_set_joined(client, db_session, admin, participant_user, program.id, joined_at)

    user = auth_header(client, "user@example.com")
    visible = client.get("/api/v1/recipes/visible", headers=user)
    assert visible.status_code == 200, visible.text
    ids = {r["id"] for r in visible.json()}
    assert w1 in ids
    assert w2 in ids
    assert w3 not in ids
    assert w0 not in ids

    # Same via scope=mine
    mine = client.get("/api/v1/recipes?scope=mine", headers=user)
    assert mine.status_code == 200
    assert {r["id"] for r in mine.json()} == ids


def test_user_visible_empty_before_program_start(
    client: TestClient,
    admin_user: User,
    participant_user: User,
    program,
    db_session: Session,
) -> None:
    admin = auth_header(client, "admin@example.com")
    future = datetime.now(UTC) + timedelta(days=14)
    recipe_id = _create_recipe(client, admin, "Future Only")
    _assign_recipe(client, admin, program.id, recipe_id, 1)
    _enroll_and_set_joined(client, db_session, admin, participant_user, program.id, future)

    user = auth_header(client, "user@example.com")
    visible = client.get("/api/v1/recipes/visible", headers=user)
    assert visible.status_code == 200
    assert visible.json() == []


def test_user_visible_all_weeks_after_program_ends(
    client: TestClient,
    admin_user: User,
    participant_user: User,
    program,
    db_session: Session,
) -> None:
    admin = auth_header(client, "admin@example.com")
    # 8-week program: join far enough in the past that last week has ended.
    joined_at = datetime.now(UTC) - timedelta(days=8 * 7 + 2)
    recipes = {
        week: _create_recipe(client, admin, f"End Week{week}")
        for week in (1, 4, 8)
    }
    for week, rid in recipes.items():
        _assign_recipe(client, admin, program.id, rid, week)
    unassigned = _create_recipe(client, admin, "End Unassigned")
    _assign_recipe(client, admin, program.id, unassigned, 0)

    _enroll_and_set_joined(client, db_session, admin, participant_user, program.id, joined_at)

    user = auth_header(client, "user@example.com")
    visible = client.get("/api/v1/recipes/visible", headers=user)
    assert visible.status_code == 200
    ids = {r["id"] for r in visible.json()}
    assert set(recipes.values()).issubset(ids)
    assert unassigned not in ids


def test_user_without_enrollment_sees_empty(
    client: TestClient, participant_user: User
) -> None:
    user = auth_header(client, "user@example.com")
    visible = client.get("/api/v1/recipes/visible", headers=user)
    assert visible.status_code == 200
    assert visible.json() == []


def test_client_sees_all_weeks_for_assigned_program_only(
    client: TestClient,
    admin_user: User,
    client_org_user: User,
    program,
    db_session: Session,
) -> None:
    from app.models import Program

    admin = auth_header(client, "admin@example.com")
    other = Program(name="Other Program", number_of_weeks=4)
    db_session.add(other)
    db_session.commit()
    db_session.refresh(other)

    assigned_early = _create_recipe(client, admin, "Client Early")
    assigned_late = _create_recipe(client, admin, "Client Late")
    other_recipe = _create_recipe(client, admin, "Other Prog Recipe")

    _assign_recipe(client, admin, program.id, assigned_early, 1)
    _assign_recipe(client, admin, program.id, assigned_late, 8)
    _assign_recipe(client, admin, other.id, other_recipe, 1)

    assign_client = client.post(
        f"/api/v1/programs/{program.id}/clients",
        headers=admin,
        json={"client_user_id": client_org_user.id},
    )
    assert assign_client.status_code == 200, assign_client.text

    org = auth_header(client, "client@example.com")
    visible = client.get("/api/v1/recipes/visible", headers=org)
    assert visible.status_code == 200, visible.text
    ids = {r["id"] for r in visible.json()}
    assert assigned_early in ids
    assert assigned_late in ids
    assert other_recipe not in ids


def test_client_without_program_assignment_sees_empty(
    client: TestClient, client_org_user: User
) -> None:
    org = auth_header(client, "client@example.com")
    visible = client.get("/api/v1/recipes/visible", headers=org)
    assert visible.status_code == 200
    assert visible.json() == []


def test_admin_visible_returns_full_catalog(
    client: TestClient, admin_user: User
) -> None:
    admin = auth_header(client, "admin@example.com")
    a = _create_recipe(client, admin, "Admin Cat A")
    b = _create_recipe(client, admin, "Admin Cat B")
    visible = client.get("/api/v1/recipes/visible", headers=admin)
    assert visible.status_code == 200
    ids = {r["id"] for r in visible.json()}
    assert a in ids and b in ids

    catalog = client.get("/api/v1/recipes?scope=catalog", headers=admin)
    assert catalog.status_code == 200
    assert {r["id"] for r in catalog.json()} == ids


def test_participant_cannot_access_catalog_scope(
    client: TestClient, participant_user: User
) -> None:
    user = auth_header(client, "user@example.com")
    assert client.get("/api/v1/recipes?scope=catalog", headers=user).status_code == 403
    assert client.get("/api/v1/recipes?scope=all", headers=user).status_code == 403


def test_soft_deleted_recipe_excluded_from_user_visible(
    client: TestClient,
    admin_user: User,
    participant_user: User,
    program,
    db_session: Session,
) -> None:
    admin = auth_header(client, "admin@example.com")
    joined_at = datetime.now(UTC) - timedelta(days=1)
    keep = _create_recipe(client, admin, "Keep Visible")
    trash_me = _create_recipe(client, admin, "Trash Visible")
    _assign_recipe(client, admin, program.id, keep, 1)
    _assign_recipe(client, admin, program.id, trash_me, 1)
    _enroll_and_set_joined(client, db_session, admin, participant_user, program.id, joined_at)

    deleted = client.delete(f"/api/v1/recipes/{trash_me}", headers=admin)
    assert deleted.status_code == 200, deleted.text

    user = auth_header(client, "user@example.com")
    visible = client.get("/api/v1/recipes/visible", headers=user)
    assert visible.status_code == 200
    ids = {r["id"] for r in visible.json()}
    assert keep in ids
    assert trash_me not in ids


def test_soft_deleted_recipe_excluded_from_client_visible(
    client: TestClient,
    admin_user: User,
    client_org_user: User,
    program,
) -> None:
    admin = auth_header(client, "admin@example.com")
    keep = _create_recipe(client, admin, "Client Keep")
    trash_me = _create_recipe(client, admin, "Client Trash")
    _assign_recipe(client, admin, program.id, keep, 2)
    _assign_recipe(client, admin, program.id, trash_me, 3)
    assert (
        client.post(
            f"/api/v1/programs/{program.id}/clients",
            headers=admin,
            json={"client_user_id": client_org_user.id},
        ).status_code
        == 200
    )
    assert client.delete(f"/api/v1/recipes/{trash_me}", headers=admin).status_code == 200

    org = auth_header(client, "client@example.com")
    ids = {r["id"] for r in client.get("/api/v1/recipes/visible", headers=org).json()}
    assert keep in ids
    assert trash_me not in ids


def test_invalid_recipe_scope_400(client: TestClient, admin_user: User) -> None:
    admin = auth_header(client, "admin@example.com")
    assert client.get("/api/v1/recipes?scope=bogus", headers=admin).status_code == 400
