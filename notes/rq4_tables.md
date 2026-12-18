# RQ4 Summary Tables (Cleaned Primary Comments: Human vs. AI Review)

Coded comments: **109 / 109** across 8 changes.

## Table A — Case Study Summary

| Change | Bucket | Owner | Status | Lines | PS | Total (H / AI) | Dominant Code | Driver Summary |
| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |
| 1009097 | High-tail review (human) | `human` | MERGED | 437 | 27 | 34 (34 / 0) | Clarification (14/34) | Multi-reviewer test-suite review (34 cleaned human comments: 7 design/API suggestions, 1 bug fix, and 14 owner replies) across 27 patch sets. |
| 1012090 | Typical IQR (human) | `human` | MERGED | 62 | 1 | 5 (5 / 0) | Process/Signoff (4/5) | Clean single-patch-set unit-test reproduction approved immediately by two core reviewers with one deferred future-cleanup nit. |
| 997364 | Counterexample: small diff, high comments | `human` | MERGED | 2 | 50 | 23 (4 / 19) | Defect/EdgeCase (12/23) | Final 2-line CI config patch with 23 cleaned comments (19 teim-ci AI reviews catching missing vars/PF-parity bugs and stale commit text + 4 human) across 50 patch sets. |
| 1012289 | Counterexample: large diff, zero comments | `human` | MERGED | 3237 | 10 | 0 (0 / 0) | — (0 comments) | 3,237-line diff dominated by AI-assisted (Kiro) zh-Hans .po translation catalogs (2,916 lines) plus template wrapping; merged after 10 patch sets with zero review discussion. |
| 1015725 | Coding agent — typical merge | `coding_agent` | MERGED | 343 | 2 | 4 (1 / 3) | Process/Signoff (3/4) | Routine coding-agent change: Archon review agent posted two +1 summaries and one unrelated-CI triage before a single human +2/W+1 signoff. |
| 1014823 | Coding agent — max human outlier | `coding_agent` | MERGED | 143 | 8 | 18 (8 / 10) | Process/Signoff (10/18) | Human maintainer overrode Archon's initial +1 on a design/policy flaw (server-enforced vs. agent-controlled is_ai), triggering 7 follow-up patch sets and AI CI triage. |
| 910511 | Abandonment — silent / iterating alone | `human` | ABANDONED | 103 | 35 | 0 (0 / 0) | — (0 comments) | Long-lived DNM scratch patch rebased 35 times over 1,003 days to test a cross-repo dependency, then abandoned once tests were folded into the main change. |
| 738432 | Abandonment — reviewed & stalled | `human` | ABANDONED | 119 | 4 | 25 (25 / 0) | Design/Scope (10/25) | Nova SR-IOV bug fix received two rounds of escalating Design/Scope rework from two core reviewers (backportability stash, then signature refactor); author stopped responding and it stalled for 6.4 years. |

## Table B — Comment Class Breakdown (Human vs. AI Review)

| Category | Human (n) | Human (%) | AI Review (n) | AI Review (%) | Total (n) | Total (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Design/Scope` | 19 | 24.7% | 1 | 3.1% | 20 | 18.3% |
| `Defect/EdgeCase` | 2 | 2.6% | 11 | 34.4% | 13 | 11.9% |
| `Test/CI` | 2 | 2.6% | 6 | 18.8% | 8 | 7.3% |
| `Style/Nit` | 11 | 14.3% | 5 | 15.6% | 16 | 14.7% |
| `Clarification` | 21 | 27.3% | 0 | 0.0% | 21 | 19.3% |
| `Process/Signoff` | 22 | 28.6% | 9 | 28.1% | 31 | 28.4% |
| **Total** | **77** | **100.0%** | **32** | **100.0%** | **109** | **100.0%** |
