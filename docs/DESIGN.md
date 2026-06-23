# Design: BNZ → NetSuite Bank Statement Connector

**Status:** Draft for review
**Owner:** scott.wishart@nzab.co.nz
**Last updated:** 2026-06-23

---

## 1. Goal

Automatically bring BNZ bank account activity into NetSuite so it can be
reconciled against NetSuite's ledger, with no manual statement download/upload.

**In scope (v1)**
- Read-only access to BNZ accounts: account list, balances, transactions.
- Daily incremental sync + a bounded one-time historical backfill.
- Delivery into NetSuite as bank statement lines for reconciliation.

**Out of scope (v1)**
- Payment initiation (moving money). Read-only only.
- Posting directly to the General Ledger or rebuilding categorisation logic.
- Multi-bank support. Architecture should not preclude it, but only BNZ is built.

---

## 2. Key design decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| Language / runtime | **Python** | First-class libraries for OAuth2/FAPI, mutual TLS, JWT-signed request objects (`httpx`, `cryptography`, `authlib`). Easy to run as a scheduled container/cloud function. |
| NetSuite target | **Bank statement lines** (reconciliation), not GL postings | BNZ provides raw bank activity with no GL account / customer / category. Posting to the GL would mean re-implementing NetSuite's matching rules. Statement lines let NetSuite's reconciliation engine do that job. |
| Intermediate format | **ISO 20022 CAMT.053** | NetSuite parses CAMT.053 natively via a Format Profile. Well-specified, bank-neutral, keeps the connector decoupled from NetSuite internals. |
| Sync pattern | **Daily incremental + one-time backfill**, dedup on bank transaction ID, per-account cursor state | Open banking transaction endpoints support date-range queries. Cursor state makes runs idempotent and recoverable. |
| Direction | **Read-only** | v1 has no payment requirement; read-only dramatically reduces accreditation and security scope. |

These reflect the decisions confirmed during planning. Open items are in §9.

---

## 3. Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  BNZ Open Banking — Account Information API                   │
│  (Payments NZ API Centre standard; FAPI security profile)     │
│   • OAuth2 authorization + account-information consent        │
│   • mutual TLS (client cert)                                  │
│   • GET accounts → balances → transactions (date-ranged)      │
└───────────────┬───────────────────────────────────────────────┘
                │ HTTPS (mTLS)
                ▼
┌─────────────────────────────────────────────────────────────┐
│  Connector (Python)                                           │
│                                                               │
│   auth/        FAPI/OAuth2 client, mTLS, signed request obj,  │
│                consent + token storage and refresh            │
│   bnz/         API client: accounts, balances, transactions   │
│   state/       per-account last-synced cursor (idempotency)   │
│   transform/   BNZ model → canonical model → CAMT.053         │
│   sink/        deliver statement file to NetSuite             │
│   cli/         backfill, sync, dry-run commands               │
└───────────────┬───────────────────────────────────────────────┘
                │ CAMT.053 file
                ▼
┌─────────────────────────────────────────────────────────────┐
│  NetSuite ingestion                                           │
│   • Auto Bank Statement Import (SFTP drop + Format Profile)   │
│     — OR — Bank Feeds / Financial Institution Connectivity    │
│   • → Bank statement lines → Reconciliation + matching rules  │
└─────────────────────────────────────────────────────────────┘
```

### 3.1 Delivery options into NetSuite

Two supported paths; we will pick one in §9 once the NetSuite side is scoped.
The connector's `sink/` layer abstracts this so the choice is swappable.

1. **Auto Bank Statement Import (file-based).** Connector writes CAMT.053 to an
   SFTP location NetSuite polls, governed by a Format Profile. Simplest to build
   and test; fully decoupled.
2. **Bank Feeds / Financial Institution Connectivity plug-in.** Tighter
   integration, but more NetSuite-side configuration and a plug-in to maintain.

**Recommendation:** start with Auto Bank Statement Import (file + SFTP). It is
the lowest-coupling option and lets us validate the CAMT.053 output independently
of live bank access.

---

## 4. Data flow

### 4.1 One-time backfill
1. Establish consent + tokens (operator-driven, interactive authorization).
2. For each account: page transactions over the retained history window
   (subject to what the BNZ API exposes — confirm retention, see §9).
3. Transform → CAMT.053 statement file(s), chunked by account + period.
4. Deliver to NetSuite. Record the high-water cursor per account.

### 4.2 Daily incremental
1. Refresh tokens; ensure consent is still valid (re-consent if expired).
2. For each account: query transactions from `last_cursor` → now.
3. Dedup on the bank's unique transaction identifier.
4. Transform → CAMT.053; deliver; advance cursor on success only.

### 4.3 Idempotency & recovery
- Cursor advances **only** after successful delivery, so a failed run re-pulls.
- Dedup on transaction ID protects against overlap from a re-pull.
- Each delivered statement file is uniquely named (account + date range + run id).

---

## 5. Data mapping (BNZ → CAMT.053 → NetSuite)

Field names below follow the Payments NZ / OBIE Account Information model and
ISO 20022 CAMT.053. **Exact field availability must be confirmed against the BNZ
sandbox** (see §9) — this table is the intended mapping, not a verified contract.

| Concept | BNZ (Account Information) | CAMT.053 | NetSuite |
| --- | --- | --- | --- |
| Account | `Account.AccountId` / identification | `Stmt/Acct/Id` | Bank account record (mapped in Format Profile) |
| Statement period | derived from query range | `Stmt/FrToDt` | Statement date range |
| Opening / closing balance | `Balance` (e.g. ClosingAvailable / Booked) | `Stmt/Bal` (OPBD / CLBD) | Statement opening/closing balance |
| Transaction | `Transaction` entry | `Stmt/Ntry` | Statement line |
| Amount + direction | `Amount` + `CreditDebitIndicator` | `Ntry/Amt` + `CdtDbtInd` | Line amount (signed) |
| Booking date | `BookingDateTime` | `Ntry/BookgDt` | Line date |
| Value date | `ValueDateTime` | `Ntry/ValDt` | Value date |
| Unique id (dedup key) | `TransactionId` | `Ntry/NtryRef` / `AcctSvcrRef` | — (dedup happens in connector) |
| Description / counterparty | `TransactionInformation`, `MerchantDetails`, creditor/debtor names | `Ntry/NtryDtls/TxDtls/RmtInf` etc. | Line memo / matching fields |
| Status | `Status` (Booked/Pending) | `Ntry/Sts` | Only **Booked** imported in v1 |

**Pending transactions:** excluded from v1 statement output (they are not final
and would churn during reconciliation). Revisit if a use case needs them.

---

## 6. Security

- **Transport:** mutual TLS to BNZ using a client certificate issued/registered
  via the BNZ Developer Portal. Standard TLS verification everywhere; never
  disabled.
- **Request signing:** FAPI requires signed request objects (JWT) for
  authorization requests; signing key managed alongside the mTLS cert.
- **Secrets:** mTLS private key, signing key, OAuth client credentials, and
  refresh/consent tokens stored in a secrets manager (e.g. cloud KMS/secret
  store), never in the repo. Local dev uses a `.env` that is git-ignored.
- **Consent lifecycle:** account-information consents expire and must be
  re-authorized; the connector detects expiry and surfaces a re-consent action.
  Document the maximum consent duration once confirmed with BNZ.
- **Least privilege:** read-only scopes only. No payment scopes requested.
- **Data at rest:** statement files contain financial data; storage location
  (SFTP, object store) must be access-controlled and retention-limited.

---

## 7. Tech stack & dependencies (proposed)

- **Python 3.11+**
- **Core** — stdlib only. The canonical model, CAMT.053 generation, pipeline,
  cursor store, and the dry-run path have no required third-party dependencies,
  so tests/linters/dry-run install nothing heavy. CAMT.053 is generated with
  `xml.etree`.
- **`live` extra** (production integration only):
  - `httpx` — HTTP client with mTLS support
  - `authlib` — OAuth2 / OIDC / FAPI client, JWT handling
  - `cryptography` — key/cert handling, request-object signing
  - `pydantic` / `pydantic-settings` — typed config validation
  - `paramiko` — SFTP delivery
- **`dev` extra** — `pytest`, `ruff`, `mypy`.
- Packaging/run: containerised; scheduled via the host platform's cron/scheduler.

---

## 8. Project layout (planned)

```
bankapi/
  auth/        # FAPI/OAuth2 client, mTLS, token + consent management
  bnz/         # BNZ Account Information API client + response models
  state/       # cursor persistence (per-account high-water mark)
  transform/   # canonical model + CAMT.053 generation
  sink/        # NetSuite delivery (SFTP file drop; pluggable)
  cli/         # backfill / sync / dry-run entry points
  config.py    # typed config (env-driven)
tests/
  fixtures/    # recorded/mocked BNZ sandbox responses
docs/
  DESIGN.md
  ONBOARDING.md
```

---

## 9. Open questions / to confirm

These gate the build but most can be answered against the **BNZ sandbox** in
parallel with accreditation.

1. **BNZ transaction history retention** — how far back does the Account
   Information API expose transactions? Bounds the backfill window.
2. **Consent maximum duration & re-consent UX** — how long is an
   account-information consent valid, and what's the re-authorization flow for an
   unattended connector?
3. **Field availability** — confirm the §5 mapping against actual sandbox
   responses (counterparty names, merchant details, value vs booking dates,
   stable transaction IDs for dedup).
4. **NetSuite delivery path** — Auto Bank Statement Import (SFTP + Format
   Profile) vs Bank Feeds plug-in. Recommendation: SFTP file import for v1.
5. **CAMT.053 profile NetSuite expects** — confirm the exact CAMT.053 variant /
   Format Profile settings NetSuite needs so generated files validate on import.
6. **Accreditation requirement** — confirm whether Payments NZ Third Party
   accreditation is required for production access to your own accounts, and
   start that process early (long lead time). See ONBOARDING.md.

---

## 10. Milestones (proposed)

1. **M0 — Design sign-off** (this doc) + start onboarding paperwork.
2. **M1 — BNZ sandbox auth:** FAPI/OAuth2 + mTLS handshake, consent, token
   refresh against sandbox.
3. **M2 — Read path:** accounts → balances → transactions, with cursor state.
4. **M3 — CAMT.053 generation:** transform + validate sample files against the
   NetSuite Format Profile (test import in a NetSuite sandbox).
5. **M4 — Delivery:** SFTP sink + end-to-end dry run (mocked BNZ → real NetSuite
   sandbox import).
6. **M5 — Production:** swap sandbox for production credentials once accredited;
   run backfill; enable daily schedule + monitoring/alerting.
