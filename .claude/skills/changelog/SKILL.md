---
name: changelog
description: Write the player-facing changelog for a mod version, save it in docs/changelog/, and update the GitHub release notes. Use when asked for a changelog, release notes, patch notes, or what changed in a version.
---

# Changelog

Write short, player-facing notes for one version. Players want to know what changed in the game and which
specific problem was fixed, not which script was edited.

## Sources, cheapest first

1. **The `Changelog:` trailer of each commit.** This is the normal source. Every player-visible change carries
   its finished sentence:

   ```
   Fix senate event chain stalling after the fifth event

   Changelog: Fixed: Senate events 6 to 9 never appeared; the event chain stopped after the fifth event.
   ```

2. **The subject and body** of commits without a trailer. A clear subject can become an entry directly.
3. **The commit's own diff**, only for a vague subject with real player-visible changes:
   `git show -w --ignore-blank-lines <hash>`. Never read the whole range diff unless nothing else explains
   the change.
4. **The user or docs** for a large batch commit that bundles many fixes, such as a review round. Ask for the
   list instead of reconstructing it from a thousand-line diff.

## Workflow

1. Run the collector from the repository root:

   ```
   python .claude/skills/changelog/scripts/collect_changes.py
   ```

   Default: the newest version. Other ranges:

   ```
   python .claude/skills/changelog/scripts/collect_changes.py --version 1.1.0.6
   python .claude/skills/changelog/scripts/collect_changes.py --unreleased
   python .claude/skills/changelog/scripts/collect_changes.py --from v1.1.0.5 --to v1.1.0.7
   ```

   Add `--diffs` only when the whole range really is needed; it writes one diff per module file to the temp
   folder.

2. Read `report.md`. It contains:
   - finished entries grouped by `New`, `Changed`, `Balance` and `Fixed`;
   - commits with player-visible changes but no trailer, with a `VAGUE` marker when the subject says too
     little;
   - commits dropped because their content is already in the previous version (stable-line fixes merged
     under another hash) or was replaced later;
   - the release commit and the assets it contains, which are usually player-visible.
3. Fill the gaps. Turn clear subjects into entries. Read one commit's diff only for a `VAGUE` one. Ignore
   internal commits (tests, docs, tooling, formatting) and website-only changes.
4. Write `docs/changelog/<version>.md` following `references/writing-guide.md`. Use the four sections and
   omit empty ones:

   ```
   ## New
   ## Changed
   ## Balance
   ## Fixed
   ```
5. Check the result against the guide's checklist. Show the user the file and a one-line summary. Do not
   commit or push unless asked.
6. Once the file is pushed, `.github/workflows/update-release-notes.yml` copies it into the GitHub release
   for `v<version>` (pre-release and stable). The release workflows also use it when the version is bumped,
   so the notes are correct even if both run in the same push.

## Rules

- One sentence per change, two at most. Name the specific situation, not the implementation.
- Merge duplicates and near-duplicates.
- Never mention scripts, variables, slots, opcodes, files, line numbers, tests or AI.
- Say "only applies to new games" when a fix does not change an existing save.
- Use the mod's game terms: campaign map, fief, marshal, relation, denarii, cohort.
- Do not list every commit. A release note is a summary a player can read in two minutes.

## Trailer convention

The commit that makes a player-visible change carries one trailer per change:

```
Changelog: New: ...
Changelog: Changed: ...
Changelog: Balance: ...
Changelog: Fixed: ...
```

`Changelog: none` is for refactoring, formatting, tests, docs and tooling. The blocking hook
`.githooks/commit-msg` calls `aux_functions/check_commit_message.py`; it only checks commits that stage real
changes to `module_system/module_*.py` or to mod assets. The convention is documented in `AGENTS.md`.

## Fixing an already published release

If the changelog was pushed and the release text is wrong, correct `docs/changelog/<version>.md` and push.
The workflow updates the release. Do not edit release notes by hand on GitHub; the next push would overwrite
them.
