# Changelog writing guide

The reader is a player who last played the previous version. They want two things: what is new or different
in the game, and which specific annoyance is gone. They do not know or care how the mod is built.

## Sections

Use these four, in this order. Omit a section when it has no entries.

| Section | Use for |
|---------|---------|
| `## New` | Content or a feature the player can now use: a troop, item, event, option, screen, companion. |
| `## Changed` | Behavior that works differently but was not broken: a rule, a menu, a flow, a cost, a reaction. |
| `## Balance` | Numbers and difficulty: chances, prices, relations, stats, army composition. |
| `## Fixed` | Something that was broken and now works. Include the situation so the player recognizes it. |

A change can fit two sections; pick the one a player would use to describe it. "Lords now demand 25,000
denarii for a gift" is `Balance`, not `Changed`.

## One entry

- **One sentence, two at most.** A release note is scanned, not studied.
- **Start with what the player experiences.** Name the event, place, troop, menu or item.
- **For a fix, give the situation, then the wrong result, then the new result.** "Fixed senate events 6 to 9
  never appearing; the chain stopped after the fifth event."
- **Be specific enough to recognize.** "Fixed a crash" is useless; "Fixed a crash when entering the arena with
  a two-handed weapon" is useful.
- **Merge near-duplicates.** Five timing fixes in the same event chain are one entry.
- **Do not explain the code.** No scripts, variables, slots, opcodes, file names, line numbers, function
  names, tests or AI.
- **Do not list commits.** A release can have a hundred commits and twenty entries.

## Words and style

- Write in the past tense for fixes ("Fixed..."), the present for current behavior ("Lords now..."), and the
  past for new content ("Added...").
- Use the mod's terms: campaign map, fief, marshal, relation, denarii, cohort, legion, auxilia. Match the
  spelling used in the game.
- Use `one time in six`, not `16.67%`. Use exact numbers only when the player can act on them.
- Avoid "various", "minor", "some", "improved", "optimized", "refactored", "updated the code".
- Avoid "now" twice in one sentence.
- Do not mention savegames unless the change needs it. If a fix only affects games started after the update,
  say "only applies to new games".

## Examples

Good:

- `New: You can now enlist in the service of Praefectus Scipio.`
- `Changed: Wine, tea and ale no longer count as food; the days-of-food display now counts only real food.`
- `Balance: Pillaging farms now fails one time in six.`
- `Fixed: Senate events 6 to 9 never appeared; the event chain stopped after the fifth event.`
- `Fixed: The fiefs of a lord who died without a successor no longer become neutral while the kingdom still
  has other lords.`
- `Fixed: Honor-based dialogue now uses your actual honor, so lords react correctly to your reputation.`

Bad:

- `Fixed an off-by-one in the senate event state.` (implementation, no player situation)
- `Various fixes and improvements.` (says nothing)
- `Updated module_scripts.py and module_dialogs.py.` (files, not game)
- `Fixed a bug.` (which bug? where?)
- `New: Added new content.` (empty)
- `Balance: Changed some numbers.` (which numbers?)

## Savegames

Most script and dialog fixes apply to existing saves. Say so only when it matters:

- A fix that runs during new-game setup (starting troops, initial relations, spawned parties) only affects
  games started after the update. Write "only applies to new games".
- A change to stored data that already exists in a save may need a new game. If unsure, ask; do not guess.

## Checklist before saving

- [ ] Every entry tells a player what they can see or do differently.
- [ ] Every `Fixed` entry names the situation that used to go wrong.
- [ ] No script, variable, slot, file, test or commit references.
- [ ] Similar entries are merged; nothing is repeated between sections.
- [ ] Numbers are exact and actionable, or left out.
- [ ] The file has only the non-empty sections `New`, `Changed`, `Balance`, `Fixed`.
- [ ] The file name is exactly the version from `version.txt` (`docs/changelog/1.1.0.7.md`).
- [ ] The text can be read in about two minutes.
