"""Canonical domain model.

The connector translates BNZ Account Information responses into these
bank-neutral types, then renders them to CAMT.053. Keeping a canonical layer
between the bank API and the output format means neither side leaks into the
other (and leaves room for a second bank later). See docs/DESIGN.md §5.

Stdlib-only dataclasses so the dry-run path needs no third-party install.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum


class CreditDebit(str, Enum):
    CREDIT = "CRDT"
    DEBIT = "DBIT"


class EntryStatus(str, Enum):
    BOOKED = "BOOK"
    PENDING = "PDNG"


class BalanceType(str, Enum):
    OPENING = "OPBD"  # opening booked
    CLOSING = "CLBD"  # closing booked


@dataclass(frozen=True)
class Account:
    """A bank account exposed by the Account Information API."""

    account_id: str          # bank's stable identifier (BNZ Account.AccountId)
    identification: str       # human/scheme identifier (e.g. account number)
    currency: str             # ISO 4217
    name: str | None = None


@dataclass(frozen=True)
class Balance:
    account_id: str
    type: BalanceType
    amount: Decimal
    currency: str
    as_of: datetime


@dataclass(frozen=True)
class Transaction:
    """A single statement entry.

    ``transaction_id`` is the dedup key (see docs/DESIGN.md §4.3) and must be
    stable across re-pulls. Confirm BNZ provides a stable id (open question §9).
    """

    account_id: str
    transaction_id: str
    amount: Decimal           # always positive; direction carried separately
    currency: str
    credit_debit: CreditDebit
    status: EntryStatus
    booking_date: date
    value_date: date | None = None
    description: str | None = None
    counterparty: str | None = None
    reference: str | None = None


@dataclass
class Statement:
    """One account's activity over a period — the unit rendered to CAMT.053."""

    account: Account
    from_date: date
    to_date: date
    opening_balance: Balance | None = None
    closing_balance: Balance | None = None
    transactions: list[Transaction] = field(default_factory=list)

    @property
    def booked(self) -> list[Transaction]:
        """Only booked entries are imported in v1 (docs/DESIGN.md §5)."""
        return [t for t in self.transactions if t.status is EntryStatus.BOOKED]
