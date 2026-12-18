# AI log: session log

Assistant: Grok Bot. Date: 16 December 2026 (SAST).

## What the assistant did

1. Read the exercise email. It asks for code review comments from OpenDev for closed reports in November 2026, a README with run instructions, a zip or compressed JSON with the discussion per report, and the prompts and session logs if an AI assistant is used.
2. Checked the OpenDev API live. OpenDev runs Gerrit 3.13.11. Read the Gerrit search and REST documentation served by review.opendev.org. Confirmed that after: and before: filter on the last update time, that mergedafter: and mergedbefore: filter on the merge time, that status:closed means merged or abandoned, that times are UTC, that responses start with )]}', and that a page returns at most 500 changes.
3. Counted the changes. 3,554 changes were merged in November 2026. 1,006 abandoned changes were updated on or after 1 November 2026; 648 of them were last abandoned in November. The other 358 were abandoned earlier or later.
4. Looked at sample comments and messages. Inline comments can be on files, on /COMMIT_MSG or on /PATCHSET_LEVEL. Many change messages are CI results from Zuul and third-party CI accounts, or Gerrit events.
5. Wrote src/download_comments.py, tests/test_download_comments.py, requirements.txt, .gitignore and README.md.
6. Ran a two-day sample (1 to 2 November 2026): 187 changes, 277 inline comments, 46 seconds.
7. Ran the full November 2026 download: 4,202 closed changes (3,554 merged, 648 abandoned), 17,437 inline comments, about 15 minutes, no failed changes. A rerun from the cache took about 6 seconds and made no requests.
8. Checked the output. The inline comment count matched the Gerrit total_comment_count for every change. Every kept change has a close time in November 2026 (UTC).
9. Ran the 20 unit tests; all passed.

## Decisions made by the assistant, for Kelechi to review

- Closed means merged or abandoned.
- A change is in November if it was closed in November (UTC), not if it was last updated in November.
- Inline comments and change messages are both kept, in separate fields.
- Bot and CI accounts are flagged, not removed. Each change message gets a kind: event, ci, empty or review.

## Not done yet

- No commit, no push and no GitHub repository.
- Visualisation, hypotheses, case checks and the report are later steps.

## 16 December 2026, after Kelechi's review

1. Applied Kelechi's decisions. Only merged changes are kept. The abandoned query, the abandonment-time logic and the status option were removed from the script.
2. Defined the main count as inline comments plus change messages of kind review plus CI result messages. CI result messages are counted because bot comments are included. Event messages and empty vote-only messages are excluded. Owner, bot and CI authors are included.
3. Added the counts comments, comments_human, comments_excluding_ci and comments_human_excluding_ci, owner counts, and owner_is_bot to each change.
4. Regenerated data/comments_2026-11.json.gz from the cache, with no network requests: 3,554 merged changes, 48,572 comments in the main count (15,445 inline, 7,528 review messages, 25,599 CI messages).
5. Updated the tests. All 18 tests pass.
6. Wrote src/plot_comments.py, which writes seven figures and three CSV tables to figures/.
7. Wrote notes/exploration.md with descriptive numbers and five candidate hypotheses. The hypotheses are not tested.
8. Updated README.md.

## 16 December 2026, commit and repository

Kelechi approved: "commit and create the GitHub repo". The files were committed on main, and the private GitHub repository classickeys/waterloo-opendev was created and main was pushed.

## 16 December 2026, cleaning and abandoned changes

1. Added Kelechi's instruction to ai-log/prompts.md.
2. Scope: all closed changes are included again, merged and abandoned. Merged changes are counted by merge time. Abandoned changes are listed with status:abandoned after:"2026-11-01 00:00:00 +0000" and kept if the last abandonment message is in November 2026 (UTC). Each change keeps its status.
3. The cached listing already held the abandoned changes, and the cached comments from the first run covered all 4,202 closed changes, so no new download was needed.
4. Cleaning: the primary count, comments, is now inline comments plus written review messages, without CI result messages. The count before cleaning is kept as comments_with_ci.
5. Before and after dropping CI messages, saved in figures/before_after_ci_cleaning.csv: all changes 54,596 before and 25,609 after; merged 48,572 and 22,973; abandoned 6,024 and 2,636.
6. Rewrote src/plot_comments.py. Every logarithmic axis of comment counts uses comments + 1 so zero counts are shown. The CI noise comparison plot is kept as figures/02_ci_noise_comparison.png. Added a plot by status. Regenerated all figures and CSV tables.
7. Updated README.md and notes/exploration.md. All 23 unit tests pass.
8. Nothing was committed or pushed.

## 16 December 2026, human and bot labels, commits, RQ2 and report draft

1. Added Kelechi's instructions (prompts 7 and 8) to ai-log/prompts.md.
2. Fetched the public account details of all 795 accounts seen in the data into .cache/accounts/. 28 accounts have the SERVICE_USER tag. Two accounts describe themselves as agents in their display name: Sword Nimi [coding agent], owner of 289 changes, and Archon [review agent], a reviewer. The earlier name heuristic missed both.
3. Wrote src/classify_authors.py with the account rule: SERVICE_USER tag, agent label, name heuristic, CI in the display name, and three accounts that only post CI results. Owners: 3,491 human and 711 bot changes (422 by the release and proposal bots, 289 by the coding agent).
4. Found 234 CI results inside the stored primary count of 25,609, mostly third-party CI reports written as "Build Succeeded" and charm test results. They are treated as CI comments in the per-change table, which leaves 25,375 primary comments: 22,769 human and 2,606 bot.
5. Wrote data/change_table.csv with human comments, bot comments, total primary comments, CI comments, diff size, files changed, patch sets, status and author type, and seeded samples for a manual check. The assistant checked 40 changes and 40 comments; all labels agreed.
6. Fetched the git author and git committer of all 11,992 patch sets of the 4,202 changes (/changes/<n>/detail with ALL_REVISIONS and ALL_COMMITS) into .cache/commits/. Wrote src/classify_commits.py and data/commit_table.csv. By uploader, 10,702 patch sets are human and 1,290 bot. 12 changes are mixed, all owned by bots and later amended by a person.
7. Wrote src/analyse_rq2.py with Mann-Whitney U, Cliff's delta and Spearman correlations, split by merged and abandoned, by bot kind, at commit level and under classification by commits. Wrote figures 10 to 13 and the RQ2 tables.
8. Started report/report.md and rendered report/report.pdf with pdflatex through src/render_report.py, because pandoc is not installed.
9. Wrote notes/classification.md and updated README.md and requirements.txt (scipy). All 44 unit tests pass.
10. Nothing was committed or pushed.

## 16 December 2026, Kelechi's decisions applied

1. Logged Kelechi's answers in ai-log/prompts.md (prompt 9).
2. Primary count 25,375 everywhere. Fixed the CI detection in src/download_comments.py: the CI report pattern now ignores case, and third-party and charm CI results are matched, including automated test output posted as patch set level comments (marked ci_result and left out of the primary count). Regenerated data/comments_2026-11.json.gz from the cache, with no HTTP requests. The stored primary count is 25,375 and the count before cleaning stays 54,596. Regenerated the RQ1 figures and tables, and updated the RQ1 numbers in README.md, notes/exploration.md and report/report.md.
3. Kept one pooled bot group in the main RQ2 analysis. Removed the bot kind split from the RQ2 summary and tests, redrew figures 10 and 11 with human and bot only, and removed figure 13, which compared the three bot owners. The report mentions in one sentence that the bot group holds very different accounts.
4. AI trailer commits stay human. The ai_trailer column is kept, and the report has a short separate note: 3,940 patch sets have an AI trailer, 3,422 of them human commits by git author.
5. Commits are now labelled by git author. By git author, 10,683 patch sets are human and 1,309 bot. No change is mixed by git author; 12 are mixed by uploader. Updated src/classify_commits.py, src/analyse_rq2.py, the tests, the tables, notes/classification.md and the report.
6. Re-rendered report/report.pdf. All 49 unit tests pass.
7. Nothing was committed or pushed.

### Aligning the RQ1 human and bot split with the full account rule

16 December 2026.

1. Logged Kelechi's approval ("I do") in ai-log/prompts.md (prompt 10).
2. src/classify_authors.py now also writes the human and bot split of the CI results (ci_comments_bot, ci_comments_human, ci_messages_bot) to data/change_table.csv.
3. src/plot_comments.py now reads data/change_table.csv and replaces the name-heuristic flags stored at download time with the full account rule: comments_human, comments_bot, the inline and review splits, the CI split, comments_human_with_ci, ci_messages_human and owner_is_bot. Figure 04 now shows CI results (messages and inline test output) split by the account rule. Run classify_authors.py before plot_comments.py.
4. RQ1 numbers with the full account rule: of 25,375 primary comments, 22,769 are human and 2,606 bot (1,555 of 17,406 inline comments and 1,051 of 7,969 review messages). owner_is_bot is true for 711 changes. Of 29,221 CI results, 29,077 are from bot accounts and 144 from human accounts.
5. Updated README.md, notes/exploration.md and report/report.md. The exploration note on merged and abandoned changes now uses the 711 bot-owned changes instead of the 422 service-user owners.
6. Checked the redrawn manual samples again: all 40 change labels (34 human, 6 bot) and all 40 comment labels (38 human, 2 bot) agree with the full account rule. Recorded in notes/classification.md.
7. Added tests/test_plot_comments.py (4 tests). All 53 unit tests pass.
8. Re-rendered report/report.pdf (6 pages).
9. Nothing was committed or pushed.

### Splitting the bot population

17 December 2026.

1. Logged Kelechi's message of 17 December 2026, 08:34 SAST, in ai-log/prompts.md (prompt 11).
2. The box had been restored without .cache listing and commit caches, and without pdflatex and pytest. pdflatex and pytest were installed with apt. classify_commits.py could not be rerun, so the commit fields were added to the rebuilt data/change_table.csv from the existing data/commit_table.csv with add_change_fields. The rebuilt table matches the previous one on all earlier columns.
3. Found that "figure 4" in Kelechi's message is report Figure 4, the scatter plot figures/12_rq2_diff_size_vs_comments_scatter.png, not figures/04_human_vs_bot.png. The bot changes there form two islands: a left island of small diffs and a right island of larger diffs.
4. Split the bot owners into the coding agent (Sword Nimi, 289 changes) and the release and proposal bots (OpenStack Release Bot 324, OpenStack Proposal Bot 98, together 422). Of 410 bot changes with 9 lines or fewer, 398 are release and proposal bot changes; of 301 with more than 9 lines, 277 are coding agent changes.
5. Split the 2,606 bot comments into agent bots (1,627), Zuul (621) and other CI accounts (358).
6. src/classify_authors.py now writes bot_group and the three bot comment subgroup columns. src/plot_comments.py carries them into figures/comments_per_change.csv and redraws figures/04_human_vs_bot.png by subgroup. src/analyse_rq2.py adds the subgroup rows and tests to the RQ2 tables, draws figures 10, 11 and 12 with the bot subgroups, and adds figures/13_rq2_bot_islands_by_owner.png.
7. Updated notes/classification.md, notes/exploration.md, README.md and report/report.md. Added Table 2 (bot comments by subgroup), split Table 3 by subgroup, and added figures 04 and 13 to the report. Figure numbers changed: the scatter plot is now Figure 5. Rendered report/report.tex and compiled report/report.pdf with pdflatex from the repo root (8 pages). src/render_report.py now scales tables with 6 or more columns to the text width.
8. Added tests/test_bot_subgroups.py. pytest: 63 passed.
9. Rebuilt /workspace/waterloo-opendev-scratch/sync.tgz. Nothing was committed or pushed.

### Second cleaning: Zuul comments, teim-ci LLM reviews and CI triggers

17 December 2026.

1. Logged Kelechi's message of 17 December 2026, 09:24 SAST, in ai-log/prompts.md (prompt 12). The report files were not edited or rebuilt.
2. Zuul: all 621 Zuul comments were inline comments; 592 linter messages and 29 configuration errors. All dropped as CI output.
3. teim-ci: 290 of 294 comments are LLM reviews (Severity and Confidence fields) and move to the AI review bucket; 4 are configuration errors on change 1012314 and are dropped.
4. CI triggers: human recheck comments are kept as human comments in the current data, so human CI triggers are kept the same way. Found 2,342 human trigger comments (recheck 2,106, run- 193, check experimental 41, reverify 1, vmware-recheck-patch 1) and 100 bot trigger comments (64 run- from third-party CI accounts, 36 recheck from the coding agent). None were dropped.
5. src/classify*authors.py drops the Zuul and teim-ci configuration comments and writes ai_review_comments, dropped*_ and ci*trigger*_ columns. The commit fields were restored from data/commit_table.csv because the download cache is not on the box.
6. src/plot_comments.py takes the primary count from data/change_table.csv and redraws figure 04 with human, AI review and CI trigger buckets. The before and after table has a stage for the first cleaning.
7. Primary count 25,375 to 24,750: 22,769 human, 1,981 bot (1,917 AI review, 64 CI triggers from CI accounts). Regenerated all figures and tables and inspected figures 02, 04, 10, 11, 12 and 13.
8. Updated notes/classification.md. Added tests. pytest: 70 passed.
9. Nothing was committed or pushed.

### Third cleaning: bare CI triggers and KIRO comments

17 December 2026.

1. Logged Kelechi's answers of 17 December 2026, 09:40 SAST, in ai-log/prompts.md (prompt 13). The report files were not edited or rebuilt.
2. Defined a bare CI trigger as a trigger comment whose text is on one line only. Dropped 2,246 bare human triggers and 88 bare bot triggers (64 run- commands from third-party CI accounts and 24 coding agent rechecks). Kept 96 human triggers and 12 coding agent triggers that have notes or logs on later lines.
3. Moved the 197 KIRO comments from human accounts into the AI review bucket, counted as bot comments, with the column kiro_comments_from_human_accounts. No KIRO comment is a CI trigger.
4. Primary count 22,416: 20,326 human and 2,090 AI review comments. No non-AI bot comments remain, so figure 04 now compares human comments with AI review comments.
5. Regenerated all tables and figures 01 to 13 and inspected figures 02, 04, 10, 11, 12 and 13.
6. Updated notes/classification.md. Updated tests. pytest: 73 passed.
7. Nothing was committed or pushed.

## Session step: RQ3 analysis of iterative reviews, time open and merged versus abandoned changes

17 December 2026, after 10:28 SAST.

1. Logged Kelechi's 09:59 and 10:28 SAST messages in prompts.md.
2. Answered the Sword Nimi question: 289 changes, human-only comments median 1 (Q1 1, Q3 1), mean 1.24; Spearman with lines changed 0.150, files changed 0.091, patch sets 0.351, days open 0.216.
3. Wrote src/analyse*rq3.py. It writes figures/rq3*\*.csv and figures 14, 15 and 16.
4. Inspected the three figures. Fixed y-axis tick labels on figures 14 and 16 and gave figure 14 more headroom.
5. Added tests/test_analyse_rq3.py. pytest: 80 passed.
6. Wrote notes/rq3_iterative_reviews.md.
7. Report files were not edited or rebuilt. Nothing was committed or pushed.

## 2026-12-17 18:00 to 18:01 SAST: Holm correction, figure fixes, Word report, split bot groups only

1. Logged Kelechi's 18:00 and 18:01 messages verbatim in ai-log/prompts.md.
2. Added src/stats_utils.py (Holm step-down, Tukey box plots on a log(x + 1) axis with quartiles and whiskers computed on raw counts) and src/apply_holm.py. Every test table gets p_holm (within the table), p_holm_global (across all 221 tests) and significance flags; summaries in figures/holm_summary.csv and figures/holm_changes.csv. 185 tests significant before correction, 166 after Holm within tables, 161 after Holm across all tables.
3. Removed the pooled bot group from all RQ2 tests, tables and figures. Holm is computed on the split-group tests only (human, coding agent, release and proposal bots; human comments and AI review comments).
4. Figure fixes: tight bounding boxes on all figures (no right-edge clipping), figure 02 legend names CI messages, inline linters and bare CI triggers, figure 12 and 13 trend lines are median comments per bin, figures 10, 11, 14 and 16 use the same whisker rule.
5. Report: src/build_report.py fills report/report_template.md from the CSV tables; src/render_report.py writes report.tex/report.pdf; src/render_docx.py writes report/report.docx. src/make_report.sh runs the whole chain. Baseline 22,416 primary comments throughout; 25,375 appears only in the cleaning waterfall table.
6. Inspected the Word file (converted with LibreOffice, 17 pages) and the LaTeX PDF (18 pages) page by page.
7. Added tests/test_holm_and_report.py. pytest: 94 passed.
8. Nothing committed or pushed.

## 2026-12-17 19:43 SAST: merged Figure 1 and Figure 2

1. Logged Kelechi's 19:43 SAST message verbatim in ai-log/prompts.md.
2. Confirmed in report/report.md that Figure 1 is figures/01_distribution_comments_per_change.png and Figure 2 is figures/02_ci_noise_comparison.png.
3. Added plot_distribution_and_ci_cleaning to src/plot_comments.py, a 2 x 2 figure with panels (a) and (b) from Figure 1 and (c) and (d) from Figure 2, and the cleaning stage legend below. Saved figures/01_02_distribution_and_ci_cleaning.png. The individual figures 01 and 02 are unchanged.
4. Running plot_comments.py rewrote figures/spearman_correlations.csv without the Holm columns, so src/apply_holm.py was rerun. pytest: 94 passed.
5. Inspected the merged figure. The report files were not rebuilt. Nothing committed or pushed.

## 2026-12-17 20:06 SAST: merged Figure 5 and Figure 6

1. Logged Kelechi's 20:06 SAST message verbatim in ai-log/prompts.md.
2. Confirmed in report/report.md that Figure 5 is figures/10_rq2_diff_size_by_author_type.png and Figure 6 is figures/11_rq2_comments_by_author_type.png.
3. Added fig_merged_diff_and_comments to src/analyse_rq2.py. Panels: (a) diff size for all closed changes by split group, (b) primary comments for all closed changes by split group, (c) primary comments next to human-only comments for each split group. Saved figures/05_06_rq2_diff_and_comments_merged.png. A first 2 x 2 draft repeated the primary comments panel, so (c) became one wide paired panel.
4. Figures 10 and 11 are unchanged (checksum). Reran src/apply_holm.py because analyse_rq2.py rewrites the RQ2 test tables. pytest: 94 passed.
5. Inspected the merged figure. Report files not rebuilt. Nothing committed or pushed.

## 2026-12-17 20:15 SAST: edit merged Figure 5 and 6

1. Logged Kelechi's 20:15 SAST message verbatim in ai-log/prompts.md.
2. Inspected figures/05_06_rq2_diff_and_comments_merged.png. Panel (a) y ticks were 0, 1, 2, 4, 9, 19, 99, 999, 9,999, 99,999, crowded at the bottom. In panel (c) the coding agent human-only violin had smoothed bumps in its tail, and the legend sat at the upper left.
3. Updated fig_merged_diff_and_comments in src/analyse_rq2.py: dropped the old panel (b); 1 x 2 layout with (a) diff size for all closed changes and (b) primary against human-only comments, both by split group. Panel (a) ticks are 0, 1, 10, 100, 1,000, 10,000, 100,000 with headroom. Panel (b) violins use a narrower kernel bandwidth (0.15) so the tails follow the discrete counts, with headroom above the longest tail and the legend at the upper right.
4. Reran src/apply_holm.py. pytest: 94 passed. Figures 10 and 11 unchanged. Report files not rebuilt. Nothing committed or pushed.

## 2026-12-17 20:42 SAST: create report/appendix.md

- Extracted Tables 4, 6, 7, 8, 10, 11, 13, 14, and 15 verbatim from `report/report.md` into `report/appendix.md`.
- Left all other report files untouched.

## 2026-12-18 07:40 SAST: verify and share updated ai-log files

1. Verified `ai-log/prompts.md` and `ai-log/session-log.md` on the box contain all prompts and steps through 17 December 2026 20:42 SAST.
2. Standardised heading numbering through Prompt 18 (18 December 2026 07:40 SAST).
