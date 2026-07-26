"""Copy storage-export files and decode base64 data-URIs into uploads/migrated/."""

from __future__ import annotations

import base64
import logging
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

_DATA_URI_RE = re.compile(
    r"^data:(?P<mime>[\w/+.-]+);base64,(?P<data>.+)$",
    re.DOTALL,
)

_EXT_MIME = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
}

_ALLOWED_EXT = set(_EXT_MIME)


@dataclass
class StoredAsset:
    storage_key: str
    content_type: str


def content_type_for_name(name: str) -> str:
    ext = Path(name).suffix.lower()
    return _EXT_MIME.get(ext, "application/octet-stream")


def _safe_filename(name: str) -> str:
    base = Path(name).name
    if not base or base in {".", ".."}:
        raise ValueError(f"Invalid filename: {name!r}")
    return base


class AssetStore:
    def __init__(self, storage_export: Path, uploads_root: Path) -> None:
        self.storage_export = storage_export.resolve()
        self.uploads_root = uploads_root.resolve()
        self.migrated_dir = self.uploads_root / "migrated"
        self.migrated_dir.mkdir(parents=True, exist_ok=True)
        self.copied = 0
        self.decoded = 0
        self.missing: list[str] = []

    def copy_named(self, filename: str | None) -> StoredAsset | None:
        """Copy a storage-export file by filename into uploads/migrated/."""
        if not filename or not str(filename).strip():
            return None
        name = _safe_filename(str(filename).strip())
        ext = Path(name).suffix.lower()
        if ext not in _ALLOWED_EXT:
            logger.warning("Skipping non-image/pdf asset %s", name)
            return None
        src = self.storage_export / name
        if not src.is_file():
            self.missing.append(name)
            logger.warning("Missing storage file: %s", name)
            return None
        dest = self.migrated_dir / name
        if not dest.exists():
            shutil.copy2(src, dest)
            self.copied += 1
        key = f"migrated/{name}"
        return StoredAsset(storage_key=key, content_type=content_type_for_name(name))

    def from_base64(self, data_uri: str, dest_name: str) -> StoredAsset | None:
        """Decode a data:image/...;base64,... URI when no storage file exists."""
        if not data_uri or not data_uri.startswith("data:"):
            return None
        m = _DATA_URI_RE.match(data_uri.strip())
        if not m:
            logger.warning("Unrecognized data URI for %s", dest_name)
            return None
        mime = m.group("mime").lower()
        try:
            raw = base64.b64decode(m.group("data"), validate=False)
        except Exception:
            logger.warning("Failed to decode base64 for %s", dest_name)
            return None
        ext = {
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/png": ".png",
            "image/gif": ".gif",
            "image/webp": ".webp",
            "application/pdf": ".pdf",
        }.get(mime)
        if not ext:
            logger.warning("Unsupported mime %s for %s", mime, dest_name)
            return None
        name = _safe_filename(dest_name if Path(dest_name).suffix else f"{dest_name}{ext}")
        if Path(name).suffix.lower() not in _ALLOWED_EXT:
            name = f"{Path(name).stem}{ext}"
        dest = self.migrated_dir / name
        if not dest.exists():
            dest.write_bytes(raw)
            self.decoded += 1
        return StoredAsset(storage_key=f"migrated/{name}", content_type=mime)

    def resolve_image(
        self,
        *,
        filename: str | None = None,
        data_uri: str | None = None,
        fallback_basename: str,
    ) -> StoredAsset | None:
        """Prefer storage-export filename; fall back to base64 data URI."""
        if filename and not str(filename).startswith("data:"):
            asset = self.copy_named(filename)
            if asset:
                return asset
        if data_uri and str(data_uri).startswith("data:"):
            return self.from_base64(data_uri, fallback_basename)
        if filename and str(filename).startswith("data:"):
            return self.from_base64(filename, fallback_basename)
        return None
