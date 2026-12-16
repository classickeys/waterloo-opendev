# First exploration of comments on OpenDev changes merged in November 2026

This note describes the data collected by src/download_comments.py and plotted by src/plot_comments.py. It gives descriptive numbers only. The candidate hypotheses at the end have not been tested.

## Data and definitions

The data set contains 3,554 changes that were merged on OpenDev between 1 November 2026 00:00:00 UTC and 1 December 2026 00:00:00 UTC. Abandoned changes are not included.

A comment is an inline comment or a written review message. The main count, called comments, is the number of inline comments plus the number of change messages of kind review plus the number of CI result messages. Automatic event messages and empty vote-only messages are left out. Comments written by the change owner, by bots and by CI systems are included. The variant comments_human keeps only authors that are not flagged as bots, and comments_excluding_ci leaves out CI result messages.

## Comment counts

| Count | Total | Mean | Median | 75th percentile | 90th percentile | 99th percentile | Maximum | Changes with zero |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| comments (main count) | 48,572 | 13.67 | 8 | 14 | 25 | 93 | 895 | 0 |
| comments_human | 22,416 | 6.31 | 2 | 6 | 13 | 53 | 465 | 84 |
| comments_excluding_ci | 22,973 | 6.46 | 2 | 6 | 14 | 58 | 423 | 82 |
| inline_comments | 15,445 | 4.35 | 1 | 3 | 10 | 50 | 393 | 1,340 |
| review_messages | 7,528 | 2.12 | 1 | 2 | 4 | 10 | 64 | 135 |
| ci_messages | 25,599 | 7.20 | 5 | 7 | 12 | 35 | 472 | 0 |

The main count is made up of 15,445 inline comments (31.8 per cent), 7,528 review messages (15.5 per cent) and 25,599 CI messages (52.7 per cent). Every merged change has at least two CI messages, so no change has a main count of zero. Without CI messages, 82 changes have no comments.

Of all comments in the main count, 26,156 (53.8 per cent) were written by accounts flagged as bots or CI systems. Almost all of these are CI messages. Of the inline comments, 827 were written by bot or CI accounts. The change owner wrote 5,948 of the inline comments (38.5 per cent) and 1,556 of the review messages (20.7 per cent).

## Shape of the distribution

The distribution is skewed to the right (figures/01_distribution_comments_per_change.png). Most changes have a small number of comments, and a small number of changes have very many. The mean of the main count (13.67) is well above the median (8). The 10 per cent of changes with the most comments hold 41.1 per cent of all comments in the main count, and 53.0 per cent of the comments without CI messages. The complementary CDF (figures/02_ccdf_comments_per_change.png) falls slowly for large counts, which shows this long tail both with and without CI messages.

The largest counts in the main count belong to change 971174 (openstack/cinder, 895 comments, of which 472 are CI messages), change 1008081 (openstack/nova-specs, 424) and change 975635 (openstack/nova-specs, 360). Two of the ten largest are nova-specs changes, which are specification documents.

## Human and bot authors

Figure figures/03_human_vs_bot.png shows that inline comments and review messages come almost entirely from human authors, while CI messages come almost entirely from bot or CI accounts. 415 changes (11.7 per cent) were opened by bot accounts, mostly the OpenStack Release Bot and the OpenStack Proposal Bot. These changes have a median main count of 5, compared with 9 for changes opened by people, and a median count without CI messages of 1, compared with 3.

## Comments and change features

The scatter plots (figures/04 to figures/07) show the main count and the count without CI messages against four features of each change. Each plot also shows the median count in bins of the feature. The table gives Spearman rank correlations, which describe how closely the ranks of two variables move together.

| Feature | Median | 90th percentile | Maximum | Spearman rho with comments | Spearman rho with comments_excluding_ci |
| --- | --- | --- | --- | --- | --- |
| patch_sets | 1 | 6 | 59 | 0.69 | 0.60 |
| lines_changed | 32 | 473 | 225,162 | 0.42 | 0.40 |
| files_changed | 2 | 9 | 355 | 0.35 | 0.32 |
| days_open | 3.77 | 40.65 | 2,758 | 0.51 | 0.44 |

When the changes are split into four equal groups by number of patch sets, the median count without CI messages is 2 and 1 in the two lower groups, which mostly contain changes with one patch set, 4 in the third group and 9 in the top group, where changes have 3 to 59 patch sets. Split by lines changed, the median count without CI messages rises from 2 in the lowest group to 7 in the highest group, where changes have 145 lines or more. Split by days open, it rises from 1 for changes merged within about half a day to 6 for changes open longer than about 13 days. Split by files changed, it rises from 2 to 5.

The median count also differs between projects. Among the projects with at least 30 merged changes, the median count without CI messages ranges from 1 (for example openstack/mistral and x/networking-mlnx) to 11 (starlingx/ansible-playbooks).

These numbers describe associations only. Several features are related to each other, for example a change with many patch sets has often been open for longer, so the plots do not show which feature matters on its own.

## Candidate hypotheses

1. Changes with more patch sets receive more comments, because each new patch set gives reviewers another chance to comment and often responds to earlier comments (variable: patch_sets).
2. Larger changes receive more comments, because more lines or files give reviewers more to comment on (variables: lines_changed and files_changed).
3. Changes that stay open longer before they are merged receive more comments, because there is more time for reviewers to join the discussion (variable: days_open).
4. Changes opened by bot accounts receive fewer comments, because many of them are automatic updates such as release or requirement proposals that need little discussion (variable: owner_is_bot).
5. The number of comments differs between projects, because projects differ in review practice, number of active reviewers and the kind of files they change, such as code, specifications or documentation (variable: project).
