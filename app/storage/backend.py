from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Protocol

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings


@dataclass
class StoredObject:
    key: str
    content_type: str | None
    size: int


class StorageBackend(Protocol):
    def save(self, key: str, data: BinaryIO, content_type: str | None = None) -> StoredObject: ...

    def open(self, key: str) -> BinaryIO: ...

    def delete(self, key: str) -> None: ...

    def public_url(self, key: str) -> str: ...


class LocalStorageBackend:
    """Local disk storage. Swap for S3 by changing STORAGE_BACKEND."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.root = Path(self.settings.uploads_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        # Prevent path traversal
        safe = Path(key)
        if safe.is_absolute() or ".." in safe.parts:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage key")
        path = (self.root / safe).resolve()
        if not str(path).startswith(str(self.root)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage key")
        return path

    def save(self, key: str, data: BinaryIO, content_type: str | None = None) -> StoredObject:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        size = 0
        with path.open("wb") as out:
            while True:
                chunk = data.read(1024 * 64)
                if not chunk:
                    break
                size += len(chunk)
                if size > self.settings.max_upload_bytes:
                    path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="File too large",
                    )
                out.write(chunk)
        return StoredObject(key=key, content_type=content_type, size=size)

    def open(self, key: str) -> BinaryIO:
        path = self._path(key)
        if not path.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return path.open("rb")

    def delete(self, key: str) -> None:
        path = self._path(key)
        path.unlink(missing_ok=True)

    def public_url(self, key: str) -> str:
        prefix = get_settings().api_v1_prefix
        return f"{prefix}/files/{key}"


def get_storage() -> StorageBackend:
    settings = get_settings()
    if settings.storage_backend == "local":
        return LocalStorageBackend(settings)
    raise RuntimeError(f"Unsupported storage backend: {settings.storage_backend}")
