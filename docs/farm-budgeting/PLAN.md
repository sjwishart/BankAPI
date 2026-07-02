# Farm Cashflow Budgeting App — Product & Delivery Plan

**Status:** Draft for review
**Owner:** scott.wishart@nzab.co.nz
**Last updated:** 2026-07-02

This is the master plan. Companion documents:

| Document | Purpose |
| --- | --- |
| [DOMAIN_MODEL.md](DOMAIN_MODEL.md) | The fundamental building blocks: clients, entities, farms, livestock, machinery, loans — and the budget/reforecast/actuals versioning model. |
| [DATA_SOURCES.md](DATA_SOURCES.md) | NZ data sources and integrations: Xero, Farm Focus, open banking, milk price, livestock schedules, interest rates, climate. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Azure internal data environment: app tier, data platform, identity, networking. |
| [SECURITY.md](SECURITY.md) | Data security and regulatory obligations (Privacy Act 2020, FMA, CPD Act 2025), Azure controls, governance. |
| [OUTPUTS.md](OUTPUTS.md) | The three deliverable types: variance reports, requests for finance, strategic review documents. |

Research basis: findings in this document set were produced by a verified
multi-source research pass (2026-07-02). Claims that could not be verified are
explicitly marked **[to confirm]** rather than stated as fact.

---

## 1. Goal

An internal NZAB application that lets advisers build farm budgets from first
principles — who the client is, what entities they operate through, the farms,
livestock, machinery and loans they hold — then model projected financial
performance through the season and produce bank-grade outputs:

1. **Variance reports** — actual vs budget vs reforecast, with persisted commentary.
2. **Requests for finance** — a structured pack a bank credit team can assess.
3. **Strategic review documents** — annual/periodic whole-of-business reviews.

New Zealand context only: NZ farm types, NZ seasonal conventions (June–May
dairy season, July–June sheep/beef year), NZ GST treatment, NZ industry KPI
conventions (DairyNZ/DairyBase, B+LNZ Economic Service), NZ entity structures
(trusts, partnerships, sharemilking, equity partnerships).

**In scope (v1 platform)**
- Adviser-operated: NZAB staff are the primary users.
- Multi-entity client groups with consolidation.
- Dairy first (largest client segment and best-verified conventions), with the
  domain model deliberately general enough for sheep, beef and mixed farms.
- Actuals ingestion from Xero (API) and Farm Focus (export files).
- Versioned budgets and reforecasts with full variance reporting.

**Out of scope (v1)**
- Farmer-facing self-service portal (phase 4 candidate).
- Payment initiation or any write-back into client accounting systems.
- Horticulture/arable-specific crop models (the enterprise abstraction should
  not preclude them).
- Replacing Xero/Farm Focus as the client's transaction-coding tool — we
  consume coded actuals, we don't recreate bank reconciliation.

---

## 2. Why build, and what to take from the incumbents

NZAB advisers currently work across Figured, Farm Focus and spreadsheets. The
incumbents each hold half the answer, and neither produces the outputs NZAB
sells (bank packs, strategic reviews) or gives NZAB a portfolio-wide data
asset.

### 2.1 What we take from Figured (verified where noted)

- **The connected-ledger integration pattern.** Figured's core differentiator
  is direct integration with cloud accounting software on a single connected
  ledger, sharing the accountant's chart of accounts and combining financial
  and production data. This follows Xero's official farming-integration
  architecture (verified against Xero's developer guide): the farm tool is the
  **subsidiary ledger and inventory system for livestock**; Xero remains the
  system of record for actuals, bank reconciliation, GST and annual reporting;
  the farm tool syncs live actuals from Xero and posts period-end **Stock
  Reconciliation Journals** so both systems agree. We adopt the read-only half
  of this pattern (sync actuals in; journal write-back is out of scope v1).
- **Livestock production tracking wired to the financials** — stock
  reconciliation (opening + births + purchases − deaths − sales = closing) as
  a first-class object that drives both the trading forecast and the balance
  sheet.
- **The adviser-side multi-farm view** — one adviser overseeing a portfolio of
  farm budgets, with status at a glance.
- Multi-farm entities modelled as Xero **tracking categories** (departments)
  — our CoA mapping layer must understand tracking categories, not just
  account codes (verified in Xero's guide).

### 2.2 What we take from Farm Focus **[to confirm by hands-on evaluation]**

Research could not verify Farm Focus feature detail from independent sources,
so this list is working knowledge to validate in a structured product
evaluation (see §6, P0):

- **Cash-first planning UX** — a working plan oriented around forward cashflow
  rather than accounting views; farmers and advisers plan in cash, GST-exclusive.
- **Automatic plan revision** — as actuals arrive, the current plan rolls
  forward without manual re-keying; our equivalent is the computed **Year
  Position** view (see DOMAIN_MODEL.md §6).
- **Low-friction transaction coding UX** including mobile — relevant to us
  only as a source-data quality consideration, since coding stays in the
  source systems.
- Its Xero relationship is a **one-way general-ledger file export** (also
  MYOB, APS, CCH iFirm), i.e. a standalone ledger — which is why ingesting
  Farm Focus data means file import, not a live API (see DATA_SOURCES.md §3).

### 2.3 What NZAB adds that neither has

1. **Bank-grade outputs as the product.** Variance packs, finance requests and
   strategic reviews generated from the data, with adviser commentary captured
   once during monthly monitoring and flowing through to documents.
2. **True multi-entity groups.** Land Co / Trade Co equity partnerships,
   trusts owning land leased to operating companies, per-shareholder salary
   vs distribution flows, inter-entity eliminations on consolidation
   (structures verified against DairyNZ guidance — see DOMAIN_MODEL.md §2).
3. **Immutable budget versioning with drift reporting.** The budget the bank
   approved is never edited; every reforecast is a new version; "what changed
   since approval, and why" is a first-class report (DOMAIN_MODEL.md §5–6).
4. **Industry-standard KPI layer.** DairyNZ **operating profit** (EBIT-like,
   with the five defined non-cash adjustments), per-ha / per-kgMS / %-of-GFR
   expression, DairyBase-comparable dimensions — so outputs read natively to
   rural bankers (verified; DOMAIN_MODEL.md §7).
5. **A portfolio data asset.** Every client budget lands in NZAB's Azure data
   environment: internal benchmarking, portfolio risk views (e.g. exposure to
   a $1 milk price fall across the book), and adviser workload management.

---

## 3. Users and core workflows

| User | Workflows |
| --- | --- |
| **NZAB adviser** (primary) | Onboard client group → capture entities/farms/assets/loans → build season budget → lock on approval → monthly: import actuals, review variances, write commentary → reforecast on trigger events → generate outputs. |
| **NZAB analyst** | Data QA on imports, CoA mapping maintenance, assumption curation (milk price, schedules, rates). |
| **NZAB leadership** | Portfolio dashboards (Power BI): pipeline, exposure, benchmarking. |
| **Farmer / client** (phase 4) | Review and approve budget, view year position, comment. |
| **Bank** (indirect) | Receives generated documents; never accesses the system. |

The one workflow to get perfect first: the **monthly monitoring loop** —
import actuals → auto-match to budget lines → adviser reviews variances,
classifies (price/volume/timing/permanent) and writes one-line commentary →
variance report generated. If that takes an adviser more than ~30 minutes per
client, the tool has failed its main job.

---

## 4. Feature set

### 4.1 Foundations
- Client group registry: people, entities, relationships, ownership %.
- Farm registry: property details, effective/total ha, farm type & production
  system, region (DairyBase's eight benchmark regions), operating arrangement
  (owner-operator, 50/50 or variable-order sharemilking, contract milking,
  lease, equity partnership).
- Asset registers: livestock (by stock class), plant & machinery, co-op
  shares, land.
- Facility register: term loans (fixed/floating tranches), overdrafts, HP and
  finance leases, with security linkage (what secures what).
- Canonical NZ farm chart of accounts + mapping layer from client CoAs.

### 4.2 Budgeting & forecasting engine
- Season budgets per entity, monthly phasing, GST-exclusive cash basis with
  GST as a modelled line.
- **Driver-based lines**: quantity × price stored separately (kgMS × advance
  rate, head × $/head, balance × interest rate) so variance decomposes into
  price/volume automatically.
- **Assumption sets** as versioned shared objects: milk price + advance
  schedule, interest rate curve, livestock schedule prices — "same plan, new
  milk price" is one action.
- Livestock reconciliation driving trading income and closing numbers.
- Scenario copies for what-if (dry summer, conversion, land purchase) distinct
  from the reforecast stream.
- **Non-cash adjustment layer** so the cash budget can also produce
  DairyNZ operating profit and balance-sheet movement (verified requirement:
  a cash-only ledger cannot produce DairyBase-comparable figures).

### 4.3 Actuals & monitoring
- Xero API sync (accounts, tracking categories, budget summary, actuals) —
  the verified Xero farming pattern, read-only.
- Farm Focus ingestion via export file.
- Open banking transaction feeds where a client consents (CPD Act 2025
  pathway; the existing BankAPI connector work is directly reusable — see
  DATA_SOURCES.md §4).
- Month-end close per entity: actual months lock, forecast months remain live.
- Variance workbench: four canonical comparisons (budget vs actual, latest
  forecast vs actual, original budget vs latest forecast, full-year outlook vs
  original budget), heat-mapped grid, drill to source transactions,
  timing-vs-permanent flagging, inline commentary.

### 4.4 Outputs (see OUTPUTS.md)
- Monthly variance pack; request-for-finance pack; strategic review document.
- All exports carry sensitivity labels and are audit-logged (SECURITY.md).

### 4.5 UI principles
- Spreadsheet-grade grid (months across, accounts down) with locked, visually
  distinct actual months and an advancing cutover line.
- Comparison mode: any two scenario versions side-by-side with variance
  columns.
- **Reforecast wizard**: snapshot current position → step through key drivers
  → cascade; minutes, not an afternoon.
- Bridge/waterfall charts for the drift story (budget EBIT → milk price →
  production → feed → interest → forecast EBIT).
- Keyboard-first data entry; bulk phasing tools (spread evenly, seasonal
  curve, copy last year).

---

## 5. Key design decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| System of record for actuals | **Client's accounting system (Xero et al.); we ingest, never own** | Verified Xero farming pattern: accounting software owns reconciliation/GST/annual accounts; farm tool owns budgeting/planning/livestock. Avoids competing with the client's accountant. |
| Budget mutability | **Immutable versions; approved budget locked forever** | The bank saw a specific budget. Every reforecast is a new full-year version with metadata. Drift is reportable only if the original survives. |
| Ledger basis | **GST-exclusive cash, monthly, with a non-cash adjustment layer** | NZ farm budgeting convention; the adjustment layer (livestock movement, unpaid labour, feed inventory, run-off, depreciation) produces DairyNZ operating profit for benchmarking. |
| Line structure | **Driver-based (qty × price) wherever a driver exists** | Enables price/volume variance decomposition — the explanation banks actually want. |
| KPI conventions | **DairyNZ/DairyBase for dairy; B+LNZ Economic Service conventions for sheep/beef [to confirm]** | Outputs must read natively to rural bankers; banks use DairyBase records in dairy stress testing. |
| First farm type | **Dairy** | Best-verified conventions, largest advisory segment; enterprise abstraction keeps sheep/beef/mixed close behind. |
| Platform | **Azure internal data environment: App Service/Container Apps + Azure SQL app tier; Fabric (OneLake, pipelines, warehouse, Power BI) data platform; Entra ID throughout** | Matches Microsoft's current enterprise-BI reference architecture (verified); NZAB is a Microsoft shop. See ARCHITECTURE.md. |
| Security posture | **Private-by-default, NZ data residency (NZ North, service availability permitting), engine-level client scoping** | See SECURITY.md. |

---

## 6. Delivery phases

**P0 — Foundations & validation (~6–8 weeks)**
- Hands-on structured evaluation of Figured and Farm Focus against §2 (fills
  the verification gaps honestly — we use both today, so this is cheap).
- Confirm bank pack formats with 2–3 friendly bank contacts (research open
  question; NZAB's relationships make this direct).
- Canonical CoA drafted with NZAB advisers; domain model review.
- Azure landing zone: subscriptions, Entra groups, networking, policy
  baseline, environments (see ARCHITECTURE.md §7).
- **Exit criteria:** signed-off domain model + CoA; security baseline deployed;
  bank output formats confirmed.

**P1 — Core registry + budgeting engine (~10–12 weeks)**
- Client/entity/farm/asset/facility registries.
- Budget grid, driver lines, assumption sets, livestock reconciliation.
- Budget approval + locking. First real client budgets built in parallel with
  spreadsheets (shadow run).
- **Exit criteria:** 5 pilot client groups fully modelled; budget output
  matches the adviser's spreadsheet.

**P2 — Actuals + variance + first outputs (~10–12 weeks)**
- Xero API ingestion + CoA mapping workbench; Farm Focus file import.
- Month-end close, variance workbench, commentary, reforecast wizard.
- Variance report generation (the monthly pack).
- **Exit criteria:** monthly monitoring loop < 30 min/client on pilots;
  variance pack accepted by a bank contact.

**P3 — Bank packs, strategic reviews, data feeds (~8–10 weeks)**
- Request-for-finance pack and strategic review document generation.
- Market data feeds: milk price/advance schedule, RBNZ rates; livestock
  schedule pricing subject to licensing [to confirm].
- KPI/benchmarking layer; portfolio Power BI.
- **Exit criteria:** a real finance request submitted to a bank from the tool.

**P4 — Scale & extend**
- Sheep/beef/mixed enterprise depth (B+LNZ conventions), open banking feeds
  at scale, farmer-facing portal, scenario library, NIWA/production data
  enrichment.

---

## 7. Open questions

Carried from the research pass and planning; owners to be assigned at P0.

1. **Bank formats** — what do Rabobank/ANZ/BNZ/ASB actually require in a
   lending application and annual review? Obtain real templates through NZAB
   relationships. (Blocks OUTPUTS.md finalisation; P0.)
2. **Sharemilking modelling detail** — 50/50 vs variable-order income/expense
   splits and livestock ownership boundaries; validate DOMAIN_MODEL.md §2.4
   with NZAB's sharemilker clients. (P0/P1.)
3. **Data source access terms** — Figured API partner access; Fonterra feeds;
   AgriHQ/B+LNZ schedule licensing; LIC/CRV and NAIT consent models for a firm
   acting on farmers' behalf. (P3.)
4. **B+LNZ conventions** — sheep/beef KPI and CoA equivalents (farm classes,
   EFS, per-SU metrics) and any benchmark confidentiality thresholds. (P4
   design, P0 awareness.)
5. **Azure NZ North service availability** — confirm required services/SKUs
   (Fabric capacity, SQL tiers, Container Apps) are live in the region;
   fallback Australia East is acceptable under OPC cross-border guidance.
   (P0; SECURITY.md §2.)
6. **NZAB's FMA licensing status** — determines whether FAP standard
   conditions (records, BCP/tech-systems, incident notification) bind directly.
   Confirmed: **no AML/CFT reporting-entity obligations apply**. (P0;
   SECURITY.md §1.)
7. **Farm Focus export fidelity** — exactly which fields (quantities?
   enterprise codes?) survive its GL export; determines how much driver detail
   we can recover from Farm Focus-coded actuals. (P2.)
