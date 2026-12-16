# OpenDev code review comments, November 2026

This repository holds a technical exercise for the Software REBELs group at the University of Waterloo. The exercise asks for a script that downloads code review comments from OpenDev (https://review.opendev.org) for closed reports in November 2026, a visualisation of the distribution of comment counts, hypotheses for why some reports receive several comments, a check of those hypotheses on a few cases, and a short report.

OpenDev calls a report a change. This README uses the word change. Closed means merged.

## What is in the repository

| Path | Content |
| --- | --- |
| src/download_comments.py | Downloads the comments of changes merged in a date range (step 1). |
| src/plot_comments.py | Makes the figures and summary tables from the data file (step 2). |
| tests/test_download_comments.py | Unit tests for parsing, classification and counting. They make no network calls. |
| data/comments_2026-11.json.gz | One compressed JSON file with the comments of each merged change. |
| figures/ | Figures, summary statistics and one row per change. |
| notes/exploration.md | A short note on the first exploration, with candidate hypotheses. |
| requirements.txt | Python dependencies. |
| ai-log/ | Prompts and a session log of the AI assistant used, as the exercise requires. |

## Setup

Python 3.9 or newer is needed.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
~~~

## How to run

### Step 1: download the comments

~~~bash
python3 src/download_comments.py
~~~

This writes data/comments_2026-11.json.gz for changes merged in November 2026. The first full run took about 15 minutes. Later runs reuse the cache.

Options:

~~~bash
python3 src/download_comments.py --start 2026-11-01 --end 2026-12-01 --output data/comments_2026-11.json.gz
python3 src/download_comments.py --start 2026-11-01 --end 2026-11-03   # a short test on two days
python3 src/download_comments.py --limit 50                            # only the first 50 changes
python3 src/download_comments.py --delay 0.5                           # slower, more polite
python3 src/download_comments.py --refresh-listing                     # query the change list again
~~~

The start day is inclusive and the end day is exclusive. Both are days in UTC, because Gerrit stores and reads times in UTC.

The script keeps a cache in .cache/<start>_<last day>/, with the change listing and one file per change. If a run stops, run the same command again and only the missing changes are fetched. Delete the cache folder to download everything again.

### Step 2: plot the comments

~~~bash
python3 src/plot_comments.py
~~~

This reads data/comments_2026-11.json.gz and writes to figures/:

| File | Content |
| --- | --- |
| 01_distribution_comments_per_change.png | Histogram of comments per merged change, and the same on logarithmic axes. |
| 02_ccdf_comments_per_change.png | Share of changes with at least k comments, on logarithmic axes, to show the long tail. |
| 03_human_vs_bot.png | Comments by type split into human and bot or CI authors, and the per-change split. |
| 04_comments_vs_patch_sets.png | Comments against the number of patch sets. |
| 05_comments_vs_lines_changed.png | Comments against lines added plus lines removed. |
| 06_comments_vs_files_changed.png | Comments against files changed. |
| 07_comments_vs_days_open.png | Comments against days from creation to merge. |
| summary_stats.csv | Summary statistics for the comment counts and change features. |
| spearman_correlations.csv | Spearman rank correlations between comment counts and change features. |
| comments_per_change.csv | One row per change, for further analysis. |

Use --input and --out-dir to change the paths.

### Tests

~~~bash
python3 -m unittest discover -s tests -v
~~~

## How the data is collected

The script uses the public Gerrit REST API of OpenDev. No login is needed. Every response starts with the prefix )]}', which the script removes before reading the JSON.

1. The script lists merged changes with
   status:merged mergedafter:"2026-11-01 00:00:00 +0000" mergedbefore:"2026-11-30 23:59:59 +0000".
   The operators mergedafter and mergedbefore filter on the time a change was merged. The listing also asks for detailed accounts, all patch sets, the files of each patch set and the change messages (o=DETAILED_ACCOUNTS, o=ALL_REVISIONS, o=ALL_FILES, o=MESSAGES).
2. Paging. Each page asks for 500 changes (n=500). OpenDev returned at most 500 changes per page when this was checked. The script moves to the next page with S= while the last change on a page has _more_changes set to true.
3. Inline comments. For each change the script calls /changes/<number>/comments, which returns the published comments of all patch sets, grouped by file path.
4. Politeness. The script waits at least 0.2 seconds between requests, sends a User-Agent that names the script, and retries network errors, HTTP 429 and HTTP 5xx with exponential backoff.

## Decisions

- Closed means merged. Changes that were abandoned, and changes that are still open, are left out. A change counts if it was merged between 1 November 2026 00:00:00 UTC and 1 December 2026 00:00:00 UTC.
- A comment is an inline comment or a written review message. Inline comments are the comments placed on files, on the commit message (/COMMIT_MSG) or on the patch set as a whole (/PATCHSET_LEVEL). Written review messages are change messages of kind review or ci (see below).
- Comments by the change owner count. Owners often reply to reviewers inline, and these replies are part of the discussion.
- Bot and CI comments count, and changes opened by bots stay in the data. The flag author_is_bot is kept on every comment and message so that human and bot authors can be compared later.
- Only non-discussion messages are excluded: automatic event messages (kind event, for example "Uploaded patch set 2", "Change has been successfully merged" or abandonment, tagged autogenerated:gerrit:...) and empty messages (kind empty), which contain only a vote, a note such as "(2 comments)", or nothing beyond the patch set line.
- CI result messages count as written review messages. CI messages (kind ci) are reports posted by Zuul and third-party CI systems, such as "Build succeeded" or "Build failed" with links to logs. They are counted in the main metric because bot comments are included. They are also kept as a separate count, because they are automatic reports and not written opinions, and because they make up about half of the main count. The variant without CI messages is stored as comments_excluding_ci.

## Comment definitions

Each change message gets a kind:

| kind | Meaning |
| --- | --- |
| event | Automatic Gerrit event, such as a patch set upload or a merge. Not counted. |
| empty | Only a vote or a comment-count note, with no written text. Not counted. |
| review | A written message on the change. Counted. |
| ci | A CI result message. Counted in the main metric. |

Each change has these counts:

| Count | Definition |
| --- | --- |
| comments | Main metric: inline comments + review messages + CI messages. Includes bots, CI and the owner. |
| comments_human | Main metric counting only authors not flagged as bots. |
| comments_excluding_ci | Inline comments + review messages, without CI messages. |
| comments_human_excluding_ci | comments_excluding_ci counting only authors not flagged as bots. |
| inline_comments, review_messages, ci_messages | The three parts of the main metric, with human-only versions. |
| inline_comments_by_owner, review_messages_by_owner | How many of them the change owner wrote. |

## Data format

data/comments_2026-11.json.gz is a gzip-compressed JSON file with two top-level keys: metadata (source, date range, query, comment definition and totals) and changes (an object keyed by change number).

~~~python
import gzip, json
with gzip.open("data/comments_2026-11.json.gz", "rt", encoding="utf-8") as fh:
    data = json.load(fh)
for number, change in data["changes"].items():
    print(number, change["counts"]["comments"])
~~~

Fields of each change:

| Field | Meaning |
| --- | --- |
| number | Change number on OpenDev. |
| change_id | Gerrit Change-Id. |
| url | Link to the change on OpenDev. |
| project, branch, subject | Project, target branch and subject line. |
| status | MERGED. |
| owner | Account id, name and username of the owner. |
| owner_is_bot | Whether the owner account looks like a bot. |
| created, updated | Creation time and last update time (UTC). |
| submitted, closed | Merge time (UTC). The two are the same for merged changes. |
| patch_sets | Number of patch sets. |
| insertions, deletions | Lines added and removed. |
| files_changed | Number of files in the current patch set, not counting the commit message. |
| work_in_progress | Whether the change is marked work in progress. |
| gerrit_total_comment_count | The total_comment_count value reported by Gerrit (inline comments only). |
| counts | The comment counts described above. |
| inline_comments | List of inline comments, sorted by time. |
| messages | List of change messages, in Gerrit order. |

Each inline comment keeps the fields returned by Gerrit, such as id, patch_set, line, range, in_reply_to, message, updated, author, tag, unresolved and change_message_id. The script adds path, location (file, commit_message or patchset_level), author_is_bot and automated (true if the tag starts with autogenerated:).

Each change message keeps the fields returned by Gerrit, such as id, author, date, message, tag and _revision_number. The script adds author_is_bot, automated and kind.

Bot flags are a heuristic based on account names, because the Gerrit groups for CI accounts cannot be read without logging in.

## Result of the November 2026 run

The data file holds 3,554 changes merged in November 2026.

| Count | Total | Mean per change | Median | 90th percentile | Maximum |
| --- | --- | --- | --- | --- | --- |
| comments (main metric) | 48,572 | 13.67 | 8 | 25 | 895 |
| comments_human | 22,416 | 6.31 | 2 | 13 | 465 |
| comments_excluding_ci | 22,973 | 6.46 | 2 | 14 | 423 |
| inline_comments | 15,445 | 4.35 | 1 | 10 | 393 |
| review_messages | 7,528 | 2.12 | 1 | 4 | 64 |
| ci_messages | 25,599 | 7.20 | 5 | 12 | 472 |

Of the inline comments, 827 were written by accounts flagged as bots. 415 changes were opened by bot accounts.
