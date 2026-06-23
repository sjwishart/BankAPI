"""Per-account high-water cursor.

Records the last successfully delivered booking date per account so incremental
runs are idempotent and recoverable: the cursor advances only after a statement
is delivered (docs/DESIGN.md §4.3). File-backed JSON for v1; swap for a shared
store if the connector is ever run from multiple workers.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path


class CursorStore:
    def __init__(self, state_dir: Path) -> None:
        self._path = Path(state_dir) / "cursors.json"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, str] = {}
        if self._path.exists():
            self._data = json.loads(self._path.read_text())

    def get(self, account_id: str) -> date | None:
        raw = self._data.get(account_id)
        return date.fromisoformat(raw) if raw else None

    def set(self, account_id: str, value: date) -> None:
        self._data[account_id] = value.isoformat()
        self._flush()

    def _flush(self) -> None:
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, indent=2, sort_keys=True))
        tmp.replace(self._path)  # atomic
