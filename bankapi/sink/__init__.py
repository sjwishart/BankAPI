"""Statement delivery into NetSuite (local file / SFTP)."""

from bankapi.sink.base import Sink
from bankapi.sink.local import LocalSink

__all__ = ["Sink", "LocalSink"]
