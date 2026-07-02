# Security & Regulatory — Data Protection Design

**Status:** Draft for review
**Owner:** scott.wishart@nzab.co.nz
**Last updated:** 2026-07-02

The app holds the most sensitive data NZAB handles: client financial
positions, bank facilities, and personal information. Posture: **private by
default, engine-enforced client scoping, every access auditable, exports
labelled and logged**. Findings below were verified against primary sources
(2026-07-02) except where marked **[to confirm]**.

Confirmed by NZAB: **no AML/CFT reporting-entity obligations apply** — no
AML record-keeping or CDD requirements are designed for.

---

## 1. Regulatory footing (NZ)

### Privacy Act 2020
- Client financial data about identifiable individuals (sole traders,
  partners, trustees, shareholders) is **personal information**; the 13 IPPs
  apply. Most load-bearing for this app:
  - **IPP5** — reasonable security safeguards against loss, unauthorised
    access/use/modification/disclosure → §2–3 controls.
  - **IPP9** — retain no longer than needed → §5 retention schedule.
  - **IPP6/7** — access and correction rights → per-party data export must be
    buildable (the domain model keys personal data to `party`, making this
    tractable).
  - **IPP12** — cross-border: OPC's position is that offshore cloud storage
    with a provider acting as agent/processor under contract (Azure standard
    terms) is generally **not** a disclosure — so Australia East fallback is
    acceptable (verified; ARCHITECTURE.md §7).
- **IPP3A (in force 1 May 2026, Privacy Amendment Act 2025)** — collecting
  personal information *indirectly* (bank feeds, Xero pulls, data from
  accountants) requires reasonable steps to make the individual aware of the
  collection and their access/correction rights. → Baked into client
  onboarding consent packs and connection flows (§4). Not retrospective.
- **Notifiable privacy breach regime** — breaches likely to cause serious
  harm must be notified to the Privacy Commissioner and affected individuals
  as soon as practicable (OPC expects ~72h; failure to notify OPC is an
  offence). → Incident runbook + Sentinel alerting (§2.6) exist to make the
  assessment fast.

### FMA / financial advice
- **[to confirm — open question 6]** whether NZAB holds a FAP licence. If so,
  standard conditions add: record keeping (~7 years), outsourcing due
  diligence (Microsoft as cloud provider), and the business
  continuity & technology systems condition — maintain a BCP, ensure
  operational resilience of critical tech systems, notify the FMA of
  materially impacting events (72h vs 10-working-day timeframe wording
  **[to confirm against the FAP standard conditions directly]**).
- Code of Professional Conduct **Standard 5** (protect client information;
  only authorised personnel access it) aligns with §3 regardless of licence
  status.
- **CoFI** binds banks, not advisory intermediaries — but expect banks to
  impose conduct/data expectations contractually on NZAB as a distribution
  channel; keep bank-facing data handling documented (§5.4).

### Records & residency
- **Tax Administration Act 1994 s22**: business records kept **7 years** (+3
  if under audit) — anchors the retention schedule (§5.2).
- IRD requires offshore-stored records be with an approved provider —
  Microsoft is on IRD's approved list per IRD guidance **[re-verify current
  list at P0]**.
- **NZISM** (GCSB) used as a reference baseline (not mandatory for private
  sector); Microsoft publishes an NZISM→Azure control mapping and Azure
  Policy initiative — adopt the relevant subset in the landing-zone policy
  baseline.

---

## 2. Platform controls (Azure)

Anchored to the **Microsoft Cloud Security Benchmark** (measured via Defender
for Cloud secure score).

### 2.1 Identity — Entra ID only
- SSO for the app and all Azure/Fabric access; **no local accounts, no SQL
  logins** (Entra-only authentication on Azure SQL).
- **MFA for all users**; **Conditional Access**: block legacy auth, require
  compliant device or trusted location, stricter policy for admin roles.
- **PIM** for all privileged roles — just-in-time, time-boxed, approval-
  gated; **no standing admin access** to production.
- Quarterly **access reviews** (Entra ID Governance) on client-data groups.

### 2.2 Workload identity & secrets
- **Managed identities** for every service-to-service call (app→SQL,
  app→Storage, pipelines→sources where possible). Key Vault only for
  irreducible external secrets (Xero client secret, open-banking mTLS
  certs/keys); Key Vault with Azure RBAC, private endpoint, public access
  disabled, purge protection on.

### 2.3 Network
- Private endpoints + public network access **disabled** on SQL, Storage,
  Key Vault, Fabric where supported; App Service VNet-integrated; centralised
  private DNS. Azure Policy denies public-endpoint creation.

### 2.4 Encryption & data protection (Azure SQL)
- TDE (default) at rest; TLS 1.2+ everywhere. Platform-managed keys (CMK is
  available but adds rotation/availability burden disproportionate to a firm
  this size — revisit only if a bank/insurer requires it).
- **Row-Level Security keyed to `client_group`** membership derived from
  Entra groups — client scoping enforced in the engine, not just app code
  (can't be bypassed by ad-hoc queries/exports).
- **Dynamic data masking** on identifiers (IRD/bank account numbers) for
  non-privileged roles; **Always Encrypted** considered for those columns so
  even DBAs can't read them **[decide at P1 — key management cost vs the
  small column set]**.
- **SQL Auditing → Log Analytics**: every read/write on client financial
  tables with identity, timestamp, client scope (§3.3).

### 2.5 Posture & threat protection
- **Defender for Cloud**: CSPM (with sensitive-data discovery) + Defender for
  SQL and Storage plans; MCSB secure score tracked as an ops KPI.
- **Purview**: sensitivity labels (see §5.1) and financial-data classifiers
  across SQL/OneLake/Power BI.

### 2.6 Monitoring & response
- Diagnostic settings + SQL audit + Entra sign-in logs + app audit events →
  **Log Analytics**; **Sentinel** rules: anomalous client-data access
  (volume, off-hours, cross-client patterns), mass export, privileged-role
  activation, failed-auth bursts. Feeds the breach-assessment runbook (§1).

### 2.7 Backup & resilience
- Azure SQL PITR + geo-redundant backup (default); Blob GRS; **immutable
  backup vault with multi-user authorisation** for anything backup-vault
  managed (a compromised admin cannot purge backups); soft delete on.
- IaC-redeployable estate (ARCHITECTURE.md §6); restore tested annually.

---

## 3. Application-level controls

- **Target: OWASP ASVS 5.0 Level 2** (appropriate for sensitive financial
  data). Top-10 2025 emphasis: broken access control (#1) and software
  supply chain (new A03) are our two biggest classes → engine-level RLS +
  §3.4 SDLC controls.
- **Roles** (deny-by-default): `adviser` (assigned client groups only),
  `analyst` (mapping/assumptions; masked identifiers), `leadership`
  (aggregated portfolio; drill-down only where also adviser), `admin`
  (platform, no business-data read as standing access). Adviser↔client
  assignment drives RLS (§2.4) and is itself audited and access-reviewed.
- **Audit trail**: every view/edit/export of client financial data logged
  (who, what client, when, what) at the app layer in addition to SQL audit;
  retained per §5.2. Scenario locking (DOMAIN_MODEL.md §5.1) gives financial-
  content immutability on top.
- **Secure SDLC**: protected branches + mandatory review; secret scanning +
  push protection; dependency/SCA scanning (supply chain — A03); SAST in CI;
  PSRule-for-Azure IaC scanning against MCSB; no client data in dev/test
  (masked or synthetic — ARCHITECTURE.md §6).

---

## 4. Client data connections & consent

- Every source connection (Xero org, bank consent, Farm Focus uploads) has a
  recorded **consent**: who authorised, scope, date, duration, revocation
  path. Revocation stops sync immediately and triggers retention handling.
- **Open banking (CPD Act 2025)**: accredited-requestor obligations —
  security/insurance requirements, **annual authorisation reminders** to
  customers, revocation handling, use limited to authorisation scope —
  implemented in the consent register; Payments NZ security profile (FAPI)
  handled by the BankAPI connector (../DESIGN.md §6). v3.0 standards details
  **[to confirm against API Centre docs]**.
- **IPP3A flow**: onboarding pack tells the individuals whose data flows in
  (including from banks/accountants) what is collected, by whom, and their
  access/correction rights — before the first indirect collection.

---

## 5. Data governance

### 5.1 Classification
Four tiers as Purview labels: Public / Internal / **Confidential** (all
client financial data — default for this app) / **Restricted** (identifiers,
bank credentials/consents). Labels propagate to Power BI and persist on
exported Excel/PDF.

### 5.2 Retention & disposal
- Financial records and generated outputs: **7 years** (Tax Administration
  Act; aligns with FAP record-keeping if applicable), then automated disposal
  — IPP9 requires *not* keeping personal information beyond need, so the
  schedule is documented and enforced by lifecycle policies (SQL archival
  jobs, Blob lifecycle rules), not left to habit.
- Off-boarded clients: sync stops at revocation; data enters the retention
  clock; personal data beyond record-keeping need is disposed/de-identified.

### 5.3 Power BI specifics (verified)
- RLS is enforced **only for Viewer-role users** — Members/Contributors/
  Admins bypass it. Advisers therefore consume via an app/workspace as
  **Viewers only**; workspace elevated roles restricted to the platform team.
  OLS for hidden columns; labels + DLP + export audit on top.

### 5.4 Exports leaving the system (reports to banks)
- Generated documents inherit Confidential labels; **Purview DLP** governs
  share/export of labelled content; every export/send is audit-logged (which
  client, which document version, who, when, to which bank).
- Sent documents are retained immutably (Blob versioning/immutability) — the
  pack a bank received is reproducible exactly (OUTPUTS.md §5).

---

## 6. P0 security checklist

1. Confirm NZAB FAP licence status → which FMA conditions bind (§1).
2. Verify Azure NZ North service coverage; document any Australia East
   components + IPP12 rationale (ARCHITECTURE.md §7).
3. Re-verify IRD approved offshore-storage list includes Microsoft.
4. Read FAP standard conditions directly (FMA PDF) for notification
   timeframes.
5. Stand up landing zone with the policy baseline (deny public endpoints,
   require private link, diagnostic settings on).
6. Write the privacy-breach and incident runbooks; wire Sentinel alerts.
7. Draft the IPP3A onboarding/consent pack with NZAB's privacy officer.
