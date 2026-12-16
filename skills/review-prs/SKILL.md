---
name: review-prs
description: Light, unblocking review of one or more GitHub PRs, stacked ones included, or of a local branch with "quick [head] [base]". Gives a merge verdict, an approval trade-off and short, emoji-led, paste-ready comments anchored to the lines they belong on, a short closing comment and a denser reviewer note saying what the PR does and why it's safe, with the evidence behind it, applying the repo's own CLAUDE.md, AGENTS.md and review conventions. Can add an adversarial-review pass. Never posts anything. Use when the user pastes PR URLs (or a local head ref and base) and says "review these PRs", "review PR [url]", or runs /review-prs.
argument-hint: "[PR URLs | quick <head> <base>]"
---

# Review PRs

Review the PRs the user pastes so they can move forward. The user posts everything themselves, by copying each comment and pasting it on its lines in GitHub, so they read every word they post. Never comment, review, approve, or push, and never give commands that post for them.

## 1. Get the code

If the user gives a local head ref and base instead of PR URLs (`/review-prs quick <head> <base>`), skip the rest of this section. Review it as one PR with that head and base, named by the head ref. This mode needs git alone.

Find the default branch with `git symbolic-ref --short refs/remotes/origin/HEAD` (`<default>` below).

`gh` gives each PR's base, title, body, comments and CI status, never its code. Try `gh pr view <n> --json number,title,body,baseRefName,headRefName,isDraft` once. If `gh auth status` fails, or a call returns 404 for a repo you know exists, treat `gh` as unavailable. The code always comes from a fetch, whether `gh` worked or not. Run it once yourself; if it fails, ask the user to run it in their own terminal (fill in the default branch and PR numbers) and wait:

```
git fetch origin <default> pull/<n>/head:refs/review/<n> [pull/<m>/head:refs/review/<m> ...]
```

`gh` and authenticated git often fail inside a sandbox, so don't spend more than one attempt on either.

Skip draft PRs unless the user asks for them.

## 2. Map the stack

For each PR, find its base: `origin/<default>`, or the PR below it for stacked PRs. Confirm with `git merge-base --is-ancestor <base> <head>`, then list `git log --oneline <base>..<head>` and `git diff --stat <base>...<head>`. Write refs out explicitly and don't rely on word-splitting a variable (zsh doesn't split).

Review each PR only against its own base so a change is never flagged twice.

## 3. Adversarial pass (ask first)

Ask once, now, before reviewing, whether to add an adversarial pass and how deep. Use the question tool if there is one, otherwise ask one plain question and wait. The pass runs four reviewer angles (correctness, contracts, behaviour, tests) and a judge. The same prompt finds different things in separate runs, so running an angle more than once catches more, at one subagent per run. Offer:

- **None:** no adversarial pass.
- **Standard:** 1 run per angle, 5 subagents per PR.
- **Deep:** 3 runs per angle, 13 subagents per PR.
- **Custom:** runs per angle and per PR, 0 to 3 each, in the `adversarial-review` form (`#123 correctness=3 tests=2`, an angle left out keeps 1).

In the question, give a suggestion per PR with the reason in a few words, and the total subagents for the suggestion:

- Skip: under ~50 changed lines and touches none of these high-risk areas: authentication, authorisation or permissions; payments or money movement; data migrations or schema; secrets, or config that reaches production; dependency bumps; concurrency, ordering or a rewritten algorithm, which can be hard to follow however small.
- Deep: touches a high-risk area, or has more than ~400 changed lines, counted as in "Size" in section 4.
- Standard: everything else.

Judge risk from the changed file paths and the diff, never the PR title. Name the area or the size in the reason ("changes the token check", "bumps a dependency", "~900 lines"). Don't ask if the request already answers it: "with adversarial review", "adversarial" or "go deeper" mean the suggestions as given, "deep adversarial" means Deep for every PR, and "quick" or "just a light review" mean None.

Unless the answer is None, run it after your own review in section 4, so your reading isn't shaped by its findings.

- Skip the PRs marked Skip, and say so in one line, unless the user picked a depth for them.
- For each remaining PR, invoke the `adversarial-review` skill with the PR's head ref from section 2 (`refs/review/<n>` when it was fetched) as the target, that PR's own base from section 2 (the PR below it for stacked PRs), so nothing is flagged twice across the stack, and the runs chosen for it. Pass the PR title and body as the stated intent when you have them.
- Treat the judge's verdicts as candidates for section 4, not as comments:
  - valid blocker: 🔴 if it meets the blocking list in section 4. Re-read the cited line first.
  - valid should fix: 🔴 only if it meets that list, otherwise a 💡 that counts towards the 2 suggestions per PR.
  - nit: drop.
  - unverifiable: ❓ only if the answer would change the verdict, otherwise drop.
  - invalid: drop.
- Merge with your own findings. When both found the same issue, keep one comment and say in its `Why:` note that the judge confirmed it, with its evidence.
- When an angle ran more than once, add `found by k/N runs` to the `Why:` note of each comment that came from the pass. It's for the user only and never changes the emoji: the judge's verdict and the blocking list decide that.
- Write every comment yourself under "Writing comments". Don't paste adversarial-review wording through.

## 4. Review

- **Repo standards.** Before reading the diff, find the files that set this repo's rules:
  - `CLAUDE.md` and `AGENTS.md` at the root and in any changed file's directory or its parents. Read them at the PR head, not the working tree: list with `git ls-tree -r --name-only <head>` and read with `git show <head>:<path>`.
  - the review conventions doc at `docs/plans/review-conventions.md`, if it exists. It's usually git-ignored, so read it from disk.

  Pair each file with the changed files it governs. A nested file covers its own subtree. A root file and the conventions doc cover the whole repo, unless a rule names paths. Judge each changed file only against its paired rules. Never apply a rule from another repo, an earlier review or memory, even when it looks like it should hold here.
- **Test rules.** If the PR changes test files, read `../review-tests/references/test-rules.md` relative to this skill's base directory. If it isn't there, skip this bullet and say so under "Checked". Apply only these rules, to changed or added examples, by reading the code, never by running it:
  - 2.6: can the assertion go red? Trace setup to the asserted line for an early return, flag, env value or skipped call that makes it pass for nothing.
  - 1.1 and 2.3: the name claims more than the body asserts.
  - 1.3: a bare count (`.twice`, `toHaveBeenCalledTimes(2)`) where the behaviour has a hidden variant the assertions don't settle.
  - 2.1 and 2.2: a deleted test whose guarded behaviour is still in the code.

  Leave the other rules to the author. A test finding is a 💡 that counts towards the 2 per PR. It's a ❓ when the PR's main claim rests on a test that can't go red, and 🔴 only when it fits the blocking list below. Cite the rule number in the `Why:` note. The repo's own rules win where they disagree.
- **Previous comments and CI.** If `gh` worked in section 1, read the comments already on each PR (`gh pr view <n> --comments` and `gh api repos/{owner}/{repo}/pulls/<n>/comments`) and its checks (`gh pr checks <n>`). Don't raise a point someone already made. If an open thread still applies to the head, it still counts towards the verdict, but mention it in a `Why:` note or the checked bullets, not as a new comment. A failing check counts towards the verdict like a blocker: name it in the final comment's `Why:` note. A passing check settles only what it runs: after a green type check, lint or build, don't spend the review on type errors, style or whether it compiles. Spend it on what no check sees, such as callers the tests don't reach or a test that can't go red.
- **Review history.** When a PR already has reviews, fixes added as new commits let the next review read only what changed. Amending or force-pushing hides that and means reading the whole PR again. If the history has to be rewritten, every review comment should at least have a reply or a reaction. Only check this when `gh` worked and the PR has a submitted review by someone other than its author. Skip it in `quick` mode.
  - List the reviews with `gh api repos/{owner}/{repo}/pulls/<n>/reviews`. Keep those not by the author and not `PENDING`, and take each one's `commit_id`.
  - For each reviewed commit, run `git merge-base --is-ancestor <commit_id> <head>`. A non-zero exit, a missing commit included, means the history was rewritten after that review.
  - From the review comments already read under "Previous comments and CI", count the unanswered ones: top-level comments (no `in_reply_to_id`) with no reply and a `reactions.total_count` of 0.
  - Don't count the rewrite when a paired `CLAUDE.md`, `AGENTS.md` or the conventions doc asks for rebasing or squashing. Unanswered comments still count.
  - New commits only: nothing to say. Rewritten with at least one unanswered comment, or rewritten on a PR over ~400 changed lines (counted as in "Size"): one 💡 comment anchored `PR history`, never inline, e.g. `💡 Fixes as new commits would let the next review check just what changed. Two earlier comments still have no reply.` Its `Why:` note names the review whose commit is gone from the history, the unanswered count and how it was checked. Otherwise, a rewrite goes under "Checked" only.
  - It's never blocking and doesn't count towards the 2 suggestions.
- **PR description.** Only check this when `gh` worked in section 1. Skip it in `quick` mode. Read the body fetched in section 1 and check two things:
  - Matches the diff: it doesn't claim files, scripts, behaviour or platforms the diff doesn't have, and doesn't leave out a change a reviewer would need to know about (a second platform, a migration, a flag). Follow the diff, not the description, and verify every mismatch against `git diff --stat <base>...<head>` before raising it, and against the diff itself for a claim about behaviour.
  - Says why: someone who hasn't opened the ticket can tell what problem or goal the PR serves from the description alone. A link to the ticket doesn't count as the why.

  Don't comment on template checkboxes, formatting, length or writing style. One 💡 comment anchored `PR description`, never inline, covers both checks, e.g. `💡 The description says what's added but not why. A short line on the goal would keep that context after the ticket changes.` or `💡 The description still mentions a revoke script that isn't in the PR.` Make it a ❓ only when the mismatch hides real scope, for example the description says one platform and the diff touches two. Its `Why:` note says what the description claims, what the diff shows and where the goal actually lives (ticket key, Slack thread). It's never blocking and doesn't count towards the 2 suggestions.
- If the diffs total under ~1000 lines, read them yourself. For bigger ones, use one subagent per PR, on the session's model or lower, and follow any model policy in the user's `CLAUDE.md`. Finding problems is a judgment call: don't move these subagents to the smallest model tier to save cost. Subagents return findings with `file:line` and evidence, not comment text. You write every comment and note yourself, following "Writing comments".
- Blocking issues: bugs, crashes, data loss, security, broken build or tests, callers broken by removed or renamed symbols, a clear break of a rule in a paired `CLAUDE.md` or `AGENTS.md`, or a PR too big to review that can be split ("Size" below). A conventions doc rule is blocking only when the break also fits this list, otherwise it's a suggestion.
- Non-blocking suggestions: at most 2 per PR, only where a user or the next developer would notice the difference (clearer code, a missing test for a case that matters, a simpler way to do the same thing). Skip pure style and naming preferences. A test name that claims more than its body checks isn't a preference.
- Verify every candidate issue before reporting it: grep for callers of removed symbols, read the implementation behind any new wrapper, and compare behaviour with the existing implementation when a PR claims parity with it (another platform, module or service). Turn anything uncertain into a short question, not a blocker, and only when the answer would change the verdict, otherwise drop it. A 🔴 or ❓ on a sound PR costs the author time the way a miss costs the user.
- **Size.** The AI review adds to a human review and doesn't replace it, so size matters even when the code looks fine.
  - Count the lines added and removed against the PR's own base, leaving out lockfiles, generated or synced files, snapshots and vendored code. Take the totals from `gh pr view <n> --json additions,deletions` when `gh` works, otherwise from `git diff --shortstat <base>...<head>`. Find the files to leave out with `git diff --numstat <base>...<head>`, not the PR's `files` list, which stops at 100 files.
  - Under ~1000 lines, only flag a PR that mixes unrelated changes (a feature, a refactor and a dependency bump together), with a `Size:` line that proposes the split. It isn't blocking.
  - Over ~1000 lines, it's too big for one human review. Spawn one subagent per such PR to check whether it can be split, on the session's model or lower, following any model policy in the user's `CLAUDE.md`. It works from commits and file stats, so it doesn't need the top tier. Give it the head and base refs, the PR title and body, `git log --oneline <base>..<head>` and the numstat. It returns findings, not comment text: whether the PR splits into smaller PRs, on their own or stacked; the split as 2-4 chunks in stack order, each named by commit range or paths; what share of the lines is new tests, images or other assets; and any reason the description gives for not splitting. Common splits: a refactor or moved code first, tests for existing behaviour first, separate platforms or packages apart, unfinished parts behind a feature flag.
  - If it can be split, it's blocking and the verdict is ❌ Not yet. Write one 🔴 comment anchored `PR size` instead of `path:line`, never inline, that names the split, e.g. `🔴 This is too big for one careful review and splits cleanly: the move first, then the new screen.` The `Why:` note gives the line count, what was left out and the chunks.
  - If it can't be split, or most of the lines are new tests, images or other assets, it isn't blocking. Say why in one `Size:` line under the verdict, e.g. `Size: big, but most of it is images and the logic change is small` or `Size: big, mostly new unit tests`. It doesn't count towards the 2 suggestions.
  - If the PR description, or the author in a comment read under "Previous comments", explains why it can't be split, accept that reason and treat it as not blocking.
- Check across the stack: a later PR relying on something missing earlier, or an earlier PR that stays broken until a later one lands. For PRs in the set that don't stack, check whether they disagree in intent even though each merges and passes alone (one moves invoice totals to cents while another changes the report that reads them). When the PRs make up one piece of work, add one `Set:` line under the verdicts: whether the set can go in as a whole, and any ✅ PR that's wasted if a blocked one never lands. It doesn't change any PR's own verdict.
- **Other open PRs.** When `gh` worked, run the same intent check against open PRs outside the set. List them with `gh pr list --state open --limit 100 --json number,title,files` and take only those that change a file a reviewed PR changes. Fetch each as in section 1 and read only the shared files. Sharing a file isn't a finding. Raise a real clash, one PR undoing or breaking what the other relies on, as a ❓ naming the other PR, with both lines in its `Why:` note. It doesn't count towards the 2 suggestions. Skip it in `quick` mode.
- **Reviewer note checks.** These feed the reviewer note in section 8, one evidence line each. Most reuse checks above. Mark each OK, Concern or Not checked as you go, and only mark OK what you actually checked.
  - **Intent.** The PR description check above covers title, body and whether the diff does what they say, anything in the diff they don't describe included. If the title or body links a ticket (Jira, Linear or similar) and a connector for that tracker is available, read it and compare it with the diff too. Otherwise the ticket is Not checked.
  - **Context.** The base from section 2. Child PRs: with `gh`, list the open PRs based on this one with `gh pr list --base <headRefName> --json number,title`. When one PR in the stack or set is easier to follow after another, say which to read first. Classify the change as moved or ported, refactor, behaviour change, new code, or a mix, from the diff, not the title. Unrelated changes mixed in come from "Size".
  - **Correctness.** For moved or ported code (another file, module or language), compare the removed logic with the added logic branch by branch: conditions, early returns, defaults, order of calls. "Mostly moved" is where small behaviour changes slip through. Any difference is a candidate issue under the rules above, never a silent OK. For new behaviour, follow the failure paths and the empty, missing and repeated inputs. For tests, list the new or changed ones, which branches of the logic they cover and which they don't. CI comes from "Previous comments and CI".
  - In `quick` mode or without `gh`, the description, ticket, child PRs and CI are Not checked.

## 5. Report (in chat)

Keep it short enough to read at a glance: about one screen per PR, not counting the paste-ready comments. Cut before adding.

1. **Verdict.** One line per PR: `#<n> <title>: ✅ OK to merge | ⚠️ Merge after fix | ❌ Not yet`, in a small table if there are several. Under a PR with a non-blocking size note from section 4, add its `Size:` line. A blocking split goes in the 🔴 `PR size` comment instead.
2. **Comments.** Under it, paste-ready comments if there's anything to say, written as in "Writing comments" below. List 🔴 first, then ❓, then 💡. Each comment uses this shape:

   ```
   `path:line` or `path:start-end`
   > 🔴 <paste-ready comment>

   Why: <for the user, never pasted>
   ```

   The anchor tells the user where to paste the comment in GitHub's Files changed view:
   - The path is relative to the repo root. Line numbers are from the head version, the new side of the diff, so they match what GitHub shows.
   - When the point is about more than one line (a block, a function, a condition spread over lines), give the range that covers exactly that block, e.g. `src/cart/total.ts:90-100`, so the user can select it before commenting. A single line only when the point is about one line.
   - When the lines are outside the PR's diff (a caller the PR doesn't touch), add `(outside the diff, post as a PR comment)` after the anchor. GitHub only takes inline comments on lines in the diff.
   - A blocking size comment from section 4 is anchored `` `PR size` (post as a PR comment) ``, a review history comment `` `PR history` (post as a PR comment) ``, a description comment `` `PR description` (post as a PR comment) ``.

3. **`Why:` notes.** For the user only. Every comment gets one, the final comment included. In a few plain sentences, say what you found, how you checked it (callers grepped, implementation read, compared with the other platform) and what happens if it's ignored. When the comment rests on a repo rule, name the file it came from. This is where the technical detail and evidence go, so the comment itself can stay short. Write it so the user could defend the comment if the author pushes back. For an inline comment, also answer what the author is likely to ask:
   - What each named thing is: the class or file, what the user sees on it, and when it counts as open or active (still in memory, on the navigation stack, or actually visible).
   - When it happens: the exact trigger and input kind.
   - Why it happens, and how often.
   - For a code-read 💡 or ❓, the possible fix, held back from the comment.

   End it with a `Reply if asked:` line, one or two sentences the user can post if the author asks why. The final comment's `Why:` note stays one line, as section 7 says.
4. Suggestions alone never move a PR off ✅.
5. **Checked.** At most 4 short bullets, for the user, on what was checked, the limits (no CI status or existing comments without `gh`, nothing built locally), and which standards files were read, or that there were none. Say whether the test rules were applied, or why not (no test files changed, `review-tests` not installed). Say whether the review history was checked, or why not (no earlier reviews, no `gh`, `quick` mode), and name any rewrite that didn't get a `PR history` comment. Say whether the PR description was checked, or why not (no `gh`, `quick` mode). Say how many other open PRs shared files with the set, or why they weren't checked. When a search found nothing (no other callers, no other readers of a changed field), say none were found in the places searched and name them, here and in any `Why:` note, never that none exist. Checks specific to one PR go in its evidence block under the reviewer note (section 8), not here.
6. **Adversarial pass.** If section 3 ran, one bullet per PR: the pass ran or was skipped (and why), the runs per angle, how many findings were kept and dropped, and which checks ran. When an angle ran more than once, add how many kept findings only one run found.
7. **Cleanup.** One line: mention that `refs/review/*` can be removed with `git for-each-ref --format="%(refname)" refs/review | xargs -n1 git update-ref -d`.
8. **Final comment.** Close the report with the final comment for each PR (section 7). It's always included, not only when asked. The comment is quoted, under a `Final comment #<n>` line, and its `Why:` note sits under it, outside the quote, so the user can copy the comment by itself.
9. **Reviewer notes.** After everything else, a separate block under its own `## Reviewer notes` heading, so it reads as a second message: the reviewer note and its evidence for each PR (section 8). Always included.

### Writing comments

Applies to every comment, the final one included, except where section 7 says otherwise: the final comment opens with a varied approval phrase on ✅, can be written in the first person and says in plain words what the PR does and that it can go in. The reviewer note has its own shape, in section 8.

- Start with one emoji, then the text:
  - 🔴 must fix before merge (a real bug, crash, data loss, broken build)
  - ❓ question, when something couldn't be verified
  - 💡 suggestion, non-blocking, fine to skip or do later
- Say why, not what. The author can see the code, so don't describe what it does or restate the diff. Say what happens to a user or the next developer if it stays as it is, then the fix in a few words, except in a code-read 💡 or ❓ (below).
- Name the trigger: what the user does and the exact kind of input (deep link, universal link, push tap, cold start), never "a link comes in". When only some kinds are affected, check which in the code and name those.
- Don't walk through the internals (call chains, render cycles). When the symptom alone would make the author ask why, add one short clause of cause in plain words ("as that screen's router tries them first"). The rest goes in the `Why:` note.
- Seen or read. A 💡 or ❓ about something seen happening (a CI check, a test that exercises it, a run) states it plainly. One that comes only from reading the code opens with "From reading the code" (adding "it looks like" when the words allow) and ends by asking the author to confirm ("Is that right?"). The user posts under their own name, so the comment claims only what they can stand behind. A 🔴 needs a traced bug, as section 4 says, and stays a plain statement with its fix.
- Ask before fixing. A code-read 💡 or ❓ proposes no fix, because a fix assumes the author agrees it's a problem. Put the possible fix in the `Why:` note so the user has it ready.
- If these rules push a comment past about 25 words, move detail to the `Why:` note. Cut the cause clause and the "From reading the code" framing last.
- One sentence by default, two at most, about 20 words. If it needs more, the rest belongs in the `Why:` note. The final comment and the reviewer note have their own shapes, in sections 7 and 8.
- Someone who hasn't opened the file should understand the first sentence.
- At most one name in backticks, and none when the line the comment sits on already shows the thing.
- Write it the way a colleague would type it in half a minute. Contractions are fine. No semicolons, brackets or `label: detail` structure inside a comment.
- Talk about the code, not the author or the team (the final comment is the exception). The subject is the code or what it does ("This", "the spinner", a backticked name), never "we", "you" or "let's". Give the fix as what the code needs ("hiding it on error too would fix it") or as a question about the code ("Should this also hide on error?").
- Exception: when the point is product behaviour the code can't settle (who should see something, what should happen in a flow), make it a ❓ that asks for the intended behaviour to be confirmed. Addressing people is fine there.
- Friendly, as to a colleague. The phrasing carries the tone, not pronouns.
- Everyday words, no technical or AI jargon: "the list shows twice on a fast double tap", not "race condition on re-render". Use code names in backticks only when needed to point at the thing.

Examples:

- `🔴 If the request fails, the spinner never goes away. It needs hiding on error too.`
- `💡 One helper for the date logic would mean one place to fix next time.`
- `❓ Guests no longer see the price here. Is that intended?`

Too long, and mostly the what:

> 🔴 `fetchItems` is called inside the effect without a cleanup, so when `filter` changes the previous promise can resolve after the new one and `setItems` overwrites the fresh results with stale data, which is a race condition. You should add an `AbortController` or an ignore flag in the cleanup function.

Better:

> 🔴 If the filter changes quickly, the list can show results for the old one.
>
> Why: the effect has no cleanup, so an older request can resolve last and overwrite the newer results. An ignore flag or `AbortController` in the cleanup fixes it.

A misleading log found only by reading the code. Vague trigger, no cause, too sure and a fix the author hasn't agreed to:

> 💡 While the linking screen is open, a link that opens fine still logs "Not routing" first. Logging the miss once in `LinkRouter` would avoid that.

Better:

> 💡 From reading the code, deep links on the linking screen log _Not routing_ before opening, as its router tries them first. Is that right?
>
> Why: the linking screen is `LinkGuideScreen`, the guide shown before an account is connected. While it's on the navigation stack, visible or not, it registers a second URL router that's tried before the main one. So every deep link opened in that time logs _Not routing_ from that router, then _Routing URL to …_ from the main one, and still opens. Only the log misleads. If the author agrees, logging the miss once in `LinkRouter` would fix it.
> Reply if asked: It's only the log, the link still opens. The guide screen's router gets the first try and logs the miss before the main router handles it.

**Style pass.** Check every comment, the final one and the reviewer note included, before handing it over and fix failures in place, without mentioning them:

- No em dashes outside code, commands and paths. Use a comma, full stop, colon or brackets.
- No "it's not X, it's Y" or "less X, more Y" contrasts. Say the point directly.
- No opener ("Good catch", "Great question") and no closing recap.
- Plain words over tell-words: delve, robust, seamless, crucial, comprehensive, leverage (say "use"), ensure (say "make sure", or cut it).
- Don't force groups of three. At most one hedge per sentence. A claim seen happening (CI, a test, a run) takes none. A claim only read in the code takes the "From reading the code" framing and the confirm question, and no other hedge.
- Every "it", "they", "this" and "that" points at the noun meant. When the nearest earlier noun is something else ("even when they work" right after "the guest", meaning the links), name the noun instead.
- Leave quoted text, code and identifiers as they are.
- The only openers allowed are the approval phrase at the start of a ✅ final comment and 👍🏻 at the start of a ✅ reviewer note.
- No technical jargon: regression, edge case, race condition, idempotent, side effect, refactor. Say what happens instead.
- No reviewer stock phrases: "Nit:", "Consider", "Note that", "Worth noting". Say the point.
- At most one name in backticks, no semicolons, no brackets.
- No sentence that only describes what the code does. The exceptions are the final comment's plain summary of what the PR does and the reviewer note's first sentence, both about behaviour, never code.
- No "we", "you", "let's" or "could we", except in a ❓ that confirms product behaviour, the final comment and the reviewer note, which are written in the first person but never open with "I see" or "I see you".
- Every comment starts with its emoji (an approval phrase for a ✅ final comment) and has a `Why:` note under it. The reviewer note has an evidence block instead.

## 6. Approval trade-off (per PR, in the report)

For each PR, answer three questions in one short line each, based on the actual diff. Use a table when there are several PRs (columns: PR, Cost, If it's wrong, What I get back).

- **Cost:** what approving takes from the user. How much they had to read or understand, anything they're vouching for without having verified it (CI, a manual test, the matching implementation), and anything they now co-own.
- **If it's wrong:** what breaks and for whom, how visible it is (crash, wrong data, hidden row, test-only), how easy it is to undo (revert one PR, fix forward, or a stacked PR has to come out with it), and whether a feature flag or staged rollout you can point to would catch it before most users see it. Say so plainly when the blast radius is small.
- **What I get back:** the concrete payoff. A bug fix users feel, parity with another implementation, tests that protect later work, unblocking the next PR in the stack, or less code to maintain.

Keep it to three lines per PR, each a short phrase rather than a full sentence, with no hedging. If a PR is refactor-only with tests, say that the risk is low and why.

## 7. Final comment (always)

One short paste-ready comment per PR, whatever the verdict, at the end of the section 5 report, under a `Final comment #<n>` line. It's the simple one: it says what was decided, in words someone outside the team would follow. The reviewer note in section 8 carries the detail. First person is fine, but never open with "I see" or "I see you".

- ✅ OK to merge: start with an approval phrase, then one plain sentence on what the PR does for a user or the next developer and that it's fine to merge. Phrases: "Looks good to me", "LGTM", "LGTM 👍🏻", "No blockers", "Good to go", "All good here", or a similar one. A thumbs up is always the light one, 👍🏻, never 👍. Pick a different one for each PR in the run and don't default to the first on the list.
- ⚠️ Merge after fix or ❌ Not yet: start with the verdict emoji, no approval phrase. One plain sentence on what has to change before it can merge, pointing to the inline comments. Same tone, no list.
- When size blocks the PR in section 4, the sentence on what has to change says to split it along the chunks in the `PR size` comment.
- Non-technical. Describe what changes for someone using the app or working on it, never the code: no package versions, file names, function names, paths or other technical detail.
- Only claim a check that was actually done, in words that say how: read, compared, searched. Never "tested" or "ran" unless a passing CI check did it, and then say so.
- Plain, natural English, no filler, no AI attribution. About 20 words at most.
- Anything it says about the change must match the diff. A new property on an existing event isn't a "new event". When the user's wording and the diff disagree, follow the diff and flag the difference outside the comment.
- Don't reuse the same wording or sentence pattern across PRs.
- Its `Why:` note says in a line why you gave that verdict. The checks behind it go in the reviewer note's evidence block, not here.
- Run the style pass from "Writing comments" on it.

Examples, a copy change, a dependency bump and a small bug fix:

Final comment #412
> Looks good to me. Both apps now show the same wording on the sign-up screen, fine to merge.

Why: no blockers, CI green, both platforms read the same keys.

- `No blockers. This moves the app to the newer version of the charts library, nothing visible changes. Good to go.`
- `LGTM 👍🏻 The basket total no longer jumps when an item is removed. Fine to merge.`

## 8. Reviewer note (always)

The denser one. A second paste-ready comment per PR, in the `## Reviewer notes` block at the very end of the report. It tells the author what the reviewer understood the PR to do, and tells the user what they're accepting when they approve. Write it after the review, from the section 4 checks.

Four parts, in this order, each on its own line:

1. **What the PR is meant to do.** The behaviour in plain terms, never a list of files.
2. **What I reviewed and how.** The context that helped: a stacked or related PR read first, what kind of change it is (moved or ported, refactor, behaviour change, new code, a mix).
3. **Why it's okay.** The evidence: same logic as before, new tests cover the main paths, CI passing. Only what the checks marked OK.
4. **A short closing line**, a few words.

- 3 to 5 plain sentences, under 80 words. No headers, no bullets, no list.
- First person, casual, direct, as the user would type it. Start with 👍🏻 only when the verdict is ✅.
- Straight apostrophes, no em dashes, no filler such as "great work overall" or "this PR looks solid".
- If "why it's okay" can't be backed by the checks, don't write an approving note: no 👍🏻, and part 3 says what's missing or has to change, pointing to the inline comments.
- Never write a claim that wasn't verified. A check that wasn't done goes under Not checked in the evidence, never in the note.
- Put the note in a fenced code block, under a `Reviewer note #<n>` line, so it pastes as is.
- Under it, `Evidence behind the note:` with one bullet per check from "Reviewer note checks" in section 4: `- <check>: OK | Concern | Not checked, <how, a few words>`. Checks: Intent, Ticket, Context, Unrelated changes, Logic, Tests, CI. Say how in the same words as elsewhere: read, compared, searched.
- Run the style pass from "Writing comments" on it.

Example, a stacked port to Swift, for tone:

Reviewer note #418
```
👍🏻 This part decides when to lock the screen after the app comes back from the background.
It was easier to review after I went through the entering background PR. It's mostly just moved to Swift, and there are new tests as well.
Good job!
```

Evidence behind the note:
- Intent: OK, the diff matches the title and description
- Ticket: Not checked, no tracker connector
- Context: OK, read #417 first, this PR is stacked on it, moved code plus new tests
- Unrelated changes: OK, none in the diff
- Logic: OK, compared the old and new code branch by branch, same conditions and order
- Tests: Concern, cover locking and staying unlocked, not a lock delay of zero
- CI: OK, all checks passing

## 9. Summary (when asked)

One line on what the set of PRs does overall, then one bullet per PR: what changed and where (module, platform or service), and whether it's a refactor, a behaviour change, or tests. Short enough to answer "what was in those PRs?" in a meeting.

## Rules

- Use one simple command per Bash call. No `cd`, loops, `$(...)` or `2>/dev/null`.
- Don't edit this skill's files or offer to, while running it. If the skill got something wrong, say what in one line; the user changes it in the skill's source repo.
