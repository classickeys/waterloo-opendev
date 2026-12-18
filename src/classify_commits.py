#!/usr/bin/env python3
"""Label each commit (patch set) of the closed changes as human or bot.

A commit here is one patch set (revision) of a Gerrit change. For every patch
set of the 4,202 closed changes the script records:
  * the uploader, the Gerrit account that pushed the patch set (ALL_REVISIONS);
  * the git author and the git committer of the commit (/changes/{n}/detail
    with o=ALL_COMMITS, cached in .cache/commits/).
Each of the three is labelled human or bot with the same account rule used for
change owners and comment authors (classify_authors.classify_account). Git
identities have no account id, so they are linked to an account by email, then
by name. A git identity that matches no account is labelled by its name with
the same name rules. The commit label follows the git author, as Kelechi decided. The uploader
and committer labels are recorded next to it. Differences
between uploader, author and committer are recorded.

Outputs:
  data/commit_table.csv   one row per patch set
  data/change_table.csv   adds per-change patch set fields (see below)

Per-change fields added to data/change_table.csv:
  patch_sets_human, patch_sets_bot       patch sets by commit label (git author)
  mixed_commits                         true if a change has both
  commit_author_bot_patch_sets          patch sets whose git author is a bot
  commit_author_type                    human or bot, from the git author
  first_patch_set_type, last_patch_set_type
  any_bot_commit                        true if any patch set is a bot commit
  ai_trailer_patch_sets                 patch sets whose commit message has an
                                        AI trailer (recorded, not used as label)
"""

import argparse
import collections
import csv
import glob
import gzip
import json
import logging
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classify_authors as ca  # noqa: E402
import download_comments as dc  # noqa: E402

log = logging.getLogger("classify_commits")

GERRIT_SERVER_NAME = "Gerrit Code Review"
AI_TRAILER_RE = re.compile(r"^(Generated-by|Assisted-by|Co-Authored-By|Co-Developed-by):"
                           r".*(claude|anthropic|kiro|gpt|openai|codex|copilot|gemini|"
                           r"deepseek|glm|opencode|qwen|cursor|ai\b|llm|euria)",
                           re.IGNORECASE | re.MULTILINE)


def load_commits(cache_dir):
    out = {}
    for p in glob.glob(os.path.join(cache_dir, "*.json")):
        with open(p, encoding="utf-8") as fh:
            j = json.load(fh)
        out[int(j["number"])] = j["revisions"]
    return out


def fetch_missing_commits(numbers, cache_dir, delay=0.15):
    """Fetch commit info for changes not yet cached."""
    import time
    import requests
    os.makedirs(cache_dir, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = dc.USER_AGENT
    for n in numbers:
        p = os.path.join(cache_dir, f"{n}.json")
        if os.path.exists(p):
            continue
        r = s.get(f"{dc.BASE_URL}/changes/{n}/detail",
                  params=[("o", "ALL_REVISIONS"), ("o", "ALL_COMMITS")], timeout=60)
        r.raise_for_status()
        t = r.text
        if t.startswith(dc.XSSI_PREFIX):
            t = t[len(dc.XSSI_PREFIX):]
        j = json.loads(t)
        out = {"number": n, "revisions": {
            k: {"number": v.get("_number"), "kind": v.get("kind"),
                "uploader": v.get("uploader"), "real_uploader": v.get("real_uploader"),
                "commit": v.get("commit")}
            for k, v in (j.get("revisions") or {}).items()}}
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(out, fh)
        time.sleep(delay)


class GitIdentityIndex:
    """Links git author and committer identities to Gerrit accounts."""

    def __init__(self, details):
        self.details = details
        self.by_email = collections.defaultdict(set)
        self.by_name = collections.defaultdict(set)
        for k, v in details.items():
            aid = int(k)
            if v.get("email"):
                self.by_email[v["email"].lower()].add(aid)
            for f in ("name", "display_name"):
                if v.get(f):
                    self.by_name[v[f].strip().lower()].add(aid)

    def add_account(self, account):
        if not account or account.get("_account_id") is None:
            return
        aid = account["_account_id"]
        if account.get("email"):
            self.by_email[account["email"].lower()].add(aid)
        for f in ("name", "display_name"):
            if account.get(f):
                self.by_name[account[f].strip().lower()].add(aid)

    def lookup(self, ident, uploader=None):
        """Return (account_id or None, how)."""
        if not ident:
            return None, "missing"
        if ident.get("name") == GERRIT_SERVER_NAME:
            # An edit made in the Gerrit web UI; the committer is the server.
            return (uploader or {}).get("_account_id"), "gerrit_web_edit"
        email = (ident.get("email") or "").lower()
        name = (ident.get("name") or "").strip().lower()
        ids = self.by_email.get(email) or set()
        if len(ids) == 1:
            return next(iter(ids)), "email"
        ids = self.by_name.get(name) or set()
        if len(ids) == 1:
            return next(iter(ids)), "name"
        if len(ids) > 1:
            return None, "ambiguous_name"
        return None, "unmatched"


def label_git_identity(ident, index, labels, uploader=None):
    aid, how = index.lookup(ident, uploader)
    if aid is not None and aid in labels:
        return labels[aid][0], labels[aid][1], aid, how
    if aid is not None:
        lab, why = ca.classify_account({"_account_id": aid}, index.details.get(str(aid)))
        return lab, why, aid, how
    if not ident:
        return "unknown", "missing", None, how
    name = ident.get("name") or ""
    email = ident.get("email") or ""
    fake = {"_account_id": -1, "name": name, "username": email.split("@")[0]}
    lab, why = ca.classify_account(fake, {})
    if lab == "human" and re.search(r"codex|claude|copilot", name + " " + email, re.I):
        lab, why = "bot", "agent_label"
    return lab, why if lab == "bot" else "unmatched_" + how, None, how


def revision_lines(rev):
    files = rev.get("files") or {}
    ins = sum(f.get("lines_inserted", 0) for p, f in files.items() if p != "/COMMIT_MSG")
    dele = sum(f.get("lines_deleted", 0) for p, f in files.items() if p != "/COMMIT_MSG")
    nfiles = sum(1 for p in files if p != "/COMMIT_MSG")
    return ins, dele, nfiles


def same_identity(git_ident, account, matched_id):
    if matched_id is not None and account:
        return matched_id == account.get("_account_id")
    if not git_ident or not account:
        return False
    return (git_ident.get("name") or "").strip().lower() == \
        (account.get("name") or "").strip().lower()


def build_commit_rows(changes, listing, commits, details, labels):
    index = GitIdentityIndex(details)
    for c in listing.values():
        index.add_account(c.get("owner"))
        for v in (c.get("revisions") or {}).values():
            index.add_account(v.get("uploader"))
    rows = []
    for n in sorted(changes):
        rec = changes[n]
        c = listing[n]
        owner = rec.get("owner") or {}
        owner_label = labels.get(owner.get("_account_id"), ("unknown", ""))[0]
        revs = c.get("revisions") or {}
        crevs = commits.get(n, {})
        for sha, rev in sorted(revs.items(), key=lambda kv: kv[1]["_number"]):
            up = rev.get("uploader") or {}
            up_label, up_reason = labels.get(up.get("_account_id"), ("unknown", ""))
            cm = (crevs.get(sha) or {}).get("commit") or {}
            au = cm.get("author")
            co = cm.get("committer")
            a_lab, a_why, a_id, a_how = label_git_identity(au, index, labels, up)
            c_lab, c_why, c_id, c_how = label_git_identity(co, index, labels, up)
            ins, dele, nf = revision_lines(rev)
            real_up = rev.get("real_uploader")
            msg = cm.get("message") or ""
            rows.append({
                "change": n,
                "status": rec["status"].lower(),
                "project": rec.get("project"),
                "patch_set": rev["_number"],
                "revision": sha,
                "kind": rev.get("kind"),
                "is_current": rev["_number"] == c.get("current_revision_number"),
                "owner_account_id": owner.get("_account_id"),
                "owner_name": owner.get("name"),
                "owner_type": owner_label,
                "uploader_account_id": up.get("_account_id"),
                "uploader_name": up.get("name"),
                "uploader_type": up_label,
                "uploader_reason": up_reason,
                "real_uploader_account_id": (real_up or {}).get("_account_id"),
                "real_uploader_name": (real_up or {}).get("name"),
                "commit_author_name": (au or {}).get("name"),
                "commit_author_email": (au or {}).get("email"),
                "commit_author_account_id": a_id,
                "commit_author_match": a_how,
                "commit_author_type": a_lab,
                "committer_name": (co or {}).get("name"),
                "committer_email": (co or {}).get("email"),
                "committer_account_id": c_id,
                "committer_match": c_how,
                "committer_type": c_lab,
                "uploader_differs_from_owner": up.get("_account_id") != owner.get("_account_id"),
                "author_differs_from_uploader": not same_identity(au, up, a_id),
                "committer_differs_from_uploader": not same_identity(co, up, c_id),
                "author_differs_from_committer": (
                    ((au or {}).get("name"), (au or {}).get("email")) !=
                    ((co or {}).get("name"), (co or {}).get("email"))),
                "author_type_differs_from_uploader_type": a_lab != up_label,
                "committer_type_differs_from_uploader_type": c_lab != up_label,
                "commit_type": a_lab,
                "ai_trailer": bool(AI_TRAILER_RE.search(msg)),
                "insertions": ins,
                "deletions": dele,
                "lines_changed": ins + dele,
                "files_changed": nf,
            })
    return rows


def add_change_fields(change_rows, commit_rows):
    by = collections.defaultdict(list)
    for r in commit_rows:
        by[r["change"]].append(r)
    for cr in change_rows:
        rs = sorted(by[int(cr["change"])], key=lambda r: r["patch_set"])
        h = sum(1 for r in rs if r["commit_type"] == "human")
        b = sum(1 for r in rs if r["commit_type"] == "bot")
        hu = sum(1 for r in rs if r["uploader_type"] == "human")
        bu = sum(1 for r in rs if r["uploader_type"] == "bot")
        cr["patch_sets_human"] = h
        cr["patch_sets_bot"] = b
        cr["mixed_commits"] = h > 0 and b > 0
        cr["patch_sets_human_uploader"] = hu
        cr["patch_sets_bot_uploader"] = bu
        cr["mixed_commits_uploader"] = hu > 0 and bu > 0
        ab = sum(1 for r in rs if r["commit_author_type"] == "bot")
        cr["commit_author_bot_patch_sets"] = ab
        cr["commit_author_type"] = "bot" if ab > 0 else "human"
        cr["first_patch_set_type"] = rs[0]["commit_type"] if rs else ""
        cur = [r for r in rs if r["is_current"]]
        cr["last_patch_set_type"] = (cur[0] if cur else rs[-1])["commit_type"] if rs else ""
        cr["any_bot_commit"] = b > 0
        cr["ai_trailer_patch_sets"] = sum(1 for r in rs if r["ai_trailer"])
        cr["uploaders_other_than_owner"] = sum(1 for r in rs if r["uploader_differs_from_owner"])
    return change_rows


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--input", default="data/comments_2026-11.json.gz")
    p.add_argument("--listing", default=".cache/2026-11-01_2026-11-30/listing.json")
    p.add_argument("--accounts", default=".cache/accounts/all_accounts.json")
    p.add_argument("--commits-cache", default=".cache/commits")
    p.add_argument("--change-table", default="data/change_table.csv")
    p.add_argument("--output", default="data/commit_table.csv")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    with gzip.open(args.input, "rt", encoding="utf-8") as fh:
        changes = {int(k): v for k, v in json.load(fh)["changes"].items()}
    L = json.load(open(args.listing, encoding="utf-8"))
    listing = {c["_number"]: c for g in L for c in L[g]}
    details = json.load(open(args.accounts, encoding="utf-8"))
    fetch_missing_commits(sorted(changes), args.commits_cache)
    commits = load_commits(args.commits_cache)

    # Labels from the account table written by classify_authors.py.
    labels = {}
    for r in read_csv(os.path.join(os.path.dirname(args.change_table), "account_labels.csv")):
        labels[int(r["account_id"])] = (r["label"], r["reason"])

    rows = build_commit_rows(changes, listing, commits, details, labels)
    ca.write_csv(args.output, rows)
    ct = read_csv(args.change_table)
    ct = add_change_fields(ct, rows)
    ca.write_csv(args.change_table, ct)

    cnt = collections.Counter(r["commit_type"] for r in rows)
    log.info("patch sets: %d, by commit label (git author): %s", len(rows), dict(cnt))
    log.info("patch sets by uploader type: %s",
             dict(collections.Counter(r["uploader_type"] for r in rows)))
    log.info("patch sets by git author type: %s",
             dict(collections.Counter(r["commit_author_type"] for r in rows)))
    log.info("patch sets by committer type: %s",
             dict(collections.Counter(r["committer_type"] for r in rows)))
    mixed = collections.Counter((r["author_type"], r["mixed_commits"]) for r in ct)
    log.info("changes by owner type and mixed flag: %s", dict(mixed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
