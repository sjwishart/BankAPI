"""Render a canonical Statement to ISO 20022 CAMT.053.

CAMT.053 (BankToCustomerStatement) is what NetSuite's Auto Bank Statement
Import parses natively via a Format Profile (docs/DESIGN.md §3). This generator
emits the structurally-important subset of camt.053.001.02. The exact variant
NetSuite expects must be confirmed (docs §9 item 5) before relying on it for a
live import; tests assert structure, not NetSuite acceptance.

Stdlib xml.etree only.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from xml.etree import ElementTree as ET

from bankapi.models import Balance, Statement

_NS = "urn:iso:std:iso:20022:tech:xsd:camt.053.001.02"


def _money(value: Decimal) -> str:
    return f"{value:.2f}"


def _el(parent: ET.Element, tag: str, text: str | None = None) -> ET.Element:
    child = ET.SubElement(parent, tag)
    if text is not None:
        child.text = text
    return child


def _balance(stmt_el: ET.Element, bal: Balance) -> None:
    bal_el = _el(stmt_el, "Bal")
    tp = _el(bal_el, "Tp")
    cd = _el(tp, "CdOrPrtry")
    _el(cd, "Cd", bal.type.value)
    amt = _el(bal_el, "Amt", _money(bal.amount))
    amt.set("Ccy", bal.currency)
    # Sign indicator: balances are reported as a credit/debit position.
    _el(bal_el, "CdtDbtInd", "CRDT" if bal.amount >= 0 else "DBIT")
    dt = _el(bal_el, "Dt")
    _el(dt, "Dt", bal.as_of.date().isoformat())


def render_statement(statement: Statement, *, msg_id: str) -> bytes:
    """Render one account Statement to a CAMT.053 XML document (bytes)."""
    root = ET.Element("Document", xmlns=_NS)
    doc = _el(root, "BkToCstmrStmt")

    grp = _el(doc, "GrpHdr")
    _el(grp, "MsgId", msg_id)
    _el(grp, "CreDtTm", datetime.now(timezone.utc).isoformat(timespec="seconds"))

    stmt = _el(doc, "Stmt")
    _el(stmt, "Id", msg_id)
    _el(stmt, "CreDtTm", datetime.now(timezone.utc).isoformat(timespec="seconds"))

    acct = _el(stmt, "Acct")
    acct_id = _el(acct, "Id")
    othr = _el(acct_id, "Othr")
    _el(othr, "Id", statement.account.identification)
    _el(acct, "Ccy", statement.account.currency)
    if statement.account.name:
        _el(acct, "Nm", statement.account.name)

    period = _el(stmt, "FrToDt")
    _el(period, "FrDtTm", statement.from_date.isoformat() + "T00:00:00")
    _el(period, "ToDtTm", statement.to_date.isoformat() + "T23:59:59")

    if statement.opening_balance:
        _balance(stmt, statement.opening_balance)
    if statement.closing_balance:
        _balance(stmt, statement.closing_balance)

    for txn in statement.booked:
        ntry = _el(stmt, "Ntry")
        _el(ntry, "NtryRef", txn.transaction_id)
        amt = _el(ntry, "Amt", _money(txn.amount))
        amt.set("Ccy", txn.currency)
        _el(ntry, "CdtDbtInd", txn.credit_debit.value)
        _el(ntry, "Sts", txn.status.value)
        bookg = _el(ntry, "BookgDt")
        _el(bookg, "Dt", txn.booking_date.isoformat())
        if txn.value_date:
            valdt = _el(ntry, "ValDt")
            _el(valdt, "Dt", txn.value_date.isoformat())

        dtls = _el(ntry, "NtryDtls")
        txdtls = _el(dtls, "TxDtls")
        refs = _el(txdtls, "Refs")
        _el(refs, "AcctSvcrRef", txn.transaction_id)
        if txn.reference:
            _el(refs, "EndToEndId", txn.reference)
        if txn.counterparty:
            rel = _el(txdtls, "RltdPties")
            party = _el(rel, "Cdtr" if txn.credit_debit.value == "CRDT" else "Dbtr")
            _el(party, "Nm", txn.counterparty)
        if txn.description:
            rmt = _el(txdtls, "RmtInf")
            _el(rmt, "Ustrd", txn.description)

    ET.indent(root)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8")
