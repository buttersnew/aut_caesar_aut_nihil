---
name: bug-triage
description: Read a pile of raw player bug reports (copied Discord or Steam conversations, pasted logs), extract what each one actually claims, check it against the module code, and sort it into crash, script error, bugged feature, scene issue, balance, not a bug, engine limitation, environment, or needs info. Use when the user drops a file or paste of reports, asks what is actually a bug, or wants a batch of player complaints sorted and prioritised.
---

# Bug Triage

The job is to turn a pile of raw reports into decisions, not to fix anything. Each report ends up in one
category, and the category decides who acts: a human in the scene editor, a code fix, a design decision, an
answer to the player, or nothing.

Never edit code, strings or scenes during triage. Read and report; fix later, one report at a time.

## What the input looks like

Discord copy-paste is the normal case:

```
Marshal mission bug
[11:07 PM]
OP
 Tribunus Lucius Meridius L. Mate: The Army Quest: Scout (3 names of villages, castles or towns)
 After scouting the targets and returning to the Marshal I don't have any option to finish the mission
Image
[4:42 AM]Caesar [BLCC], : Did you try reloading your save?
[2:15 AM]
OP
 Tribunus Lucius Meridius L. Mate: I figure it out. The problem is that ...
```

- The line before the first `[time]` is the **title**.
- `OP` marks the reporter; later `OP` blocks are follow-ups by the same player. Lines from other people are
  replies. A dev reply is not the report, but it may already answer it.
- `Image` means a screenshot that is **not in the paste**. Record it as missing evidence.
- There are no dates, usernames carry decorations (`rolen [INRI], ,`), and text has typos. Match names
  loosely and never copy the decorations.
- A report may end with a resolution from the reporter. That closes it, but the cause may still be a bug.
- Pasted logs (`rgl_log.txt`, WSE2 crash log) start with `Build: Release` and
  `Mount&Blade Warband WSE2 version: ...`.

Steam posts, bug-tracker text and a single loose sentence work the same way.

## Pass 1: extract

For each report, write down only what is stated:

- title, reporter, and whether the thread is still open;
- what the player did (steps), what happened, what they expected;
- error text **verbatim**, including stack frames and the `Starting map X in mode Y` line;
- every named scene, quest, troop, faction, item, menu or companion;
- the version if the report names one ("late May update") and the save/version if it matters;
- missing evidence: `Image` without image, "I got a script error" without text.

Do not improve the wording into a bug you would like to have. If the steps are unclear, that is a finding.

## Pass 2: check the code

Look up the claim before judging it. Use search, not memory.

- Feature or script: `module_system/module_*.py`, especially `module_scripts.py`, `module_game_menus.py`,
  `module_dialogs.py`, `module_mission_templates.py`, `module_simple_triggers.py`.
- Player-visible text: `module_strings.py`, and the strings inline in menus and dialogs.
- Scenes: `module_system/module_scenes.py`, `module_system/IDs/ID_scenes.py`.
- Already fixed: `git log --oneline -S"<text>"`, `git log --oneline --grep="<topic>"`, and
  `docs/changelog/`.
- Balance: find the formula or the constant and read what it actually computes.

Quote the result as `file:line` plus one line on what the code does. "No match found" is a valid result and
better than a guess. Do not cite a line you did not read.

## Pass 3: categorise

| # | Category | The report says | Must extract | Turns into |
|---|----------|-----------------|--------------|------------|
| 1 | **Crash** | the game closed, froze or crashed to desktop | WSE2 build line, `Starting map X in mode Y`, top 3 stack frames, what was done right before, whether it repeats | engine run or repro attempt; the scene, if it crashed in a mission |
| 2 | **Script error** | an error appeared and the game kept running | the exact error text, which feature was running | find the failing operation or script |
| 3 | **Bugged feature** | a mechanic, quest, menu or dialog gives the wrong result | which feature, expected vs actual, steps, affected quest/troop/faction/item | code fix |
| 4 | **Scene issue** | one specific map is broken: hole, floating prop, AI stuck, enemies outside the map, missing spawn | the **exact scene name**, mission mode, where in the scene, what is wrong | a human with the scene editor |
| 5 | **Balance** | numbers, wages, limits or difficulty feel wrong | observed numbers vs expected, the formula, the stated intent | design decision |
| 6 | **Not a bug** | intended mechanic, player error, wrong stat, outdated guide | the player's belief vs the actual rule, with the numbers | answer to the player, maybe clearer in-game text |
| 7 | **Limitation** | it cannot work in this engine or UI | what is impossible and why, and what is possible instead | known-limitation entry or workaround |
| 8 | **Environment** | install, launcher, wrong WSE2, old save after an update, module version mismatch, corrupted save | version, log header, save origin | support question, not a code fix |
| 9 | **Needs info** | nothing above can be decided yet | the one question that unblocks it | ask the reporter |

Also record two fields per report:

- **Status**: `confirmed` (code proves it), `plausible` (code allows it, unverified in game), `intended`
  (code shows it is by design), `already fixed`, `duplicate`, `needs info`.
- **Severity**: crash > progression blocker > save damage > wrong result > cosmetic.

## Hard cases

- **Two issues in one report.** Split it and give each part its own block. A missing item and a quest that
  never ends are two fixes.
- **Same bug twice.** Merge reports that describe one cause and say which reports belong together.
- **"Not a bug" is a result.** Report 6 exists so a misunderstanding does not become a fake bug. Quote the
  rule and the numbers the player hit.
- **Balance is not a bug** until the formula was read. If the code does what was intended, it is `balance` or
  `not a bug`, not `bugged feature`.
- **Never invent a scene name.** Without one, the category is `scene issue` + `needs info`, and the question
  is "which battle map, and can you send the scene name from the log or the Ctrl+F debug view".
- **A crash needs the scene and the action.** If the stack only shows engine frames, say so; do not blame a
  script that does not appear in it.
- **Quoted dev answers** go under the report as a note, not as the player's claim.

## Output

Chat first. A file only when the user asks (`docs/bug_reports/<date>.md`).

1. One summary table: category, count, which report numbers.
2. One line on what stands out: merged duplicates, the single most severe issue, how many are not bugs.
3. One block per report, in the order of the input:

```
### 7  Bug in the first fight against Superbus
Reporter   Sanguinius (Discord, open)
Claim      no gladius in the tutorial duel; the fight never ends although EXP pops up
Expected   a gladius, as the tutorial text says; the fight called off at some point
Steps      join a legion -> tutorial duel -> punch Superbus repeatedly
Evidence   module_troops.py:6403 trp_superbus carries itm_roman_gladius
           no line found for the arena loadout that should give the player one
           no line found for what ends the duel
Category   Bugged feature (x2 - split)
Status     plausible
Severity   progression blocker
Next       (a) give the trial gladius, (b) find why the duel does not end
Ask        -
```

4. A numbered list of questions for the reporter, each tied to a report number. Only for `needs info`,
   `scene issue` without a name, and crashes without an action.
5. A reply draft only for `not a bug` reports: two or three sentences in the user's chat style (see the
   `chat-schreibstil` skill), naming the rule and the number the player hit. No lecture, no apology.

Keep the blocks short. No fix suggestions beyond one `Next` line, no code changes, no patches.

## Don't

- Do not fix, refactor or "just quickly" change a string while triaging.
- Do not trust a screenshot you cannot see; mark it missing.
- Do not repeat a dev reply, a guess or a wiki claim as if it were the code.
- Do not classify by tone. An angry report can be a misunderstanding; a calm one can be a progression blocker.
- Do not use the report's title as the category. "Bug" in a title means nothing yet.
