"""BNZ Account Information API client.

Defines the read interface the pipeline depends on (``BNZClientProtocol``) plus
the real, sandbox-backed implementation (stub) and a mock used by the dry-run
and tests. Endpoint paths/field names follow the Payments NZ / OBIE Account
Information model and must be confirmed against the BNZ sandbox (docs §9).
"""

from __future__ import annotations

from datetime import date
from typing import Iterable, Protocol, runtime_checkable

from bankapi.auth.client import FapiAuthClient, TokenSet
from bankapi.config import BNZConfig
from bankapi.models import Account, Balance, Transaction


@runtime_checkable
class BNZClientProtocol(Protocol):
    """Read surface of the Account Information API used by the pipeline."""

    def list_accounts(self) -> list[Account]: ...

    def get_balances(self, account_id: str) -> list[Balance]: ...

    def get_transactions(
        self, account_id: str, *, from_date: date, to_date: date
    ) -> Iterable[Transaction]: ...


class BNZClient:
    """Live client against the BNZ Account Information API. STUB (M2)."""

    def __init__(self, config: BNZConfig, auth: FapiAuthClient, tokens: TokenSet) -> None:
        self._config = config
        self._auth = auth
        self._tokens = tokens
        # TODO(M2): construct an mTLS httpx client carrying the bearer token.

    def list_accounts(self) -> list[Account]:
        # TODO(M2): GET {base_url}/accounts -> map to Account
        raise NotImplementedError("M2: implement against BNZ sandbox")

    def get_balances(self, account_id: str) -> list[Balance]:
        # TODO(M2): GET {base_url}/accounts/{id}/balances -> map to Balance
        raise NotImplementedError("M2: implement against BNZ sandbox")

    def get_transactions(
        self, account_id: str, *, from_date: date, to_date: date
    ) -> Iterable[Transaction]:
        # TODO(M2): GET {base_url}/accounts/{id}/transactions with date range;
        # follow pagination links; map each entry to Transaction.
        raise NotImplementedError("M2: implement against BNZ sandbox")
