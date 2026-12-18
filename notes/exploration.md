# Exploration of comments on OpenDev changes closed in November 2026

This note describes the data collected by src/download_comments.py and plotted by src/plot_comments.py. It gives descriptive numbers only. The candidate hypotheses at the end have not been tested.

## Data and definitions

The data set contains 4,202 changes that were closed on OpenDev between 1 November 2026 00:00:00 UTC and 1 December 2026 00:00:00 UTC: 3,554 merged changes and 648 abandoned changes.

A merged change is counted if its merge time is in November 2026 (UTC). An abandoned change is counted if its last abandonment is in November 2026 (UTC). Gerrit has no search operator for the abandonment time, so abandoned changes were listed with status:abandoned after:"2026-11-01 00:00:00 +0000", which returns abandoned changes updated on or after 1 November 2026. The time of the last abandonment message was then used to keep only the changes abandoned in November. Of 1,006 abandoned changes updated since 1 November, 648 were last abandoned in November. The last update time would not be a sound rule, because an abandoned change can still receive messages after it was abandoned. Each change keeps a status field.

A comment is an inline comment or a written review message. After a first look at the data, CI result messages were dropped from the primary count, because they are automatic reports from Zuul and third-party CI systems and not written review discussion. Later, 234 more CI results were found in the primary count: 203 third-party CI messages that the first CI pattern missed because it was case sensitive ("Build Succeeded") or used another wording, and 31 patch set level comments with charm test output. The CI pattern was fixed, so the primary count is now 25,375. The primary count, called comments, is therefore the number of inline comments plus the number of change messages of kind review. Automatic event messages and empty vote-only messages are also left out. Comments written by the change owner and by bots are included. The count before cleaning, comments_with_ci, adds all CI results, and comments_human keeps only primary comments from authors not flagged as bots.

## Before and after dropping CI messages

| Group | Stage | Changes | Total | Mean | Median | 90th percentile | Maximum | Changes with zero |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | Before (with CI) | 4,202 | 54,596 | 12.99 | 7 | 25 | 895 | 58 |
| All | After (primary) | 4,202 | 25,375 | 6.04 | 2 | 13 | 415 | 374 |
| Merged | Before (with CI) | 3,554 | 48,572 | 13.67 | 8 | 25 | 895 | 0 |
| Merged | After (primary) | 3,554 | 22,781 | 6.41 | 2 | 14 | 415 | 82 |
| Abandoned | Before (with CI) | 648 | 6,024 | 9.30 | 3 | 21 | 232 | 58 |
| Abandoned | After (primary) | 648 | 2,594 | 4.00 | 1 | 10 | 94 | 292 |

Dropping CI results removes 29,221 comments, which is 53.5 per cent of the count before cleaning. These are 29,190 CI messages and 31 patch set level comments with automated test output. The median falls from 7 to 2, and the number of changes with no comments rises from 58 to 374. The change is largest for abandoned changes: 292 of the 648 abandoned changes (45.1 per cent) have no primary comments, compared with 82 of the 3,554 merged changes (2.3 per cent). All 58 changes that had no comments before cleaning are abandoned changes.

Figure figures/02_ci_noise_comparison.png compares the distribution and the long tail before and after dropping CI messages. Both curves keep the same skewed shape, but the curve after cleaning lies below the curve before cleaning, because every change loses its CI messages.

## Primary comment counts

The primary count is made up of 17,406 inline comments and 7,969 review messages. Of these 25,375 comments, 935 (3.7 per cent) were written by accounts flagged as bots by the name heuristic in the download script. The change owner wrote 6,728 of the inline comments (38.7 per cent) and 1,719 of the review messages (21.6 per cent). The human and bot labels used for RQ2 follow a fuller account rule, described in notes/classification.md.

The distribution is skewed to the right (figures/01_distribution_comments_per_change.png). Most changes have few comments, and a small number have very many. The mean (6.04) is about three times the median (2). The 10 per cent of changes with the most primary comments hold 54.0 per cent of all primary comments. The complementary CDF (figures/03_ccdf_comments_per_change.png) falls slowly at large counts, which shows this long tail. The logarithmic plots use comments + 1, so the 374 changes with zero comments are included.

The largest primary counts belong to change 1008081 (openstack/nova-specs, 415), change 971174 (openstack/cinder, 385) and change 975635 (openstack/nova-specs, 349). Two of these are nova-specs changes, which are specification documents.

## Merged and abandoned changes

Abandoned changes have fewer primary comments than merged changes (figures/05_comments_by_status.png). The median is 1 for abandoned changes and 2 for merged changes, and the mean is 4.00 against 6.41. The median time from creation to closing is 10.8 days for abandoned changes and 3.8 days for merged changes. 422 changes were opened by bot accounts, 415 merged and 7 abandoned. Changes opened by bots have a median primary count of 1 when merged and 0 when abandoned, compared with 3 and 1 for changes opened by people.

## Comments and change features

The scatter plots (figures/06 to figures/09) show the primary count against four features of each change, with merged and abandoned changes in different colours and the median count in bins of the feature. The table gives Spearman rank correlations, which describe how closely the ranks of two variables move together.

| Feature | Median | Spearman rho, all changes | Spearman rho, merged | Spearman rho, abandoned |
| --- | --- | --- | --- | --- |
| patch_sets | 1 | 0.57 | 0.60 | 0.51 |
| lines_changed | 32 | 0.35 | 0.41 | 0.15 |
| files_changed | 2 | 0.28 | 0.32 | 0.12 |
| days_open | 4.07 | 0.38 | 0.43 | 0.40 |

For merged changes only, the primary count is the same as the earlier count without CI messages, so the merged correlations match the earlier results (0.60, 0.40, 0.32 and 0.44). For abandoned changes, the correlations with lines changed and files changed are weaker than for merged changes.

When all changes are split into four equal groups by number of patch sets, the median primary count is 2 and 1 in the two lower groups, which contain changes with one patch set, 3 in the third group and 8 in the top group, where changes have 3 to 72 patch sets. Split by lines changed, the median rises from 2 in the lowest group to 5 in the highest group, where changes have 145 lines or more. Split by days from creation to closing, it rises from 1 for changes closed within about 0.6 days to 5 for changes closed after more than about 16 days. Split by files changed, it rises from 2 to 5.

These numbers describe associations only. Several features are related to each other, for example a change with many patch sets has often been open for longer, so the plots do not show which feature matters on its own.

## Candidate hypotheses

1. Changes with more patch sets receive more comments, because each new patch set gives reviewers another chance to comment and often responds to earlier comments (variable: patch_sets).
2. Larger changes receive more comments, because more lines or files give reviewers more to comment on (variables: lines_changed and files_changed).
3. Changes that stay open longer before they are closed receive more comments, because there is more time for reviewers to join the discussion (variable: days_open).
4. Abandoned changes receive fewer comments than merged changes, because some are abandoned early or replaced by another change before a review takes place (variable: status).
5. Changes opened by bot accounts receive fewer comments, because many of them are automatic updates such as release or requirement proposals that need little discussion (variable: owner_is_bot).
