from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.storage import get_storage

router = APIRouter(prefix="/files", tags=["files"])


@router.post("/upload")
def upload_file(
    user: Annotated[User, Depends(require_permissions(Permission.AUTH_SESSION))],
    file: Annotated[UploadFile, File()],
    db: Annotated[Session, Depends(get_db)],  # reserved for future ownership records
) -> dict[str, str | int | None]:
    _ = db
    storage = get_storage()
    suffix = ""
    if file.filename and "." in file.filename:
        suffix = "." + file.filename.rsplit(".", 1)[-1].lower()
    key = f"users/{user.id}/{uuid4().hex}{suffix}"
    stored = storage.save(key, file.file, content_type=file.content_type)
    return {
        "key": stored.key,
        "url": storage.public_url(stored.key),
        "content_type": stored.content_type,
        "size": stored.size,
    }


@router.get("/{file_path:path}")
def get_file(file_path: str) -> StreamingResponse:
    """Serve stored files for <img>/<video> tags (keys are unguessable UUID paths)."""
    storage = get_storage()
    handle = storage.open(file_path)
    # Best-effort content type from suffix; LocalStorage does not persist MIME.
    media = "application/octet-stream"
    lower = file_path.lower()
    if lower.endswith((".jpg", ".jpeg")):
        media = "image/jpeg"
    elif lower.endswith(".png"):
        media = "image/png"
    elif lower.endswith(".gif"):
        media = "image/gif"
    elif lower.endswith(".webp"):
        media = "image/webp"
    elif lower.endswith(".pdf"):
        media = "application/pdf"
    return StreamingResponse(handle, media_type=media)
