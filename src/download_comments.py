#!/usr/bin/env python3
"""Download code review comments for OpenDev changes closed in a date range.

OpenDev (https://review.opendev.org) runs Gerrit. This script uses the public
Gerrit REST API. See README.md for the choices made and the output format.
"""

import argparse
import datetime as dt
import gzip
import json
import logging
import os
import re
import sys
import time
from urllib.parse import quote

import requests

BASE_URL = "https://review.opendev.org"
XSSI_PREFIX = ")]}'"
PAGE_SIZE = 500  # OpenDev returned at most 500 changes per page when checked.
USER_AGENT = (
    "waterloo-opendev-review-comments/0.1 "
    "(academic exercise; Python requests)"
)
RETRY_STATUSES = {429, 500, 502, 503, 504}

log = logging.getLogger("download_comments")


# ---------------------------------------------------------------------------
# HTTP client
# ---------------------------------------------------------------------------

class GerritClient:
    """Small polite client for the Gerrit REST API."""

    def __init__(self, base_url=BASE_URL, delay=0.2, max_retries=6, timeout=120):
        self.base_url = base_url.rstrip("/")
        self.delay = delay
        self.max_retries = max_retries
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._last_request = 0.0
        self.request_count = 0

    def _wait_turn(self):
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)

    def get_json(self, path, params=None):
        """GET a REST path and return the decoded JSON (XSSI prefix removed).

        Retries network errors, HTTP 429 and HTTP 5xx with exponential backoff.
        Honours a Retry-After header when the server sends one.
        """
        url = self.base_url + path
        backoff = 2.0
        for attempt in range(1, self.max_retries + 1):
            self._wait_turn()
            self._last_request = time.monotonic()
            self.request_count += 1
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                if attempt == self.max_retries:
                    raise
                log.warning("Network error on %s: %s; retry %d in %.0fs",
                            path, exc, attempt, backoff)
                time.sleep(backoff)
                backoff *= 2
                continue
            if resp.status_code in RETRY_STATUSES and attempt < self.max_retries:
                wait = backoff
                retry_after = resp.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    wait = max(wait, float(retry_after))
                log.warning("HTTP %d on %s; retry %d in %.0fs",
                            resp.status_code, path, attempt, wait)
                time.sleep(wait)
                backoff *= 2
                continue
            resp.raise_for_status()
            return parse_gerrit_json(resp.text)
        raise RuntimeError("unreachable")


def parse_gerrit_json(text):
    """Decode a Gerrit REST response, stripping the )]}' XSSI prefix."""
    if text.startswith(XSSI_PREFIX):
        text = text[len(XSSI_PREFIX):]
    return json.loads(text)


# ---------------------------------------------------------------------------
# Dates and queries
# ---------------------------------------------------------------------------

def parse_day(value):
    return dt.datetime.strptime(value, "%Y-%m-%d").date()


def gerrit_time(day):
    """Format a date as a Gerrit query time in UTC (midnight)."""
    return f'"{day.isoformat()} 00:00:00 +0000"'


def merged_query(start, end):
    """Merged changes whose submit time is in [start, end) (UTC days)."""
    # mergedbefore is inclusive, so use one second before the end day.
    last = dt.datetime.combine(end, dt.time()) - dt.timedelta(seconds=1)
    return (f'status:merged mergedafter:{gerrit_time(start)} '
            f'mergedbefore:"{last.strftime("%Y-%m-%d %H:%M:%S")} +0000"')


def in_range(timestamp, start, end):
    """True if a Gerrit UTC timestamp falls in [start, end) (dates)."""
    if not timestamp:
        return False
    day = timestamp[:10]
    return start.isoformat() <= day < end.isoformat()


def list_changes(client, query, options):
    """Return all changes matching a query, following Gerrit paging."""
    results = []
    start = 0
    while True:
        params = [("q", query), ("n", str(PAGE_SIZE)), ("S", str(start))]
        params += [("o", o) for o in options]
        page = client.get_json("/changes/", params=params)
        if not page:
            break
        more = bool(page[-1].get("_more_changes"))
        results.extend(page)
        start += len(page)
        log.info("  listed %d changes so far for: %s", len(results), query)
        if not more:
            break
    return results


# ---------------------------------------------------------------------------
# Comment and message annotation
# ---------------------------------------------------------------------------

# Account names or usernames that look like CI systems or bots. This is a
# heuristic; the flag is advisory and nothing is removed from the data.
BOT_NAME_RE = re.compile(
    r"(\bci\b|[-_.]ci\b|\bci[-_.]|[-_.]ci[-_.]|jenkins|zuul|\bbots?\b|robot|"
    r"automation|third[- ]party)",
    re.IGNORECASE,
)
# Known automation accounts on OpenDev.
KNOWN_BOT_USERNAMES = {"zuul", "jenkins", "release", "proposal-bot", "proliantci"}
CI_TAG_PREFIXES = (
    "autogenerated:zuul",
    "autogenerated:jenkins",
)


def is_bot_account(account):
    """Heuristic: does this account look like a CI system or bot?"""
    if not account:
        return False
    name = account.get("name") or ""
    username = (account.get("username") or "")
    if username.lower() in KNOWN_BOT_USERNAMES:
        return True
    if BOT_NAME_RE.search(name) or BOT_NAME_RE.search(username):
        return True
    return False


def is_automated_tag(tag):
    """True if a message or comment tag marks it as autogenerated."""
    return bool(tag) and tag.startswith("autogenerated:")


def is_ci_tag(tag):
    return bool(tag) and tag.startswith(CI_TAG_PREFIXES)


def looks_like_ci_report(text):
    """Heuristic for untagged CI result messages (e.g. third-party CI)."""
    if not text:
        return False
    head = text[:400]
    return bool(re.search(r"^Patch Set \d+:(\s|\n)*(\(\d+ comments?\)\s*)?"
                          r"(Build (succeeded|failed)|.*Verified[+-]1)", head))


def classify_message(msg):
    """Label a change message: event, ci, review or empty."""
    tag = msg.get("tag")
    text = msg.get("message") or ""
    if tag and tag.startswith("autogenerated:gerrit:"):
        return "event"
    if is_ci_tag(tag) or is_bot_account(msg.get("author")):
        return "ci"
    if looks_like_ci_report(text):
        return "ci"
    body = re.sub(r"^Patch Set \d+:\s*", "", text)
    body = re.sub(r"^\(\d+ comments?\)\s*", "", body)
    body = re.sub(r"^(Code-Review|Verified|Workflow)[+-]\d+\s*", "", body,
                  flags=re.MULTILINE)
    if not body.strip():
        return "empty"
    return "review"


def comment_location(path):
    if path == "/PATCHSET_LEVEL":
        return "patchset_level"
    if path == "/COMMIT_MSG":
        return "commit_message"
    return "file"


def flatten_comments(comments_map):
    """Turn the /comments map (path -> list) into one sorted list."""
    out = []
    for path, items in (comments_map or {}).items():
        for c in items:
            item = dict(c)
            item["path"] = path
            item["location"] = comment_location(path)
            author = c.get("author")
            item["author_is_bot"] = is_bot_account(author) or is_ci_tag(c.get("tag"))
            item["automated"] = is_automated_tag(c.get("tag"))
            out.append(item)
    out.sort(key=lambda c: (c.get("updated", ""), c.get("patch_set", 0),
                            c.get("path", "")))
    return out


def annotate_messages(messages):
    out = []
    for m in messages or []:
        item = dict(m)
        item["author_is_bot"] = is_bot_account(m.get("author"))
        item["automated"] = is_automated_tag(m.get("tag"))
        item["kind"] = classify_message(m)
        out.append(item)
    return out


def account_summary(account):
    if not account:
        return None
    return {k: account[k] for k in ("_account_id", "name", "username")
            if k in account}


def is_owner(author, owner):
    """True if the author account is the change owner."""
    if not author or not owner:
        return False
    return author.get("_account_id") == owner.get("_account_id")


def count_comments(inline, messages, owner):
    """Comment counts for one change. See README.md for the definitions.

    Main count: every inline comment plus every change message of kind
    review or ci. Event messages and empty vote-only messages are left out.
    Bot and CI authors and the change owner are included.
    """
    review = [m for m in messages if m["kind"] == "review"]
    ci = [m for m in messages if m["kind"] == "ci"]
    human = lambda items: [x for x in items if not x["author_is_bot"]]
    return {
        "inline_comments": len(inline),
        "inline_comments_human": len(human(inline)),
        "inline_comments_bot": len(inline) - len(human(inline)),
        "inline_comments_by_owner": sum(
            1 for c in inline if is_owner(c.get("author"), owner)),
        "review_messages": len(review),
        "review_messages_human": len(human(review)),
        "review_messages_by_owner": sum(
            1 for m in review if is_owner(m.get("author"), owner)),
        "ci_messages": len(ci),
        "ci_messages_human": len(human(ci)),
        "messages": len(messages),
        "event_messages": sum(1 for m in messages if m["kind"] == "event"),
        "empty_messages": sum(1 for m in messages if m["kind"] == "empty"),
        # Main metric: inline comments + written review messages + CI messages.
        "comments": len(inline) + len(review) + len(ci),
        # Human-only variant of the main metric.
        "comments_human": (len(human(inline)) + len(human(review))
                           + len(human(ci))),
        # Variant without CI result messages.
        "comments_excluding_ci": len(inline) + len(review),
        "comments_human_excluding_ci": len(human(inline)) + len(human(review)),
    }


def build_record(change, comments_map, closed_at):
    revisions = change.get("revisions") or {}
    patch_sets = len(revisions) if revisions else change.get("current_revision_number")
    files = None
    if revisions:
        current = [r for r in revisions.values()
                   if r.get("_number") == change.get("current_revision_number")]
        if current and "files" in current[0]:
            files = len([p for p in current[0]["files"] if not p.startswith("/")])
    inline = flatten_comments(comments_map)
    messages = annotate_messages(change.get("messages"))
    number = change["_number"]
    return {
        "number": number,
        "change_id": change.get("change_id"),
        "url": f"{BASE_URL}/c/{quote(change.get('project', ''), safe='')}/+/{number}",
        "project": change.get("project"),
        "branch": change.get("branch"),
        "subject": change.get("subject"),
        "status": change.get("status"),
        "owner": account_summary(change.get("owner")),
        "created": change.get("created"),
        "updated": change.get("updated"),
        "submitted": change.get("submitted"),
        "closed": closed_at,
        "patch_sets": patch_sets,
        "insertions": change.get("insertions"),
        "deletions": change.get("deletions"),
        "files_changed": files,
        "work_in_progress": bool(change.get("work_in_progress", False)),
        "gerrit_total_comment_count": change.get("total_comment_count"),
        "owner_is_bot": is_bot_account(change.get("owner")),
        "counts": count_comments(inline, messages, change.get("owner")),
        "inline_comments": inline,
        "messages": messages,
    }


# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------

def write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)
    os.replace(tmp, path)


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Download code review comments for OpenDev changes merged "
                    "in a date range (UTC). Closed means merged.")
    p.add_argument("--start", default="2026-11-01",
                   help="first day, inclusive (YYYY-MM-DD, UTC); default 2026-11-01")
    p.add_argument("--end", default="2026-12-01",
                   help="end day, exclusive (YYYY-MM-DD, UTC); default 2026-12-01")
    p.add_argument("--output", default=None,
                   help="output .json.gz path; default data/comments_<YYYY-MM>.json.gz "
                   "for a whole month, else data/comments_<start>_<last day>.json.gz")
    p.add_argument("--cache-dir", default=".cache",
                   help="folder for resumable per-change cache; default .cache")
    p.add_argument("--delay", type=float, default=0.2,
                   help="minimum seconds between requests; default 0.2")
    p.add_argument("--limit", type=int, default=None,
                   help="only fetch the first N changes (for a quick test)")
    p.add_argument("--refresh-listing", action="store_true",
                   help="ignore the cached change listing and query again")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    start, end = parse_day(args.start), parse_day(args.end)
    if end <= start:
        sys.exit("--end must be after --start")
    last_day = end - dt.timedelta(days=1)
    label = f"{start.isoformat()}_{last_day.isoformat()}"
    whole_month = (start.day == 1 and end == (start.replace(day=28) + dt.timedelta(days=4)).replace(day=1))
    name = f"comments_{start.strftime('%Y-%m')}.json.gz" if whole_month else f"comments_{label}.json.gz"
    output = args.output or os.path.join("data", name)
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)

    cache_root = os.path.join(args.cache_dir, label)
    comments_dir = os.path.join(cache_root, "comments")
    os.makedirs(comments_dir, exist_ok=True)
    listing_path = os.path.join(cache_root, "listing.json")

    client = GerritClient(delay=args.delay)
    t0 = time.monotonic()

    # 1. List candidate changes (cached so a rerun need not list again).
    if os.path.exists(listing_path) and not args.refresh_listing:
        listing = read_json(listing_path)
        log.info("Loaded cached listing from %s", listing_path)
    else:
        listing = {"merged": []}
        q = merged_query(start, end)
        log.info("Listing merged changes: %s", q)
        listing["merged"] = list_changes(
            client, q, ["DETAILED_ACCOUNTS", "ALL_REVISIONS", "ALL_FILES",
                        "MESSAGES"])
        write_json_atomic(listing_path, listing)

    # 2. Keep changes whose close time is inside the range.
    selected = []
    for c in listing["merged"]:
        if in_range(c.get("submitted"), start, end):
            selected.append((c, c.get("submitted")))
    selected.sort(key=lambda pair: pair[0]["_number"])
    log.info("Selected %d merged changes", len(selected))
    if args.limit:
        selected = selected[:args.limit]
        log.info("Limiting to the first %d changes", len(selected))

    # 3. Fetch inline comments per change, with a resumable cache.
    records = {}
    fetched = reused = failed = 0
    failures = []
    for i, (change, closed) in enumerate(selected, 1):
        number = change["_number"]
        cache_file = os.path.join(comments_dir, f"{number}.json")
        if os.path.exists(cache_file):
            comments_map = read_json(cache_file)
            reused += 1
        else:
            try:
                comments_map = client.get_json(f"/changes/{number}/comments")
            except (requests.RequestException, ValueError) as exc:
                failed += 1
                failures.append(number)
                log.error("Failed to fetch comments for %d: %s", number, exc)
                continue
            write_json_atomic(cache_file, comments_map)
            fetched += 1
        records[str(number)] = build_record(change, comments_map, closed)
        if i % 100 == 0 or i == len(selected):
            rate = i / max(time.monotonic() - t0, 1e-9)
            log.info("Progress %d/%d (fetched %d, from cache %d, failed %d, "
                     "%.1f changes/s)", i, len(selected), fetched, reused,
                     failed, rate)

    # 4. Write one compressed JSON file.
    inline_total = sum(r["counts"]["inline_comments"] for r in records.values())
    comment_total = sum(r["counts"]["comments"] for r in records.values())
    result = {
        "metadata": {
            "source": BASE_URL,
            "start_inclusive_utc": start.isoformat(),
            "end_exclusive_utc": end.isoformat(),
            "status_filter": "merged",
            "comment_definition": (
                "comments = inline comments + change messages of kind review "
                "+ change messages of kind ci; event and empty messages "
                "excluded; bot, CI and owner authors included"),
            "merged_query": merged_query(start, end),
            "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S"),
            "changes": len(records),
            "merged": sum(1 for r in records.values() if r["status"] == "MERGED"),
            "inline_comments": inline_total,
            "comments": comment_total,
            "failed_changes": failures,
            "limited_to": args.limit,
        },
        "changes": records,
    }
    tmp = output + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False)
    os.replace(tmp, output)
    log.info("Wrote %s: %d merged changes, %d inline comments, %d comments "
             "(main count), %d HTTP requests, %.1f s",
             output, len(records), inline_total, comment_total,
             client.request_count,
             time.monotonic() - t0)
    if failures:
        log.warning("%d changes failed; rerun the same command to retry them",
                    len(failures))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
