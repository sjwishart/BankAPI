# BankAPI — BNZ → NetSuite Bank Statement Connector

A connector that pulls account and transaction data from **BNZ's Open Banking
Account Information API** and lands it in **NetSuite** as bank statement lines
for reconciliation.

> **Status:** Design phase. This repository currently contains the design and
> onboarding documentation only. No production code has been written yet.

## What it does (planned)

- Authenticates to BNZ using the Open Banking security profile (FAPI / OAuth2 +
  mutual TLS) and an account-information consent.
- Pulls accounts, balances, and transactions on a daily incremental schedule,
  with a one-time historical backfill.
- Normalises the data into an **ISO 20022 CAMT.053** bank statement file.
- Delivers the statement to NetSuite, where existing reconciliation and matching
  rules categorise and post the activity.

## Why this shape

We land **statement lines for reconciliation** rather than posting GL
transactions directly, so NetSuite's own matching engine handles
categorisation. CAMT.053 is used as the intermediate format because NetSuite
parses it natively. See [docs/DESIGN.md](docs/DESIGN.md) for the full rationale.

## Documentation

| Document | Purpose |
| --- | --- |
| [docs/DESIGN.md](docs/DESIGN.md) | Architecture, data flow, data mapping, security, and open questions. |
| [docs/ONBOARDING.md](docs/ONBOARDING.md) | External access checklist: BNZ portal, Payments NZ accreditation, NetSuite setup. |
| [docs/farm-budgeting/PLAN.md](docs/farm-budgeting/PLAN.md) | Plan for a separate initiative: NZAB's internal farm cashflow budgeting app (reuses this connector for open-banking ingestion). |

## Tech stack

Python. Rationale and dependency choices are in the design doc.
