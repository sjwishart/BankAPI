"""End-to-end pipeline test against the mock client + local sink."""

from __future__ import annotations

from datetime import date

from bankapi.bnz.mock import MockBNZClient
from bankapi.pipeline import Pipeline
from bankapi.sink.local import LocalSink
from bankapi.state.cursor import CursorStore


def test_pipeline_delivers_and_advances_cursor(tmp_path):
    client = MockBNZClient()
    sink = LocalSink(tmp_path / "out")
    cursors = CursorStore(tmp_path / "state")
    pipeline = Pipeline(client, sink, cursors)

    results = pipeline.run(
        from_date=date(2026, 6, 1), to_date=date(2026, 6, 23), run_id="test"
    )

    by_account = {r.account_id: r for r in results}

    # ACC-0001 has 2 booked txns -> delivered, cursor advanced to latest booking.
    acc1 = by_account["ACC-0001"]
    assert acc1.transactions == 2
    assert acc1.delivered_to is not None
    assert (tmp_path / "out" / "ACC-0001-2026-06-01-2026-06-23-test.xml").exists()
    assert cursors.get("ACC-0001") == date(2026, 6, 10)

    # ACC-0002 has no transactions -> nothing delivered, no cursor.
    acc2 = by_account["ACC-0002"]
    assert acc2.transactions == 0
    assert acc2.delivered_to is None
    assert cursors.get("ACC-0002") is None


def test_incremental_resumes_from_cursor(tmp_path):
    client = MockBNZClient()
    sink = LocalSink(tmp_path / "out")
    cursors = CursorStore(tmp_path / "state")
    cursors.set("ACC-0001", date(2026, 6, 5))  # already synced through 06-05
    pipeline = Pipeline(client, sink, cursors)

    results = pipeline.run_incremental(
        to_date=date(2026, 6, 23), run_id="inc", default_lookback_days=7
    )
    acc1 = next(r for r in results if r.account_id == "ACC-0001")

    # Only TXN-1002 (06-10) is after the cursor; TXN-1001 (06-05) excluded.
    assert acc1.transactions == 1
    assert cursors.get("ACC-0001") == date(2026, 6, 10)
