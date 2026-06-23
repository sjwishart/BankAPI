"""Delivery sink interface.

The sink is the swap point for how statements reach NetSuite (docs/DESIGN.md
§3.1): a local file for dry-runs/tests, SFTP for Auto Bank Statement Import, or
a future connectivity plug-in. The pipeline depends only on this Protocol.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Sink(Protocol):
    def deliver(self, filename: str, content: bytes) -> str:
        """Deliver one statement file. Returns a delivery locator (path/uri)."""
        ...
