"""Local-filesystem sink — used by dry-run and tests."""

from __future__ import annotations

from pathlib import Path


class LocalSink:
    def __init__(self, out_dir: Path) -> None:
        self._dir = Path(out_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def deliver(self, filename: str, content: bytes) -> str:
        path = self._dir / filename
        path.write_bytes(content)
        return str(path)
