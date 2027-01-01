# Documentation index

This index distinguishes active engineering guidance from historical research and prototype material. The active application is under `app/`; root `src/` and `frontend/` are legacy paths.

## Start here

- [Project overview](PROJECT_OVERVIEW.md) — product scope, active architecture and delivery priorities.
- [Master engineering plan](engineering/MASTER_PLAN.md) — authoritative phases, invariants, exit gates and definition of done.
- [Current progress](engineering/PROGRESS.md) — dated implementation and CI evidence; verify its audit date before relying on status claims.
- [Requirements matrix](engineering/REQUIREMENTS_MATRIX.md) — requirement-level acceptance and verification status.
- [Repository map](engineering/REPOSITORY_MAP.md) — active paths and ownership.

## Active technical and operational references

- [Implementation plan](engineering/IMPLEMENTATION_PLAN.md) — short execution queue; defers to the master plan.
- [Data contract](DATA_CONTRACT.md) — nine-category record schema and storage invariants.
- [Scraping system](SCRAPING_SYSTEM.md) — adapter and ingestion technical reference.
- [Scraping workflow](SCRAPING_WORKFLOW.md) — operator commands and run sequence.
- [Catalogue audit](../scripts/audit_catalogue.py) — read-only source/type/URL/duplicate/location quality diagnostics; run with `npm run audit:data`.
- [API](API.md) — public and privileged API contract.
- [Local development](LOCAL_DEVELOPMENT_SETUP.md) — reproducible local setup.
- [Coding rules](CODING_RULES.md) — engineering standards.
- [Risk register](RISKS_AND_EDGE_CASES.md) — data, classification, publication, security and operational risks.
- [Research workflow](RESEARCH_WORKFLOW.md) — source onboarding and evidence capture procedure.
- [Pipeline reactivation checklist](operations/PIPELINE_REACTIVATION_CHECKLIST.md) — evidence and approval gates; pipeline remains disabled until all gates pass.
- [Test report](engineering/TEST_REPORT.md) — dated test evidence; append evidence, do not rewrite history.

## Research and product context

- [Platforms research](../PLATFORMS_RESEARCH.md) — source discovery research; validate current platform status before implementation.
- [Hackathon research](research-hackathons-2026.md) — dated research evidence, not a live source registry.
- [Hyderabad student events](hyderabad-student-events.md) — local event research; verify dates and availability before use.
- [Techsnap-inspired catalogue plan](TECHSNAP_EVENTS_IMPLEMENTATION_PLAN.md) — product reference and historical design decisions; master plan governs execution.
- [PRD](PRD.md) — original product requirements; reconcile legacy personal-tracker assumptions before treating as normative.

## Historical and legacy material

- [Legacy frontend](../frontend/README.md) and [frontend plan](../frontend/PLAN.md) — old Supabase prototype; active application is `app/`.
- [Legacy full-stack notes](../fullstack.md) — large historical implementation/audit notes; verify against current code before relying on them.
- [Legacy scraper task plan](../scripts/scrapers/TASK_PLAN.md) — dated scraper audit; useful as historical evidence, not a current task list.
- [Deployment notes](VERCEL_NEON_DEPLOYMENT.md) — database migration is deferred; do not provision Neon based on this document.
- [Freeze allowlist](FREEZE_ALLOWLIST.md) — scope-specific guard for frozen paths; follow only where it does not conflict with active path ownership.

## Historical reports

Dated files under `data/reports/` are publication evidence. Preserve them as historical records; do not edit them to reflect current state.

## Maintenance rules

1. Update this index whenever a Markdown file is added, moved, archived, or deleted.
2. Active specifications must state status, owner/maintainer, and authoritative implementation path.
3. Do not maintain duplicate roadmaps. Link to the master plan.
4. Historical reports are immutable evidence; append new reports instead of rewriting history.
5. Documentation claims about counts, CI, deployment, or source health must include date and evidence.
