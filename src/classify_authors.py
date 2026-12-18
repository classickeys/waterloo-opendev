#!/usr/bin/env python3
"""Label OpenDev changes and comments as human or bot, apply 3-stage CI cleaning,
and build the per-change analysis table.

Input: data/comments_2026-11.json.gz and account details (.cache/accounts/ or
existing data/account_labels.csv when running offline).
Output:
  data/account_labels.csv   one row per account seen, with its label and reason
  data/change_table.csv     one row per closed change (22,416 cleaned primary comments)
  data/manual_sample_*.csv  seeded random samples for the manual check

Account rule (first match wins; otherwise human):
  1. service_user     account has the Gerrit SERVICE_USER tag
  2. agent_label      name, display name or username contains the word "agent"
  3. name_heuristic   name or username looks like a CI system or bot
  4. ci_display       display name contains "CI" as a word
  5. ci_only_account  known accounts that only post CI results through Jenkins

Three-stage CI cleaning (54,596 -> 25,375 -> 24,750 -> 22,416 primary comments):
  1. CI result messages (29,221): CI change messages (29,190) + automated
     patch-set-level test output (31).
  2. Inline CI comments (625): Zuul inline linter/config annotations (621) +
     non-LLM teim-ci Zuul config errors (4).
  3. Bare CI triggers (2,334): single-line CI retest commands (recheck, reverify,
     check experimental, run-* CI, *-recheck-*); multi-line triggers carrying
     extra notes or logs (108) are retained as review discussion.

Primary comments (22,416) split into:
  - AI review comments (2,090): bot-account reviews (Archon Spren, Sword Nimi,
    teim-ci LLM reviews), "Automated review (...)" comments via human accounts,
    and KIRO-tagged AI-assisted comments (197).
  - Human comments (20,326): all remaining primary comments.
"""

import argparse
import collections
import csv
import gzip
import json
import logging
import os
import random
import re
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import download_comments as dc  # noqa: E402

log = logging.getLogger("classify_authors")

BOT_REASONS = ("service_user", "agent_label", "name_heuristic", "ci_display",
               "ci_only_account")
AGENT_RE = re.compile(r"\bagents?\b", re.IGNORECASE)
CI_WORD_RE = re.compile(r"\bCI\b", re.IGNORECASE)

# Accounts with a person's name and no CI in the display name whose messages
# are all CI results posted through the Jenkins Gerrit trigger.
CI_ONLY_ACCOUNT_IDS = {
    36439: "Vivek Pandey",
    38702: "Ranjith",
    34588: "DataCore Software",
}

ZUUL_ACCOUNT_ID = 22348
TEIM_CI_ACCOUNT_ID = 28006
CODING_AGENT_ACCOUNT_ID = 38816

# Stage 1: CI results that older downloads left as review/patchset comments.
EXTRA_CI_MESSAGE_RE = re.compile(
    r"build (succeeded|successful|failed|started|aborted)|test results for charm",
    re.IGNORECASE)
EXTRA_CI_INLINE_RE = re.compile(
    r"test results for charm|func test results:|destroying model|func-target: OK",
    re.IGNORECASE)

# Stage 3: Single-line CI retrigger commands.
BARE_CI_TRIGGER_RE = re.compile(
    r"^(?:(?:[\w.-]+-)?recheck(?:-[\w.-]+)?|reverify|check\s+experimental|run-\S+)\b",
    re.IGNORECASE)

# AI-generated review comments posted through human accounts.
AUTOMATED_REVIEW_RE = re.compile(r"automated review \(", re.IGNORECASE)
KIRO_REVIEW_RE = re.compile(r"kiro", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------

def fetch_account_details(account_ids, cache_dir, delay=0.1, session=None):
    """Return {account_id: detail} using the cache, fetching what is missing."""
    import requests
    os.makedirs(cache_dir, exist_ok=True)
    session = session or requests.Session()
    session.headers["User-Agent"] = dc.USER_AGENT
    out = {}
    for aid in sorted(account_ids):
        path = os.path.join(cache_dir, f"{aid}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                out[aid] = json.load(fh)
            continue
        url = f"{dc.BASE_URL}/accounts/{aid}/detail"
        for attempt in range(5):
            try:
                resp = session.get(url, timeout=60)
                resp.raise_for_status()
                text = resp.text
                if text.startswith(dc.XSSI_PREFIX):
                    text = text[len(dc.XSSI_PREFIX):]
                detail = json.loads(text)
                break
            except (requests.RequestException, ValueError) as exc:
                log.warning("account %s: %s (attempt %d)", aid, exc, attempt + 1)
                time.sleep(2 ** attempt)
        else:
            log.error("account %s: giving up", aid)
            detail = {}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(detail, fh)
        out[aid] = detail
        time.sleep(delay)
    return out


def load_cached_account_labels(path):
    """Load existing account_labels.csv for offline reproducibility."""
    details = {}
    labels = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            aid = int(r["account_id"])
            labels[aid] = (r["label"], r["reason"])
            details[aid] = {
                "_account_id": aid,
                "name": r["name"],
                "display_name": r["display_name"],
                "username": r["username"],
                "tags": ["SERVICE_USER"] if r.get("service_user") == "True" else [],
            }
    return details, labels


def classify_account(account, detail=None):
    """Return (label, reason) for an account. See module docstring."""
    if not account or account.get("_account_id") is None:
        return "unknown", "no_account"
    detail = detail or {}
    aid = account.get("_account_id")
    if "SERVICE_USER" in (detail.get("tags") or []):
        return "bot", "service_user"
    fields = [account.get("name"), account.get("username"),
              account.get("display_name"), detail.get("name"),
              detail.get("username"), detail.get("display_name")]
    if any(AGENT_RE.search(f or "") for f in fields):
        return "bot", "agent_label"
    if dc.is_bot_account(account) or dc.is_bot_account(detail):
        return "bot", "name_heuristic"
    if CI_WORD_RE.search(detail.get("display_name") or ""):
        return "bot", "ci_display"
    if aid in CI_ONLY_ACCOUNT_IDS:
        return "bot", "ci_only_account"
    return "human", "no_bot_signal"


def owner_group_for(label, reason):
    if label == "human":
        return "human"
    if reason == "agent_label":
        return "coding_agent"
    return "release_proposal"


# ---------------------------------------------------------------------------
# Comment cleaning & classification
# ---------------------------------------------------------------------------

def clean_message_body(text):
    """Strip Gerrit Patch Set / vote / comment-count header lines from review messages."""
    body = re.sub(r"^Patch Set \d+:\s*", "", text or "")
    body = re.sub(r"^\(\d+ comments?\)\s*", "", body)
    body = re.sub(r"^(Code-Review|Verified|Workflow)[+-]\d+\s*", "", body,
                  flags=re.MULTILINE)
    return body.strip()


def is_extra_ci_message(msg):
    return msg.get("kind") == "review" and bool(
        EXTRA_CI_MESSAGE_RE.search(msg.get("message") or ""))


def is_extra_ci_inline(comment):
    """Stage 1: Automated CI test output posted as a patch set level comment."""
    if comment.get("ci_result"):
        return True
    return comment.get("location") == "patchset_level" and bool(
        EXTRA_CI_INLINE_RE.search(comment.get("message") or ""))


def is_inline_ci_linter(comment):
    """Stage 2: Zuul inline linter/config warnings and non-LLM teim-ci config errors."""
    aid = (comment.get("author") or {}).get("_account_id")
    if aid == ZUUL_ACCOUNT_ID:
        return True
    if aid == TEIM_CI_ACCOUNT_ID:
        text = (comment.get("message") or "").strip()
        if "**Severity**:" not in text and "**Confidence**:" not in text:
            return True
    return False


def is_bare_ci_trigger(body):
    """Stage 3: Single-line CI retrigger command (e.g. 'recheck', 'run-HPE ... CI')."""
    lines = [ln.strip() for ln in (body or "").splitlines() if ln.strip()]
    return len(lines) == 1 and bool(BARE_CI_TRIGGER_RE.match(lines[0]))


def is_multiline_ci_trigger(body):
    """Multi-line trigger carrying extra notes or logs (retained as review discussion)."""
    lines = [ln.strip() for ln in (body or "").splitlines() if ln.strip()]
    return len(lines) > 1 and bool(BARE_CI_TRIGGER_RE.match(lines[0]))


def is_automated_review(item):
    return bool(AUTOMATED_REVIEW_RE.search(item.get("message") or ""))


def is_kiro_comment(body):
    return bool(KIRO_REVIEW_RE.search(body or ""))


def comment_author_type(item, labels, body=None):
    """Return 'human' or 'bot' (AI review) for a cleaned primary comment."""
    aid = (item.get("author") or {}).get("_account_id")
    label = labels.get(aid, ("unknown", ""))[0]
    text = body if body is not None else (item.get("message") or "")
    if label == "bot" or is_automated_review(item) or is_kiro_comment(text):
        return "bot"
    return "human"


def parse_timestamp(ts):
    return datetime.fromisoformat(ts.split(".")[0])


def collect_account_ids(changes):
    ids = set()
    for r in changes.values():
        if r.get("owner"):
            ids.add(r["owner"].get("_account_id"))
        for c in r["inline_comments"]:
            if c.get("author"):
                ids.add(c["author"].get("_account_id"))
        for m in r["messages"]:
            if m.get("author"):
                ids.add(m["author"].get("_account_id"))
    ids.discard(None)
    return ids


def build_labels(changes, details):
    """{account_id: (label, reason)} for every account seen."""
    accounts = {}
    for r in changes.values():
        for a in ([r.get("owner")]
                  + [c.get("author") for c in r["inline_comments"]]
                  + [m.get("author") for m in r["messages"]]):
            if a and a.get("_account_id") is not None:
                accounts.setdefault(a["_account_id"], a)
    labels = {}
    for aid, a in accounts.items():
        labels[aid] = classify_account(a, details.get(aid))
    return accounts, labels


def change_row(number, r, labels):
    owner = r.get("owner") or {}
    owner_label, owner_reason = labels.get(owner.get("_account_id"),
                                           ("unknown", "no_account"))
    ogroup = owner_group_for(owner_label, owner_reason)

    human = ai_review = 0
    ai_bot = ai_teim = ai_kiro = 0
    human_inline = ai_inline = human_review = ai_review_msg = 0
    automated_review = 0
    ci_msgs = ci_inline = inline_linters = 0
    bare_trig_h = bare_trig_b = multi_trig = 0

    for c in r["inline_comments"]:
        if is_extra_ci_inline(c):
            ci_inline += 1
            continue
        if is_inline_ci_linter(c):
            inline_linters += 1
            continue
        body = (c.get("message") or "").strip()
        aid = (c.get("author") or {}).get("_account_id")
        acct_is_bot = labels.get(aid, ("human", ""))[0] == "bot"
        if is_bare_ci_trigger(body):
            if acct_is_bot:
                bare_trig_b += 1
            else:
                bare_trig_h += 1
            continue
        if is_multiline_ci_trigger(body):
            multi_trig += 1
        t = comment_author_type(c, labels, body)
        automated_review += int(is_automated_review(c))
        if t == "bot":
            ai_review += 1
            ai_inline += 1
            if acct_is_bot or is_automated_review(c):
                ai_bot += 1
                if aid == TEIM_CI_ACCOUNT_ID:
                    ai_teim += 1
            else:
                ai_kiro += 1
        else:
            human += 1
            human_inline += 1

    for m in r["messages"]:
        if m["kind"] == "ci":
            ci_msgs += 1
            continue
        if m["kind"] != "review":
            continue
        if is_extra_ci_message(m):
            ci_msgs += 1
            continue
        body = clean_message_body(m.get("message") or "")
        aid = (m.get("author") or {}).get("_account_id")
        acct_is_bot = labels.get(aid, ("human", ""))[0] == "bot"
        if is_bare_ci_trigger(body):
            if acct_is_bot:
                bare_trig_b += 1
            else:
                bare_trig_h += 1
            continue
        if is_multiline_ci_trigger(body):
            multi_trig += 1
        t = comment_author_type(m, labels, body)
        automated_review += int(is_automated_review(m))
        if t == "bot":
            ai_review += 1
            ai_review_msg += 1
            if acct_is_bot or is_automated_review(m):
                ai_bot += 1
                if aid == TEIM_CI_ACCOUNT_ID:
                    ai_teim += 1
            else:
                ai_kiro += 1
        else:
            human += 1
            human_review += 1

    ins = r.get("insertions") or 0
    dele = r.get("deletions") or 0
    total_primary = human + ai_review
    bare_triggers = bare_trig_h + bare_trig_b
    no_linters = total_primary + bare_triggers
    no_ci_msgs = no_linters + inline_linters
    with_ci = no_ci_msgs + ci_msgs + ci_inline

    days_open = 0.0
    if r.get("created") and r.get("closed"):
        days_open = (parse_timestamp(r["closed"]) - parse_timestamp(r["created"])).total_seconds() / 86400.0

    return {
        "change": int(number),
        "project": r.get("project"),
        "status": r["status"].lower(),
        "owner_account_id": owner.get("_account_id"),
        "owner_name": owner.get("name"),
        "author_type": owner_label,
        "author_reason": owner_reason,
        "owner_group": ogroup,
        "days_open": round(days_open, 6),
        "human_comments": human,
        "ai_review_comments": ai_review,
        "bot_comments": ai_review,
        "ai_bot_comments": ai_bot,
        "ai_teim_comments": ai_teim,
        "ai_kiro_comments": ai_kiro,
        "total_primary_comments": total_primary,
        "comments_no_linters": no_linters,
        "comments_no_ci_msgs": no_ci_msgs,
        "comments_with_ci": with_ci,
        "stored_primary_comments": r["counts"]["comments"],
        "human_inline_comments": human_inline,
        "ai_inline_comments": ai_inline,
        "human_review_messages": human_review,
        "ai_review_messages": ai_review_msg,
        "automated_review_comments": automated_review,
        "ci_comments": ci_msgs + ci_inline,
        "ci_messages": ci_msgs,
        "ci_inline_comments": ci_inline,
        "inline_ci_linters": inline_linters,
        "bare_ci_triggers": bare_triggers,
        "bare_ci_triggers_human": bare_trig_h,
        "bare_ci_triggers_bot": bare_trig_b,
        "multiline_ci_triggers": multi_trig,
        "insertions": ins,
        "deletions": dele,
        "lines_changed": ins + dele,
        "files_changed": r.get("files_changed"),
        "patch_sets": r.get("patch_sets"),
    }


def merge_commit_fields_if_present(change_rows, commit_table_path):
    """Attach commit-level summary fields from existing data/commit_table.csv if present."""
    if not os.path.exists(commit_table_path):
        return change_rows
    by_change = collections.defaultdict(list)
    with open(commit_table_path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            by_change[int(r["change"])].append(r)
    for cr in change_rows:
        rs = by_change.get(int(cr["change"]), [])
        rs.sort(key=lambda x: int(x["patch_set"]))
        h = sum(1 for r in rs if r["commit_type"] == "human")
        b = sum(1 for r in rs if r["commit_type"] == "bot")
        hu = sum(1 for r in rs if r["uploader_type"] == "human")
        bu = sum(1 for r in rs if r["uploader_type"] == "bot")
        ab = sum(1 for r in rs if r["commit_author_type"] == "bot")
        cur = [r for r in rs if r["is_current"] == "True"]
        cr["patch_sets_human"] = h
        cr["patch_sets_bot"] = b
        cr["mixed_commits"] = h > 0 and b > 0
        cr["patch_sets_human_uploader"] = hu
        cr["patch_sets_bot_uploader"] = bu
        cr["mixed_commits_uploader"] = hu > 0 and bu > 0
        cr["commit_author_bot_patch_sets"] = ab
        cr["commit_author_type"] = "bot" if ab > 0 else "human"
        cr["first_patch_set_type"] = rs[0]["commit_type"] if rs else ""
        cr["last_patch_set_type"] = (cur[0] if cur else rs[-1])["commit_type"] if rs else ""
        cr["any_bot_commit"] = b > 0
        cr["ai_trailer_patch_sets"] = sum(1 for r in rs if r["ai_trailer"] == "True")
        cr["uploaders_other_than_owner"] = sum(1 for r in rs if r["uploader_differs_from_owner"] == "True")
    return change_rows


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--input", default="data/comments_2026-11.json.gz")
    p.add_argument("--accounts-cache", default=".cache/accounts")
    p.add_argument("--outdir", default="data")
    p.add_argument("--refresh-accounts", action="store_true",
                   help="Fetch account details from Gerrit even if account_labels.csv exists")
    p.add_argument("--sample-size", type=int, default=40)
    p.add_argument("--seed", type=int, default=20261116)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    opener = gzip.open if args.input.endswith(".gz") else open
    with opener(args.input, "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    changes = data["changes"]
    ids = collect_account_ids(changes)

    labels_csv = os.path.join(args.outdir, "account_labels.csv")
    if not args.refresh_accounts and not os.path.isdir(args.accounts_cache) and os.path.exists(labels_csv):
        log.info("Using existing %s (offline mode)", labels_csv)
        details, cached_labels = load_cached_account_labels(labels_csv)
        accounts, labels = build_labels(changes, details)
        # Ensure cached labels win if any account lacks detail fields offline.
        for aid, lbl in cached_labels.items():
            labels[aid] = lbl
    else:
        details = fetch_account_details(ids, args.accounts_cache)
        accounts, labels = build_labels(changes, details)

    rows = [change_row(n, r, labels) for n, r in changes.items()]
    rows.sort(key=lambda x: x["change"])
    rows = merge_commit_fields_if_present(rows, os.path.join(args.outdir, "commit_table.csv"))
    os.makedirs(args.outdir, exist_ok=True)
    write_csv(os.path.join(args.outdir, "change_table.csv"), rows)

    # Account table with activity counts.
    act = {aid: {"owned_changes": 0, "inline_comments": 0,
                 "review_messages": 0, "ci_messages": 0} for aid in accounts}
    for r in changes.values():
        o = (r.get("owner") or {}).get("_account_id")
        if o in act:
            act[o]["owned_changes"] += 1
        for c in r["inline_comments"]:
            a = (c.get("author") or {}).get("_account_id")
            if a in act:
                act[a]["inline_comments"] += 1
        for m in r["messages"]:
            a = (m.get("author") or {}).get("_account_id")
            if a in act and m["kind"] in ("review", "ci"):
                act[a][m["kind"] + "_messages"] += 1
    acc_rows = []
    for aid in sorted(accounts):
        d = details.get(aid) or {}
        a = accounts[aid]
        acc_rows.append({
            "account_id": aid,
            "name": a.get("name") or d.get("name"),
            "display_name": d.get("display_name"),
            "username": a.get("username") or d.get("username"),
            "service_user": "SERVICE_USER" in (d.get("tags") or []),
            "label": labels[aid][0],
            "reason": labels[aid][1],
            **act[aid],
        })
    write_csv(labels_csv, acc_rows)

    # Seeded samples for the manual check.
    rng = random.Random(args.seed)
    owner_sample = rng.sample(rows, min(args.sample_size, len(rows)))
    write_csv(os.path.join(args.outdir, "manual_sample_changes.csv"),
              [{"change": x["change"], "project": x["project"],
                "status": x["status"], "owner_account_id": x["owner_account_id"],
                "owner_name": x["owner_name"], "author_type": x["author_type"],
                "author_reason": x["author_reason"], "manual_label": "",
                "note": ""} for x in owner_sample])
    prim = []
    for n, r in changes.items():
        for c in r["inline_comments"]:
            if not is_extra_ci_inline(c) and not is_inline_ci_linter(c):
                body = (c.get("message") or "").strip()
                if not is_bare_ci_trigger(body):
                    prim.append((n, "inline", c, body))
        for m in r["messages"]:
            if m["kind"] == "review" and not is_extra_ci_message(m):
                body = clean_message_body(m.get("message") or "")
                if not is_bare_ci_trigger(body):
                    prim.append((n, "review", m, body))
    cs = rng.sample(prim, min(args.sample_size, len(prim)))
    write_csv(os.path.join(args.outdir, "manual_sample_comments.csv"),
              [{"change": n, "kind": k,
                "author_account_id": (c.get("author") or {}).get("_account_id"),
                "author_name": (c.get("author") or {}).get("name"),
                "author_type": comment_author_type(c, labels, body),
                "text": body[:160].replace("\n", " | "),
                "manual_label": "", "note": ""} for n, k, c, body in cs])

    for key in ("comments_with_ci", "comments_no_ci_msgs", "comments_no_linters",
                "total_primary_comments", "human_comments", "ai_review_comments",
                "ai_bot_comments", "ai_teim_comments", "ai_kiro_comments",
                "ci_comments", "inline_ci_linters", "bare_ci_triggers",
                "bare_ci_triggers_human", "bare_ci_triggers_bot", "multiline_ci_triggers"):
        log.info("%s: %d", key, sum(x[key] for x in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
