"""Tests for the mock client and CAMT.053 generation."""

from __future__ import annotations

from datetime import date
from xml.etree import ElementTree as ET

from bankapi.bnz.mock import MockBNZClient
from bankapi.models import BalanceType, EntryStatus, Statement
from bankapi.transform.camt053 import render_statement

_NS = {"c": "urn:iso:std:iso:20022:tech:xsd:camt.053.001.02"}


def _statement() -> Statement:
    client = MockBNZClient()
    account = next(a for a in client.list_accounts() if a.account_id == "ACC-0001")
    balances = {b.type: b for b in client.get_balances("ACC-0001")}
    txns = list(
        client.get_transactions("ACC-0001", from_date=date(2026, 6, 1), to_date=date(2026, 6, 23))
    )
    return Statement(
        account=account,
        from_date=date(2026, 6, 1),
        to_date=date(2026, 6, 23),
        opening_balance=balances[BalanceType.OPENING],
        closing_balance=balances[BalanceType.CLOSING],
        transactions=txns,
    )


def test_mock_filters_by_date_range():
    client = MockBNZClient()
    txns = list(
        client.get_transactions("ACC-0001", from_date=date(2026, 6, 6), to_date=date(2026, 6, 30))
    )
    ids = {t.transaction_id for t in txns}
    assert "TXN-1001" not in ids  # booked 06-05, outside range
    assert "TXN-1002" in ids


def test_booked_excludes_pending():
    stmt = _statement()
    booked_ids = {t.transaction_id for t in stmt.booked}
    assert booked_ids == {"TXN-1001", "TXN-1002"}
    assert all(t.status is EntryStatus.BOOKED for t in stmt.booked)


def test_camt053_structure():
    xml = render_statement(_statement(), msg_id="MSG-1")
    root = ET.fromstring(xml)

    # Only booked entries are rendered (pending TXN-1003 excluded).
    entries = root.findall(".//c:Ntry", _NS)
    assert len(entries) == 2

    # Account identification carried through.
    acct_id = root.find(".//c:Acct/c:Id/c:Othr/c:Id", _NS)
    assert acct_id is not None and acct_id.text == "02-1234-0567890-00"

    # Credit entry has the expected amount, currency and direction.
    first = entries[0]
    amt = first.find("c:Amt", _NS)
    assert amt is not None and amt.text == "1500.00"
    assert amt.get("Ccy") == "NZD"
    assert first.find("c:CdtDbtInd", _NS).text == "CRDT"

    # Opening + closing balances present.
    assert len(root.findall(".//c:Bal", _NS)) == 2


def test_camt053_is_valid_xml_with_declaration():
    xml = render_statement(_statement(), msg_id="MSG-1")
    assert xml.startswith(b'<?xml version="1.0" encoding="UTF-8"?>')
    ET.fromstring(xml)  # parses without error
