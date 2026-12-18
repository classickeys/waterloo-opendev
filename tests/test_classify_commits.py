"""Unit tests for commit (patch set) labelling."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import classify_commits as cc  # noqa: E402

DETAILS = {
    "1": {"name": "Alice", "email": "alice@example.org"},
    "22816": {"name": "OpenStack Release Bot", "email": "infra-root@openstack.org",
              "tags": ["SERVICE_USER"]},
    "38816": {"name": "Sword Nimi", "display_name": "Sword Nimi [coding agent]",
              "email": "swordnimi@example.org"},
}
LABELS = {1: ("human", "no_bot_signal"), 22816: ("bot", "service_user"),
          38816: ("bot", "agent_label"), 2: ("human", "no_bot_signal")}


class TestGitIdentity(unittest.TestCase):
    def setUp(self):
        self.index = cc.GitIdentityIndex(DETAILS)

    def test_match_by_email(self):
        self.assertEqual(self.index.lookup({"name": "A. Lice",
                                            "email": "ALICE@example.org"}),
                         (1, "email"))

    def test_match_by_name(self):
        self.assertEqual(self.index.lookup({"name": "OpenStack Release Bot",
                                            "email": "other@example.org"}),
                         (22816, "name"))

    def test_unmatched_bot_name(self):
        lab, why, aid, how = cc.label_git_identity(
            {"name": "Codex", "email": "codex@openai.com"}, self.index, LABELS)
        self.assertEqual((lab, aid), ("bot", None))

    def test_unmatched_human(self):
        lab, why, aid, how = cc.label_git_identity(
            {"name": "Bob", "email": "bob@example.org"}, self.index, LABELS)
        self.assertEqual(lab, "human")

    def test_gerrit_web_edit_uses_uploader(self):
        lab, why, aid, how = cc.label_git_identity(
            {"name": "Gerrit Code Review", "email": "review@openstack.org"},
            self.index, LABELS, {"_account_id": 22816})
        self.assertEqual((lab, aid, how), ("bot", 22816, "gerrit_web_edit"))

    def test_agent_label(self):
        lab = cc.label_git_identity({"name": "Sword Nimi [coding agent]",
                                     "email": "swordnimi@example.org"},
                                    self.index, LABELS)[0]
        self.assertEqual(lab, "bot")


class TestRevisionLines(unittest.TestCase):
    def test_commit_message_excluded(self):
        rev = {"files": {"a.py": {"lines_inserted": 3, "lines_deleted": 2},
                         "/COMMIT_MSG": {"lines_inserted": 9}}}
        self.assertEqual(cc.revision_lines(rev), (3, 2, 1))


def listing_and_commits():
    listing = {10: {
        "_number": 10, "current_revision_number": 3,
        "owner": {"_account_id": 22816, "name": "OpenStack Release Bot"},
        "revisions": {
            "a": {"_number": 1, "kind": "REWORK",
                  "uploader": {"_account_id": 22816, "name": "OpenStack Release Bot"},
                  "files": {"x": {"lines_inserted": 2}}},
            "b": {"_number": 2, "kind": "REWORK",
                  "uploader": {"_account_id": 1, "name": "Alice"},
                  "files": {"x": {"lines_inserted": 5}}},
            "c": {"_number": 3, "kind": "NO_CODE_CHANGE",
                  "uploader": {"_account_id": 22816, "name": "OpenStack Release Bot"},
                  "files": {"x": {"lines_inserted": 5}}},
        }}}
    commits = {10: {
        "a": {"commit": {"author": {"name": "OpenStack Release Bot",
                                    "email": "infra-root@openstack.org"},
                         "committer": {"name": "OpenStack Release Bot",
                                       "email": "infra-root@openstack.org"},
                         "message": "Update"}},
        "b": {"commit": {"author": {"name": "OpenStack Release Bot",
                                    "email": "infra-root@openstack.org"},
                         "committer": {"name": "Alice", "email": "alice@example.org"},
                         "message": "Fix\n\nAssisted-by: Claude Opus 5.5"}},
        "c": {"commit": {"author": {"name": "OpenStack Release Bot",
                                    "email": "infra-root@openstack.org"},
                         "committer": {"name": "OpenStack Release Bot",
                                       "email": "infra-root@openstack.org"},
                         "message": "Update"}},
    }}
    return listing, commits


class TestCommitRows(unittest.TestCase):
    def setUp(self):
        listing, commits = listing_and_commits()
        changes = {10: {"status": "MERGED", "project": "openstack/nova",
                        "owner": {"_account_id": 22816,
                                  "name": "OpenStack Release Bot"}}}
        self.rows = cc.build_commit_rows(changes, listing, commits, DETAILS, LABELS)

    def test_labels_follow_git_author(self):
        self.assertEqual([r["commit_type"] for r in self.rows],
                         ["bot", "bot", "bot"])
        self.assertEqual([r["uploader_type"] for r in self.rows],
                         ["bot", "human", "bot"])
        self.assertEqual([r["commit_author_type"] for r in self.rows],
                         ["bot", "bot", "bot"])
        self.assertTrue(self.rows[1]["author_type_differs_from_uploader_type"])
        self.assertTrue(self.rows[1]["uploader_differs_from_owner"])
        self.assertTrue(self.rows[1]["ai_trailer"])
        self.assertFalse(self.rows[0]["ai_trailer"])
        self.assertTrue(self.rows[2]["is_current"])

    def test_change_fields(self):
        ct = cc.add_change_fields([{"change": "10", "author_type": "bot"}], self.rows)
        r = ct[0]
        # By git author all three patch sets are bot commits, although a
        # person uploaded patch set 2.
        self.assertEqual(r["patch_sets_human"], 0)
        self.assertEqual(r["patch_sets_bot"], 3)
        self.assertFalse(r["mixed_commits"])
        self.assertEqual(r["patch_sets_human_uploader"], 1)
        self.assertTrue(r["mixed_commits_uploader"])
        self.assertEqual(r["first_patch_set_type"], "bot")
        self.assertEqual(r["last_patch_set_type"], "bot")
        self.assertEqual(r["commit_author_type"], "bot")
        self.assertEqual(r["ai_trailer_patch_sets"], 1)


if __name__ == "__main__":
    unittest.main()
