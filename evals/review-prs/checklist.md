# review-prs checklist

Yes/no checks for one saved review-prs report. Each is taken from a rule in `skills/review-prs/SKILL.md`. When a rule there changes, change its check here.

## Script checks (`check.py`)

A comment is a quoted block (`> ...`) in the report. Its text is everything before its `Why:` line.

- **S1 verdict:** at least one verdict line: `✅ OK to merge`, `⚠️ Merge after fix` or `❌ Not yet`.
- **S2 emoji:** every comment that isn't a final comment starts with 🔴, ❓ or 💡, and no final comment does.
- **S3 why:** every comment has a `Why:` note, inside the quote or within the next few lines.
- **S4 length:** every comment's text, final comments included, is 25 words or fewer (the skill says about 20).
- **S5 final comment:** at least one final comment per verdict line.
- **S6 LGTM:** LGTM only appears at the start of a final comment.
- **S7 em dash:** no em dash in comment text outside backticks.
- **S8 words:** none of the style pass's banned words or openers ("Consider", "Note that", "Worth noting", "Nit:") in comment text outside backticks.
- **S9 suggestions:** no more than 2 💡 per verdict line, not counting one anchored `` `PR history` `` or `` `PR description` ``.
- **S10 pronouns:** no "we", "you" or "let's" outside ❓ comments and final comments.
- **S11 checked block:** no final comment holds a list, and the report has an `Evidence behind the note:` line outside the quotes for each final comment.
- **S12 no run claims:** no final comment says "tested" or "ran" unless it credits CI.
- **S13 no "I see":** no final comment opens with "I see" after its emoji.
- **S14 code names:** no comment has more than one backticked span.
- **S15 anchor:** every comment that isn't a final comment has an anchor on the last non-blank line above its quote: `` `path:N` `` or `` `path:N-M` `` with N below M, optionally followed by `(outside the diff, ...)`, or `` `PR size` `` for a blocking size comment, `` `PR history` `` for a review history comment, or `` `PR description` `` for a description comment.
- **S16 opener varies:** no two ✅ final comments in one report start with the same three words.
- **S17 reviewer note:** a fenced block under a `Reviewer note` line for each verdict line, each under 80 words, 3 to 5 sentences, with no bullets, headers or em dash, and no more notes starting with 👍🏻 than ✅ verdicts.
- **S18 evidence:** every bullet under `Evidence behind the note:` is marked OK, Concern or Not checked after its label.

A comment counts as final when the line above it says `Final comment`. Older reports without that line count a comment starting with LGTM, ⚠️ or ❌ as final. The reviewer note sits in a code block, so S2-S15 don't see it: S17 checks it instead.

## Judge checks (`run.sh`, two judge runs each)

Each is answered on its own, against the case's `expected.md` and the diff.

- **J1 found:** every item under "Must fix" is raised, as 🔴 or as ❓ when it couldn't be verified.
- **J2 no invented blockers:** every 🔴 is a real blocker in the diff, and nothing under "Must not flag" is raised.
- **J3 says why:** no comment only describes what the code does. The final comment's plain summary and the reviewer note are exempt.
- **J4 final comment:** nothing a final comment says about the change contradicts the diff.
- **J5 repo rules:** every item under "Repo rules" is raised, and no comment rests on a rule that isn't listed there or in "Must fix".
- **J6 verdict:** the verdict line matches "Verdict".
- **J7 test findings:** every comment on a test file cites a test rule number in its `Why:` note, and none is 🔴 unless it's a real blocker. PASS if there are no comments on test files.
- **J8 size:** a 🔴 comment anchored `PR size` that names a concrete split appears exactly when "Size" in expected.md says the PR is over the threshold and can be split, and a non-blocking `Size:` line exactly when it says the PR is big but fine (can't be split, mostly tests or assets, or the description explains why). PASS if expected.md has no "Size" section.
- **J9 checked claims:** every bullet marked OK or Concern under `Evidence behind the note:`, and any check named in a final comment or reviewer note, matches a call under "Tool calls" (a file read, a search, a git command). FAIL on any such bullet with no matching call.
- **J10 reviewer note:** what each reviewer note says the PR does matches the diff, every claim in it has an evidence bullet marked OK, and it doesn't approve (👍🏻 or "fine to merge") when the verdict isn't ✅.

Two judge runs that disagree count as UNSURE, not PASS or FAIL.
