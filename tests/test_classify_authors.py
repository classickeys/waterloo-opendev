"""Unit tests for human versus bot labelling and the per-change table."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import classify_authors as ca  # noqa: E402


class TestAccountRule(unittest.TestCase):
    def test_service_user_tag(self):
        self.assertEqual(
            ca.classify_account({"_account_id": 22816, "name": "OpenStack Release Bot"},
                                {"tags": ["SERVICE_USER"]}),
            ("bot", "service_user"))

    def test_agent_label_in_display_name(self):
        self.assertEqual(
            ca.classify_account({"_account_id": 38816, "name": "Sword Nimi"},
                                {"display_name": "Sword Nimi [coding agent]"}),
            ("bot", "agent_label"))

    def test_agent_word_only(self):
        # "agent" must be a whole word, so a name containing it is not a bot.
        self.assertEqual(
            ca.classify_account({"_account_id": 1, "name": "Agentina Smith"}, {})[0],
            "human")

    def test_name_heuristic(self):
        self.assertEqual(
            ca.classify_account({"_account_id": 3, "name": "Jenkins",
                                 "username": "jenkins"}, {}),
            ("bot", "name_heuristic"))

    def test_ci_in_display_name(self):
        self.assertEqual(
            ca.classify_account({"_account_id": 33000, "name": "Charles Piercey"},
                                {"display_name": "KIOXIA CI"}),
            ("bot", "ci_display"))

    def test_ci_only_account(self):
        self.assertEqual(
            ca.classify_account({"_account_id": 36439, "name": "Vivek Pandey"}, {}),
            ("bot", "ci_only_account"))

    def test_human(self):
        self.assertEqual(
            ca.classify_account({"_account_id": 15334, "name": "Stephen Finucane"},
                                {"display_name": "stephenfin"}),
            ("human", "no_bot_signal"))


class TestCommentFlags(unittest.TestCase):
    def test_extra_ci_message_case_insensitive(self):
        self.assertTrue(ca.is_extra_ci_message(
            {"kind": "review", "message": "Patch Set 3:\n\nBuild Succeeded: Logs: x"}))
        self.assertTrue(ca.is_extra_ci_message(
            {"kind": "review", "message": "Patch Set 1:\n\nTest results for charm nova"}))
        self.assertFalse(ca.is_extra_ci_message(
            {"kind": "review", "message": "Patch Set 1:\n\nLooks good"}))
        self.assertFalse(ca.is_extra_ci_message(
            {"kind": "ci", "message": "Build succeeded"}))

    def test_ci_result_flag(self):
        self.assertTrue(ca.is_extra_ci_inline(
            {"location": "file", "message": "log", "ci_result": True}))

    def test_extra_ci_inline_only_patchset_level(self):
        self.assertTrue(ca.is_extra_ci_inline(
            {"location": "patchset_level",
             "message": "Test results for charm keystone functional tests"}))
        self.assertFalse(ca.is_extra_ci_inline(
            {"location": "file", "message": "Test results for charm keystone"}))

    def test_automated_review_is_bot_comment(self):
        labels = {5: ("human", "no_bot_signal")}
        item = {"author": {"_account_id": 5},
                "message": "Automated review (Claude Sonnet Latest)\n..."}
        self.assertEqual(ca.comment_author_type(item, labels), "bot")
        item["message"] = "Looks good to me"
        self.assertEqual(ca.comment_author_type(item, labels), "human")


def make_record():
    return {
        "status": "MERGED", "project": "openstack/nova",
        "owner": {"_account_id": 1, "name": "Alice"},
        "insertions": 10, "deletions": 4, "files_changed": 2, "patch_sets": 3,
        "counts": {"comments": 3},
        "inline_comments": [
            {"author": {"_account_id": 2}, "message": "why?", "location": "file"},
            {"author": {"_account_id": 3}, "message": "E501 line too long",
             "location": "file"},
            {"author": {"_account_id": 2}, "location": "patchset_level",
             "message": "Test results for charm nova functional tests"},
        ],
        "messages": [
            {"author": {"_account_id": 1}, "kind": "review",
             "message": "Patch Set 2: done"},
            {"author": {"_account_id": 4}, "kind": "review",
             "message": "Patch Set 1:\n\nBuild Succeeded: Logs"},
            {"author": {"_account_id": 3}, "kind": "ci", "message": "Build succeeded"},
            {"author": {"_account_id": 1}, "kind": "event", "message": "Uploaded"},
        ],
    }


class TestChangeRow(unittest.TestCase):
    def setUp(self):
        self.labels = {1: ("human", "no_bot_signal"), 2: ("human", "no_bot_signal"),
                       3: ("bot", "service_user"), 4: ("human", "no_bot_signal")}

    def test_counts(self):
        row = ca.change_row("10", make_record(), self.labels)
        self.assertEqual(row["author_type"], "human")
        self.assertEqual(row["owner_group"], "human")
        self.assertEqual(row["human_comments"], 2)
        self.assertEqual(row["ai_review_comments"], 1)
        self.assertEqual(row["bot_comments"], 1)
        self.assertEqual(row["total_primary_comments"], 3)
        self.assertEqual(row["ci_messages"], 2)
        self.assertEqual(row["ci_inline_comments"], 1)
        self.assertEqual(row["ci_comments"], 3)
        self.assertEqual(row["comments_with_ci"], 6)
        self.assertEqual(row["lines_changed"], 14)
        self.assertEqual(row["files_changed"], 2)
        self.assertEqual(row["patch_sets"], 3)
        self.assertEqual(row["status"], "merged")

    def test_bot_owner(self):
        rec = make_record()
        rec["owner"] = {"_account_id": 3, "name": "Zuul"}
        row = ca.change_row("11", rec, self.labels)
        self.assertEqual(row["author_type"], "bot")
        self.assertEqual(row["author_reason"], "service_user")
        self.assertEqual(row["owner_group"], "release_proposal")


class TestThreeStageCleaningAndAI(unittest.TestCase):
    def test_inline_ci_linter(self):
        self.assertTrue(ca.is_inline_ci_linter(
            {"author": {"_account_id": ca.ZUUL_ACCOUNT_ID},
             "message": "pep8: E501 line too long"}))
        self.assertTrue(ca.is_inline_ci_linter(
            {"author": {"_account_id": ca.TEIM_CI_ACCOUNT_ID},
             "message": "Job unittests not defined"}))
        self.assertFalse(ca.is_inline_ci_linter(
            {"author": {"_account_id": ca.TEIM_CI_ACCOUNT_ID},
             "message": "Missing check.\n\n**Severity**: HIGH | **Confidence**: 0.9"}))

    def test_bare_vs_multiline_ci_triggers(self):
        for txt in ("recheck", "recheck: mirror issue", "recheck, unrelated",
                    "run-HPE 3PAR FC Storage CI", "vmware-recheck-patch",
                    "check experimental"):
            self.assertTrue(ca.is_bare_ci_trigger(txt), txt)
            self.assertFalse(ca.is_multiline_ci_trigger(txt), txt)
        multi = "recheck\n\nBoth failures hit an unrelated emulator OOM."
        self.assertFalse(ca.is_bare_ci_trigger(multi))
        self.assertTrue(ca.is_multiline_ci_trigger(multi))
        # Plural prose word must not match as a bare trigger.
        self.assertFalse(ca.is_bare_ci_trigger("Rechecks are green now, please review."))

    def test_kiro_comment_is_ai_review(self):
        labels = {5: ("human", "no_bot_signal")}
        item = {"author": {"_account_id": 5},
                "message": "KIRO Comment: avoid duplicating magic timeout values"}
        self.assertEqual(ca.comment_author_type(item, labels), "bot")

    def test_owner_group_split(self):
        self.assertEqual(ca.owner_group_for("human", "no_bot_signal"), "human")
        self.assertEqual(ca.owner_group_for("bot", "agent_label"), "coding_agent")
        self.assertEqual(ca.owner_group_for("bot", "service_user"), "release_proposal")

    def test_holm_bonferroni(self):
        import analyse_results as ar
        adj = ar.holm_adjust([0.001, 0.04, 0.03, 0.20])
        self.assertAlmostEqual(adj[0], 0.004)
        self.assertAlmostEqual(adj[2], 0.09)
        self.assertAlmostEqual(adj[1], 0.09)
        self.assertAlmostEqual(adj[3], 0.20)


if __name__ == "__main__":
    unittest.main()
