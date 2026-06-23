"""Fixture-backed mock of the BNZ Account Information API.

Powers the ``dry-run`` CLI command and tests so the full pipeline
(BNZ -> canonical -> CAMT.053 -> sink) is exercisable with no live access.
Reads the JSON fixtures under tests/fixtures/.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Iterable

from bankapi.models import (
    Account,
    Balance,
    BalanceType,
    CreditDebit,
    EntryStatus,
    Transaction,
)

_FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"


class MockBNZClient:
    """Implements BNZClientProtocol from local JSON fixtures."""

    def __init__(self, fixtures_dir: Path | None = None) -> None:
        self._dir = fixtures_dir or _FIXTURES
        self._data = json.loads((self._dir / "bnz_sandbox.json").read_text())

    def list_accounts(self) -> list[Account]:
        return [
            Account(
                account_id=a["accountId"],
                identification=a["identification"],
                currency=a["currency"],
                name=a.get("name"),
            )
            for a in self._data["accounts"]
        ]

    def get_balances(self, account_id: str) -> list[Balance]:
        out: list[Balance] = []
        for b in self._data["balances"].get(account_id, []):
            out.append(
                Balance(
                    account_id=account_id,
                    type=BalanceType(b["type"]),
                    amount=Decimal(b["amount"]),
                    currency=b["currency"],
                    as_of=datetime.fromisoformat(b["asOf"]),
                )
            )
        return out

    def get_transactions(
        self, account_id: str, *, from_date: date, to_date: date
    ) -> Iterable[Transaction]:
        for t in self._data["transactions"].get(account_id, []):
            booking = date.fromisoformat(t["bookingDate"])
            if not (from_date <= booking <= to_date):
                continue
            yield Transaction(
                account_id=account_id,
                transaction_id=t["transactionId"],
                amount=Decimal(t["amount"]),
                currency=t["currency"],
                credit_debit=CreditDebit(t["creditDebit"]),
                status=EntryStatus(t["status"]),
                booking_date=booking,
                value_date=date.fromisoformat(t["valueDate"]) if t.get("valueDate") else None,
                description=t.get("description"),
                counterparty=t.get("counterparty"),
                reference=t.get("reference"),
            )
