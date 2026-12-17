---
name: kickoff
description: Start a new piece of work in an existing repo from a requirements page or ticket. Reads the requirements, the review conventions and the existing feature to copy, slices the work into independently reviewable PRs, writes the plan to a git-ignored folder and stops for approval before any code. Use when starting a feature, epic or ticket (not for writing the spec itself), or when the user runs /kickoff [requirements URL or ticket key].
argument-hint: "<requirements URL or ticket key>"
---

# Kickoff

Turn a requirements page or ticket into an approved plan of small, independently reviewable PRs. This skill writes no code. It ends with a plan and stops. The `next-pr` skill builds each PR from that plan.

## Ground rules

- Never stage, commit, push or post anywhere (GitHub, issue tracker, wiki, chat). Draft text and give exact commands; the user runs them.
- The repo's `CLAUDE.md` overrides this skill where they conflict. Test commands, container prefixes, migration rules and house style come from there, not from here.
- Check every claim against the code before writing it down, and cite `file:line`. A decision or number the code can't back cites who supplied it: the requirements page, the user (with the date) or you, marked as an assumption.
- If the sandbox blocks something (a tracker the connector can't reach, `gh` without auth, a database or local service), say so in one line and give the user the exact command or the exact thing to paste back. Don't guess around it.
- No AI attribution. Never hard-wrap prose: one paragraph is one line.
- Use one simple command per Bash call. No `cd`, loops, `$(...)` or `2>/dev/null`.
- Ask the user only about decisions that are theirs.
- Don't edit this skill's files or offer to, while running it. If the skill got something wrong, say what in one line; the user changes it in the skill's source repo.

## Steps

### 1. Read the requirements and the epic

- Read the requirements page in full, including inline and footer comments. Comments often hold decisions the body doesn't.
- Read the epic and every child ticket.
- If either is missing or unreachable, ask for it, and ask for the child ticket keys if the connector can't list them. No plan until you have both, or the user confirms there's no epic.
- Summarise the requirements in a short table or list: what changes for whom, what is out of scope, and what the page leaves undecided. To find what's undecided, check the rules against each other: two rules that can't both hold (a conflict), a case no rule covers (a gap) and a term used in two senses or never defined (for example "exactly once" as delivered once or processed once). Each goes into the open-questions table.
- If the work adds or changes a UI flow with more than two states, add a state table from the user's point of view: each state the user can see (for example empty, loading, error, partial, success), the events that move between them, and which the requirements leave undecided. A plain table, not a diagram. Each undecided state goes into the open-questions table.
- For each requirement, note how the finished feature will be shown to work (a test, a manual check, a query). A requirement with no way to check it goes into the open-questions table.

### 2. Read or create the review document

- Find the repo's review conventions (default `docs/plans/review-conventions.md`). Read all of it before planning: its rules shape the slicing.
- If it doesn't exist, offer to create it with the `review-conventions` skill from whatever review notes exist. Don't create it without asking. If that skill isn't installed, note in the plan that there are no conventions yet and carry on.

### 3. Ask for the reference feature key; find and confirm its commits

- Ask the user for a key, constant or class from the existing feature this work resembles. If more than one resembles it, ask for the one they'd hold up as the standard, not just the closest: the plan copies its patterns. For a migration off an old pattern, the reference is code already on the target pattern, or its docs, never the code being migrated; the plan says which is which.
- Find its commits on the default branch with `git log -S '<key>' --oneline origin/<default>` (`-G` for a pattern; `git symbolic-ref --short refs/remotes/origin/HEAD` names the default). Use `--all` only if the feature isn't merged, and drop copies of one commit and commits from the new work. Follow merge commits back to their PRs if useful.
- Show the user the commit list and wait for confirmation before using it. Drop commits they reject.

### 4. Map changes and differences

- From the confirmed commits, list every change the reference feature made, grouped by area (for example schema, API, jobs, config, flags, translations, tests), with `file:line`.
- Then list every place the new work must differ, with `file:line` and the requirement that forces the difference.
- Collect every open question in a table with a status: **Open**, **Answered** (with the answer and date), **Moot**, or **Closed for now** (with the reason). Note which questions block which PR.
- Size the detail to expected pain: how likely a part is to change later, times how hard it is to change once merged. Pin the costly parts down in full (a database schema, a migration, a public API, a stored format); leave cheap-to-change detail (copy, styling, layout) to the build. A small change that is cheap to redo gets a short plan.

### 5. Slice into PRs

Each PR must be reviewable on its own:

- One concern and a small diff. Prove that existing behaviour is unchanged with existing tests, rather than adding new ones for it.
- For a migration off an old pattern, ban it with a check and list today's violations file by file as the check's ignore list. Slice the PRs to shrink that list, and plan them through to an empty list: a half-migrated codebase is worse than not starting.
- Behind a feature flag where one applies, and safe to merge and deploy alone. Plan the flag's removal as the plan's last PR, with a named owner: remove it from the code first, then from the flag platform once that code is in production.
- An independent branch off the main branch by default. Stack only when a PR truly needs another's code, and say why.
- A name that might still change gets one constant, plus, if the repo has feature flags, a flag that stays off in production until the name is final.
- Order PRs by deploy safety (for example a column before the code that reads it), and state each PR's deploy prerequisites. Within that order, make each PR checkable by hand on its own (for example a stub endpoint with fake data, then the screen, then the real data) rather than a layer that can only be tested once later PRs land.
- Mark which PRs can be built at the same time. Two PRs collide when both change the same function, when one changes the signature of a function the other calls, or when both touch a sequence-numbered file (migrations, schema versions), a shared registry (routes, translation files, feature-flag lists, module or DI registration), a lockfile or a generated file. PRs that collide can't be built in parallel; say which goes first. The exception is a clash that is only a sequence number between independent changes: build them in parallel and renumber at merge (the later merge takes the next free number), and say so in both PRs.
- Cap how many of this plan's PRs are open for review at once: the team's limit, or two if there is none. Too many open PRs swamp review bots and CI. A PR past the cap stays unopened at `reviewed` until another merges. If the queue keeps hitting the cap, reslice the plan instead of raising the cap.

For each PR give: branch name, base, scope, files (with the functions or symbols it changes in each), tests, deploy order, **parallel with** (the PRs it can be built alongside, or "none"), the departures from the reference feature a reviewer will ask about, and **the user's piece**: one key decision or piece of code the user writes or chooses themselves. If the repo keeps a human-owned layer (code written to read like a spec, which the user reads and edits by hand, beside agent-written code), put the piece there. When the build reaches it, stop and lay out options instead of writing it.

### 6. Record the practice baseline

- Find the last comparable piece of work (ask if unsure). Count its review comments and review rounds per PR with `gh pr view <n> --json author,reviews --jq '.author.login as $me | [.reviews[] | select(.author.login != $me)] | length'` (the author's own thread replies also show up as reviews) and `gh api repos/{owner}/{repo}/pulls/<n>/comments --paginate --jq '.[] | "\(.user.login)\t\(.in_reply_to_id // "root")"'`, counting only other people's comments. If there's no comparable reviewed work, say so and leave section 5 out.
- If `gh` doesn't work, give the user those commands to run and paste back, and mark the numbers pending. Don't fill them in from memory. If `gh auth status` fails, or a call returns 404 for a repo you know exists, treat `gh` as unavailable.
- After each review round, `answer-review` logs that PR's comments and rounds against this baseline in the session log.

### 7. Write the plan and stop

- Check the plans folder is git-ignored: `git check-ignore -v docs/plans/probe.md` prints the matching rule if it is, and nothing if it isn't. If it isn't, ask the user where to write it (or whether to add it to `.git/info/exclude`) before writing anything.
- Write the plan to `docs/plans/<YYYY-MM-DD>-<ticket>-<slug>.md` in the shape below, and create an empty session log next to it (`<YYYY-MM-DD>-<ticket>-session-log.md`) with a first dated entry.
- Stop. Tell the user where the plan is and what is waiting on them: open questions, the reference commits, the baseline data. **No code until the user approves.** In plan mode, put the plan in the plan-mode file and write it here after approval.

## Plan shape

```
---
title: <ticket> <name>, plan
summary: <one line>
---

# <ticket> <name>: plan

Review conventions for every PR in this plan: <path>.

## 0. Current state (<date>)
<table: PR | branch | what | parallel with | state>, state one of `planned`, `in progress`, `handed over`, `reviewed`, `in review`, `merged` (every PR starts `planned`), then blockers, flags and gates, drafts, and where the session log is. Every session updates this section before ending.

## 1. Requirements summary
<source links, short summary, table of what changes, and the user-facing state table for a UI flow with more than two states: state | how the user gets there | what they see | decided?>

## 2. Open questions
<table: id | question | status | blocks>

## 3. Touch-point map
### What the reference feature changed
### Where this work differs

## 4. PR list
### PR 1: <title>
<branch, base, scope, files, tests, deploy order, parallel with, departures, the user's piece>

## 5. Practice baseline
<table: PR | review comments | rounds>, pending rows marked as such

## Rules for whoever picks this up
- If the plan turns out wrong, fix the plan text and add a dated entry to the session log. Don't work around it silently.
- Don't start a PR out of order. Tick a PR off only when it merges.
- A PR's files in section 4 are its claim. If the build needs a file its entry doesn't list, add the file there before editing it. If another `in progress` PR lists that file, stop and say which goes first.
- Keep at most <cap> of this plan's PRs `in review` at once. The next one stays unopened at `reviewed` until one merges.
- Build only the current PR's scope. The other PRs in this plan are context, not work: don't build ahead or add features nobody asked for.
- Settled decisions are listed in section 2 as Answered. Don't reopen them.
```

The session log is a list of dated entries, newest last, kept verbatim: decisions with who made them, corrections to the plan, PR states, and what couldn't run.
