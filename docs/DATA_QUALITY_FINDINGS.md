# Data quality findings — approved v1 snapshot

**Inspection date:** 2026-12-19  
**Dataset:** 2,887 records; SHA-256 prefix `34630a54`  
**Important:** this is an inspection report. The approved canonical snapshot was not manually edited.

## Summary

The storage report measured 2,887 unique IDs, zero missing/invalid links and 18 repeated canonical URLs. A closer review found five URL groups containing 23 records. These are not all simple duplicate opportunities; some are multiple sections of one aggregator page, while others are clearly navigation or information-page artefacts.

## Findings

| Source | Records sharing URL | Finding | Treatment |
|---|---:|---|---|
| SimplifyJobs | 5 | Distinct internship category index entries point to the same README | Keep only if the category page is a useful source; improve to direct listing links when available |
| SimplifyJobs inactive list | 5 | “See N more closed roles” placeholders point to README-Inactive | Reject as non-opportunities |
| NASA Internships | 4 | FAQ questions are indexed as internship opportunities | Reject FAQ/help pages |
| Mitacs | 7 | Funding, eligibility, administration and other information sections point to one programme page | Consolidate to one programme listing or a distinct official application URL |
| Handshake | 2 | “Skip to content” and “Your Privacy Choices” navigation items | Reject navigation/footer content |

## Code changes made

- Generic scraper validation now rejects exact navigation labels, FAQ headings and “See N more closed roles” placeholders.
- Handshake now uses the Explore page, restricts parsing to job-card selectors and does not emit a generic fallback record when no valid cards exist.
- NASA scraper rejects FAQ/help questions and does not emit a generic placeholder when no verified listing cards exist.
- Mitacs scraper rejects information-page headings and same-page links; it does not convert page sections into opportunities.
- SimplifyJobs source now targets the current Summer 2027 list and rejects GitHub README links and inactive-role placeholders.
- Candidate-first publication remains mandatory. These fixes will affect a future candidate run; they do not rewrite the approved snapshot.

## Remaining review

- Re-run the affected scrapers and inspect the candidate output.
- Verify each retained SimplifyJobs category page is still live and useful.
- Verify the current official NASA and Mitacs listing pages before publishing new records.
- Compare candidate counts and source-level changes with the approved manifest.
- Promote only after the candidate passes all quality and compatibility gates.

Do not delete the 18 repeated-link records solely because their URLs repeat. The duplicate groups include distinct category index entries; semantic identity must be assessed using title, organiser, dates and source evidence.
