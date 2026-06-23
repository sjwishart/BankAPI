# Onboarding & Access Checklist

The long-lead items that gate **production** (but not development against the
BNZ sandbox). Start the accreditation track early — it is paperwork/legal and
slow. Build against the sandbox in parallel.

## A. BNZ Open Banking access

- [ ] Register on the **BNZ Developer Portal** and create an application.
- [ ] Obtain **sandbox** credentials (client id/secret) for the Account
      Information API.
- [ ] Generate / register the **mutual TLS client certificate**.
- [ ] Generate / register the **request-object signing key** (FAPI).
- [ ] Confirm the **OAuth2 / consent** authorization flow and scopes
      (read-only account information).
- [ ] Note sandbox base URLs and endpoint paths for accounts / balances /
      transactions.
- [ ] Confirm **transaction history retention** exposed by the API (bounds the
      backfill window).
- [ ] Confirm **consent maximum duration** and the re-consent process.

## B. Payments NZ accreditation (production gate)

- [ ] Confirm whether **Payments NZ Third Party** accreditation is required for
      production access to your own accounts via the API Centre standard.
- [ ] If required, begin the accreditation application **now** (long lead time).
- [ ] Track any security, insurance, or assessment requirements it imposes.

## C. NetSuite setup (full admin access confirmed)

- [ ] Decide delivery path: **Auto Bank Statement Import (SFTP + Format
      Profile)** — recommended for v1 — vs Bank Feeds / Financial Institution
      Connectivity plug-in.
- [ ] Create / configure the **Format Profile** for CAMT.053 import.
- [ ] Map each BNZ account to its **NetSuite bank account / GL account**.
- [ ] Stand up the **SFTP endpoint** (or enable the connectivity plug-in).
- [ ] Confirm the exact **CAMT.053 variant** NetSuite expects so generated files
      validate.
- [ ] Configure / review **reconciliation matching rules** that will categorise
      imported lines.
- [ ] Test an import end-to-end in a **NetSuite sandbox** before production.

## D. Connector operations (build/runtime)

- [ ] Secrets store for mTLS key, signing key, OAuth credentials, tokens.
- [ ] Scheduler/host for the daily incremental run.
- [ ] Monitoring/alerting for failed runs, consent expiry, and delivery errors.
- [ ] Access-controlled, retention-limited storage for generated statement files.

---

### Critical path

```
BNZ Developer Portal (sandbox) ──► build M1–M4 against sandbox
            │
Payments NZ accreditation ────────────────────────────► production credentials ──► M5
            │
NetSuite Format Profile + SFTP (sandbox) ──► validate CAMT.053 import
```

Development (M1–M4) only needs the **BNZ sandbox** + a **NetSuite sandbox**.
Accreditation and production credentials are only needed for **M5**.
