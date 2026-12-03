---
name: prune-comments
description: Audit the code comments in the current branch's changes or in a path you name, sort each one as tautology, stale, excuse, local why or cross-cutting decision, and propose an action with evidence. Deletes tautologies and stale comments, swaps excuses for an issue reference with a drafted issue, keeps the local why next to its code and drafts an ADR for decisions that span modules. Can propose a ratchet against commented-out code and TODOs without an issue link. Reports and stops for approval, then edits comments only. Never stages, commits, pushes or files issues. Use when the user says "clean up the comments", "audit the comments", "which comments can go", "prune comments", or runs /prune-comments [path or glob].
argument-hint: "[path or glob]"
---

# Prune comments

A comment has to earn its place. One that restates the code costs reading time. A stale one sends the reader the wrong way. An excuse ("temporary", "quick fix") tells the next agent the hack is fine to copy. A comment that gives the why the code can't show is the one worth keeping, and it belongs next to the line it explains. One stop: after the report, before any edit.

## Ground rules

- Read only until the user approves. After that, edit comments only, plus approved ADR files and the approved ratchet. Never touch code.
- Never stage, commit, push, file issues or post anywhere. Draft the issues and ADRs, and the user files and commits them.
- The repo's CLAUDE.md and AGENTS.md override this skill on comment style, TODO format and ADR location.
- Local why-comments stay in code. Never move one to an ADR or delete it to bring the comment count down.
- Never hard-wrap prose in the report.

## Read first

1. The repo's CLAUDE.md and AGENTS.md if present: comment rules, the TODO or issue-reference format, the lint and type-check commands.
2. The repo's review conventions doc if one exists (`docs/plans/review-conventions.md`, `CONTRIBUTING.md`, `docs/**/review*`, `docs/**/conventions*`): any rules about comments.
3. The ADR folder if one exists (`docs/adr/`, `docs/decisions/`, `adr/`, `doc/architecture/decisions/`): read two recent ADRs for the format and numbering. If there's none, say so in one line. Drafted ADRs then go in the report and nothing is written until the user names a location.
4. `git log --oneline -20` for the commit title format.

## Step 1: find the comments

1. Scope: if an argument is given, every tracked file it matches (`git ls-files -- <path or glob>`). Otherwise the current branch. For the base, use the open PR's base (`gh pr view --json baseRefName --jq .baseRefName` if `gh` works), else `git symbolic-ref --short refs/remotes/origin/HEAD`, else ask. Don't assume `main`. Take changed files from `git diff --name-only <base>...HEAD`, `git diff --name-only HEAD` and untracked files from `git status --short`.
2. On a branch, a comment is in scope if the branch adds or changes it, or if the code directly under it changed while the comment didn't. That second case is where stale comments come from.
3. Read each file in full. Count only real comments, using the language's syntax: `#` inside a string, a URL fragment or a CSS colour is not a comment.
4. Leave out: licence headers, generated or vendored files, doc comments that tooling or a public API reads (JSDoc or TSDoc on exports, docstrings, OpenAPI annotations) and type annotations written as comments.
5. Directive comments (`eslint-disable`, `@ts-expect-error`, `@ts-ignore`, `# type: ignore`, `# noqa`, `// prettier-ignore`, `istanbul ignore`) get one check only: is the reason gone? List each one whose reason looks gone. Don't classify them.

## Step 2: classify each comment

Pick one category per comment. Every verdict needs evidence: the code it restates, the grep that shows a name is gone, or the `file:line` that contradicts it.

| Category | Test | Action |
|---|---|---|
| Tautology | Says what the code beside it already says, including a why that a name or type now shows | Delete |
| Stale | Names something `git grep` can't find, describes behaviour the code no longer has, or is commented-out code (git history keeps it) | Delete |
| Excuse | Justifies a shortcut ("temporary", "for now", "quick fix", "hacky but", "should really") and the code is in fact a shortcut | Draft an issue, then swap the comment for a one-line reference to it |
| Local why | A workaround, a magic value, a deliberate oddity, an ordering that matters, anything a careful reader would otherwise "fix" | Keep. Propose a tighter wording if it runs past two lines |
| Cross-cutting decision | A decision that spans modules or limits future design, written at one site | Draft an ADR. Keep a one-line pointer only if the site would still surprise a reader, otherwise delete |

Edge cases:
- An excuse on code that isn't a shortcut is a tautology or stale. Say which.
- A decision tied to one line is a local why, however important it is. An ADR is for decisions a reader needs before touching several places.
- If a comment fits two categories, choose the one with the gentler action (keep over delete) and put it in the questions.
- A TODO with an issue link is a local why. A TODO without one is an excuse.

## Step 3: report, then stop

One section per file, headed with its path, then a table: Line | Comment (first 60 characters) | Category | Evidence | Action. Leave out a file with no comments in scope. Keeps get one line per file ("Keeps: 12, 48, 103"), unless a tighter wording is proposed.

Then:
- **Issues to file:** for each excuse, a title, a body (what the shortcut is, why it's a problem, the proper fix if it's clear, and the condition under which the shortcut can go, worded so it can be checked) and `file:line`, in a code block ready to paste.
- **ADRs to add:** each in the repo's format, with the next free number and the comments it replaces. Where the format has a consequences section, say what would make the decision worth revisiting, if anything would.
- **Directives to recheck:** each one whose reason looks gone, and the command that would confirm it.
- **Lines removed:** the net number of lines the proposed edits remove, in one line.
- **Ratchet:** see below. Leave this section out if nothing qualifies.
- **Questions for the user:** numbered. Judgement calls with two reasonable answers. Give both and recommend one.

End with what changes if the user approves everything, and say nothing has been changed yet. Then stop.

## Ratchet

Only for what can be searched mechanically: commented-out code and TODOs without an issue link. A ban on all comments would also catch the local why-comments this skill keeps.

1. Count the current violations in scope. If there are none, leave the section out.
2. Look for a rule in the repo's own linter first. Check that the rule or plugin exists and supports the installed linter version (the lockfile, then the plugin's docs). Never name a rule from memory. If nothing fits, propose a `git grep` check in the repo's existing check script or CI step.
3. Make it a ratchet: a committed baseline (a count, or a file of the current hits) so only new violations fail, plus how to lower the baseline when a violation is fixed.
4. Show the proposed config or script as code. Add it only after approval.

## After approval

1. Before the first edit, record `git status --short` and `git diff --stat HEAD`.
2. Make only the approved edits. For an excuse, swap the comment for a reference only once the user gives the issue number, in the repo's TODO format (`TODO(#123): <one line>` if there's no house format). Until then, leave the comment and list it as pending.
3. Write approved ADRs at the location the user confirmed.
4. Run both commands again. In code files, the diff should change comment lines only. If a code line changed, undo that edit and say so. Check the diff, don't trust the instruction.
5. Run the repo's lint and type-check on the changed files if the environment allows. A directive removed during the recheck that makes a tool fail goes back. If a run is blocked (sandbox, missing tool), say so and give the exact command.
6. Hand over `git diff --stat`, the issues still to file, and one commit title in the repo's format. Then stop.

## Stop conditions

Stop and ask when: a stale comment shows the code is wrong rather than the comment, an excuse marks a shortcut that looks like a live bug, or a cleanup would need a code change to make the why visible (a rename, an extracted constant). List each one as a separate change for the user. Don't make it here.

## Rules

- Use one simple command per Bash call. No `cd`, loops, `$(...)` or `2>/dev/null`.
- Don't edit this skill's files or offer to, while running it. If the skill got something wrong, say what in one line; the user changes it in the skill's source repo.
