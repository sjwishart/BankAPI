"""BNZ Open Banking -> NetSuite bank statement connector.

See docs/DESIGN.md for architecture. The package is laid out as:

    auth/        FAPI/OAuth2 client, mTLS, token + consent management
    bnz/         BNZ Account Information API client + response handling
    state/       per-account cursor persistence (idempotency)
    transform/   canonical model + CAMT.053 generation
    sink/        delivery into NetSuite (local file / SFTP)
    cli/         backfill / sync / dry-run entry points
"""

__version__ = "0.1.0"
