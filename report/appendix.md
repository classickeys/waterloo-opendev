# Appendix: Full Statistical Test Tables

Generated automatically by `src/analyse_results.py` from `data/change_table.csv` and `data/commit_table.csv` (primary baseline: 22,416 cleaned comments across 4,202 closed changes; 11,992 patch sets).

## Table A1. RQ1 Spearman Correlations

Spearman correlations of change features with comments. Within-table Holm-adjusted p-values are in brackets.

| Feature | All, primary | All, human | Merged, primary | Merged, human | Abandoned, primary | Abandoned, human |
| --- | --- | --- | --- | --- | --- | --- |
| patch sets | 0.537 (< 0.001) | 0.470 (< 0.001) | 0.573 (< 0.001) | 0.496 (< 0.001) | 0.456 (< 0.001) | 0.432 (< 0.001) |
| lines changed | 0.337 (< 0.001) | 0.207 (< 0.001) | 0.387 (< 0.001) | 0.236 (< 0.001) | 0.191 (< 0.001) | 0.132 (0.001) |
| files changed | 0.271 (< 0.001) | 0.173 (< 0.001) | 0.301 (< 0.001) | 0.185 (< 0.001) | 0.139 (0.001) | 0.089 (0.024) |
| days open | 0.308 (< 0.001) | 0.386 (< 0.001) | 0.365 (< 0.001) | 0.472 (< 0.001) | 0.341 (< 0.001) | 0.364 (< 0.001) |

## Table A2. RQ2 Change-Level Mann-Whitney U Tests

All 36 comparisons across all, merged, and abandoned subsets (Holm-adjusted across all 36 tests).

| Subset | Comparison | Variable | Medians | U | p | p (Holm) | Cliff's delta |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| All | coding agent vs human | lines changed | 343 vs 37 | 805,962 | < 0.001 | < 0.001 | 0.60 |
| All | coding agent vs human | files changed | 5 vs 2 | 727,378.5 | < 0.001 | < 0.001 | 0.44 |
| All | coding agent vs human | primary comments | 5 vs 2 | 723,442 | < 0.001 | < 0.001 | 0.43 |
| All | coding agent vs human | human comments | 1 vs 2 | 336,175.5 | < 0.001 | < 0.001 | -0.33 |
| All | release and proposal bots vs human | lines changed | 2 vs 37 | 160,682 | < 0.001 | < 0.001 | -0.78 |
| All | release and proposal bots vs human | files changed | 1 vs 2 | 293,622 | < 0.001 | < 0.001 | -0.60 |
| All | release and proposal bots vs human | primary comments | 1 vs 2 | 562,108 | < 0.001 | < 0.001 | -0.24 |
| All | release and proposal bots vs human | human comments | 1 vs 2 | 567,775 | < 0.001 | < 0.001 | -0.23 |
| All | coding agent vs release and proposal bots | lines changed | 343 vs 2 | 118,512 | < 0.001 | < 0.001 | 0.94 |
| All | coding agent vs release and proposal bots | files changed | 5 vs 1 | 113,159.5 | < 0.001 | < 0.001 | 0.86 |
| All | coding agent vs release and proposal bots | primary comments | 5 vs 1 | 111,949 | < 0.001 | < 0.001 | 0.84 |
| All | coding agent vs release and proposal bots | human comments | 1 vs 1 | 48,955 | < 0.001 | < 0.001 | -0.20 |
| Merged | coding agent vs human | lines changed | 349 vs 38 | 625,466 | < 0.001 | < 0.001 | 0.60 |
| Merged | coding agent vs human | files changed | 5 vs 2 | 560,469 | < 0.001 | < 0.001 | 0.43 |
| Merged | coding agent vs human | primary comments | 5 vs 2 | 552,560 | < 0.001 | < 0.001 | 0.41 |
| Merged | coding agent vs human | human comments | 1 vs 2 | 224,435 | < 0.001 | < 0.001 | -0.43 |
| Merged | release and proposal bots vs human | lines changed | 2 vs 38 | 114,977.5 | < 0.001 | < 0.001 | -0.81 |
| Merged | release and proposal bots vs human | files changed | 1 vs 2 | 220,575.5 | < 0.001 | < 0.001 | -0.63 |
| Merged | release and proposal bots vs human | primary comments | 1 vs 2 | 395,132.5 | < 0.001 | < 0.001 | -0.34 |
| Merged | release and proposal bots vs human | human comments | 1 vs 2 | 397,404.5 | < 0.001 | < 0.001 | -0.33 |
| Merged | coding agent vs release and proposal bots | lines changed | 349 vs 2 | 110,592 | < 0.001 | < 0.001 | 0.95 |
| Merged | coding agent vs release and proposal bots | files changed | 5 vs 1 | 105,423 | < 0.001 | < 0.001 | 0.86 |
| Merged | coding agent vs release and proposal bots | primary comments | 5 vs 1 | 105,474 | < 0.001 | < 0.001 | 0.86 |
| Merged | coding agent vs release and proposal bots | human comments | 1 vs 1 | 47,119 | < 0.001 | < 0.001 | -0.17 |
| Abandoned | coding agent vs human | lines changed | 206.5 vs 32 | 7,666 | < 0.001 | 0.003 | 0.53 |
| Abandoned | coding agent vs human | files changed | 4 vs 2 | 7,252 | 0.001 | 0.014 | 0.45 |
| Abandoned | coding agent vs human | primary comments | 2.5 vs 0 | 7,253.5 | < 0.001 | 0.009 | 0.45 |
| Abandoned | coding agent vs human | human comments | 0 vs 0 | 3,366.5 | 0.014 | 0.120 | -0.33 |
| Abandoned | release and proposal bots vs human | lines changed | 2 vs 32 | 1,982 | 0.669 | 1.000 | -0.09 |
| Abandoned | release and proposal bots vs human | files changed | 1 vs 2 | 2,046 | 0.759 | 1.000 | -0.06 |
| Abandoned | release and proposal bots vs human | primary comments | 0 vs 0 | 1,800 | 0.379 | 1.000 | -0.18 |
| Abandoned | release and proposal bots vs human | human comments | 0 vs 0 | 1,835 | 0.420 | 1.000 | -0.16 |
| Abandoned | coding agent vs release and proposal bots | lines changed | 206.5 vs 2 | 74 | 0.242 | 1.000 | 0.32 |
| Abandoned | coding agent vs release and proposal bots | files changed | 4 vs 1 | 77 | 0.166 | 1.000 | 0.38 |
| Abandoned | coding agent vs release and proposal bots | primary comments | 2.5 vs 0 | 93 | 0.013 | 0.120 | 0.66 |
| Abandoned | coding agent vs release and proposal bots | human comments | 0 vs 0 | 47.5 | 0.458 | 1.000 | -0.15 |

## Table A3. RQ2 Spearman Correlations of Diff Size with Comments

Within-table Holm-adjusted p-values across all 36 tests are in brackets.

| Subset | Group | Changes | Lines vs primary | Lines vs human | Files vs primary | Files vs human |
| --- | --- | ---: | --- | --- | --- | --- |
| All | human | 3,491 | 0.273 (< 0.001) | 0.265 (< 0.001) | 0.213 (< 0.001) | 0.211 (< 0.001) |
| All | release and proposal bots | 422 | -0.132 (0.105) | -0.132 (0.105) | -0.252 (< 0.001) | -0.252 (< 0.001) |
| All | coding agent | 289 | 0.605 (< 0.001) | 0.150 (0.147) | 0.378 (< 0.001) | 0.091 (0.968) |
| Merged | human | 2,866 | 0.300 (< 0.001) | 0.296 (< 0.001) | 0.215 (< 0.001) | 0.217 (< 0.001) |
| Merged | release and proposal bots | 415 | -0.101 (0.439) | -0.101 (0.439) | -0.224 (< 0.001) | -0.224 (< 0.001) |
| Merged | coding agent | 273 | 0.633 (< 0.001) | 0.150 (0.169) | 0.409 (< 0.001) | 0.099 (0.915) |
| Abandoned | human | 625 | 0.185 (< 0.001) | 0.165 (< 0.001) | 0.134 (0.014) | 0.116 (0.063) |
| Abandoned | release and proposal bots | 7 | -0.607 (1.000) | -0.607 (1.000) | -0.522 (1.000) | -0.522 (1.000) |
| Abandoned | coding agent | 16 | 0.227 (1.000) | -0.365 (1.000) | -0.190 (1.000) | -0.527 (0.432) |

## Table A4. RQ2 Commit-Level Diff Size Mann-Whitney U Tests

Diff size by git author subgroup against human commits (Holm-adjusted across all 18 tests).

| Patch sets, subset | Bot subgroup | Commits (bot vs human) | Median lines | U | p | p (Holm) | Cliff's delta |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| all patch sets, all | coding agent | 836 vs 10,683 | 489 vs 94 | 6,735,054 | < 0.001 | < 0.001 | 0.51 |
| all patch sets, all | release and proposal bots | 473 vs 10,683 | 2 vs 94 | 461,453.5 | < 0.001 | < 0.001 | -0.82 |
| all patch sets, merged | coding agent | 795 vs 8,811 | 503 vs 98 | 5,268,948 | < 0.001 | < 0.001 | 0.50 |
| all patch sets, merged | release and proposal bots | 466 vs 8,811 | 2 vs 98 | 335,532 | < 0.001 | < 0.001 | -0.84 |
| all patch sets, abandoned | coding agent | 41 vs 1,872 | 275 vs 85 | 54,147.5 | < 0.001 | < 0.001 | 0.41 |
| all patch sets, abandoned | release and proposal bots | 7 vs 1,872 | 2 vs 85 | 5,429 | 0.433 | 1.000 | -0.17 |
| current patch set only, all | coding agent | 289 vs 3,489 | 343 vs 37 | 805,390 | < 0.001 | < 0.001 | 0.60 |
| current patch set only, all | release and proposal bots | 424 vs 3,489 | 2 vs 37 | 160,688 | < 0.001 | < 0.001 | -0.78 |
| current patch set only, merged | coding agent | 273 vs 2,864 | 349 vs 38 | 624,926 | < 0.001 | < 0.001 | 0.60 |
| current patch set only, merged | release and proposal bots | 417 vs 2,864 | 2 vs 38 | 114,869.5 | < 0.001 | < 0.001 | -0.81 |
| current patch set only, abandoned | coding agent | 16 vs 625 | 206.5 vs 32 | 7,666 | < 0.001 | 0.001 | 0.53 |
| current patch set only, abandoned | release and proposal bots | 7 vs 625 | 2 vs 32 | 1,982 | 0.669 | 1.000 | -0.09 |
| rework patch sets only, all | coding agent | 623 vs 7,779 | 487 vs 95 | 3,603,498.5 | < 0.001 | < 0.001 | 0.49 |
| rework patch sets only, all | release and proposal bots | 468 vs 7,779 | 2 vs 95 | 337,374 | < 0.001 | < 0.001 | -0.81 |
| rework patch sets only, merged | coding agent | 593 vs 6,440 | 503 vs 94 | 2,850,612.5 | < 0.001 | < 0.001 | 0.49 |
| rework patch sets only, merged | release and proposal bots | 461 vs 6,440 | 2 vs 94 | 249,481 | < 0.001 | < 0.001 | -0.83 |
| rework patch sets only, abandoned | coding agent | 30 vs 1,339 | 226.5 vs 96 | 26,329 | 0.004 | 0.014 | 0.31 |
| rework patch sets only, abandoned | release and proposal bots | 7 vs 1,339 | 2 vs 96 | 3,813 | 0.395 | 1.000 | -0.19 |

## Table A5. RQ3 Iterative Review Mann-Whitney U Tests

| Subset | Comparison | Variable | Medians | U | p | p (Holm) | Cliff's delta |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| All | iterative (2 or more) vs single patch set | primary comments | 4 vs 1 | 3,418,230 | < 0.001 | < 0.001 | 0.55 |
| All | iterative (2 or more) vs single patch set | human comments | 3 vs 1 | 3,239,932.5 | < 0.001 | < 0.001 | 0.47 |
| All | iterative (2 or more) vs single patch set | days open | 8.57 vs 1.39 | 3,132,488 | < 0.001 | < 0.001 | 0.42 |
| All, at least 1 comment | iterative (2 or more) vs single patch set | primary comments | 5 vs 1 | 2,785,983 | < 0.001 | < 0.001 | 0.59 |
| Merged | iterative (2 or more) vs single patch set | primary comments | 5 vs 1 | 2,497,121 | < 0.001 | < 0.001 | 0.58 |
| Merged | iterative (2 or more) vs single patch set | human comments | 4 vs 1 | 2,344,800 | < 0.001 | < 0.001 | 0.49 |
| Merged | iterative (2 or more) vs single patch set | days open | 7.19 vs 1.23 | 2,257,180 | < 0.001 | < 0.001 | 0.43 |
| Merged, at least 1 comment | iterative (2 or more) vs single patch set | primary comments | 5 vs 1 | 2,358,044 | < 0.001 | < 0.001 | 0.60 |
| Abandoned | iterative (2 or more) vs single patch set | primary comments | 2 vs 0 | 75,070.5 | < 0.001 | < 0.001 | 0.44 |
| Abandoned | iterative (2 or more) vs single patch set | human comments | 2 vs 0 | 73,561.5 | < 0.001 | < 0.001 | 0.41 |
| Abandoned | iterative (2 or more) vs single patch set | days open | 49.42 vs 3.64 | 74,694 | < 0.001 | < 0.001 | 0.43 |
| Abandoned, at least 1 comment | iterative (2 or more) vs single patch set | primary comments | 5 vs 2 | 15,664 | < 0.001 | < 0.001 | 0.45 |
| All | patch sets 2 to 3 vs patch sets 1 | primary comments | 3 vs 1 | 1,886,226.5 | < 0.001 | < 0.001 | 0.45 |
| All | patch sets 4 to 5 vs patch sets 2 to 3 | primary comments | 6 vs 3 | 303,420.5 | < 0.001 | < 0.001 | 0.31 |
| All | patch sets 6 or more vs patch sets 4 to 5 | primary comments | 12 vs 6 | 110,774 | < 0.001 | < 0.001 | 0.28 |

## Table A6. RQ3 Spearman Correlations for Patch Sets and Days Open

Within-family Holm-adjusted p-values are in brackets (22 valid patch-set tests; 35 valid days-open tests).

| Subset | Group | Changes | Patch sets vs primary | Patch sets vs human | Days open vs primary | Days open vs human | Days open vs patch sets |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| All | all groups | 4,202 | 0.537 (< 0.001) | 0.470 (< 0.001) | 0.308 (< 0.001) | 0.386 (< 0.001) | 0.418 (< 0.001) |
| All | human | 3,491 | 0.524 (< 0.001) | 0.518 (< 0.001) | 0.352 (< 0.001) | 0.347 (< 0.001) | 0.430 (< 0.001) |
| All | release and proposal bots | 422 | 0.056 (1.000) | 0.056 (1.000) | 0.478 (< 0.001) | 0.478 (< 0.001) | 0.302 (< 0.001) |
| All | coding agent | 289 | 0.773 (< 0.001) | 0.351 (< 0.001) | 0.505 (< 0.001) | 0.216 (0.001) | 0.449 (< 0.001) |
| Merged | all groups | 3,554 | 0.573 (< 0.001) | 0.496 (< 0.001) | 0.365 (< 0.001) | 0.472 (< 0.001) | 0.426 (< 0.001) |
| Merged | human | 2,866 | 0.555 (< 0.001) | 0.550 (< 0.001) | 0.426 (< 0.001) | 0.427 (< 0.001) | 0.445 (< 0.001) |
| Merged | release and proposal bots | 415 | 0.053 (1.000) | 0.053 (1.000) | 0.494 (< 0.001) | 0.494 (< 0.001) | 0.303 (< 0.001) |
| Merged | coding agent | 273 | 0.779 (< 0.001) | 0.384 (< 0.001) | 0.547 (< 0.001) | 0.338 (< 0.001) | 0.448 (< 0.001) |
| Abandoned | all groups | 648 | 0.456 (< 0.001) | 0.432 (< 0.001) | 0.341 (< 0.001) | 0.364 (< 0.001) | 0.421 (< 0.001) |
| Abandoned | human | 625 | 0.455 (< 0.001) | 0.446 (< 0.001) | 0.362 (< 0.001) | 0.358 (< 0.001) | 0.424 (< 0.001) |
| Abandoned | release and proposal bots | 7 | n/a | n/a | -0.134 (1.000) | -0.134 (1.000) | n/a |
| Abandoned | coding agent | 16 | 0.658 (0.034) | 0.036 (1.000) | 0.374 (0.616) | 0.226 (1.000) | 0.470 (0.332) |

## Table A7. RQ3 Abandoned vs Merged Mann-Whitney U Tests

Cliff's delta is positive when abandoned changes have larger values (Holm-adjusted across all 32 tests).

| Condition | Group | Variable | Abandoned vs merged | Medians | p | p (Holm) | Cliff's delta |
| --- | --- | --- | --- | --- | ---: | ---: | ---: |
| All changes | all groups | primary comments | 648 vs 3,554 | 0 vs 2 | < 0.001 | < 0.001 | -0.40 |
| All changes | all groups | human comments | 648 vs 3,554 | 0 vs 2 | < 0.001 | < 0.001 | -0.41 |
| All changes | all groups | patch sets | 648 vs 3,554 | 1 vs 1 | 0.341 | 1.000 | -0.02 |
| All changes | all groups | days open | 648 vs 3,554 | 10.85 vs 3.77 | < 0.001 | < 0.001 | 0.22 |
| All changes | human | primary comments | 625 vs 2,866 | 0 vs 2 | < 0.001 | < 0.001 | -0.42 |
| All changes | human | human comments | 625 vs 2,866 | 0 vs 2 | < 0.001 | < 0.001 | -0.43 |
| All changes | human | patch sets | 625 vs 2,866 | 1 vs 2 | 0.008 | 0.112 | -0.06 |
| All changes | human | days open | 625 vs 2,866 | 13.82 vs 5.21 | < 0.001 | < 0.001 | 0.18 |
| All changes | coding agent | primary comments | 16 vs 273 | 2.5 vs 5 | 0.006 | 0.092 | -0.41 |
| All changes | coding agent | human comments | 16 vs 273 | 0 vs 1 | < 0.001 | < 0.001 | -0.86 |
| All changes | coding agent | patch sets | 16 vs 273 | 2 vs 2 | 0.417 | 1.000 | -0.12 |
| All changes | coding agent | days open | 16 vs 273 | 1.9 vs 0.3 | 0.010 | 0.127 | 0.38 |
| All changes | release and proposal bots | primary comments | 7 vs 415 | 0 vs 1 | 0.011 | 0.127 | -0.49 |
| All changes | release and proposal bots | human comments | 7 vs 415 | 0 vs 1 | 0.011 | 0.127 | -0.49 |
| All changes | release and proposal bots | patch sets | 7 vs 415 | 1 vs 1 | 0.516 | 1.000 | -0.06 |
| All changes | release and proposal bots | days open | 7 vs 415 | 0.73 vs 0.61 | 0.985 | 1.000 | 0.00 |
| At least 1 comment | all groups | primary comments | 306 vs 3,435 | 4 vs 2 | < 0.001 | < 0.001 | 0.20 |
| At least 1 comment | all groups | human comments | 306 vs 3,435 | 3 vs 2 | < 0.001 | < 0.001 | 0.18 |
| At least 1 comment | all groups | patch sets | 306 vs 3,435 | 2 vs 1 | < 0.001 | < 0.001 | 0.18 |
| At least 1 comment | all groups | days open | 306 vs 3,435 | 33.61 vs 3.76 | < 0.001 | < 0.001 | 0.45 |
| At least 1 comment | human | primary comments | 288 vs 2,749 | 4 vs 2 | < 0.001 | < 0.001 | 0.18 |
| At least 1 comment | human | human comments | 288 vs 2,749 | 3 vs 2 | < 0.001 | < 0.001 | 0.15 |
| At least 1 comment | human | patch sets | 288 vs 2,749 | 2 vs 2 | < 0.001 | < 0.001 | 0.14 |
| At least 1 comment | human | days open | 288 vs 2,749 | 43.32 vs 5.27 | < 0.001 | < 0.001 | 0.44 |
| At least 1 comment | coding agent | primary comments | 16 vs 273 | 2.5 vs 5 | 0.006 | 0.092 | -0.41 |
| At least 1 comment | coding agent | human comments | 16 vs 273 | 0 vs 1 | < 0.001 | < 0.001 | -0.86 |
| At least 1 comment | coding agent | patch sets | 16 vs 273 | 2 vs 2 | 0.417 | 1.000 | -0.12 |
| At least 1 comment | coding agent | days open | 16 vs 273 | 1.9 vs 0.3 | 0.010 | 0.127 | 0.38 |
| At least 1 comment | release and proposal bots | primary comments | 2 vs 413 | 4 vs 1 | 0.031 | 0.281 | 0.77 |
| At least 1 comment | release and proposal bots | human comments | 2 vs 413 | 4 vs 1 | 0.031 | 0.281 | 0.77 |
| At least 1 comment | release and proposal bots | patch sets | 2 vs 413 | 1 vs 1 | 0.731 | 1.000 | -0.06 |
| At least 1 comment | release and proposal bots | days open | 2 vs 413 | 0.66 vs 0.61 | 0.969 | 1.000 | 0.02 |

## Table A8. Holm-Bonferroni Multiple-Testing Summary (alpha = 0.05)

| Family of tests | Tests | Significant raw | Significant Holm (table) | Significant Holm (global) |
| --- | ---: | ---: | ---: | ---: |
| RQ1 Spearman correlations | 24 | 24 | 24 | 23 |
| RQ2 change-level Mann-Whitney U | 36 | 29 | 27 | 25 |
| RQ2 Spearman correlations | 36 | 27 | 19 | 19 |
| RQ2 commit-level Mann-Whitney U by subgroup | 18 | 15 | 15 | 14 |
| RQ2 commit-level Mann-Whitney U by bot account | 3 | 3 | 3 | 3 |
| RQ3 iterative reviews, Mann-Whitney U | 15 | 15 | 15 | 15 |
| RQ3 patch sets, Spearman | 22 | 17 | 17 | 16 |
| RQ3 days open, Spearman | 35 | 30 | 30 | 30 |
| RQ3 merged vs abandoned, Mann-Whitney U | 32 | 25 | 16 | 16 |
| **All tables** | **221** | **185** | **166** | **161** |

## Table A9. Tests Changing Significance After Holm-Bonferroni Correction

| RQ | Test | Statistic | p | p (Holm, table) | p (Holm, global) |
| --- | --- | ---: | ---: | ---: | ---: |
| RQ1 | abandoned, files changed against human comments | 0.089 | 0.024 | 0.024 | 0.988 |
| RQ2 | abandoned, coding agent vs human, files changed | 0.450 | 0.001 | 0.014 | 0.080 |
| RQ2 | abandoned, coding agent vs human, primary comments | 0.451 | < 0.001 | 0.009 | 0.051 |
| RQ2 | abandoned, coding agent vs human, human comments | -0.327 | 0.014 | 0.120 | 0.595 |
| RQ2 | abandoned, coding agent vs release and proposal bots, primary comments | 0.661 | 0.013 | 0.120 | 0.586 |
| RQ2 | all, release and proposal bots, lines changed against primary comments | -0.132 | 0.007 | 0.105 | 0.347 |
| RQ2 | all, release and proposal bots, lines changed against human comments | -0.132 | 0.007 | 0.105 | 0.347 |
| RQ2 | all, coding agent, lines changed against human comments | 0.150 | 0.010 | 0.147 | 0.503 |
| RQ2 | merged, release and proposal bots, lines changed against primary comments | -0.101 | 0.040 | 0.439 | 1.000 |
| RQ2 | merged, release and proposal bots, lines changed against human comments | -0.101 | 0.040 | 0.439 | 1.000 |
| RQ2 | merged, coding agent, lines changed against human comments | 0.150 | 0.013 | 0.169 | 0.586 |
| RQ2 | abandoned, human, files changed against human comments | 0.116 | 0.004 | 0.063 | 0.213 |
| RQ2 | abandoned, coding agent, files changed against human comments | -0.527 | 0.036 | 0.432 | 1.000 |
| RQ2 | rework patch sets only, abandoned, coding agent vs human, lines changed | 0.311 | 0.004 | 0.014 | 0.206 |
| RQ3 | abandoned, coding agent, patch sets against primary comments | 0.658 | 0.006 | 0.034 | 0.316 |
| RQ3 | all changes, human, abandoned vs merged, patch sets | -0.063 | 0.008 | 0.112 | 0.410 |
| RQ3 | all changes, coding agent, abandoned vs merged, primary comments | -0.408 | 0.006 | 0.092 | 0.318 |
| RQ3 | all changes, coding agent, abandoned vs merged, days open | 0.385 | 0.010 | 0.127 | 0.488 |
| RQ3 | all changes, release and proposal bots, abandoned vs merged, primary comments | -0.492 | 0.011 | 0.127 | 0.504 |
| RQ3 | all changes, release and proposal bots, abandoned vs merged, human comments | -0.492 | 0.011 | 0.127 | 0.504 |
| RQ3 | at least 1 comment, coding agent, abandoned vs merged, primary comments | -0.408 | 0.006 | 0.092 | 0.318 |
| RQ3 | at least 1 comment, coding agent, abandoned vs merged, days open | 0.385 | 0.010 | 0.127 | 0.488 |
| RQ3 | at least 1 comment, release and proposal bots, abandoned vs merged, primary comments | 0.766 | 0.031 | 0.281 | 1.000 |
| RQ3 | at least 1 comment, release and proposal bots, abandoned vs merged, human comments | 0.766 | 0.031 | 0.281 | 1.000 |
