# Domain Model — Fundamental Building Blocks

**Status:** Draft for review
**Owner:** scott.wishart@nzab.co.nz
**Last updated:** 2026-07-02

The model builds bottom-up, in the same order an adviser onboards a client:
**who** (people and entities) → **what they farm** (farms and operating
arrangements) → **what they own** (livestock, machinery, shares, land) →
**what they owe** (facilities and security) → **the plan** (budgets,
reforecasts, actuals) → **the measures** (KPI layer).

```
Layer 0  PARTY ──────── ENTITY ─────── ENTITY_RELATIONSHIP (ownership %, role)
                          │
Layer 1                 FARM ───────── OPERATING_ARRANGEMENT (who farms it, on what terms)
                          │                    │
Layer 2            ENTERPRISE          ASSET registers: LIVESTOCK / PLANT / SHARES / LAND
                          │
Layer 3            FACILITY (loans) ── SECURITY_INTEREST (asset ↔ facility)
                          │
Layer 4            SCENARIO (budget / reforecast / working / actuals)
                          │
                   FACT_LINE (qty × price, monthly) + ADJUSTMENT + COMMENTARY
                          │
Layer 5            KPI layer (operating profit, FWE/kgMS, debt servicing…)
```

---

## 1. Layer 0 — Parties and entities

NZ farming businesses are rarely one legal person. The verified reference case
(DairyNZ equity-partnership guidance) is the **two-entity structure**: a
**Land Co** owns land and buildings and leases them to a **Trade Co** that
owns all operating assets — cows, plant and equipment, dairy company shares —
with Land Co investors earning lease income plus capital gain, and the
operating partner paid a management salary plus a profit-based return on their
stake. Family trusts owning land leased to a family company are the same shape.

- **`party`** — a natural person (farmer, spouse, trustee, shareholder,
  investor) or external organisation (bank, accountant). Holds contact and
  identity data; personal information under the Privacy Act (see SECURITY.md).
- **`entity`** — a legal/accounting unit that can hold assets, owe debt and
  have a ledger: `company | trust | partnership | sole_trader | equity_partnership`.
  Attributes: name, NZBN/IRD linkage refs [held, not displayed broadly — see
  SECURITY.md §3], balance date, GST basis/frequency, accounting system
  (Xero org ID, Farm Focus business, other).
- **`entity_relationship`** — party↔entity and entity↔entity edges with role
  and effective dating: `shareholder(%) | trustee | beneficiary | partner(%) |
  director | lessor/lessee | manager`.
- **`client_group`** — the adviser-facing umbrella over related entities
  ("the Hendersons"): the consolidation boundary and the access-control
  boundary (row-level security keys off `client_group_id` — SECURITY.md §3).

**Consolidation rule:** budgets and actuals live at **entity** level. Group
views consolidate across entities and **eliminate inter-entity flows** — the
lease between Land Co and Trade Co is real cash in each entity's budget and
zero in the group view. Inter-entity lines are explicitly paired
(`counterparty_entity_id` on the fact line) so elimination is mechanical, not
name-matching.

**Per-shareholder flows:** salary-type payments to working shareholders are
operating expenses; distributions/drawings are funding lines below operating
level, per party. The distinction is verified DairyNZ practice for equity
partnerships and matters to banks (it changes reported operating performance).

---

## 2. Layer 1 — Farms and operating arrangements

### 2.1 `farm`

The physical/management unit, distinct from its owner (land may sit in a
different entity than the operator).

- Location, region — using **DairyBase's eight benchmark regions** (Northland,
  Waikato, Bay of Plenty, Taranaki, Lower North Island, West Coast–Tasman,
  Marlborough–Canterbury, Otago–Southland) so outputs are benchmark-comparable
  (verified).
- Total ha / **effective ha** (the per-ha KPI denominator).
- Farm type: `dairy | dairy_support | sheep | beef | sheep_beef | mixed | other`.
- Dairy production system (DairyNZ System 1–5), organic / winter-milk flags —
  the DairyBase benchmark-group dimensions (verified).
- Dairy supply: company (Fonterra, OCD, Synlait…), supply number, share
  requirement linkage (→ `share_holding`, §3.3).
- Sheep/beef: B+LNZ farm class **[to confirm exact class conventions — open
  question 4]**.

### 2.2 `land_parcel`

Titles/blocks under a farm: area, tenure `owned | leased_in | leased_out`,
owning entity, rateable/market value (dated), lease terms if leased (rent,
review dates, expiry). Run-offs are parcels (or separate farms) linked to the
home farm — needed for the owned run-off adjustment in operating profit (§7).

### 2.3 `enterprise`

The budgeting dimension within a farm: `dairy_milking | dairy_young_stock |
sheep | beef | grazing | cropping | other`. Fact lines can carry an
enterprise so mixed farms produce per-enterprise gross margins. Single-
enterprise dairy farms just use one default enterprise — no ceremony.

### 2.4 `operating_arrangement`

Who farms the land, on what terms — the object that encodes NZ's arrangement
types and drives how income/expenses split and where livestock sit. One farm
has one active arrangement at a time (effective-dated; arrangements change at
season boundaries).

| Type | Income/expense split (typical) | Livestock owner | Notes |
| --- | --- | --- | --- |
| `owner_operator` | 100% operator | Operator | Default. |
| `sharemilker_50_50` (herd-owning) | Milk income shared ~50/50; sharemilker typically carries labour, shed costs, own stock costs; owner carries land/property costs | **Sharemilker** | Two ledgers: the farm produces *two* budgets (owner's and sharemilker's) from one production plan. |
| `sharemilker_variable_order` | Sharemilker on a lower % of milk income (commonly ~20–30%); owner owns herd | Owner | Split % is contractual, not fixed by rule. |
| `contract_milker` | Operator paid $/kgMS fee; owner keeps milk income | Owner | Fee is a driver line (kgMS × rate). |
| `lease` | Lessee keeps income, pays rent | Lessee | Rent may be per-ha, per-kgMS or fixed. |
| `equity_partnership` | Per shareholders agreement; operator on salary and/or a contract-milking/sharemilking agreement (verified: both occur) | Trade Co | Combine with entity layer (§1). |

**Typical splits above are defaults, not rules** — every arrangement stores
its actual contractual splits as data (percentages/rates per income and
expense category). Research could not verify industry-standard split tables
(open question 2); defaults get validated against NZAB's sharemilker clients
in P0/P1 and are always overridable per contract.

**Design consequence:** a "farm budget" is really **one production plan
feeding 1–2 entity budgets** through the arrangement's split rules. Getting
this right is what makes the tool usable for the large sharemilking segment.

---

## 3. Layer 2 — Asset registers

### 3.1 Livestock

Following the verified Xero farming pattern: **this app is the subsidiary
ledger and inventory system for livestock**; the accounting system holds only
summary totals.

- **`stock_class`** — NZ conventions per species: dairy (R1/R2 heifers, mixed-
  age cows, breeding bulls), sheep (ewe hoggets, 2-tooth ewes, MA ewes, rams,
  lambs), beef (weaners, R1/R2 steers/heifers, cows, bulls).
- **`stock_reconciliation`** — per entity × stock class × period:

  `opening + births + purchases + transfers_in − deaths − sales − transfers_out
  − killed_for_own_use = closing`

  Class-change events (R2 heifer → MA cow at season start) are paired
  transfers. The reconciliation exists **per scenario** — the budgeted stock
  flow is a plan; actuals reconcile against it, and the variance in numbers is
  reported alongside dollar variance.
- **`stock_valuation`** — closing numbers × valuation method: IRD **herd
  scheme** or **national standard cost** for tax-aligned views; **market
  value** for bank security schedules (the same animals have two legitimate
  values; store both, label clearly which appears where).
- Sales/purchases are driver lines: **head × $/head**, with $/head optionally
  linked to a schedule-price assumption set (DATA_SOURCES.md §5).

### 3.2 Plant & machinery

`plant_asset`: description, category (tractor, milking plant, vehicle,
irrigation…), owning entity, purchase date/cost, book value + depreciation
(diminishing value % per IRD class — indicative, not a tax engine), estimated
market value (dated, for security schedules), and disposal/replacement
planning hooks (a planned replacement generates capex + trade-in lines in the
scenario it belongs to).

### 3.3 Shares and other investments

`share_holding`: co-op shares (Fonterra shares tied to supply — the share
requirement is a function of production, so a growth scenario can surface a
share-purchase obligation), Farm Source/rebate balances, other investments.
Verified: dairy company shares are core operating assets held by the trading
entity in equity partnerships.

### 3.4 Balance sheet

Entity balance sheet = land parcels (§2.2) + livestock valuation (§3.1) +
plant (§3.2) + shares (§3.3) + working capital (from the cashflow) − facilities
(§4). Produced per scenario at any date; opening position is entered/imported
at onboarding, movements derive from the plan. This is what makes the finance
request's statement of position generate rather than get retyped.

---

## 4. Layer 3 — Facilities and security

- **`facility`** — per entity: `term_loan | overdraft | hire_purchase |
  finance_lease | seasonal`; lender; limit; drawn balance (dated);
  **tranches** each with fixed/floating flag, rate, fixed-until date,
  repayment type (table/interest-only/reducing), maturity/review dates.
  Interest and principal in every scenario are **driver lines: balance ×
  rate**, so an RBNZ rate-change assumption reprices floating tranches across
  every client in one update (DATA_SOURCES.md §5), and refixing dates surface
  as portfolio-wide risk events.
- **`security_interest`** — asset ↔ facility links: mortgages over land
  parcels, GSA over an entity, specific charges (livestock, plant), and
  **cross-guarantees between entities** (common in family groups; a bank pack
  must show them). The security schedule in OUTPUTS.md renders straight from
  this table plus current valuations, with LVR computed per security pool.

---

## 5. Layer 4 — Planning: scenarios, versions, facts

The heart of the app. Design principle: **the approved budget is immutable;
everything after it is a new version; actuals are a separate stream; blended
views are computed, never stored.**

### 5.1 `scenario`

A complete season-long financial dataset for one entity.

| Field | Notes |
| --- | --- |
| `entity_id`, `season` | e.g. 2026/27 (dairy Jun–May; sheep/beef Jul–Jun; per-entity balance date respected) |
| `kind` | `budget | reforecast | working | what_if | actual` |
| `version_no` | Budget = v0; reforecasts increment |
| `status` | `draft → approved → locked → superseded` |
| `based_on_scenario_id` | Lineage: which version this was snapshotted from |
| `assumption_set_ids` | Which milk price curve / rate curve / schedule prices it uses |
| `reason`, `created_by`, `approved_by`, `approved_at` | "Fonterra midpoint cut 50c, Dec"; audit trail |

Lifecycle:

```
Budget v0 ──approve──▶ LOCKED (the version the bank saw; never edited again)
    │ snapshot
    ▼
Working forecast ──(monthly actuals supersede elapsed months in views)──▶ edits
    │ trigger event (price revision, drought, review)
    ▼ snapshot = actuals-to-date + remaining working forecast
Reforecast v1 ──approve──▶ LOCKED ; working forecast continues from it
    ▼ …v2, v3
"CURRENT FORECAST" pointer ──▶ whichever approved version is live
```

`what_if` scenarios branch from any version for modelling (land purchase,
conversion, dry summer) and never enter the reforecast lineage unless
explicitly promoted.

### 5.2 `assumption_set`

Versioned, shared objects — the mechanism that makes a reforecast "same plan,
new milk price" and makes variance decompose:

- **Milk price**: forecast $/kgMS + **advance rate schedule** (monthly payout
  timing — the thing that turns annual price into monthly cash), per dairy
  company, per season. Deferred/capacity adjustments as schedule variants.
- **Interest rates**: base curves + margin per facility tranche.
- **Livestock schedule prices**: $/head or $/kg by stock class/grade over time.
- **Cost indices** (optional later): fertiliser, feed $/kgDM.

Assumption sets are maintained centrally by analysts and referenced by
scenarios; a scenario may pin (freeze) or track a named set. Every locked
scenario records the exact set values it used.

### 5.3 `fact_line`

The atomic financial fact: `(scenario, canonical_account, enterprise, month)`
with:

- **`quantity`, `unit`, `price`, `amount`** — driver lines store qty × price
  (kgMS × advance rate; head × $/head; balance × rate; ha × $/ha); plain
  lines store amount only. `amount` is always materialised so reporting never
  recomputes drivers.
- `source`: `manual | driver | split(arrangement) | import | adjustment`.
- `counterparty_entity_id` for inter-entity lines (elimination, §1).
- `gst_treatment` (standard/zero/exempt) — the ledger is GST-exclusive; the
  GST cashflow line is computed from treatments + entity GST basis/frequency,
  and is itself visible/adjustable (provisional tax likewise as scheduled
  lines).

### 5.4 Actuals stream and CoA mapping

- `actual_line` mirrors `fact_line` plus `source_system` (xero | farmfocus |
  bank_feed | manual), `source_ref` (Xero transaction/journal ID etc.) for
  drill-down and audit, and `import_batch_id`.
- **`coa_mapping`** — per entity, effective-dated: source account (+ Xero
  tracking category → farm/enterprise) → canonical account. Effective dating
  means a mid-year recode in Xero doesn't rewrite history. Unmapped codes
  land in a mapping workbench queue, never silently dropped.
- **Month-end close** per entity marks a month `closed`: its actuals become
  the month of record in all computed views; the working forecast's version
  of that month is retained (needed for forecast-vs-actual variance) but no
  longer editable.
- Canonical CoA: NZ farm convention, structured to produce DairyNZ/DairyBase
  groupings for dairy (and B+LNZ groupings later) — income by source, Farm
  Working Expenses by standard category, then interest/rent/tax/drawings/
  capital below the operating line. Drafted with NZAB advisers in P0.

### 5.5 Non-cash adjustment layer

Verified requirement: DairyNZ operating profit starts from cash and applies
**five defined non-cash adjustments** — a cash-only ledger cannot produce
benchmark-comparable figures. `adjustment_line` records, per scenario/season:

1. Change in dairy livestock numbers (value of herd movement — from §3.1).
2. Unpaid family labour and management (normalises owner-operator vs managed).
3. Supplementary feed inventory change.
4. Owned run-off adjustment (imputed lease).
5. Depreciation (from §3.2).

Defaults per DairyNZ Economic Survey methodology (herd scheme closing values,
standard $/kgDM feed values, regional lease rates) with adviser override.

### 5.6 `variance_commentary`

Persisted, first-class data — written once in monthly monitoring, reused in
every output:

`(scenario_pair, canonical_account | line-group, period, text, classification:
price | volume | timing | permanent, author, created_at)`

**Timing vs permanent** is the flag banks care most about: a timing variance
(March invoice paid in April) reverses; a permanent one changes the year-end
position. Timing-flagged variances offer a "shift phasing" action on the
working forecast instead of a re-key.

---

## 6. Computed views (never stored)

- **Year Position** = closed months' actuals + current forecast's open months.
  The always-true answer to "where will this year land?".
- **Four canonical comparisons**: ① Budget v0 vs Actual (month/YTD);
  ② Current forecast vs Actual; ③ Budget v0 vs Current forecast (**drift** —
  what changed since the bank approved, decomposed price/volume via drivers
  and assumption-set diffs); ④ Year Position vs Budget v0 (full-year outlook).
- **Group consolidation** of any view across a client group with inter-entity
  elimination (§1).
- **Peak debt / funding view**: monthly closing cash/OD position against
  facility limits — the single most-watched line in a seasonal farm cashflow;
  limit breaches in any scenario are flagged prominently.

---

## 7. Layer 5 — KPI layer

Computed per scenario (so KPIs are comparable budget-vs-actual too):

| KPI | Definition | Convention |
| --- | --- | --- |
| Gross Farm Revenue (GFR) | Milk + net livestock trading + other farm income | DairyNZ (verified) |
| Farm Working Expenses (FWE) | Operating cash expenses, standard categories | DairyNZ |
| **Operating profit** | Cash income − cash expenses ± five non-cash adjustments (§5.5) | DairyNZ; "similar to EBIT", not accounting EBIT (verified) |
| Expressions | per **effective ha**, per **kgMS**, **% of GFR** | DairyBase (verified) |
| FWE $/kgMS; operating expenses $/kgMS | Cost structure | DairyBase |
| **Break-even milk price** | $/kgMS covering FWE + interest + rent + tax + drawings − net other income | Bank convention |
| Debt servicing | Interest (+ principal) / GFR; interest cover | Bank convention |
| Equity % | (Assets − liabilities) / assets, market values | Bank convention |
| Sheep/beef: EFS, per-SU metrics | **[to confirm — open question 4]** | B+LNZ Economic Service |

Farms carry the DairyBase benchmark dimensions (region, ownership type,
production system — §2.1), so NZAB-internal benchmarking and DairyBase-
comparable reporting come free. External benchmark data itself is
annual/seasonal — a refuted research claim confirms it is **not**
continuously updated; don't design for live benchmark feeds.

---

## 8. Worked example — the Henderson group, 2026/27

1. **Layer 0**: `client_group` Henderson. Entities: Henderson Farm Trust
   (owns land), Henderson Dairy Ltd (trades; trust and two individuals as
   shareholders). Lease between them: paired inter-entity lines.
2. **Layer 1**: one farm, Waikato, 142 ha effective, System 3, Fonterra
   supply; arrangement `owner_operator` under Henderson Dairy Ltd; a 60 ha
   run-off parcel owned by the trust.
3. **Layer 2**: 420 MA cows + 95 R2 + 100 R1 (stock reconciliation plans
   ~22% replacement rate); plant register; Fonterra shares at supply-backed
   requirement.
4. **Layer 3**: BNZ term loan $3.2M (two tranches: $2M fixed 5.9% to Mar-27,
   $1.2M floating), $250k OD; mortgage over trust land, GSA + stock charge
   over the company, cross-guarantee.
5. **Layer 4**: Budget v0 approved 28 May 2026 (milk assumption set:
   Fonterra 26/27 opening midpoint + advance schedule), locked. From
   December: Fonterra cuts midpoint 50c → adviser runs reforecast wizard →
   Reforecast v1 = Jun–Nov actuals + repriced Dec–May (milk driver lines
   reprice from the new assumption set; nothing else touched), reason
   recorded, approved.
6. **Outputs**: December variance pack shows comparison ③: full-year milk
   income down $98k — decomposed $91k price / $7k volume from the driver
   data; commentary written once; peak OD forecast now $212k vs $250k limit —
   flagged; bank variance report generated with the same commentary
   (OUTPUTS.md).
