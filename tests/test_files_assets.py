"""File upload and recipe asset CRUD / authorization coverage."""

import io
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.models import User
from app.storage.backend import get_storage
from tests.conftest import auth_header


@pytest.fixture()
def uploads_tmpdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("UPLOADS_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()
    # Restore test defaults from conftest env
    os.environ["DATABASE_URL"] = "sqlite://"
    os.environ["SECRET_KEY"] = "test-secret-key-must-be-at-least-32b"
    os.environ["EMAIL_DRY_RUN"] = "true"
    os.environ["DEBUG"] = "true"
    os.environ["REFRESH_COOKIE_SECURE"] = "false"


def _png_bytes() -> bytes:
    # Minimal valid-ish PNG header + padding (storage does not validate image bytes)
    return b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def test_upload_requires_auth(client: TestClient, uploads_tmpdir: Path) -> None:
    res = client.post(
        "/api/v1/files/upload",
        files={"file": ("pic.png", io.BytesIO(_png_bytes()), "image/png")},
    )
    assert res.status_code in (401, 403)


def test_upload_and_serve_file(
    client: TestClient, admin_user: User, uploads_tmpdir: Path
) -> None:
    admin = auth_header(client, "admin@example.com")
    uploaded = client.post(
        "/api/v1/files/upload",
        headers=admin,
        files={"file": ("cover.png", io.BytesIO(_png_bytes()), "image/png")},
    )
    assert uploaded.status_code == 200, uploaded.text
    body = uploaded.json()
    assert body["key"]
    assert body["key"].startswith(f"users/{admin_user.id}/")
    assert body["key"].endswith(".png")
    assert body["size"] == len(_png_bytes())
    assert "/api/v1/files/" in body["url"]

    served = client.get(body["url"])
    assert served.status_code == 200
    assert served.content == _png_bytes()
    assert "image/png" in (served.headers.get("content-type") or "")


def test_upload_rejects_oversized_file(
    client: TestClient, admin_user: User, uploads_tmpdir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "100")
    get_settings.cache_clear()
    admin = auth_header(client, "admin@example.com")
    big = b"x" * 200
    res = client.post(
        "/api/v1/files/upload",
        headers=admin,
        files={"file": ("big.bin", io.BytesIO(big), "application/octet-stream")},
    )
    assert res.status_code == 413
    get_settings.cache_clear()


def test_storage_path_traversal_rejected(uploads_tmpdir: Path) -> None:
    from fastapi import HTTPException

    storage = get_storage()
    with pytest.raises(HTTPException) as exc_info:
        storage.open("../secrets.txt")
    assert exc_info.value.status_code == 400

    with pytest.raises(HTTPException) as exc_info:
        storage.open("foo/../../etc/passwd")
    assert exc_info.value.status_code == 400

    # Encoded traversal still rejected by the files route / storage key check
    with pytest.raises(HTTPException) as exc_info:
        storage.save("users/../escape.png", io.BytesIO(b"x"), content_type="image/png")
    assert exc_info.value.status_code == 400


def test_get_missing_file_404(client: TestClient, uploads_tmpdir: Path) -> None:
    assert client.get("/api/v1/files/users/nobody/missing.png").status_code == 404


def test_recipe_asset_add_replace_delete(
    client: TestClient, admin_user: User, uploads_tmpdir: Path
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe = client.post("/api/v1/recipes", headers=admin, json={"name": "Asset Soup"})
    assert recipe.status_code == 200, recipe.text
    recipe_id = recipe.json()["id"]

    up1 = client.post(
        "/api/v1/files/upload",
        headers=admin,
        files={"file": ("a.png", io.BytesIO(_png_bytes()), "image/png")},
    )
    key1 = up1.json()["key"]

    added = client.post(
        f"/api/v1/recipes/{recipe_id}/assets",
        headers=admin,
        json={
            "storage_key": key1,
            "kind": "COVER",
            "content_type": "image/png",
        },
    )
    assert added.status_code == 200, added.text
    assets = added.json()["assets"]
    assert len(assets) == 1
    assert assets[0]["kind"] == "COVER"
    assert assets[0]["storage_key"] == key1
    asset_id = assets[0]["id"]

    up2 = client.post(
        "/api/v1/files/upload",
        headers=admin,
        files={"file": ("b.png", io.BytesIO(_png_bytes()), "image/png")},
    )
    key2 = up2.json()["key"]
    replaced = client.put(
        f"/api/v1/recipes/{recipe_id}/assets/{asset_id}",
        headers=admin,
        json={"storage_key": key2, "content_type": "image/png"},
    )
    assert replaced.status_code == 200, replaced.text
    assert replaced.json()["assets"][0]["storage_key"] == key2

    deleted = client.delete(
        f"/api/v1/recipes/{recipe_id}/assets/{asset_id}",
        headers=admin,
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["assets"] == []


def test_nutrition_assets_allow_multiple(
    client: TestClient, admin_user: User, uploads_tmpdir: Path
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Nutrition Only"}
    ).json()["id"]
    key = client.post(
        "/api/v1/files/upload",
        headers=admin,
        files={"file": ("n.png", io.BytesIO(_png_bytes()), "image/png")},
    ).json()["key"]

    first = client.post(
        f"/api/v1/recipes/{recipe_id}/assets",
        headers=admin,
        json={"storage_key": key, "kind": "NUTRITION", "content_type": "image/png"},
    )
    assert first.status_code == 200, first.text

    second = client.post(
        f"/api/v1/recipes/{recipe_id}/assets",
        headers=admin,
        json={"storage_key": key, "kind": "NUTRITION", "content_type": "image/png"},
    )
    assert second.status_code == 200, second.text
    nutrition = [a for a in second.json()["assets"] if a["kind"] == "NUTRITION"]
    assert len(nutrition) == 2


def test_nutrition_pdf_asset_accepted(
    client: TestClient, admin_user: User, uploads_tmpdir: Path
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "PDF Nutrition"}
    ).json()["id"]
    key = client.post(
        "/api/v1/files/upload",
        headers=admin,
        files={"file": ("facts.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    ).json()["key"]
    res = client.post(
        f"/api/v1/recipes/{recipe_id}/assets",
        headers=admin,
        json={"storage_key": key, "kind": "NUTRITION", "content_type": "application/pdf"},
    )
    assert res.status_code == 200, res.text
    assert res.json()["assets"][0]["content_type"] == "application/pdf"


def test_invalid_asset_kind_rejected(
    client: TestClient, admin_user: User, uploads_tmpdir: Path
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Bad Kind"}
    ).json()["id"]
    res = client.post(
        f"/api/v1/recipes/{recipe_id}/assets",
        headers=admin,
        json={"storage_key": "users/x/y.png", "kind": "THUMBNAIL"},
    )
    assert res.status_code == 400


def test_participant_cannot_mutate_assets(
    client: TestClient,
    admin_user: User,
    participant_user: User,
    uploads_tmpdir: Path,
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "Locked Assets"}
    ).json()["id"]
    key = client.post(
        "/api/v1/files/upload",
        headers=admin,
        files={"file": ("c.png", io.BytesIO(_png_bytes()), "image/png")},
    ).json()["key"]
    added = client.post(
        f"/api/v1/recipes/{recipe_id}/assets",
        headers=admin,
        json={"storage_key": key, "kind": "COVER", "content_type": "image/png"},
    )
    asset_id = added.json()["assets"][0]["id"]

    user = auth_header(client, "user@example.com")
    assert (
        client.post(
            f"/api/v1/recipes/{recipe_id}/assets",
            headers=user,
            json={"storage_key": key, "kind": "INSTRUCTION"},
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/api/v1/recipes/{recipe_id}/assets/{asset_id}",
            headers=user,
            json={"storage_key": key},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/recipes/{recipe_id}/assets/{asset_id}",
            headers=user,
        ).status_code
        == 403
    )


def test_replace_missing_asset_404(
    client: TestClient, admin_user: User, uploads_tmpdir: Path
) -> None:
    admin = auth_header(client, "admin@example.com")
    recipe_id = client.post(
        "/api/v1/recipes", headers=admin, json={"name": "No Asset"}
    ).json()["id"]
    assert (
        client.put(
            f"/api/v1/recipes/{recipe_id}/assets/missing-asset",
            headers=admin,
            json={"storage_key": "users/x/y.png"},
        ).status_code
        == 404
    )


def test_storage_public_url_prefix(uploads_tmpdir: Path) -> None:
    storage = get_storage()
    assert storage.public_url("users/a/b.png") == "/api/v1/files/users/a/b.png"
