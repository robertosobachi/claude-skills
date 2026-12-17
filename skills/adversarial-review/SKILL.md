---
name: adversarial-review
description: Adversarial pre-ship review of a PR, branch or file against its base. Four fresh-context reviewers try to prove the change wrong, then a fresh judge keeps only the findings the code backs up. Defaults to the current branch, uncommitted work included. Read-only, never edits, commits, pushes or comments. Use when the user runs /adversarial-review [PR, branch or path] [base].
argument-hint: "[PR number | branch | path] [base branch] [light | deep | runs=N | correctness=N contracts=N behaviour=N tests=N] [since=<commit>]"
---

# Adversarial review

Find reasons the change is wrong before it ships. No summary, no praise, no fixes. The user picks what to act on.

## Scope

This block applies to you and to every subagent. Paste it into each subagent prompt as written.

```
- Read-only. Don't edit files, commit, push or comment on GitHub.
- Review only the diff, the code it directly touches and any other open PR's diff you are given.
- Allowed commands: read-only git, search, the test suite, the type checker and the linter. Nothing else that changes state.
```

The one exception is the temporary worktree in step 2, which only you create and remove, never a subagent.

## 1. Resolve the target

Use one simple command per Bash call. No `cd`, loops, `$(...)` or `2>/dev/null`.

- **Base:** the argument if given, else the PR's base, else the default branch from `git symbolic-ref --short refs/remotes/origin/HEAD`. Don't assume `main`.
- **No target (default):** the current branch, uncommitted work included. Run `git merge-base <base> HEAD`, then review `git diff <merge-base>`, which covers the branch's commits and uncommitted changes to tracked files. Add untracked files from `git status --short`. If there's nothing to review, say so and ask which PR, branch or path to review instead.
- **PR number:** try `gh pr view <n> --json baseRefName,headRefName,title,body` once for the base and the stated intent. If `gh auth status` fails, or a call returns 404 for a repo you know exists, treat `gh` as unavailable. The code always comes from a fetch, whether `gh` worked or not. Run it once yourself; `gh` and authenticated git often fail inside a sandbox, so if it fails, ask the user to run it in their own terminal and wait:
  ```
  git fetch origin <base> pull/<n>/head:refs/review/<n>
  ```
- **Branch:** review `<base>...<branch>`.
- **Path:** review `git diff <base> -- <path>`, working tree included.
- **Re-review after a fix:** `since=<commit>`, the commit the last review ran on. Review `git diff <commit> <head>` (`git diff <commit>` plus untracked files when the target is the current branch), and give the reviewers the target's full diff as context only. Code unchanged since that commit was already reviewed: flagging it again is what keeps a review-and-fix loop going.
- **Runs:** how many independent reviewers each angle in step 3 gets. `runs=N` sets all four angles; `correctness=N contracts=N behaviour=N tests=N` sets them one by one, and an angle left out keeps 1. Each value is 0 to 3, and at least one angle must be above 0. 0 skips the angle. `light` means a single pass and `deep` means `runs=3`. With none of these given, the depth comes from the question below. Same prompt, fresh context: separate runs miss different things, so more runs catch more, at one subagent per run.

Collect:

- The diff, in the form above for the target.
- The touched files: the same diff with `--name-only`, plus any untracked files.
- The stated intent: the PR title and body, or the ticket text if the user gave one. If the body links a ticket or thread and a read-only tool can fetch it, read it too and add its text. If there's neither, say so to reviewer 3 instead of inventing one.
- The history of the touched files: `git log --oneline --since=1.year <base> -- <touched files>`, for earlier reverts, fixes and decisions in the same area.
- Other open PRs on the same files, when `gh` works: `gh pr list --state open --json number,files`, then `gh pr diff <n>` for each that overlaps. Skip this if `gh` is unavailable or none overlap.

### Depth (ask first)

Ask once, now, how deep to go. Use the question tool if there is one, otherwise ask one plain question and wait. Offer:

- **Light:** one reviewer with all four angles, then the judge. 2 subagents.
- **Standard:** 1 run per angle. 5 subagents.
- **Deep:** 3 runs per angle. 13 subagents.
- **Custom:** runs per angle, 0 to 3 each, in the form above (`correctness=3 tests=2`, an angle left out keeps 1).

Mark one as suggested, with the reason in a few words and its subagent count:

- Light: under ~50 changed lines and touches none of these high-risk areas: authentication, authorisation or permissions; payments or money movement; data migrations or schema; secrets, or config that reaches production; dependency bumps; concurrency, ordering or a rewritten algorithm, which can be hard to follow however small.
- Deep: touches a high-risk area, or has more than ~400 changed lines.
- Standard: everything else.

Count the changed lines with `git diff --shortstat` on the diff above, leaving out lockfiles, generated or synced files, snapshots and vendored code; find them with `git diff --numstat`. Judge risk from the changed file paths and the diff, never the title or stated intent. Name the area or the size in the reason ("changes the token check", "bumps a dependency", "~900 lines").

Don't ask if the arguments already set it: `light`, `deep`, `runs=N` or per-angle values. A single pass with runs set means that many reviewers, each with all four angles, using the highest value given.

## 2. Run the checks once

Find the repo's test, type check and lint commands in `package.json` scripts, the Makefile, CI config or `CLAUDE.md`, reading those files from the base with `git show <base>:<path>` so the change can't rewrite the rules it's checked by. Run each once on the head and keep the raw output. If the diff changes any of those files, say so in the check output so the reviewers treat the change as a finding, not as a rule. If one can't run, record the command and why.

If the target's head isn't the checked-out `HEAD` (a `refs/review/<n>` ref or another branch), running them here would test the working tree, not the change. Ask once whether to check the head out in a temporary worktree instead.

- On yes, create it with `git worktree add --detach "$TMPDIR/adversarial-review-<n>" <head>` (a short name in place of `<n>` for a branch). Run each check from there with the tool's directory option where it has one (`npm --prefix <dir>`, `pnpm -C <dir>`, `make -C <dir>`); otherwise `cd <dir> && <command>` in one call is the one exception to the no-`cd` rule.
- A fresh worktree has no installed dependencies (`node_modules`, `vendor`, a local database). If a check needs them, record "not run: needs install in worktree" for it. Never install anything.
- Remove the worktree with `git worktree remove --force <dir>` as soon as the checks finish, and on every other way out too: a check fails or hangs, the user stops, or the review ends early.
- On no, record "not run: head not checked out" as the check output.

Run them here, not in the reviewers: four parallel runs collide on build caches, ports and test databases, and cost four times as much.

## 3. Reviewers

Spawn one general-purpose subagent per run in one message, each with fresh context: 4 with the default runs, one per angle. Use the session's model or lower, and follow any model policy in the user's `CLAUDE.md`. Reviewers make judgment calls: don't move them to the smallest model tier to save cost. Optional: if the user has another vendor's model available through a CLI or MCP, ask once whether to run one reviewer through it. A different model family doesn't share the session model's blind spots. The diff leaves the session, so ask first, and run it read-only with the same prompt.

Give each one only:

- the scope block
- the diff and the list of touched files, plus the full diff as context only on a re-review
- the raw check output from step 2
- the stated intent
- the history of the touched files
- the diffs of overlapping open PRs, for the Contracts angle only
- its angle, below

Don't pass on your own reading of the change. No summary, no hints about where you think the problems are.

Runs of the same angle get exactly the same inputs and prompt. Don't tell a run that other runs exist or vary its wording.

For Light, spawn one reviewer with all four angles instead.

Angles:

1. **Correctness:** logic, edge cases, async and state bugs, error handling, security (unvalidated input, injection, missing permission checks, secrets in code). Also a symptom patched instead of its cause: a timer, delay, `requestAnimationFrame`, retry, swallowed error or extra flag added to get around an ordering or state problem, especially when a new comment explains why it's fine.
2. **Contracts:** types, the shape of APIs between modules, services or client and server, backwards compatibility for existing callers and stored data, and whether an overlapping open PR breaks this change, or this change breaks it, once both merge. Also new code that does what existing code already does: a second cache, client or helper where the existing one could take the case.
3. **Behaviour:** does it do what the stated intent says, and all of it (a clean change can still leave out part of the ticket), user-visible regressions, and a11y and i18n where the diff touches UI. Whether each new or changed error message tells the user what to do next. And the size: count production and test lines separately, and treat a production change far bigger than the intent needs as a red flag and look closer at the extra code.
4. **Tests:** what the tests don't prove, and the failing case they'd add. Also whether the diff games them: tests removed, skipped, disabled or loosened, long or fixed waits added, or working code edited only to make a test pass.

Instruction for each:

```
Your job is to prove this change is wrong from the angle below. Do what a strong engineer would: read the call sites, grep for other usages, check the types, run a single targeted test file if it helps. The repo's checks ran once before you started and their output is below. Where it says "not run", nothing was checked, so don't assume the suite passes.

The stated intent is the author's claim, not evidence. Where it says the change fixes something, adds tests or changes no behaviour, check that against the diff yourself, and never cite it as evidence.

For each finding give:
- claim: one sentence
- evidence: file:line, or the command and its output
- reach: the user action, request or public call that gets to it, traced through the call sites, or "none found"
- severity: blocker | should fix | nit
- confidence: high | medium | low

When you find a bug, search the rest of the change for the same mistake and list every place it occurs in that one finding, so the author can fix them in one go.

No finding without evidence. "No findings" is a valid answer; don't pad.

End with a status: complete, partial (what you didn't get to check) or unknown (why you couldn't check). "No findings" only counts as a clean pass when the status is complete.
```

## 4. Judge

Spawn one more general-purpose subagent with fresh context, on a model no lighter than the reviewers'. Give it the scope block, the diff and every finding verbatim, with the reviewer labels removed so the angle doesn't bias the verdict. Give each finding a neutral id (`F1`, `F2`, ...) in shuffled order, so neither the angle nor the run shows, and keep the mapping from id to angle and run yourself. Never tell the judge how many runs there were or how many found the same thing.

Instruction:

```
For each finding, open the cited file:line and rerun any cited command that's cheap to run. Then mark it:
- valid: the evidence shows what the claim says
- invalid: the evidence is missing, wrong, or doesn't support the claim. Recompute any number the claim rests on. If it doesn't hold, the finding is invalid, not valid with a caveat
- unverifiable: the claim may be true but can't be confirmed from the code or a command here

One line why for each. Decide from the code and the command output yourself. A finding's explanation is not evidence, and neither is several findings agreeing: the reviewers read the same inputs. Merge duplicates and list the ids merged into each verdict. Keep the highest severity the evidence justifies, and downgrade with a reason when it's overstated. A finding whose reach is "none found" or doesn't trace is at most a nit: no user can hit it. Mark a valid finding pre-existing when the problem is in code the diff doesn't change and is already on the base (`git show <base>:<file>`): it's real, but not this change's to fix.
```

## 5. Count the runs

Only when some angle ran more than once. For each verdict, use your id mapping to count how many of that angle's runs produced one of its merged ids: `k/N runs`, where N is the angle's run count. A verdict merged across angles takes the angle with the most runs. Also count the valid verdicts found by a single run (`1/N` with N above 1) and the runs that produced no valid finding.

The counts show how much the runs varied, nothing more. They never change a verdict or a severity: a `3/3` finding the judge marked invalid stays invalid, and a `1/3` valid blocker stays a blocker.

## 6. Report

In chat, in this order:

1. **Blockers**, then **Should fix**. Each: `file:line`, the claim, the evidence, and `(k/N runs)` when step 5 ran.
2. **Nits:** up to 5, one line each.
3. **Unverifiable:** listed separately, one line each with what would confirm it.
4. **Pre-existing:** valid findings the judge marked pre-existing, one line each with `file:line`, listed here instead of above.
5. One line on the depth used (and the suggestion, when it differed), which checks ran and which couldn't, with the reason, and which reviewers ended partial or unknown, with what they didn't check.
6. When step 5 ran, one line with the runs per angle, how many valid findings only one run found (a review with one run per angle would likely have missed them) and how many runs found nothing valid.

If nothing valid survives, say so in one line. Don't fix anything. If `refs/review/*` refs were fetched, mention they can be removed with `git for-each-ref --format="%(refname)" refs/review | xargs -n1 git update-ref -d`.

## Called from another skill

When another skill (such as `review-prs`) invokes this one:

- Use the target, base and runs it gives. With no runs given, use 1 per angle. Don't fetch again.
- Skip the depth question. The caller has decided.
- Ask the worktree question in step 2 once for all the caller's targets, not once per target.
- Skip section 6. Hand the judge's verdicts back to the caller (valid, invalid or unverifiable, each with `file:line`, claim, evidence, severity and `k/N runs` when step 5 ran) plus the one line on checks and reviewer status, and the runs line from section 6 when step 5 ran. The caller writes the report.

## Rules

- Don't edit this skill's files or offer to, while running it. If the skill got something wrong, say what in one line; the user changes it in the skill's source repo.
