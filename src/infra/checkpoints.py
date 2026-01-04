from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple


@dataclass
class CheckpointManager:

    name: str
    base_dir: str = os.path.join("data", "checkpoints")

    def __post_init__(self) -> None:
        os.makedirs(self.base_dir, exist_ok=True)

    @property
    def path(self) -> str:
        return os.path.join(self.base_dir, f"{self.name}.json")

    def load(self) -> Dict[str, Any]:
        if not os.path.exists(self.path):
            return {
                "status": "new",
                "cursor": None,
                "processed": 0,
                "total": None,
                "meta": {},
                "ts": time.time(),
            }
        with open(self.path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Backward-safe defaults
        data.setdefault("status", "running")
        data.setdefault("cursor", None)
        data.setdefault("processed", 0)
        data.setdefault("total", None)
        data.setdefault("meta", {})
        data.setdefault("ts", time.time())
        return data

    def save(
        self,
        *,
        status: str,
        cursor: Optional[Any],
        processed: int,
        total: Optional[int],
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        payload = {
            "status": status,
            "cursor": cursor,
            "processed": int(processed),
            "total": total if total is None else int(total),
            "meta": meta or {},
            "ts": time.time(),
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
            f.flush()
            os.fsync(f.fileno())

    # Convenience helpers (optional but nice)
    def get_index_cursor(self) -> Tuple[int, Dict[str, Any]]:
        d = self.load()
        cursor = d.get("cursor")
        idx = int(cursor) if isinstance(cursor, int) or (isinstance(cursor, str) and str(cursor).isdigit()) else 0
        return idx, d.get("meta", {}) or {}

    def get_token_cursor(self) -> Tuple[Optional[str], Dict[str, Any], int, Optional[int]]:
        d = self.load()
        token = d.get("cursor")
        token = str(token) if token not in (None, "") else None
        meta = d.get("meta", {}) or {}
        processed = int(d.get("processed", 0))
        total = d.get("total", None)
        total = int(total) if isinstance(total, int) else None
        return token, meta, processed, total
