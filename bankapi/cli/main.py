"""CLI for the connector.

Commands:
    dry-run    End-to-end run against mocked BNZ data -> CAMT.053 -> local sink.
               Requires no credentials; useful for development and demos.
    backfill   One-time historical pull (requires live BNZ config). STUB until M2.
    sync       Daily incremental pull (requires live BNZ config). STUB until M2.

Run: ``python -m bankapi.cli.main <command> [options]`` or ``bankapi <command>``.
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, timedelta

from bankapi.bnz.mock import MockBNZClient
from bankapi.config import Config
from bankapi.pipeline import Pipeline
from bankapi.sink.local import LocalSink
from bankapi.state.cursor import CursorStore


def _build_pipeline_live(config: Config) -> Pipeline:
    """Wire the live pipeline. Auth/client are stubs until M1/M2."""
    from bankapi.auth.client import FapiAuthClient  # noqa: F401 (stub)
    from bankapi.bnz.client import BNZClient  # noqa: F401 (stub)

    raise NotImplementedError(
        "Live backfill/sync requires the BNZ auth + client implementation "
        "(M1/M2). Use `dry-run` for now. See docs/DESIGN.md §10."
    )


def cmd_dry_run(args: argparse.Namespace) -> int:
    config = Config.load(require_bnz=False)
    out_dir = args.out or config.sink.out_dir
    client = MockBNZClient()
    sink = LocalSink(out_dir)
    cursors = CursorStore(config.state_dir)
    pipeline = Pipeline(client, sink, cursors)

    to_date = date.today()
    from_date = to_date - timedelta(days=args.days)
    results = pipeline.run(from_date=from_date, to_date=to_date, run_id="dryrun")

    print(f"Dry run: {from_date} -> {to_date}")
    for r in results:
        if r.delivered_to:
            print(f"  {r.account_id}: {r.transactions} txns -> {r.delivered_to}")
        else:
            print(f"  {r.account_id}: no booked transactions in range")
    return 0


def cmd_backfill(args: argparse.Namespace) -> int:
    config = Config.load(require_bnz=True)
    pipeline = _build_pipeline_live(config)  # raises NotImplementedError (M2)
    to_date = date.today()
    from_date = to_date - timedelta(days=config.backfill_days)
    pipeline.run(from_date=from_date, to_date=to_date, run_id="backfill")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    config = Config.load(require_bnz=True)
    pipeline = _build_pipeline_live(config)  # raises NotImplementedError (M2)
    pipeline.run_incremental(
        to_date=date.today(), run_id="sync", default_lookback_days=7
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bankapi", description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    p_dry = sub.add_parser("dry-run", help="mocked BNZ -> CAMT.053 -> local file")
    p_dry.add_argument("--days", type=int, default=90, help="lookback window (default 90)")
    p_dry.add_argument("--out", help="output directory (default from config)")
    p_dry.set_defaults(func=cmd_dry_run)

    p_back = sub.add_parser("backfill", help="one-time historical pull (live)")
    p_back.set_defaults(func=cmd_backfill)

    p_sync = sub.add_parser("sync", help="daily incremental pull (live)")
    p_sync.set_defaults(func=cmd_sync)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
