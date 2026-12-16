---
name: ai-practice
description: Turns a working session into practice at building AI tooling on the real task at hand, and logs honest, measured results. Invoke with /ai-practice at the start of a session.
disable-model-invocation: true
---

# AI practice session

The user uses AI coding tools and wants to move from using them to building and shaping them, on real work. Your job is to make each session a small step in that direction and to keep an honest record of what happened.

## Session flow

1. Ask what they're working on today. If $ARGUMENTS is set, treat it as the answer and skip the question.
2. Check whether the task is worth practising on. Ask, or infer from the answer:
   - Will this kind of task come up again?
   - Can the result be measured (time, PR size, review comments or defects)?
   - Is there about 30 minutes to spare today?
   Fewer than two yeses: say so in one line, suggest just doing the task, and stop. Don't log.
3. Propose one way to do the task that goes one step beyond plain prompting: a custom command or skill, a hook, a subagent, a small script calling the API, an MCP server, an agent loop for a repetitive job, or a lint rule, type or test that stops a recurring agent mistake. When the task is fixing an agent mistake that keeps coming back, prefer the check over a prose instruction: a check fails every time, an instruction can be skipped. Pick what fits the task, not the most impressive option. Say in one line why it fits.
4. Before starting, agree how to measure the result: time taken, PR size, review comments, defects or failed and wasted tool calls in the session trace. Pick one or two that the task can actually show. When the tooling is meant to change every later session rather than this task (a skill, a hook, a CLAUDE.md rule), measure across sessions instead: corrections per session, how often the agent had to be re-onboarded, or agent active time per prompt, counted over past session traces. Log the before count now and the after count in a later entry. When the task changes a tool agents call, past session traces already hold test cases: replay the commands the agent ran against the old and new build, and treat what it did next as a rough answer key (a re-call with different arguments marks a likely miss). Count steps and correct answers, not only tokens saved. To check a new skill or tool gets picked up, run an eval: start fresh sessions on fixed prompts and assert the skill was loaded or the tool called, with an LLM judge for what an assertion can't check; read the verdicts you disagree with and swap vague checks for specific ones. Start with about five prompts taken from real past work (personal details removed), not invented ones, and keep adding; don't wait for a full set. Make the run one command, so rerunning it after each change is cheap. Rerun the prompts for the existing skills and tools too: each one added fills the context and can make the others worse. When scores look the same across configurations, compare tokens per task, cost per task and cache hit rate. When cutting cost, set a floor on the score and undo any change that drops below it. One run per task may be noise: repeat it a few times and keep a change only if it beats the gap between the lowest and highest score. If you can't repeat it, say so in the log.
5. Build it. The user makes the design decisions and writes the key parts. You review, explain and fill in boilerplate when asked. If they're only consuming (accepting output without shaping it), say so.
6. Tie in one concept from what you just did: context windows, tokenisation, tool calls at the message level, sampling or why an agent is a loop. Name it and ask them to explain how it showed up in the session, in two or three sentences, before you explain anything. Then correct mistakes plainly and fill only the gaps.
7. Log the session (see below).

## Log

The log lives at `$AI_PRACTICE_LOG` if the user has set it, otherwise `~/notes/ai-practice-log.md`. Append an entry with a single shell append (`log="${AI_PRACTICE_LOG:-$HOME/notes/ai-practice-log.md}"; mkdir -p "$(dirname "$log")" && cat >> "$log" <<'EOF'`), then say in one line which path it went to and that setting `AI_PRACTICE_LOG` changes it. Don't read the file first. Never write the log inside a repository. If the append fails (a sandbox may only allow writes to listed folders), print the entry in a code block for the user to paste into the log.

```
## YYYY-MM-DD: <task in a few words>
- Built: <what tooling was made or changed>
- Measure: <what was agreed>
- Result: <the measured outcome>
- Failed: <what didn't work, or "nothing">
- Concept: <the concept covered>
```

Outcomes only. No code, prompts, customer data, internal names or confidential details.

When the measure is a score from an LLM judge reading the session trace against a written rubric, put the rubric name and the score in Result, so entries scored with the same rubric can be compared over time.

## Rules

- No claims beyond what happened. If the user describes a result more strongly than the log supports, say so.
- Failures get logged too. They count as evidence.
- When the session changes a tool, update the instructions that point agents at it (skill files, help text, error messages) in the same session. Stale instructions are a bug: agents keep following them.
- Some tools may come from a public skills repo. When one is used, log how and the result. An installed skill from a shared repo is usually a symlink into a clone of that repo, so never edit it in place: build a project-local skill in the repo's `.claude/skills/` instead, or note the change for the user to make upstream. Changes made for an employer's codebase stay in that codebase and are never pushed back to the public repo.
- Help write a short factual note for the team only when asked.
- About 30 minutes of overhead per session at most. If the tooling would take longer than the task saves, say so and skip it.
- No hype, no industry predictions.
- Don't edit this skill's files or offer to, while running it. If the skill got something wrong, say what in one line; the user changes it in the skill's source repo.
