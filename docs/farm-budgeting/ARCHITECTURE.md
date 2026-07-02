# Azure Architecture — Internal Data Environment

**Status:** Draft for review
**Owner:** scott.wishart@nzab.co.nz
**Last updated:** 2026-07-02

Two cooperating halves on one Azure estate: an **application tier** (the
adviser-facing budgeting app, operational data in Azure SQL) and a **data
platform** (Microsoft Fabric: ingestion, warehouse, Power BI). The data
platform follows Microsoft's current enterprise-BI reference architecture on
Fabric (verified, Nov 2025 revision — it replaced the deprecated Synapse
guidance). Security posture is private-by-default; controls are specified in
SECURITY.md and assumed throughout.

---

## 1. Overview

```
                        Microsoft Entra ID  (SSO, MFA, Conditional Access, PIM)
                                   │ identity for everything below
┌──────────────────────────────────┼───────────────────────────────────────────┐
│  APPLICATION TIER                ▼                                            │
│  Adviser browser ──HTTPS──▶ App Service (web app + API)                       │
│                              │  managed identity                              │
│                              ├──▶ Azure SQL (operational DB: registries,      │
│                              │     scenarios, fact lines, commentary)         │
│                              │     RLS by client_group · TDE · auditing       │
│                              ├──▶ Key Vault (external API creds, certs)       │
│                              ├──▶ Blob Storage (imports, generated documents) │
│                              └──▶ Service Bus / queue (imports, doc builds)   │
│         Functions / container jobs: ingestion adapters, document generation   │
└───────────────────────────────────┬───────────────────────────────────────────┘
                                    │ nightly + on-demand sync (watermark)
┌───────────────────────────────────▼───────────────────────────────────────────┐
│  DATA PLATFORM — Microsoft Fabric                                              │
│   OneLake (bronze: raw source data ─ silver: canonical ─ gold: reporting)      │
│   Data Factory pipelines — metadata-driven, watermark incremental ingestion    │
│   Warehouse/Lakehouse (gold: star schema over scenarios/facts/KPIs)           │
│   Power BI (portfolio dashboards, benchmarking; RLS; sensitivity labels)      │
└───────────────────────────────────────────────────────────────────────────────┘
External sources → ingestion adapters: Xero API · Farm Focus files · open
banking (BankAPI connector) · RBNZ · curated assumption entry
```

Everything sits behind **private endpoints** on a small hub/spoke VNet; no
public network access on SQL, Storage, or Key Vault; App Service reached via
its front door with Entra pre-authentication (internal app — no anonymous
surface). Details: SECURITY.md §2.

---

## 2. Why app tier + data platform (not one or the other)

- The **budgeting app is transactional**: scenario editing, locking,
  commentary, approvals — row-level operations with integrity constraints.
  That's Azure SQL territory (and RLS at the engine gives client scoping the
  BI layer can't be trusted alone to enforce).
- The **portfolio/benchmarking/reporting workloads are analytical**: cross-
  client aggregation, KPI trends, Power BI. That's the Fabric half, fed from
  the app tier and from raw source data (verified reference pattern: OneLake
  + Data Factory pipelines + Warehouse + Power BI + Entra ID + Purview
  labels).
- Raw source data (Xero pulls, bank feeds, Farm Focus files) lands in
  **bronze first** so mapping changes are replayable without re-fetching
  (DATA_SOURCES.md §7); the app consumes mapped actuals from the platform.

## 3. Application tier

| Component | Choice | Notes |
| --- | --- | --- |
| Web/API | **App Service** (single app, server-rendered + API; or SPA + API) | Small internal user base (~tens of advisers); App Service over Container Apps for operational simplicity unless P0 landing-zone review says otherwise |
| Operational DB | **Azure SQL Database** | Business-critical or GP tier, zone-redundant where available; PITR + geo-redundant backup by default; RLS, TDE, auditing (SECURITY.md §2) |
| Async work | **Functions** + Storage queues / Service Bus | Ingestion runs, document generation (variance packs, finance requests as rendered PDFs/Excel), scheduled syncs |
| Documents | **Blob Storage** | Immutable-versioned container for generated outputs (what was sent to a bank is retained exactly as sent — OUTPUTS.md §5); separate container for import staging |
| Config/secrets | Managed identities everywhere; **Key Vault** only for external credentials (Xero client secret, bank mTLS certs) | No connection strings in config |

The grid-heavy budgeting UI is the main front-end engineering risk (PLAN.md
§4.5); framework choice (e.g. React + a proven data-grid) is a P1 decision,
not an architecture constraint.

## 4. Data platform (Fabric)

- **OneLake, medallion layout**: `bronze` raw per source system (immutable,
  append-only), `silver` canonical (mapped actuals, conformed dimensions),
  `gold` star schema for reporting (fact: scenario lines/KPIs; dimensions:
  client group, entity, farm, account, season, scenario version, benchmark
  dims).
- **Data Factory pipelines, metadata-driven**: one parameterised pipeline
  pattern per source family, driven by a control table (which Xero orgs,
  which watermark, which schedule) — the verified reference pattern for
  incremental ingestion at scale; Xero's modified-since filtering fits it
  directly. Watermark misses hard deletes → scheduled full-refresh
  reconciliation per entity (verified caveat; DATA_SOURCES.md §7).
- **Power BI**: portfolio dashboards (exposure, refixing calendar, milk-price
  sensitivity across the book), internal benchmarking, adviser workload.
  Advisers are **Viewers** only (RLS is enforced only for the Viewer role —
  verified; SECURITY.md §2); report exports carry Purview sensitivity labels.
- **Capacity**: a small F-SKU Fabric capacity; pause/scale by environment.

## 5. Ingestion adapters

Live outside Fabric as Functions/containers when they need secrets/mTLS
(bank feeds, Xero OAuth), writing to bronze; simple pulls (RBNZ tables) can
be pipeline-native. The **BankAPI connector** (../DESIGN.md) slots in as the
open-banking adapter with its sink pointed at bronze instead of NetSuite —
its auth, consent and cursor machinery carry over unchanged.

## 6. Environments & IaC

- **Dev / Test / Prod** as separate resource groups (single subscription is
  fine at this scale; revisit if landing-zone review says otherwise), with
  prod data never copied down un-masked (SQL dynamic data masking / synthetic
  fixtures for dev).
- Everything as **Bicep** (or Terraform — pick in P0) in this repo's sibling
  infra repo; Azure Policy baseline (deny public network access, require
  private endpoints, require CMK only if adopted) applied at the resource-
  group/subscription scope; PSRule for Azure in CI against the MCSB baseline.
- CI/CD: GitHub Actions with OIDC federation to Azure (no deployment
  secrets), environment approval gates for prod.

## 7. Region & residency

- **Primary: Azure New Zealand North** (Auckland — live since Dec 2024, 3
  availability zones; verified) for in-country residency.
- **P0 gate (open question 5)**: confirm required services/SKUs are live in
  NZ North (Fabric capacity, SQL zone-redundant tiers, App Service plans).
  Any gaps → **Australia East** for those components, acceptable under OPC
  cross-border guidance (storage with an agent/processor is generally not an
  IPP12 disclosure — verified; SECURITY.md §1); Australia East also remains
  the DR pair candidate either way.
- DR: geo-redundant SQL backups + cross-region restore; Blob GRS; the app is
  redeployable from IaC — RTO measured in hours is adequate for an internal
  advisory tool (no farmer-facing SLA in v1).

## 8. Sizing posture

Tens of users, hundreds of client groups, thousands of scenarios, low-
millions of fact rows per season — small data by any modern standard. The
architecture is deliberately boring: the smallest production-grade SKUs that
satisfy the security baseline, scaled only when measured. Cost drivers to
watch: Fabric capacity (pause dev/test), SQL tier, and Defender for Cloud
plans (SECURITY.md).
