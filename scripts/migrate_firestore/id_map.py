"""Allocate and persist old Firestore id → new UUID mappings."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4


class IdMap:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self._by_kind: dict[str, dict[str, str]] = {}
        if path and path.exists():
            raw = json.loads(path.read_text())
            self._by_kind = {k: dict(v) for k, v in raw.items()}

    def get(self, kind: str, old_id: str) -> str | None:
        return self._by_kind.get(kind, {}).get(old_id)

    def ensure(self, kind: str, old_id: str) -> str:
        bucket = self._by_kind.setdefault(kind, {})
        if old_id not in bucket:
            bucket[old_id] = str(uuid4())
        return bucket[old_id]

    def bind(self, kind: str, old_id: str, new_id: str) -> str:
        """Force-map an old id to an existing new id (e.g. duplicate email)."""
        bucket = self._by_kind.setdefault(kind, {})
        bucket[old_id] = new_id
        return new_id

    def save(self) -> None:
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._by_kind, indent=2, sort_keys=True) + "\n")
