# docs/

See **`PROJECT_DOCUMENTATION.md`** in this folder for the full, code-verified project reference
(architecture, setup, workflows, gotchas). This file is just an index of what's under `docs/`.

| Folder | Contents |
|---|---|
| `00_Project_Governance/` | Governance framework (`AUTH/`, `GOV/`, `GDR/`) and concrete engineering standards (`STD/`) |
| `01_Authoritative_References/` | Source-faithful transcription of NSS's Constitution & Bye-Laws (NSS, Mahila Sangha); `CIRCULARS/`, `NOTIFICATIONS/`, `RESOLUTIONS/` awaiting source material |
| `03_Solution/` | 23 module folders (`modules/`, incl. `guide`), `architecture/` (incl. `GETTING_STARTED.md`, `DEPLOYMENT_PROCEDURE.md`, `MEMBER_DASHBOARD.md`), `standards/`, `infrastructure/`, `database/` (cross-module conventions), `security/` (architecture map + per-tier audits through `TIER5_SECURITY_AUDIT.md`; no Tier 6 audit yet), `ui/` (13 mockups), `code_explanations/` (per-layer walkthroughs); `api/` holds per-tier contract docs (Bootstrap, Foundation, Organization, Person) plus a consolidated `API_CONTRACT.md` covering all tiers (415 endpoints across 32 router modules on `feature/tier12-finance`, 2026-12-12, incl. the Tier 5 auth/admin/registration/claims/audit routers, the Tier 6 governance, membership-change-request, correspondence, attendance, org re-parent, assets & property and live-refresh routers, and the Tier 12 finance and User Guide routers; 284 / 19 at the Tier 6 release v0.12.0) — the Tier 5 work itself is released in v0.11.0 |
| `05_Releases/` | Release notes, v0.1.0 → v0.12.0, each with its own file (Tier 4 Family + Membership is v0.10.0; Tier 5 Authentication + Administration is released as v0.11.0; Tier 6 (Governance, Correspondence, Attendance, Assets & Property, Aadhaar, live refresh, audit diagnostics) is released as v0.12.0 (2026-11-10, published); `v0.11.0.md` exists for Tier 5, `v0.12.0.md` for Tier 6) |
