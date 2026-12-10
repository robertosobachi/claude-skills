---
name: friction-log
description: After a PR ships, draft issues for what made the work hard (slow or flaky checks, missing seed data or scripts, unclear conventions, context that was read and not needed), each with evidence from the session, the PR, its review threads and CI. Or group existing friction issues into proposed fix PRs, one per shared cause. Drafts only, never files issues or opens PRs. Use when the user says "friction log", "what made that hard", "after merge, what should we fix", "after shipping, log the friction", "group the friction issues", or runs /friction-log [PR number, URL or "group"].
argument-hint: "[PR number, URL or \"group\"]"
---

# Friction log

Agents and people work around what made a job hard and move on, so the cause stays. Right after a PR ships is when the evidence is freshest. Two modes. **Log** drafts friction issues for the work just shipped. **Group** batches friction issues already filed into proposed fix PRs. Both end in text for the user to file or build.

## Ground rules

- Read only. Never file issues, open PRs, comment, edit files, commit or push. Draft everything for the user.
- The repo's CLAUDE.md and AGENTS.md override this skill on issue format, labels and where friction goes.
- Every item needs evidence: a command and its time, a `file:line`, a review thread, a CI log line. No evidence means a question for the user, not an item.
- Friction is about the code base, tooling, docs and process, never about a person.
- Never hard-wrap prose.

## Read first

1. The repo's CLAUDE.md and AGENTS.md if present: issue format, labels, the check commands.
2. `git log --oneline -20` for the title format.
3. If `gh` works (try once, `gh auth status`), `gh issue list --label friction --state open --limit 100 --json number,title,body`. If there's no such label, ask which label or folder holds friction notes. If `gh` is unavailable, use git alone and ask the user to paste existing notes for Group.

## Mode 1: log

1. Find the shipped work: the argument, else the current branch's PR (`gh pr view --json number,title,baseRefName,body`), else the user's last merged one (`gh pr list --state merged --author @me --limit 5 --json number,title,mergedAt`, newest `mergedAt`). Take the diff, the commits, the review threads and the CI runs.
2. Collect what made it hard, from the session first, then the PR:
   - Checks that were slow, flaky or failed for a reason unrelated to the change
   - Setup that took hand work: seed data, accounts, environment, a workflow to click through again
   - A convention or doc that was missing, stale or wrong
   - Context read and not needed: files or docs opened that the work never used, and what would have pointed straight to the right ones
   - A tool, script or error message that cost a retry
   - Waiting on process rather than compute: access that arrived late, a release step done by hand, an approval that sat unreviewed. Evidence is the timestamps.
   If this session didn't do the work, say so and ask whether a transcript or trace of that run was saved. If one was, read it as the session; if not, the context item needs the user.
3. Drop anything with no evidence, anything already covered by an open friction issue (name the issue), anything the PR itself fixed and deliberate gates (a required review, a checklist, a confirmation step). If a gate is undocumented, draft the docs gap instead.
4. Draft one issue per cause, not per symptom. Each has a title and a body (what happened, the evidence, what it cost, the smallest fix that would stop it).

## Mode 2: group

1. Take the open friction issues from the list above, or from what the user pasted.
2. Cluster them by shared cause or shared files. One cluster becomes one fix PR. A cluster of one is fine.
3. For each cluster propose a PR title in the repo's format, the issues it closes, the change in two lines and the files likely touched (checked with `git grep`, not guessed). Put issues that recur or cost the most first.
4. List what you left out and why: too vague, needs a design call, already fixed in the code.

## Hand over

Log: the issues in code blocks ready to paste, then **Questions for you** for anything without evidence. Group: the clusters in order, then the leftovers. If there's nothing, say "No friction found" and why in one line.

Say nothing has been filed or opened. Then stop.

## Rules

- Use one simple command per Bash call. No `cd`, loops, `$(...)` or `2>/dev/null`.
- Don't edit this skill's files or offer to, while running it. If the skill got something wrong, say what in one line; the user changes it in the skill's source repo.
