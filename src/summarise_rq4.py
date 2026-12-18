#!/usr/bin/env python3
"""Aggregate completed notes/rq4_coding.csv into RQ4 Table A and Table B (Human vs. AI Review).

Inputs:
  notes/rq4_coding.csv       completed manual coding sheet
  notes/rq4_selection.csv    metadata for the 8 selected changes (+ optional driver_summary)

Outputs:
  notes/rq4_tables.md        formatted Markdown for Table A and Table B
  figures/rq4_table_a.csv    case-study summary table
  figures/rq4_table_b.csv    comment class breakdown (Human vs. AI Review)
"""

import argparse
import csv
import os
import sys
from collections import Counter, defaultdict

VALID_CODES = [
    "Design/Scope",
    "Defect/EdgeCase",
    "Test/CI",
    "Style/Nit",
    "Clarification",
    "Process/Signoff",
]
CODE_RANK = {c: i for i, c in enumerate(VALID_CODES)}
CANONICAL_CODE = {c.lower(): c for c in VALID_CODES}


def pct(num, den):
    return f"{(100.0 * num / den):.1f}%" if den else "0.0%"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coding", default="notes/rq4_coding.csv")
    parser.add_argument("--selection", default="notes/rq4_selection.csv")
    parser.add_argument("--out-md", default="notes/rq4_tables.md")
    parser.add_argument("--out-dir", default="figures")
    parser.add_argument("--allow-incomplete", action="store_true")
    args = parser.parse_args()

    with open(args.selection, encoding="utf-8") as fh:
        selections = list(csv.DictReader(fh))
    with open(args.coding, encoding="utf-8") as fh:
        coding = list(csv.DictReader(fh))

    blank_rows = []
    invalid_rows = []
    coded = []
    for i, row in enumerate(coding, start=2):
        raw_code = (row.get("code") or "").strip()
        if not raw_code:
            blank_rows.append((i, row["change_id"], row["comment_idx"]))
            continue
        canon = CANONICAL_CODE.get(raw_code.lower())
        if not canon:
            invalid_rows.append((i, row["change_id"], row["comment_idx"], raw_code))
            continue
        row["code"] = canon
        coded.append(row)

    if invalid_rows:
        print("ERROR: Invalid code values found:", file=sys.stderr)
        for line_no, cid, cidx, val in invalid_rows:
            print(f"  line {line_no} (change {cid} #{cidx}): {val!r}", file=sys.stderr)
        sys.exit(1)

    if blank_rows and not args.allow_incomplete:
        print(
            f"ERROR: {len(blank_rows)} of {len(coding)} rows still have a blank `code` column.",
            file=sys.stderr,
        )
        sys.exit(1)

    by_change = defaultdict(Counter)
    by_author_type = defaultdict(Counter)
    for row in coded:
        by_change[row["change_id"]][row["code"]] += 1
        by_author_type[row["author_type"]][row["code"]] += 1

    table_a = []
    for s in selections:
        cid = s["change_id"]
        counts = by_change[cid]
        if counts:
            dom_code, dom_n = min(counts.items(), key=lambda kv: (-kv[1], CODE_RANK[kv[0]]))
            dom_str = f"{dom_code} ({dom_n}/{sum(counts.values())})"
        else:
            dom_str = "— (0 comments)"
        table_a.append({
            "change_id": cid,
            "bucket": s["bucket_label"],
            "owner_group": s["owner_group"],
            "status": s["status"],
            "lines": s["lines_changed"],
            "patch_sets": s["patch_sets"],
            "total_comments": s["primary_comments"],
            "human_comments": s["human_comments"],
            "ai_review_comments": s["ai_review_comments"],
            "dominant_code": dom_str,
            "driver_summary": (s.get("driver_summary") or "").strip(),
        })

    n_human = sum(by_author_type["human"].values())
    n_ai = sum(by_author_type["ai_review"].values())
    n_all = len(coded)

    table_b = []
    for code in VALID_CODES:
        h = by_author_type["human"][code]
        a = by_author_type["ai_review"][code]
        tot = h + a
        table_b.append({
            "code": code,
            "human_n": h,
            "human_pct": pct(h, n_human),
            "ai_review_n": a,
            "ai_review_pct": pct(a, n_ai),
            "total_n": tot,
            "total_pct": pct(tot, n_all),
        })

    os.makedirs(args.out_dir, exist_ok=True)
    ta_path = os.path.join(args.out_dir, "rq4_table_a.csv")
    with open(ta_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(table_a[0].keys()))
        w.writeheader()
        w.writerows(table_a)

    tb_path = os.path.join(args.out_dir, "rq4_table_b.csv")
    with open(tb_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(table_b[0].keys()))
        w.writeheader()
        w.writerows(table_b)

    md = [
        "# RQ4 Summary Tables (Cleaned Primary Comments: Human vs. AI Review)",
        "",
        f"Coded comments: **{len(coded)} / {len(coding)}** across 8 changes.",
        "",
        "## Table A — Case Study Summary",
        "",
        "| Change | Bucket | Owner | Status | Lines | PS | Total (H / AI) | Dominant Code | Driver Summary |",
        "| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |",
    ]
    for r in table_a:
        counts_str = f"{r['total_comments']} ({r['human_comments']} / {r['ai_review_comments']})"
        md.append(
            f"| {r['change_id']} | {r['bucket']} | `{r['owner_group']}` | {r['status']} | "
            f"{r['lines']} | {r['patch_sets']} | {counts_str} | {r['dominant_code']} | "
            f"{r['driver_summary'] or '_TBD_'} |"
        )

    md.extend([
        "",
        "## Table B — Comment Class Breakdown (Human vs. AI Review)",
        "",
        "| Category | Human (n) | Human (%) | AI Review (n) | AI Review (%) | Total (n) | Total (%) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in table_b:
        md.append(
            f"| `{r['code']}` | {r['human_n']} | {r['human_pct']} | "
            f"{r['ai_review_n']} | {r['ai_review_pct']} | "
            f"{r['total_n']} | {r['total_pct']} |"
        )
    md.append(f"| **Total** | **{n_human}** | **100.0%** | **{n_ai}** | **100.0%** | **{n_all}** | **100.0%** |")

    with open(args.out_md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    print(f"Wrote {args.out_md}")
    print(f"Wrote {ta_path}")
    print(f"Wrote {tb_path}")


if __name__ == "__main__":
    main()
