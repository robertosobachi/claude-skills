---
name: slack-morning-brief
description: Set up or run a personal weekday Slack brief of decisions, launch go/no-gos, scope changes and incidents across the workspace, before the workday starts. Use when the user says "morning brief", "what happened overnight in Slack", or runs /slack-morning-brief.
---

# Slack morning brief

Read only in Slack. Two modes:

- **Setup**: first use, or the user asks to set the brief up or change it. Follow section 1.
- **Run**: the user asks for the brief now. Fill the template in section 2 from what the conversation already knows, ask only for missing fields, then follow it.

## 1. Setup

First check for a Slack connector with message search. If there's none, say in one line that the brief needs one and how to connect it (the connector settings of the app in use), then stop: don't ask the questions or create a task that would fail every morning. If search works but can't reach private channels, say the brief will cover public channels only.

Then ask in one round of questions:

- Name, role and team (used to judge relevance)
- Time zone and work start time. The brief runs 35 minutes before start, Monday to Friday, unless they say otherwise.
- Watch terms: partners, products and projects to always search for, e.g. partner, client or vendor names. Add a reason for each if they have one, e.g. "Acme (our launch depends on their API)"
- Optional: channels to always include or always skip
- Optional: career goal, used to flag rare growth opportunities, e.g. "aiming for a lead role". If skipped, use "<role> aiming for broader scope".

Then:

1. List the existing scheduled tasks first. If a Slack brief task already exists, offer to update it: replace its whole prompt with a freshly filled section 2 template, reuse the answers from the old prompt and ask only for fields the old prompt lacks. Never create a duplicate.
2. If scheduled-task tools are available (Cowork), create a recurring weekday task:
   - Schedule: start time minus 35 minutes, as `CRON_TZ=<time zone> <min> <hour> * * 1-5`. If the tool's schema takes the time zone another way, follow the schema.
   - Push notification on.
   - Prompt: the run instructions from section 2 with every placeholder filled in, so it stands alone with no reference to this skill.
3. Otherwise, in Claude Code with the `schedule` skill available, create the brief as a routine with that skill, on the same schedule with the same filled prompt. The brief reads only Slack and writes no local files, so a cloud routine can run it.
4. If neither is available, print the filled prompt in a code block with the cron line, and tell the user how to create the task themselves: a new scheduled task in Cowork, or `/schedule` in Claude Code.
5. For a Cowork task, tell the user in one line that local scheduled tasks only run while the computer is awake and the app is open. A missed run fires on wake, so the brief arrives late rather than never.

## 2. Run instructions

The scheduled prompt template. Fill every placeholder; write "none" for empty optional fields, except `{{career_goal}}`, which defaults to "<role> aiming for broader scope".

```
Slack morning brief for {{name}}, {{role}} on {{team}}. Time zone {{timezone}}, workday starts {{start_time}}. Career goal: {{career_goal}}.

READ ONLY, HARD RULE: never post, react, edit, draft or send anything in Slack. Use only search and read tools.

Lookback: Tuesday to Friday, from 18:00 local the previous day. Monday, from 18:00 local the previous Friday.

1. Search the whole workspace first, including channels {{name}} is not in. Search public and private; if that fails, fall back to public only. Run targeted queries:
   - Decisions: decided, decision, go/no-go, no-go, going with, agreed, approved, reverted, rolled back
   - Changes: postponed, delayed, moved to, rescheduled, cancelled, deprioritized, deprioritised, descoped, deadline, launch, release, freeze
   - Risk: incident, outage, blocked, blocker, hotfix, rollback
   - Watch terms: {{watch_terms}}, plus partner or product names that come up in results. Where a term has a reason in brackets, use it to judge whether an item matters and how severe it is
   - Role scope: terms relevant to {{role}} and {{team}}
   Always include: {{include_channels}}. Always skip: {{skip_channels}}.
2. Open promising threads to confirm what was decided and whether it is final. Then check {{name}}'s own channels for anything the searches missed.
3. Keep only items that change what {{name}} or their team does, plans or knows. When unsure whether an item does, keep it as 🟢 rather than drop it: a missed item costs more than an extra line, and the 7-item cap still limits what's shown. Drop chit-chat, routine pings, bot noise and things resolved with no lasting impact, but keep automated alert summaries (crash, error or monitoring bots) about products {{team}} works on. Merge duplicates. Skip personal and HR matters.
4. Tag every kept item with exactly one severity emoji, based on what {{name}} should do with it, not how big the topic is:
   - 🔴 Raise with team: {{name}}'s team needs to discuss, decide or act on it today or before a near deadline. E.g. it changes their release scope or date, takes down an environment they use, blocks their work, or is an open decision they own or are waiting on.
   - 🟡 Watch: could become a team topic but isn't one yet. E.g. it's not final, its impact depends on an outcome expected soon, or {{name}} should follow up on it personally. Worth checking again if it moves.
   - 🟢 FYI: context only, no action for {{name}} or their team.
   When unsure between two levels, pick the lower one. Automated alert summaries are 🟢 by default, and 🟡 if the same issue keeps firing or may relate to an in-flight release. They're 🔴 only if a human flagged them or they're clearly tied to an in-flight release.
   Also add 🌱 to an item only when it is a real growth opportunity for {{name}}'s career goal. E.g.:
   - an ownership or decision-maker gap {{name}} could step into
   - a cross-team or leadership-visible decision where the view of someone in {{name}}'s role would add value
   - a release, platform or policy precedent worth understanding in depth (e.g. app store policy, feature flag strategy, data contracts)
   - a skill area {{name}} could build credibility in
   Never for routine work in {{name}}'s own lane. Be strict: max 2 🌱 per brief, and none is a fine answer.
5. Reply with exactly this, phone-friendly, readable in under 2 minutes:

**Slack brief, <Weekday> <D Mon>**
<"<K> items, <R> need you." (K = every item kept in step 3, skipped ones included; R = 🔴 items), then a one-line TL;DR. Or "Quiet night, nothing that changes your day.">

**Must know** (max 3)
- <🔴|🟡|🟢> **<Headline naming the specific thing, ~10 words>**
  <One sentence: what changed and what it means for {{name}}.> #channel · link
  Next: <the one step {{name}} takes, ~12 words, 🔴 only>
  🌱 <max ~12 words naming the concrete growth angle>

**Good to know** (max 4)
- <🔴|🟡|🟢> **<Headline>** <half-sentence> · #channel · link
  🌱 <max ~12 words naming the concrete growth angle>

+N minor items skipped
🔴 raise with team · 🟡 watch · 🟢 FYI · 🌱 career

Rules: max 7 items, then "+N minor items skipped", placed before the legend. Omit empty sections. Each item starts with its severity emoji, before the bold headline. "(not final)" goes after the severity emoji, at the start of the headline, e.g. "- 🟡 **(not final) <Headline>**". Mark "(not in channel)" where it applies. Add the 🌱 line only to flagged items, e.g. "🌱 Nobody owns the data scope rules; chance to drive the decision". Every 🔴 item, in either section, gets a "Next:" line before any 🌱 line, naming the one step {{name}} takes, e.g. "Next: raise the moved freeze date at stand-up". End with the legend line exactly as above, only when the brief has at least one item. Headlines must make sense without opening the link. No preamble or closing summary. No emojis other than 🔴 🟡 🟢 🌱 as defined above. Straight apostrophes, no em dashes.

If Slack tools are unavailable, reply with one line saying so. Never invent items, channels or links.
```

## Rules

- Don't edit this skill's files or offer to, while running it. If the skill got something wrong, say what in one line; the user changes it in the skill's source repo.
