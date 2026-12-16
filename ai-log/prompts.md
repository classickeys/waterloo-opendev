# AI log: prompts

This folder records the use of an AI assistant (Grok Bot) for this exercise, as the exercise asks.

## Prompt 1: task brief from the exercise email

Email from Shane McIntosh <shane.mcintosh@uwaterloo.ca>, cc Georges Aaron Randrianaina, received 15 December 2026 at 16:00 SAST. Subject: Software REBELs @ U. Waterloo (Technical Exercise).

> Dear Kelechi,
>
> Please find the exercise below.
>
> Overview: In this activity, you will examine why certain reports contain several code review comments. You will (1) collect real-world software engineering data, (2) clean and visualize the data set, (3) propose hypotheses for why some reports have several comments, and (4) evaluate those hypotheses against empirical observations.
>
> Steps:
>
> 1. Write a script to download code review comments from OpenDev (https://review.opendev.org). We will focus on closed reports in November 2026.
> 2. Extract the code review comments of each of the reports and visualize the distribution of comment counts.
> 3. Propose hypotheses to explain why some reports receive several code review comments.
> 4. Evaluate those hypotheses by analyzing a few specific cases.
> 5. Write a short report summarizing your reasoning, hypotheses, and findings
>
> Submission Format: We would prefer it if you could host and share your submission on GitHub. Please let us know if this presents an issue for you. In your repository, alongside your code, include the script execution instructions in the README.md file and a zip file containing the discussion per report or a compressed json file. If you choose to use an AI assistant to help, you must include a copy of the prompts and trajectories from your session(s) in your GitHub repository.
>
> Deadline: When you have completed the exercise (within 72 hours of receipt of this email), please send us the GitHub URL for your repository.
>
> All the best,
> Aaron & Shane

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
> 1. Closed means MERGED only. Drop abandoned changes from the download and the data file.
> 2. A comment = inline comments + written review messages (kind "review"), and the change owner's own comments COUNT.
> 3. INCLUDE bot and CI comments and the bot-opened changes. Keep the author_is_bot flag so we can compare human and bot later, but the main count includes them. Exclude only non-discussion messages: automatic event messages and empty vote-only messages. Decide whether CI result messages count as written review messages and state the choice clearly; lean towards counting them since bots are included, but make the main metric's definition explicit and also give a human-only variant.
> 4. November range in UTC is confirmed.
>
> Then update the script, the data file (regenerate from cache), README, tests and ai-log. Start the visualisation: a separate Python script that makes a few clear plots in figures/ (distribution, log scale, ranked or CCDF plot, human vs bot split, exploratory scatter plots) plus a summary stats table. Write a short data-exploration note with descriptive numbers only and 3 to 5 candidate hypotheses, each tied to a variable we have. British English, plain prose, no em dashes. Sync to the Mac. Do not commit, push or create a GitHub repo.
