# Data Sources & Integrations — NZ Context

**Status:** Draft for review
**Owner:** scott.wishart@nzab.co.nz
**Last updated:** 2026-07-02

Three categories: **actuals** (client financial data), **market/assumption
data** (prices, rates), and **farm/production data** (herd, climate — later
phases). Verification status is marked per source; access terms for several
are P0/P3 open questions (PLAN.md §7).

Every ingestion path lands raw data in the Fabric data platform first
(bronze), then maps into the app's canonical model (ARCHITECTURE.md §4) — so
source data is replayable when mappings change.

---

## 1. Xero (primary actuals source) — verified pattern

Xero's official farming-integration architecture (verified against its
developer guide) is the model: **accounting software owns bank
reconciliation, invoicing, payables, GST and annual reports; the farm tool
owns budgeting, planning and livestock inventory**, syncing live actuals from
Xero. We implement the read-only half:

- **Scope**: chart of accounts, **tracking categories** (Xero's mechanism for
  multi-farm entities — verified; the CoA mapping layer consumes them as
  farm/enterprise dimensions), account transactions/journals, bank account
  balances, budget summary (useful at onboarding when the client's existing
  budget lives in Xero), GST basis metadata.
- **Pattern**: OAuth2 per client organisation (client authorises NZAB's app;
  consent recorded — SECURITY.md §4); incremental sync via modified-since
  filtering (verified as the fit for the watermark ingestion pattern,
  ARCHITECTURE.md §4); read-only scopes only.
- **Out of scope v1**: writing Stock Reconciliation Journals back to Xero
  (the full Figured-style two-way pattern). The domain model produces the
  journal (DOMAIN_MODEL.md §3.1); posting it can be enabled later without
  redesign.
- MYOB/other GLs: same canonical landing shape, adapter later if client mix
  demands.

## 2. Figured (where the client already budgets there)

- Access is relationship/partner-dependent — **[to confirm: API partner
  access terms; open question 3]**. Fallback: report exports at onboarding.
- Used for migration (pull existing budget + livestock recon as opening
  data), not as a live feed — clients on our tool budget in our tool.

## 3. Farm Focus (actuals for clients who code there)

- Documented integration is a **one-way GL transaction-file export** (Xero,
  MYOB, APS, CCH iFirm formats) — i.e. a standalone ledger, no public live
  API (verified as documented; fidelity **[to confirm]**).
- We ingest the export file (adviser-uploaded or client-emailed on a monthly
  cadence) through the same mapping workbench as Xero data. P2 must confirm
  exactly which fields survive the export (quantities? enterprise codes?) —
  this bounds how much driver detail (qty × price) we can recover from
  Farm Focus actuals vs dollars-only (PLAN.md §7.7).

## 4. Open banking / bank feeds (supplementary actuals, cash position)

- **Pathway (verified in security research)**: the **Customer and Product
  Data Act 2025** — NZ's consumer data right, banking designated first, with
  the Customer and Product Data (Banking) Standards 2025 in force since
  1 Dec 2025, based on Payments NZ API Centre standard v2.3.3. Receiving
  bank data as/via an **accredited requestor** carries obligations: security
  and insurance requirements, annual authorisation reminders to customers,
  revocation handling, and use limited to the customer's authorisation scope.
- **Reuse**: the existing BankAPI connector work (BNZ Account Information
  API, FAPI/OAuth2 + mTLS, consent lifecycle, incremental cursor sync —
  ../DESIGN.md) is directly reusable as the ingestion adapter here; the sink
  becomes the Fabric bronze layer instead of NetSuite.
- **Value**: near-real-time cash/OD position against limits (the peak-debt
  view, DOMAIN_MODEL.md §6) and a coding-quality cross-check on GL actuals.
  Not a replacement for coded actuals — bank lines carry no farm CoA.
- **Privacy**: bank feeds are *indirect collection* of personal information —
  IPP3A (in force 1 May 2026) requires making the individual aware; handled
  in the consent/onboarding flow (SECURITY.md §4). Phase 4 at scale; earlier
  for pilot clients already on the BNZ consent.

## 5. Market & assumption data (feeds the assumption sets, DOMAIN_MODEL.md §5.2)

| Source | Data | Access | Status |
| --- | --- | --- | --- |
| Dairy company announcements (Fonterra et al.) | Forecast milk price ranges, **advance rate schedules**, deferral terms | Public announcements; analyst-curated into assumption sets (low volume — a handful of updates/season) | Curation workflow: **firm**. Automated feed: not needed v1 |
| GDT (GlobalDairyTrade) | Auction results — leading indicator for price-revision triggers | Public results | Nice-to-have dashboard signal; not a budget input directly |
| RBNZ statistics | OCR, retail/wholesale rates series | Public statistical tables | **Firm** — feeds rate assumption sets; portfolio repricing (DOMAIN_MODEL.md §4) |
| AgriHQ / B+LNZ | Livestock schedule prices ($/kg by class/grade), store market | **Licensed** — terms **[to confirm; open question 3]** | P3; manual $/head entry works meanwhile |
| B+LNZ Economic Service | Sheep/beef benchmarks, farm classes | Publication-based | P4 with sheep/beef depth |
| DairyNZ / DairyBase | Benchmark statistics | Annual/seasonal publications (verified **not** continuously updated; benchmark groups need ≥20 farms) | Reference data for strategic reviews; no live feed to design for |
| NIWA | Climate/soil-moisture data | Public/licensed APIs | P4 — context in strategic reviews (e.g. drought narrative), not a financial input |

Assumption data is **centrally curated by NZAB analysts** with provenance
(source, date, who entered it) — a deliberate editorial step, not blind
automation: a milk-price revision should be a conscious, versioned event that
advisers act on (reforecast triggers), and locked scenarios must record
exactly which values they used.

## 6. Farm & production systems (later phases)

- **LIC / CRV (herd records)**, **NAIT** (movement/compliance), **FarmIQ /
  farm management systems**: potential to pre-populate and cross-check stock
  reconciliations (births, deaths, movements) — consent models for a firm
  acting on farmers' behalf are **[to confirm; open question 3]**. P4.
- **Dairy company production portals** (daily kgMS): the highest-value
  production feed — actual kgMS against budgeted kgMS monthly. Access is per-
  supplier authorisation **[to confirm]**. Until then, monthly kgMS entered
  from the company statement (already in the client's records) — the milk
  income driver line makes even manual entry cheap.

## 7. Ingestion principles

1. **Raw first** (bronze), map second — replayable, auditable (source refs
   kept end-to-end to the fact line).
2. **Watermark incremental** where the source supports it (Xero modified-
   since; bank feed cursors); watermark loading misses hard deletes, so
   periodic full-refresh reconciliation per entity (verified caveat).
3. **Nothing silently dropped** — unmapped accounts/classes queue in the
   mapping workbench.
4. **Consent-scoped**: every client-data connection has a recorded consent
   (scope, duration, revocation path); revocation stops sync and triggers the
   retention workflow (SECURITY.md §4).
5. **Amounts GST-exclusive** at the canonical layer; source GST treatment
   preserved for the GST line computation.
