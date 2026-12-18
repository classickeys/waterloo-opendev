# AI log: prompts

This folder records the use of an AI assistant (Grok Bot) for this exercise, as the exercise asks.

## Prompt 1: task brief

> Overview: In this activity, you will examine why certain reports contain several code review comments. You will (1) collect real-world software engineering data, (2) clean and visualize the data set, (3) propose hypotheses for why some reports have several comments, and (4) evaluate those hypotheses against empirical observations.
>
> Steps:
>
> 1. Write a script to download code review comments from OpenDev (https://review.opendev.org). We will focus on closed reports in November 2026.
> 2. Extract the code review comments of each of the reports and visualize the distribution of comment counts.
> 3. Propose hypotheses to explain why some reports receive several code review comments.
> 4. Evaluate those hypotheses by analyzing a few specific cases.
> 5. Write a short report summarizing your reasoning, hypotheses, and findings

## Prompt 2: Kelechi's instruction for step 1

16 December 2026:

> Set up a repo with the first script; let me review. We investigated the rest api endpoint. We will use Python to build out this script. Then we can start a visualisation of the comments and start to understand the data in order to do the empirical research and formulate the hypotheses

## Prompt 3: brief given to the assistant for step 1

> Build step 1 of Kelechi Nwachukwu's PhD technical exercise for Prof Shane McIntosh (Software REBELs, University of Waterloo). Kelechi wants to review this first script before we move on to visualisation and hypotheses.
>
> 1. Find the exact task email in Gmail. Read the full spec and any attachments and follow it exactly (date range, which changes count as "closed", what counts as a comment, output format).
> 2. OpenDev is Gerrit at https://review.opendev.org. Use its REST API (responses start with the )]}' XSSI prefix, which must be stripped). Use Python. Page through results, then fetch per-change comments and change messages. Decide sensibly whether to include both inline comments and review messages, keep them in separate fields, and flag bot/CI accounts so they can be filtered later. Write the reasons in the README.
> 3. Make it polite and reliable: rate limiting, retries with backoff, resumable (cache per-change results so a rerun skips finished changes), progress logging, CLI args for the date range and output path. Output one compressed JSON keyed by change, with change metadata and its comments. Write clean, simple code with small unit tests for parsing (no network calls).
> 4. Do a real test run. Do the full November 2026 run only if it takes a reasonable time; otherwise run a sample and estimate.
> 5. Repo layout: README.md (purpose, setup, how to run, data format, decisions), script, tests, requirements.txt, .gitignore, and an ai-log/ folder holding this task brief as the first prompt plus a short session log. Build it on the box, git init with branch main, and do not commit or push. Copy the folder to Kelechi's Mac. Do not create a GitHub repo yet.
>
> Use British English in the README. Never invent facts about the API; check them live.

## Prompt 4: Kelechi's answers to the review questions

16 December 2026, answering the questions about the first script:

> 1. we focus on closed reports so those that are merged and completed not abandoned

> 2. yes, written review messages count, and those from the change owner,

> 3 should be include

> 4 yes

The questions were: (1) should abandoned changes count as closed, or only merged ones; (2) what should count as a comment, and should the change owner's own comments count; (3) should bot and CI comments, and changes opened by bots, be included; (4) is UTC right for the November limits.

## Prompt 5: brief given to the assistant after the review

> Apply these decisions:
>
> 1. Closed means MERGED only. Drop abandoned changes from the download and the data file.
> 2. A comment = inline comments + written review messages (kind "review"), and the change owner's own comments COUNT.
> 3. INCLUDE bot and CI comments and the bot-opened changes. Keep the author_is_bot flag so we can compare human and bot later, but the main count includes them. Exclude only non-discussion messages: automatic event messages and empty vote-only messages. Decide whether CI result messages count as written review messages and state the choice clearly; lean towards counting them since bots are included, but make the main metric's definition explicit and also give a human-only variant.
> 4. November range in UTC is confirmed.
>
> Then update the script, the data file (regenerate from cache), README, tests and ai-log. Start the visualisation: a separate Python script that makes a few clear plots in figures/ (distribution, log scale, ranked or CCDF plot, human vs bot split, exploratory scatter plots) plus a summary stats table. Write a short data-exploration note with descriptive numbers only and 3 to 5 candidate hypotheses, each tied to a variable we have. British English, plain prose, no em dashes. Sync to the Mac. Do not commit, push or create a GitHub repo.

## Prompt 6: Kelechi's instruction on cleaning and scope

16 December 2026:

> drop the ci messages from the primary count with the before and after count, we want to now clean the dataset now that we have evaluated it a bit. keep the ci noise comparison plot, keep all closed changes inclusive of abandoned and merged , we need to handle zero counts in the comments in our logarithmic graph accordingly by using logx + 1

## Prompt 7: Kelechi's instruction on human and bot classification, RQ2 and the report

16 December 2026:

> We want to classify commits as human vs bot and identify the comments for each review. We are looking at code diff sizes for bots and humans and how that relates to comment volume. That's our second research question; we can start building our report. The first research question is how code review comments are distributed across closed changes and how CI comments affect that

## Prompt 8: Kelechi's addition on labelling commits

16 December 2026:

> can we check per commit and label those as human and bot as well since commits can be created by anyone it would be good to label those as well

The brief for this addition asked for each commit (each patch set or revision, from the ALL_REVISIONS data) to be labelled as human or bot using its uploader and its commit author and committer, recording both and noting if they differ, keeping the per-change owner label, and adding per-change fields for the number of human and bot patch sets and a mixed flag. It also asked for the same bot and CI account identification already built for comments, and for (a) the number of commits labelled human versus bot, (b) which accounts make up most of the bot commits, and (c) whether bot commits differ in diff size from human commits.

## Prompt 9: Kelechi's answers on the open choices

16 December 2026:

> Should the report use the cleaned count of 25,375 everywhere? Yes, use 25,375 everywhere. Should bots be split into two groups in the report? Keep one bot group. 3,940 human commits name an AI tool in their message. How should we treat them? Keep as human, add a separate note. How should each commit be labelled? By git author

## Prompt 10: Kelechi approves aligning the RQ1 bot flag

16 December 2026. Kelechi was offered switching figure 04 and the RQ1 human and bot comment columns from the earlier name heuristic to the full account rule used in RQ2. His reply:

> I do

This approves aligning the RQ1 bot flag with the full account rule.

## Prompt 11: Kelechi asks to split the bot population

17 December 2026, 08:34 SAST:

> we need to split the bot population to see which bots are populating the comments because there are two islands on figure 4 and we need to note which is which combining the bots was not the best idea

## Prompt 12: Kelechi on Zuul linter comments, teim-ci LLM reviews and human CI triggers

17 December 2026, 09:24 SAST:

> Don't make the report yet, just generate the updated graphs while we investigate some discrepancies here,
>
> We wanted to drop the ci messages however I have noticed that Zuul linter and config errors exist here as well as LLM review comments in the teim-ci which should be treated as an ai review buckets, the there are human ci triggers so we should do the same thing we do for the human recheck ones

## Prompt 13: Kelechi's answers on CI triggers and KIRO comments

17 December 2026, 09:40 SAST:

> 1. "Drop bare CI triggers and keep the 96 human triggers that include extra notes or logs."
> 2. "Move the 197 KIRO comments posted from human accounts into the AI review bucket."

## Prompt 14: Kelechi asks about human-only comments on Sword Nimi's changes

17 December 2026, 09:59 SAST (answered inline earlier):

> There is one more thing I want to check. I want to see what the human-only comments on Sword Nimi's changes are; what are the median and Spearman's count?

## Prompt 15: Kelechi asks about iterative reviews, time open and merged vs abandoned changes

17 December 2026, 10:28 SAST:

> What I want to investigate now is how code review comments relate to iterative reviews, code review comments vs time open and patch sets, and how merged and abandoned changes affect comment volumes.

## Prompt 16: Kelechi asks for the full RQ1 to RQ3 report as docx with Holm correction and figure fixes

17 December 2026, 18:00 SAST:

> now i want to compile our report docx with our rq1-3 but in our table we need to apply Holms correction to our p values because otherwise they are misleading we need to see if they still are significant, we want to use Holms so that we use the most strictness. lastly the rq 1 images has clipped text on the right border, update the legend for ci messages,inline linters and bare ci triggers. rq2 should be median comments per bin. rq3 has mismatched whiskers

17 December 2026, 18:00 SAST:

> ensure that we use the baseline number without the full ci in the whole report please

17 December 2026, 18:01 SAST:

> and use the new bot groups and not the collective bot group that we previously used

17 December 2026, 19:43 SAST:

> can we merge Figure 1 and Figure 2 into a single figure then just give me the figure alone

17 December 2026, 20:06 SAST:

> can we merge fig 5 with fig 6 then have primary comments vs. human-only comments as we as diff size for all vs primary comments for all, gimme only the new figure please

17 December 2026, 20:15 SAST:

> Drop panel b fix the tail in c, fix y axis ticks in a

## Prompt 17: Kelechi asks for appendix.md with selected tables

17 December 2026, 20:42 SAST:

> can we create an appendix md with tables, 4, 6, 7, 8, 10, 11, 13, 14, and 15 create that only please

## Prompt 18: Kelechi asks to update the AI log

18 December 2026, 07:40 SAST:

> update the ai log its not updated
