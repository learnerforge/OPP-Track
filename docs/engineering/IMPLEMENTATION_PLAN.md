# Implementation plan

**Authority:** [Master engineering plan](MASTER_PLAN.md). This file is a concise execution index, not a second roadmap.

## Delivery order

1. Data pipeline integrity: source contracts, failure isolation, safe merge, freshness and regression gates.
2. Classification engine: controlled type taxonomy, geography, participation mode, eligibility, evidence and confidence.
3. Publication: one validated build produces canonical snapshot, manifest and public artifact atomically.
4. Website: search, filters, sorting, provenance, deadline clarity, accessibility and mobile usability.
5. Security and deployment: server-side admin auth, production verification, monitoring and rollback.

## Immediate work queue

- [x] Reproduce the original verification failure: canonical/manifest checksum mismatch and unexplained source-level deltas.
- [ ] Explain each source-level count delta before accepting or rejecting the new candidate.
- [x] Add conservative `empty_unverified` and `partial` source outcomes; preserve last-known records on incomplete scans.\n- [ ] Complete a structured source registry with parser version, access method, allowed types/geographies and last-success metadata.
- [~] Add fixture-based regression tests for Microsoft, Indeed, LinkedIn, Himalayas, Remotive and location inference; continue across remaining adapters.
- [ ] Build a labelled classification evaluation set and measure precision/recall by category and participation mode.
- [ ] Enforce artifact parity and checksum verification from one build directory.
- [ ] Expand deployed-app/API integration tests.
- [ ] Implement secure admin sessions and production smoke tests.

## Execution constraints

Work on `master` only. Do not hand-edit generated data, manifests or public snapshots. Do not weaken quality thresholds without evidence. Update [Progress](PROGRESS.md) and [Requirements matrix](REQUIREMENTS_MATRIX.md) only with verified results. See the master plan for detailed architecture, gates and definition of done.
