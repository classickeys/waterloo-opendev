# OpenDev Code Review Comments (November 2026)

This repository contains the data, analysis scripts, unit tests, and report for the technical exercise. It collects all **4,202** closed changes (3,554 merged, 648 abandoned) from OpenDev (`https://review.opendev.org`) in November 2026 (UTC), applies three-stage CI cleaning to isolate **22,416** primary code review comments, evaluates four hypotheses quantitatively across all changes and 11,992 patch sets, and inspects eight deterministically sampled cases (**109** coded comments).

## Repository Layout

| Path | Content |
| --- | --- |
| `src/download_comments.py` | Step 1: downloads closed OpenDev changes and comments into `data/comments_2026-11.json.gz`. |
| `src/classify_authors.py` | Step 2a: labels accounts/owners, applies 3-stage CI cleaning (54,596 → 22,416), classifies human vs. AI review comments, and writes `data/change_table.csv`. |
| `src/classify_commits.py` | Step 2b: labels all 11,992 patch sets by git author, uploader, and committer into `data/commit_table.csv`. |
| `src/analyse_results.py` | Step 3: reproduces all RQ1–RQ3 summary tables, all 221 statistical tests with within-table and global Holm-Bonferroni corrections, Figures 1–6 in `figures/`, and `report/appendix.md`. |
| `src/export_rq4.py` | Step 4a: deterministically selects the 8 RQ4 case studies and exports `notes/rq4_transcripts.md`, `notes/rq4_selection.csv`, and `notes/rq4_coding.csv`. |
| `src/summarise_rq4.py` | Step 4b: aggregates `notes/rq4_coding.csv` into `notes/rq4_tables.md`, `figures/rq4_table_a.csv`, and `figures/rq4_table_b.csv`. |
| `data/comments_2026-11.json.gz` | Compressed JSON dataset with full change metadata, inline comments, and change messages for all 4,202 closed changes. |
| `data/change_table.csv` | Per-change cleaned analysis table (4,202 rows). |
| `data/commit_table.csv` | Per-patch-set commit authorship and diff-size table (11,992 rows). |
| `data/account_labels.csv` | Human/bot label and classification rule for all 795 Gerrit accounts seen in the dataset. |
| `figures/` | Publication figures (`fig1` to `fig6`) and all reproduced CSV result tables. |
| `notes/` | Classification rules (`classification.md`), exploration notes (`exploration.md`), and full RQ4 transcripts, selection rules, and manual coding sheet (`rq4_*`). |
| `report/` | Final report (`report.pdf`, `report.docx`) and full 221-test statistical appendix (`appendix.md`). |
| `tests/` | Offline unit tests covering parsing, cleaning, author/commit labelling, and Holm-Bonferroni adjustment. |
| `ai-log/` | Copy of AI assistant prompts and session logs, per submission requirements. |

## Setup

Python 3.9+ is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Reproduction Instructions

### Fast offline reproduction (from the included compressed JSON)

All tables, figures, statistical tests, and RQ4 summaries reproduce directly from `data/comments_2026-11.json.gz`, `data/account_labels.csv`, and `data/commit_table.csv` without making network calls:

```bash
# 1. Clean comments (54,596 -> 22,416) and build data/change_table.csv
python3 src/classify_authors.py

# 2. Reproduce all RQ1-RQ3 tables, 221 statistical tests, Figures 1-6, and report/appendix.md
python3 src/analyse_results.py

# 3. Reproduce RQ4 transcripts, coding sheet, and Case Study / Comment Class tables
python3 src/export_rq4.py --no-fetch
python3 src/summarise_rq4.py

# 4. Run all unit tests
python3 -m unittest discover -s tests -v
```

### Full collection from OpenDev (live Gerrit REST API)

To re-download the raw dataset and account/commit metadata from `https://review.opendev.org` (public API, no login needed; resumable cache stored in `.cache/`):

```bash
python3 src/download_comments.py --start 2026-11-01 --end 2026-12-01 --output data/comments_2026-11.json.gz
python3 src/classify_authors.py --refresh-accounts
python3 src/classify_commits.py
python3 src/analyse_results.py
python3 src/export_rq4.py
python3 src/summarise_rq4.py
```

Useful `download_comments.py` options for quick tests:

```bash
python3 src/download_comments.py --start 2026-11-01 --end 2026-11-03   # 2-day test window
python3 src/download_comments.py --limit 50                            # cap at 50 changes
python3 src/download_comments.py --delay 0.5                           # polite rate limit
```

## Key Methodological Decisions

- **Closed window (UTC):** Merged changes are queried by `mergedafter`/`mergedbefore` in November 2026 (UTC). Because Gerrit 3.13 has no abandon-time search operator, abandoned changes are queried with `after:"2026-11-01 00:00:00 +0000"` and retained only if their final abandonment message falls in November 2026 (UTC).
- **Three-stage CI cleaning:** Starting from 54,596 raw entries, we drop 29,221 CI result messages/automated test outputs (leaving 25,375), 625 inline Zuul linter/config annotations (leaving 24,750), and 2,334 single-line bare CI triggers such as `recheck` or `run-HPE ... CI` (retaining 108 multi-line triggers with failure notes), yielding the **22,416** primary comment baseline (14,686 inline, 7,730 review messages).
- **Author and comment groups:** Bot-owned changes split into coding agent (`Sword Nimi`, n = 289) and release/proposal bots (`OpenStack Release Bot` and `OpenStack Proposal Bot`, n = 422), alongside 3,491 human-owned changes. Primary comments split into 20,326 human comments (90.7%) and 2,090 AI review comments (9.3%: Archon Spren, Sword Nimi, `teim-ci` LLM reviews, automated reviews, and 197 KIRO-tagged human comments).
- **Compressed dataset format:** `data/comments_2026-11.json.gz` is a gzip-compressed JSON object with top-level keys `metadata` and `changes` (keyed by Gerrit change number):

```python
import gzip, json
with gzip.open("data/comments_2026-11.json.gz", "rt", encoding="utf-8") as fh:
    data = json.load(fh)
print(data["metadata"]["changes"], "changes")
```
