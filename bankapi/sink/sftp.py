"""SFTP sink for NetSuite Auto Bank Statement Import. STUB (M4).

Drops CAMT.053 files into the SFTP location NetSuite polls. Real implementation
uses paramiko with key-based auth; credentials come from config/secrets, never
the repo.
"""

from __future__ import annotations

from bankapi.config import SinkConfig


class SFTPSink:
    def __init__(self, config: SinkConfig) -> None:
        self._config = config
        # TODO(M4): open a paramiko SFTP session using config.sftp_* + key.

    def deliver(self, filename: str, content: bytes) -> str:
        # TODO(M4): write content to {sftp_remote_dir}/{filename} atomically
        # (upload to a temp name, then rename) so NetSuite never reads a
        # partially-written file.
        raise NotImplementedError("M4: implement SFTP delivery")
