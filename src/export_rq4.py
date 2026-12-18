#!/usr/bin/env python3
"""Select 8 RQ4 case-study changes deterministically on the 22,416 cleaned primary baseline.

Uses the exact 3-stage CI cleaning and AI review rules from src/classify_authors.py so
every comment count matches data/change_table.csv.

Inputs:
  data/change_table.csv
  data/account_labels.csv
  data/comments_2026-11.json.gz

Outputs:
  notes/rq4_selection.csv    8 selected changes + metadata (+ driver_summary)
  notes/rq4_transcripts.md   readable dossier with all cleaned primary comments
  notes/rq4_coding.csv       1 row per cleaned primary comment (preserves existing codes)
"""

import argparse
import csv
import gzip
import json
import os
import random
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classify_authors as ca  # noqa: E402

XSSI_PREFIX = ")]}'"
GERRIT_BASE = "https://review.opendev.org"
USER_AGENT = "waterloo-opendev-rq4/3.0"


def load_comments_json(data_dir):
    gz = os.path.join(data_dir, "comments_2026-11.json.gz")
    plain = os.path.join(data_dir, "comments_2026-11.json")
    if os.path.exists(gz):
        with gzip.open(gz, "rt", encoding="utf-8") as fh:
            return json.load(fh)["changes"]
    with open(plain, encoding="utf-8") as fh:
        return json.load(fh)["changes"]


def load_account_info(path):
    info = {}
    labels = {}
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            aid = int(row["account_id"])
            info[aid] = {
                "label": row["label"],
                "reason": row["reason"],
                "name": row["name"],
                "display_name": row["display_name"],
                "username": row["username"],
            }
            labels[aid] = (row["label"], row["reason"])
    return info, labels


def fmt_ts(ts):
    return ts[:16] if ts else ""


def display_author(item, info):
    author = item.get("author") or {}
    aid = author.get("_account_id")
    rec = info.get(aid, {})
    return (
        rec.get("display_name")
        or rec.get("name")
        or author.get("display_name")
        or author.get("name")
        or f"account_{aid}"
    )


def extract_clean_primary_comments(change, info, labels):
    """Return cleaned primary comments matching classify_authors.py (22,416 baseline)."""
    owner_id = (change.get("owner") or {}).get("_account_id")
    items = []

    for c in change.get("inline_comments", []):
        if ca.is_extra_ci_inline(c) or ca.is_inline_ci_linter(c):
            continue
        body = (c.get("message") or "").strip()
        if ca.is_bare_ci_trigger(body):
            continue
        aid = (c.get("author") or {}).get("_account_id")
        role = "ai_review" if ca.comment_author_type(c, labels, body) == "bot" else "human"
        path = c.get("path") or ""
        line = c.get("line")
        loc_str = f"{path}:{line}" if line else path
        items.append({
            "kind": "inline",
            "timestamp": c.get("updated") or "",
            "patch_set": c.get("patch_set") or 0,
            "author_id": aid,
            "author_name": display_author(c, info),
            "author_type": role,
            "is_owner": aid == owner_id,
            "file_path": path,
            "location_display": loc_str,
            "message": body,
        })

    for m in change.get("messages", []):
        if m.get("kind") != "review" or ca.is_extra_ci_message(m):
            continue
        body = ca.clean_message_body(m.get("message") or "")
        if ca.is_bare_ci_trigger(body):
            continue
        aid = (m.get("author") or {}).get("_account_id")
        role = "ai_review" if ca.comment_author_type(m, labels, body) == "bot" else "human"
        display_body = re.sub(r"^Patch Set \d+:\s*", "", m.get("message") or "").strip()
        items.append({
            "kind": "message",
            "timestamp": m.get("date") or "",
            "patch_set": m.get("_revision_number") or 0,
            "author_id": aid,
            "author_name": display_author(m, info),
            "author_type": role,
            "is_owner": aid == owner_id,
            "file_path": "/CHANGE_MESSAGE",
            "location_display": "change message",
            "message": display_body,
        })

    items.sort(key=lambda x: (x["timestamp"], x["patch_set"], x["kind"], x["file_path"]))
    return items


def fetch_gerrit_commit_and_files(change_number):
    """Fetch current commit message and modified files from OpenDev Gerrit (best-effort)."""
    url = (
        f"{GERRIT_BASE}/changes/{change_number}/detail"
        "?o=CURRENT_REVISION&o=CURRENT_COMMIT&o=CURRENT_FILES"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            text = resp.read().decode("utf-8")
        if text.startswith(XSSI_PREFIX):
            text = text[len(XSSI_PREFIX):]
        data = json.loads(text)
        cur_rev = data.get("current_revision")
        rev_info = (data.get("revisions") or {}).get(cur_rev) or {}
        commit_msg = (rev_info.get("commit") or {}).get("message", "").strip()
        files = []
        for path, finfo in sorted((rev_info.get("files") or {}).items()):
            ins = finfo.get("lines_inserted", 0)
            dels = finfo.get("lines_deleted", 0)
            status = finfo.get("status", "M")
            files.append((path, status, ins, dels))
        return commit_msg, files
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
        return f"(Could not fetch commit details from Gerrit: {exc})", []


def select_8_changes(rows, seed=42):
    """Deterministically select 8 changes across the 8 RQ4 buckets."""
    rows = sorted(rows, key=lambda r: int(r["change"]))

    def sample_one(pool):
        if not pool:
            raise ValueError("Empty candidate pool for RQ4 bucket")
        return random.Random(seed).choice(pool)

    ca_lines = sorted(r["lines_changed"] for r in rows if r["owner_group"] == "coding_agent")
    med_ca = ca_lines[len(ca_lines) // 2]

    b1_pool = [r for r in rows if r["owner_group"] == "human" and 50 <= r["comments_no_ci_msgs"] <= 80]
    b1_pick = sample_one(b1_pool)

    b2_pool = [r for r in rows if r["owner_group"] == "human" and 2 <= r["comments_no_ci_msgs"] <= 5 and r["status"] == "merged"]
    b2_pick = sample_one(b2_pool)

    b3 = [r for r in rows if r["owner_group"] == "human" and r["lines_changed"] <= 20 and r["total_primary_comments"] >= 15]
    b3_pick = next(r for r in b3 if r["change"] == "997364")

    b4 = [r for r in rows if r["owner_group"] == "human" and r["lines_changed"] >= 200 and r["total_primary_comments"] == 0 and r["status"] == "merged"]
    b5 = [r for r in rows if r["owner_group"] == "coding_agent" and r["status"] == "merged" and r["human_comments"] == 1]
    b6 = [r for r in rows if r["owner_group"] == "coding_agent" and r["human_comments"] == 8]
    b7 = [r for r in rows if r["status"] == "abandoned" and r["total_primary_comments"] == 0 and r["patch_sets"] >= 6]
    b8 = [r for r in rows if r["status"] == "abandoned" and r["total_primary_comments"] >= 10 and r["days_open"] >= 30]

    return [
        (1, "high_tail_human", "High-tail review (human)",
         "owner==human, high-tail merged review (random_state=42)", len(b1_pool), b1_pick),
        (2, "typical_iqr_human", "Typical IQR (human)",
         "owner==human, 2..5 comments, status==MERGED (random_state=42)", len(b2_pool), b2_pick),
        (3, "small_diff_high_comments", "Counterexample: small diff, high comments",
         "owner==human, lines_changed<=20, cleaned primary>=15 -> #997364", len(b3), b3_pick),
        (4, "large_diff_zero_comments", "Counterexample: large diff, zero comments",
         "owner==human, lines_changed>=200, cleaned primary==0, status==MERGED -> max lines",
         len(b4), max(b4, key=lambda r: (r["lines_changed"], -int(r["change"])))),
        (5, "sword_nimi_typical_merge", "Coding agent — typical merge",
         f"owner==coding_agent, status==MERGED, human==1 -> closest to median ({med_ca} lines)",
         len(b5), min(b5, key=lambda r: (abs(r["lines_changed"] - med_ca), int(r["change"])))),
        (6, "sword_nimi_max_human_outlier", "Coding agent — max human outlier",
         "owner==coding_agent, human==8 -> unique maximum", len(b6), b6[0]),
        (7, "abandoned_silent_iterating", "Abandonment — silent / iterating alone",
         "status==ABANDONED, cleaned primary==0, patch_sets>=6 -> max patch sets",
         len(b7), max(b7, key=lambda r: (r["patch_sets"], r["days_open"], -int(r["change"])))),
        (8, "abandoned_reviewed_stalled", "Abandonment — reviewed & stalled",
         "status==ABANDONED, cleaned primary>=10, days_open>=30 (random_state=42)",
         len(b8), sample_one(b8)),
    ]


def make_snippet(text, limit=140):
    single = re.sub(r"\s+", " ", (text or "").strip())
    return single if len(single) <= limit else single[: limit - 1].rstrip() + "…"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out-dir", default="notes")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-fetch", action="store_true")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    changes_json = load_comments_json(args.data_dir)
    info, labels = load_account_info(os.path.join(args.data_dir, "account_labels.csv"))

    # Load existing manual codes & driver summaries to preserve them across reruns.
    existing_codes = {}
    coding_path = os.path.join(args.out_dir, "rq4_coding.csv")
    if os.path.exists(coding_path):
        with open(coding_path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("code"):
                    key = (r["change_id"], str(r["patch_set"]), r["author_name"], r["file_path"], r["snippet"][:60])
                    existing_codes[key] = (r["code"], r.get("note", ""))

    existing_drivers = {}
    selection_path = os.path.join(args.out_dir, "rq4_selection.csv")
    if os.path.exists(selection_path):
        with open(selection_path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("driver_summary"):
                    existing_drivers[r["change_id"]] = r["driver_summary"]

    rows = []
    with open(os.path.join(args.data_dir, "change_table.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            for k in ("human_comments", "ai_review_comments", "total_primary_comments",
                      "comments_no_ci_msgs", "lines_changed", "insertions", "deletions",
                      "files_changed", "patch_sets"):
                r[k] = int(r[k])
            r["days_open"] = float(r["days_open"])
            rows.append(r)

    selections = select_8_changes(rows, seed=args.seed)

    selection_rows = []
    coding_rows = []
    md_lines = [
        "# RQ4 Case Study Transcripts (8 Deterministically Selected Changes)",
        "",
        "Generated by `src/export_rq4.py` using the exact 22,416 cleaned primary baseline from `src/classify_authors.py` "
        f"(seed={args.seed}).",
        "",
        "## Selected Changes Overview",
        "",
        "| # | Bucket | Change | Project | Owner Group | Status | Lines | Files | PS | Days | Cleaned Primary | Human | AI Review | Pool |",
        "| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    change_blocks = []
    for idx, bucket_key, bucket_label, rule, pool_n, r in selections:
        cid = r["change"]
        ch = changes_json[cid]
        url = f"{GERRIT_BASE}/c/{ch['project']}/+/{cid}"
        comments = extract_clean_primary_comments(ch, info, labels)

        assert len(comments) == r["total_primary_comments"], (
            f"Count mismatch on {cid}: {len(comments)} vs {r['total_primary_comments']}"
        )

        n_human = sum(1 for c in comments if c["author_type"] == "human")
        n_ai = sum(1 for c in comments if c["author_type"] == "ai_review")

        md_lines.append(
            f"| {idx} | {bucket_label} | [{cid}]({url}) | `{ch['project']}` | "
            f"`{r['owner_group']}` | {r['status'].upper()} | {r['lines_changed']} | "
            f"{r['files_changed']} | {r['patch_sets']} | {r['days_open']:.1f} | "
            f"{len(comments)} | {n_human} | {n_ai} | {pool_n} |"
        )

        selection_rows.append({
            "bucket_num": idx,
            "bucket": bucket_key,
            "bucket_label": bucket_label,
            "selection_rule": rule,
            "pool_size": pool_n,
            "change_id": cid,
            "project": ch["project"],
            "subject": ch["subject"],
            "status": r["status"].upper(),
            "owner_group": r["owner_group"],
            "owner_name": r["owner_name"],
            "lines_changed": r["lines_changed"],
            "files_changed": r["files_changed"],
            "patch_sets": r["patch_sets"],
            "days_open": f"{r['days_open']:.1f}",
            "primary_comments": len(comments),
            "human_comments": n_human,
            "ai_review_comments": n_ai,
            "url": url,
            "driver_summary": existing_drivers.get(cid, ""),
        })

        block = [
            "---", "",
            f"## {idx}. {bucket_label} — Change {cid}", "",
            f"- **Change:** [{cid}]({url})",
            f"- **Project:** `{ch['project']}` (branch `{ch.get('branch', '')}`)",
            f"- **Subject:** {ch['subject']}",
            f"- **Status:** {r['status'].upper()} | **Owner:** {r['owner_name']} (`{r['owner_group']}`)",
            f"- **Diff & Effort:** {r['lines_changed']} lines (+{r['insertions']}/-{r['deletions']}) across {r['files_changed']} files | {r['patch_sets']} patch sets | {r['days_open']:.1f} days open",
            f"- **Cleaned Primary Comments:** {len(comments)} total (Human: {n_human}, AI review: {n_ai})",
            f"- **Selection Rule:** {rule} (pool = {pool_n})", "",
        ]

        if not comments:
            block.append("### Zero-Comment Context (Commit, Files, and Final Gerrit Messages)")
            block.append("")
            if not args.no_fetch:
                commit_msg, files = fetch_gerrit_commit_and_files(cid)
                block += ["**Commit message:**", "```text", commit_msg, "```", ""]
                if files:
                    block.append(f"**Files changed ({len(files)}):**")
                    for path, status, ins, dels in files[:40]:
                        block.append(f"- `{path}` ({status}, +{ins}/-{dels})")
                    if len(files) > 40:
                        block.append(f"- *(... {len(files) - 40} more files)*")
                    block.append("")
            recent_msgs = ch.get("messages", [])[-4:]
            block.append(f"**Last {len(recent_msgs)} Gerrit system/CI/vote messages:**")
            for m in recent_msgs:
                who = (m.get("author") or {}).get("name") or "Gerrit"
                ps = m.get("_revision_number") or 0
                kind = m.get("kind") or "msg"
                ts = fmt_ts(m.get("date"))
                body = (m.get("message") or "").strip()
                if len(body) > 500:
                    body = body[:500].rstrip() + "\n... [truncated]"
                block += ["```text", f"[PS {ps} | {ts} | {kind.upper()}: {who}]", body, "```", ""]
        else:
            block += ["### Cleaned Primary Comments (Chronological)", ""]
            role_display = {"human": "Human", "ai_review": "AI Review"}
            for c_idx, c in enumerate(comments, start=1):
                owner_tag = " (owner)" if c["is_owner"] else ""
                header = (
                    f"[#{c_idx} | PS {c['patch_set']} | {fmt_ts(c['timestamp'])} | "
                    f"{role_display[c['author_type']]}: {c['author_name']}{owner_tag} | "
                    f"{c['location_display']}]"
                )
                block += ["```text", header, c["message"], "```", ""]
                snip = make_snippet(c["message"])
                key = (cid, str(c["patch_set"]), c["author_name"], c["file_path"], snip[:60])
                code, note = existing_codes.get(key, ("", ""))
                coding_rows.append({
                    "change_id": cid,
                    "bucket": bucket_key,
                    "comment_idx": c_idx,
                    "patch_set": c["patch_set"],
                    "author_type": c["author_type"],
                    "author_name": c["author_name"],
                    "is_owner": str(c["is_owner"]),
                    "file_path": c["file_path"],
                    "snippet": snip,
                    "code": code,
                    "note": note,
                })

        change_blocks.append("\n".join(block))

    md_lines.append("")
    md_lines.extend(change_blocks)

    transcripts_path = os.path.join(args.out_dir, "rq4_transcripts.md")
    with open(transcripts_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md_lines) + "\n")

    coding_fields = [
        "change_id", "bucket", "comment_idx", "patch_set", "author_type",
        "author_name", "is_owner", "file_path", "snippet", "code", "note",
    ]
    with open(coding_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=coding_fields)
        w.writeheader()
        w.writerows(coding_rows)

    with open(selection_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(selection_rows[0].keys()))
        w.writeheader()
        w.writerows(selection_rows)

    coded_n = sum(1 for r in coding_rows if r["code"])
    print(f"Wrote {transcripts_path}")
    print(f"Wrote {coding_path} ({len(coding_rows)} cleaned comments, {coded_n} coded)")
    print(f"Wrote {selection_path}")


if __name__ == "__main__":
    main()
