# Outputs — Variance Reports, Finance Requests, Strategic Reviews

**Status:** Draft for review
**Owner:** scott.wishart@nzab.co.nz
**Last updated:** 2026-07-02

The outputs are the product. Everything in DOMAIN_MODEL.md exists so these
three documents generate from data instead of being assembled by hand in
Word/Excel. Design rule: **an output is a rendered, versioned snapshot of
scenario data + persisted commentary — never a separate dataset**, so a
document can always be traced to the exact scenario versions and assumption
sets behind it.

Bank format specifics are the top P0 open question (PLAN.md §7.1): research
could not verify Rabobank/ANZ/BNZ/ASB template requirements, and NZAB's bank
relationships are the direct route to real templates. The structures below
are the working baseline to validate. What *is* verified: DairyNZ positions
the benchmarking report as the artefact taken into banker discussions, banks
use DairyBase records in dairy stress testing, and DairyNZ's recommended
governance cadence is an annual budget/cashflow monitored monthly — which is
exactly the cadence these outputs serve.

---

## 1. Monthly variance pack

**Audience:** client + adviser file + bank (during monitoring/watch periods).
**Source:** the four canonical comparisons (DOMAIN_MODEL.md §6) + commentary.

Contents:
1. **Summary page** — Year Position vs Original Budget: full-year operating
   result, peak debt vs facility limits, key driver moves (milk price,
   production, interest), traffic-light status.
2. **Month + YTD variance table** — canonical account groups; Budget v0 vs
   Actual; variances decomposed **price / volume** (from driver lines) and
   flagged **timing / permanent**; commentary inline per line-group.
3. **Forecast drift** — Original Budget vs Current Forecast bridge
   (waterfall): budget operating profit → milk price → production → feed →
   other FWE → interest → forecast operating profit; each step traceable to
   an assumption-set diff or line edits with recorded reasons.
4. **Cashflow & funding** — monthly actual/forecast cash position against
   limits; peak-debt month; covenant/limit flags.
5. **Stock reconciliation variance** — numbers, not just dollars (planned vs
   actual births/deaths/sales).
6. **Appendix** — scenario version identifiers, assumption sets used,
   close-off date.

Generation target: < 5 minutes of adviser review after the monthly
monitoring loop (commentary already written in the workbench; PLAN.md §3).

## 2. Request for finance (bank pack)

**Audience:** bank credit team. **Trigger:** new/increased facility, seasonal
extension, restructure, land purchase.

Baseline structure **[validate against real bank templates in P0]**:
1. **Purpose & amount** — facility sought, term, structure, repayment source.
2. **Group structure** — entity diagram from Layer 0 (ownership %, roles,
   inter-entity leases, cross-guarantees) — generated from
   `entity_relationship` data.
3. **Business overview** — farms, ha, production system, arrangement,
   history; DairyBase-comparable dimensions.
4. **Historical performance** — 3 years actuals (imported/entered at
   onboarding) in canonical CoA + KPI layer (operating profit /ha, /kgMS,
   FWE/kgMS, break-even milk price).
5. **The proposal case** — a `what_if` scenario (DOMAIN_MODEL.md §5.1)
   promoted to the pack: full-season(s) cashflow, funding line, peak debt,
   with and without the proposal.
6. **Sensitivity analysis** — the proposal under stressed assumption sets
   (e.g. milk price −$1.00/kgMS, +200bp interest — the moves banks stress);
   break-even milk price stated explicitly.
7. **Statement of position** — per entity + consolidated balance sheet from
   the asset/facility registers at market values.
8. **Security schedule** — generated from `security_interest` + valuations:
   what secures what, LVR per security pool, proposed new security.
9. **Debt servicing** — interest cover, debt/GFR, servicing under base and
   stressed scenarios.
10. **Appendices** — variance track record (do their budgets come true? the
    monitoring history is the evidence), assumption provenance.

The pack's credibility engine is §10: NZAB can show the bank *budget vs
actual history* across prior seasons — evidence the numbers are managed, not
aspirational.

## 3. Strategic review document

**Audience:** client (board/family) + adviser; annual or event-driven.
**Cadence anchor:** DairyNZ's verified governance discipline — annual budget
and cashflow, monitored monthly — reviewed strategically once per season.

Baseline structure:
1. **Season in review** — final Year Position vs Budget v0; what drove the
   gap (drift bridge across the whole season); management response quality
   (how variances were acted on).
2. **Multi-year trends** — KPI layer across seasons: operating profit /ha
   and /kgMS, FWE/kgMS, break-even, debt, equity %.
3. **Benchmarking** — vs DairyBase group (region × system × ownership type)
   where available (annual data — no live feed; DOMAIN_MODEL.md §7), and
   NZAB internal portfolio percentiles.
4. **Balance sheet & structure review** — equity trajectory, facility
   structure (refixing calendar, tranche mix), entity structure fitness
   (e.g. is the Land Co/Trade Co lease rate still fair — verified DairyNZ
   concern).
5. **Scenarios for the next horizon** — `what_if` library: debt reduction vs
   expansion vs conversion; each a full scenario with cashflow + KPI deltas.
6. **Agreed actions** — captured as structured items with owners; next
   review picks them up (§1 of the following year's review reports on them).

## 4. Format & generation

- **PDF** (client/bank-facing, rendered from HTML templates) + **Excel**
  companion for the cashflow tables (banks re-key into credit models —
  assume they want the numbers machine-readable) + Power BI for the internal/
  interactive versions.
- Templates are code (versioned in the repo); NZAB branding; every document
  footer carries client group, scenario versions, assumption set IDs,
  generation timestamp and document version.
- Commentary flows from `variance_commentary` — written once in the
  workbench, rendered wherever the line appears.

## 5. Document custody

- Generated documents land in immutable, versioned Blob storage; the exact
  artefact sent to a bank is reproducible byte-for-byte (SECURITY.md §5.4).
- Confidential sensitivity label on all outputs; export/send events audited
  (which document version, who, when, which bank).
- Retention: 7 years with the financial records (SECURITY.md §5.2).
