# Documentation index

This index is the entry point for project documentation. The active engineering priority is data pipeline → classification → publication → website → security/deployment.

## Authoritative documents

| Document | Purpose | Status |
|---|---|---|
| [Master engineering plan](engineering/MASTER_PLAN.md) | Single roadmap, invariants, phases, gates and execution protocol | Authoritative |
| [Progress](engineering/PROGRESS.md) | Evidence-backed implementation status and current blockers | Active |
| [Requirements matrix](engineering/REQUIREMENTS_MATRIX.md) | Requirement-level acceptance and verification status | Active |
| [Repository map](engineering/REPOSITORY_MAP.md) | Active paths and ownership | Active |
| [Data contract](DATA_CONTRACT.md) | Record schema and storage invariants | Active; reconcile against runtime |
| [Scraping system](SCRAPING_SYSTEM.md) | Adapter and ingestion technical reference | Active; audit against code |
| [Scraping workflow](SCRAPING_WORKFLOW.md) | Operator commands and run sequence | Active; audit against workflows |
| [API](API.md) | Public and privileged API contract | Active; audit against handlers |
| [Local development](LOCAL_DEVELOPMENT_SETUP.md) | Reproducible local setup | Active |
| [Coding rules](CODING_RULES.md) | Engineering standards | Active |
| [Test report](engineering/TEST_REPORT.md) | Dated test evidence | Active; append evidence, do not rewrite history |

## Research and product context

- [Platforms research](../PLATFORMS_RESEARCH.md) — source discovery research; validate current platform status before implementation.
- [Hackathon research](research-hackathons-2026.md) — dated research evidence, not a live source registry.
- [Hyderabad student events](hyderabad-student-events.md) — local event research; verify dates and availability before use.
- [Techsnap-inspired catalogue plan](TECHSNAP_EVENTS_IMPLEMENTATION_PLAN.md) — product reference and historical design decisions; master plan governs execution.
- [PRD](PRD.md) — original product requirements; reconcile legacy personal-tracker assumptions before treating as normative.

## Historical and legacy material

- [Legacy architecture](ARCHITECTURE.md) — historical personal-tracker architecture; not the active implementation specification.
- [Legacy frontend](../frontend/README.md) and [frontend plan](../frontend/PLAN.md) — old Supabase prototype; active application is `app/`.
- [Legacy decision log](KNOWN_ISSUES_AND_DECISIONS.md) and [legacy task list](TASKS.md) — historical decisions/tasks; superseded by the master plan and requirements matrix.
- [Legacy full-stack notes](../fullstack.md) — archived implementation notes; verify against code before relying on them.
- [Legacy scraper task plan](../scripts/scrapers/TASK_PLAN.md) — historical task notes; current work is governed by the master plan.
- [Deployment notes](VERCEL_NEON_DEPLOYMENT.md) — database migration is deferred; do not provision Neon based on this document.
- [Freeze allowlist](FREEZE_ALLOWLIST.md) — scope-specific guard for frozen paths; follow only where it does not conflict with active path ownership.

## Historical reports

Dated files under `data/reports/` are publication evidence. Preserve them as historical records; do not edit them to reflect current state.

## Maintenance rules

1. Update this index whenever a Markdown file is added, moved, archived, or deleted.
2. Active specifications must state status, owner/maintainer, and authoritative implementation path.
3. Do not maintain duplicate roadmaps. Link to the master plan.
4. Historical reports are immutable evidence; append new reports instead of rewriting old ones.
5. Documentation claims about counts, CI, deployment, or source health must include date and evidence.
