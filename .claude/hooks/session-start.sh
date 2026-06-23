#!/bin/bash
set -euo pipefail

# Install the connector and its dev tooling (pytest, ruff, mypy) so tests and
# linters are runnable in Claude Code on the web sessions. Idempotent: pip
# install is safe to re-run and benefits from the cached container state.

# Only run in the remote (web) environment.
if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

cd "$CLAUDE_PROJECT_DIR"

python3 -m pip install --quiet -e ".[dev]"
