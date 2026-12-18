# Human and bot labels for changes, comments and commits

This note records how changes, comments and commits (patch sets) are labelled as human or bot, the edge cases found, and the manual check. The labels are produced by src/classify_authors.py and src/classify_commits.py.

## Account rule

An account is a bot if one of these holds, checked in this order. Otherwise it is human.

1. service_user: the account has the Gerrit SERVICE_USER tag. The tag is read from the public account details (/accounts/<id>/detail). 28 accounts have it, including Zuul, the OpenStack Release Bot, the OpenStack Proposal Bot and many third-party CI accounts.
2. agent_label: the name, display name or username contains the word "agent". This catches two accounts that describe themselves as agents: "Sword Nimi [coding agent]" (account 38816, owner of 289 changes) and "Archon Spren [review agent]" (account 38903, a reviewer). The earlier name heuristic in download_comments.py missed both.
3. name_heuristic: the name or username looks like a CI system or bot, using the heuristic already in download_comments.py (CI, jenkins, zuul, bot, robot, automation, third party, and the known bot usernames).
4. ci_display: the display name contains "CI" as a word, while the account name is a person's name. Examples are "KIOXIA CI", "HPE 3PAR iSCSI CI" and "Lightbits CI".
5. ci_only_account: three accounts with a person's or company name that only post CI results through the Jenkins Gerrit trigger: Vivek Pandey (53 CI messages), Ranjith (40) and DataCore Software (2).

Of the 795 accounts seen in the data, 78 are labelled bot (28 service_user, 2 agent_label, 37 name_heuristic, 8 ci_display, 3 ci_only_account) and 717 human. The label of every account is in data/account_labels.csv.

## Changes

A change is bot-authored if its owner account is a bot.

| Owner type | Reason | Changes | Merged | Abandoned |
| --- | --- | --- | --- | --- |
| human | no bot signal | 3,491 | 2,866 | 625 |
| bot | service_user (OpenStack Release Bot 324, OpenStack Proposal Bot 98) | 422 | 415 | 7 |
| bot | agent_label (Sword Nimi, coding agent) | 289 | 273 | 16 |
| bot | total | 711 | 688 | 23 |

All 493 distinct owners were listed with their names, display names, projects and a sample subject, and only these three bot owners were found.

## Comments

Starting from 54,596 raw comment records (inline comments + review messages + CI messages), `src/classify_authors.py` derives the primary baseline of **22,416** comments (14,686 inline and 7,730 review messages) in three cleaning stages:

1. **CI result messages (dropped 29,221):** 29,190 CI status messages plus 31 patch-set-level charm test-output comments, leaving 25,375 comments.
2. **Inline CI linter and config notes (dropped 625):** 621 Zuul inline linter/config annotations (592 linter warnings, 29 Zuul YAML config errors) plus 4 non-LLM `teim-ci` Zuul config errors, leaving 24,750 comments.
3. **Bare CI triggers (dropped 2,334):** single-line commands restarting CI jobs (2,246 human and 88 bot, such as `recheck`, `reverify`, `vmware-recheck-patch`, or `run-HPE ... CI`). The 108 multi-line triggers carrying extra failure notes or logs are retained as review discussion.

The 22,416 cleaned primary comments split into **20,326 human comments (90.7%)** and **2,090 AI review comments (9.3%)**. A primary comment is labelled AI review if its author account is a bot (Archon Spren, Sword Nimi, or `teim-ci` LLM reviews), if the text declares an automated reviewer (`Automated review (...)`), or if it carries a KIRO review tag (197 comments posted through human accounts).

| Comment author group | Primary comments | Share |
| --- | ---: | ---: |
| human | 20,326 | 90.7% |
| AI review (bot accounts + automated reviews + KIRO) | 2,090 | 9.3% |
| total | 22,416 | 100.0% |

Of the 2,090 AI review comments, 1,579 fall on the 289 coding-agent changes, 511 on human-owned changes (314 from bot/automated reviewers plus 197 KIRO-tagged human comments), and 0 on release or proposal bot changes.

## Commits (patch sets)

A commit is one patch set of a change. The 4,202 changes have 11,992 patch sets. For each patch set the uploader comes from the ALL_REVISIONS data in the cached listing, and the git author and git committer come from /changes/<n>/detail with o=ALL_COMMITS, cached in .cache/commits/.

Git authors and committers have no account id. They are linked to an account by email, then by name. For git authors, 10,693 matched by email, 869 by name and 430 matched no account. For committers, 10,805 matched by email, 859 by name, 313 matched no account and 15 were edits made in the Gerrit web UI, where the committer is "Gerrit Code Review"; these take the uploader's label. An unmatched identity is labelled by its name with the same rules. One unmatched git author is "Codex" (codex@openai.com), which is labelled bot; it is on a change uploaded by the coding agent.

The commit label follows the git author, as Kelechi decided. The uploader and committer labels are recorded next to it.

| Label by | human | bot |
| --- | --- | --- |
| uploader | 10,702 | 1,290 |
| git author (commit label) | 10,683 | 1,309 |
| git committer | 10,702 | 1,290 |

The 1,309 bot commits have these git authors: Sword Nimi [coding agent] (835), the OpenStack Release Bot (329), the OpenStack Proposal Bot (144) and Codex (1).

Differences between uploader, author and committer:

| Difference | Patch sets |
| --- | --- |
| uploader is not the change owner | 584 |
| git author is not the uploader | 1,189 |
| git committer is not the uploader | 313 |
| git author is not the git committer | 1,528 |
| git author type differs from uploader type | 19 |
| git committer type differs from uploader type | 0 |

The 19 patch sets where the git author is a bot but the uploader is a person are mostly bot commits amended by a person, which keeps the bot as git author. Two of them are on changes owned by people (1017759 and 1017877), where the git author is the OpenStack Proposal Bot.

Mixed changes. A change is mixed if it has both human and bot patch sets by git author. No change is mixed on this basis: every bot-owned change has only bot git authors, and the two human-owned changes with bot git authors (1017759 and 1017877) have only bot git authors. By uploader, 12 changes are mixed, all merged and all owned by bots: 9 owned by the OpenStack Proposal Bot, 2 by the OpenStack Release Bot and 1 by the coding agent. In each case a person later uploaded a patch set to a bot change, but the git author stayed the bot.

AI trailers. 3,940 of the 11,992 patch sets have a commit message trailer that names an AI tool, such as "Generated-by: Claude Opus 5.5" or "Assisted-by: Kiro". 3,422 of these are human commits by git author, and 1,381 changes have at least one such patch set, 1,191 of them owned by people. Kelechi decided that these commits stay human. The trailer is recorded as ai_trailer in data/commit_table.csv and is not used as a label, and the report mentions these commits in a separate note.

## Manual check

Two seeded random samples of 40 were written by src/classify_authors.py: data/manual_sample_changes.csv (changes with their owners) and data/manual_sample_comments.csv (primary comments with their authors and text). The assistant checked each sampled label against the account name, display name, project and text. All 40 change labels (34 human, 6 bot) and all 40 comment labels (38 human, 2 bot) agreed with the manual reading. In addition, every account labelled bot was read, and every owner was listed. This check was done by Kelechi.

Edge cases seen in the samples and lists:

- People often write short messages such as "recheck" to restart CI. These are human comments.
- Some CI accounts use a person's name and only show "CI" in the display name.
- Reviews written by an AI tool but posted from a person's account are counted as bot comments only when the text says so ("Automated review (...)"). Other AI-assisted reviews posted by people cannot be detected reliably.
- A person can upload a patch set to a bot change, and a bot commit can be cherry-picked or amended by a person, which is why the uploader and the git author can differ.
