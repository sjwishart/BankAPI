"""Orchestration: pull -> transform -> deliver, with cursor bookkeeping.

Bank-agnostic by design — it depends on the BNZClientProtocol and Sink
interfaces, not concrete implementations, so the same flow drives the live
client, the mock (dry-run), and tests. See docs/DESIGN.md §4.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta

from bankapi.bnz.client import BNZClientProtocol
from bankapi.models import Account, BalanceType, Statement
from bankapi.sink.base import Sink
from bankapi.state.cursor import CursorStore
from bankapi.transform.camt053 import render_statement

log = logging.getLogger("bankapi.pipeline")


@dataclass
class SyncResult:
    account_id: str
    transactions: int
    delivered_to: str | None
    new_cursor: date | None


class Pipeline:
    def __init__(self, client: BNZClientProtocol, sink: Sink, cursors: CursorStore) -> None:
        self._client = client
        self._sink = sink
        self._cursors = cursors

    def run(self, *, from_date: date, to_date: date, run_id: str) -> list[SyncResult]:
        """One-time backfill: every account over a fixed window."""
        return [
            self._sync_account(a, from_date, to_date, run_id)
            for a in self._client.list_accounts()
        ]

    def run_incremental(self, *, to_date: date, run_id: str, default_lookback_days: int) -> list[SyncResult]:
        """Sync each account from its cursor (or a default lookback) to ``to_date``."""
        results: list[SyncResult] = []
        for account in self._client.list_accounts():
            cursor = self._cursors.get(account.account_id)
            start = cursor + timedelta(days=1) if cursor else to_date - timedelta(days=default_lookback_days)
            results.append(self._sync_account(account, start, to_date, run_id))
        return results

    def _sync_account(self, account: Account, from_date: date, to_date: date, run_id: str) -> SyncResult:
        account_id = account.account_id
        txns = list(self._client.get_transactions(account_id, from_date=from_date, to_date=to_date))
        # Dedup on the bank transaction id (docs/DESIGN.md §4.3).
        seen: set[str] = set()
        deduped = []
        for t in txns:
            if t.transaction_id in seen:
                continue
            seen.add(t.transaction_id)
            deduped.append(t)

        balances = {b.type: b for b in self._client.get_balances(account_id)}
        statement = Statement(
            account=account,
            from_date=from_date,
            to_date=to_date,
            opening_balance=balances.get(BalanceType.OPENING),
            closing_balance=balances.get(BalanceType.CLOSING),
            transactions=deduped,
        )

        booked = statement.booked
        if not booked:
            log.info("account %s: no booked transactions in range", account_id)
            return SyncResult(account_id, 0, None, None)

        msg_id = f"{account_id}-{from_date.isoformat()}-{to_date.isoformat()}-{run_id}"
        content = render_statement(statement, msg_id=msg_id)
        filename = f"{msg_id}.xml"
        locator = self._sink.deliver(filename, content)

        # Advance cursor only after successful delivery.
        new_cursor = max(t.booking_date for t in booked)
        self._cursors.set(account_id, new_cursor)

        log.info("account %s: delivered %d txns -> %s", account_id, len(booked), locator)
        return SyncResult(account_id, len(booked), locator, new_cursor)
