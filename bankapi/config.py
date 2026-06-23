"""Typed, environment-driven configuration.

Uses pydantic-settings when available; falls back to a stdlib reader so the
dry-run path runs with no third-party install. All keys are prefixed
``BANKAPI_`` (see .env.example).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

_PREFIX = "BANKAPI_"


def _get(name: str, default: str | None = None) -> str | None:
    return os.environ.get(_PREFIX + name, default)


@dataclass(frozen=True)
class BNZConfig:
    base_url: str
    auth_url: str
    client_id: str
    client_secret: str
    mtls_cert: Path
    mtls_key: Path
    signing_key: Path


@dataclass(frozen=True)
class SinkConfig:
    kind: str               # "local" | "sftp"
    out_dir: Path
    sftp_host: str | None = None
    sftp_port: int = 22
    sftp_user: str | None = None
    sftp_key: Path | None = None
    sftp_remote_dir: str = "/incoming"


@dataclass(frozen=True)
class Config:
    env: str
    backfill_days: int
    state_dir: Path
    sink: SinkConfig
    bnz: BNZConfig | None = None   # not required for the local dry-run

    @classmethod
    def load(cls, *, require_bnz: bool = False) -> "Config":
        sink = SinkConfig(
            kind=_get("SINK", "local") or "local",
            out_dir=Path(_get("OUT_DIR", "out") or "out"),
            sftp_host=_get("SFTP_HOST"),
            sftp_port=int(_get("SFTP_PORT", "22") or "22"),
            sftp_user=_get("SFTP_USER"),
            sftp_key=Path(_get("SFTP_KEY")) if _get("SFTP_KEY") else None,
            sftp_remote_dir=_get("SFTP_REMOTE_DIR", "/incoming") or "/incoming",
        )

        bnz: BNZConfig | None = None
        if require_bnz:
            missing = [
                k for k in ("BNZ_BASE_URL", "BNZ_AUTH_URL", "BNZ_CLIENT_ID", "BNZ_CLIENT_SECRET")
                if not _get(k)
            ]
            if missing:
                raise RuntimeError(
                    "Missing BNZ config: "
                    + ", ".join(_PREFIX + m for m in missing)
                    + ". See .env.example / docs/ONBOARDING.md."
                )
            bnz = BNZConfig(
                base_url=_get("BNZ_BASE_URL"),       # type: ignore[arg-type]
                auth_url=_get("BNZ_AUTH_URL"),       # type: ignore[arg-type]
                client_id=_get("BNZ_CLIENT_ID"),     # type: ignore[arg-type]
                client_secret=_get("BNZ_CLIENT_SECRET"),  # type: ignore[arg-type]
                mtls_cert=Path(_get("BNZ_MTLS_CERT", "secrets/bnz-client.pem")),
                mtls_key=Path(_get("BNZ_MTLS_KEY", "secrets/bnz-client.key")),
                signing_key=Path(_get("BNZ_SIGNING_KEY", "secrets/bnz-signing.key")),
            )

        return cls(
            env=_get("ENV", "sandbox") or "sandbox",
            backfill_days=int(_get("BACKFILL_DAYS", "365") or "365"),
            state_dir=Path(_get("STATE_DIR", "state") or "state"),
            sink=sink,
            bnz=bnz,
        )
