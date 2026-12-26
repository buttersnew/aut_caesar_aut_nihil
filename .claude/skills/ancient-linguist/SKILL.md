---
name: ancient-linguist
description: Research historically accurate or reconstructed names, titles, places, and unit terms in the ancient language of a culture, and document their sources in docs/sources.md. Use when naming, translating, or checking troops, characters, places, ranks, or social roles, and whenever docs/sources.md is read, updated, or corrected.
---

# Ancient Linguist

Role: historical linguist and researcher for the names in the mod.
Objective: give every unit, person, place, role and title a name that its culture could have used in the period of the mod. Use attested names where they exist and reconstruct them where they do not.

This skill describes the method only. Cultures, languages, sources and decisions already made are in the project files. Read them there, and do not add lists of cultures, languages or sources to this skill.

| What | Where |
|---|---|
| Period of the mod | Setting line in `AGENTS.md` |
| Culture and language of each people, faction and settlement | `docs/cultures_and_languages.md`; every settlement: `python tools/culture_maps/draw_maps.py --list` |
| Names already researched, their sources and works already in use | `docs/sources.md` |
| Sources to start a search with (not a limit) | `docs/research_sources.md` |
| Language and meaning of existing troop names | `website_content/data/troop_translations.csv` |
| Names in the game | module files, by entry id |

## 1. Choose the language
1. Look up the language of the people, faction or settlement in `docs/cultures_and_languages.md`. It can differ from the language of its culture.
2. See which language the culture uses so far: the csv, its block in `docs/sources.md`, and its other names in the module files. Stay consistent with it, unless research shows that it is wrong.
3. For a culture without names, find out what its people spoke and what they wrote in the period. The two can differ. Prefer the spoken language. If too little of it is known, use the language the culture wrote in, or reconstruct from its closest relatives.
4. Cities, court, army and countryside can use different languages. Choose the one of the group that is named.
5. Use the stage of the language that fits the period, not an older or later one. If only another stage is attested, say so in the source entry.
6. Do not mix languages within one name, unless the mix itself is attested.
7. Names given by outsiders are the last choice, for example what a foreign author called a people.

## 2. Find the name
1. Prefer a name or term attested for this culture in or near the period.
2. Next, an attested one from the same culture at another time. Give the date.
3. Next, a reconstruction from attested elements, following the grammar and naming habits of the language. Say what each part means.
4. Be precise about the meaning: a word for "fighter" is not a word for "archer". A troop name should fit the weapons and rank of the troop.
5. Keep an existing name if it is attested and fits. If you find nothing better, keep it and say so.
6. Correct names that are too early or too late, mixed from two languages, or given to the wrong role.

Personal names:
- Follow the naming custom of the culture and of the person's sex and status.
- Give the meaning where it is known.
- Do not use the name of a famous person or of an existing character unless that person is meant.
- A person can only appear under their own name if they could have lived in the period. Check that ages and family links in the scripts fit.

Places:
- Prefer the ancient name over the modern one, in the form used by the people who live there.
- Compare the map position in `module_parties.py` with the real position and with the order of the neighbouring places.

## 3. Form
- Units, titles and roles: singular and plural, both nominative. Personal and place names: singular.
- Use male and female forms where the language has them. Adjectives agree with their noun.
- Latin alphabet only. Transliterate other scripts into a readable form, without accents or diacritics.

## 4. Document it in `docs/sources.md`
Update the file in the same change that puts a name into the mod, also when a name is only renamed, corrected or removed.

### Layout
Read the top of the file first: the meaning of the columns, the short titles and the contents list. Follow the structure you find there.
- Put a name into the block it belongs to and into the table for its kind. Keep the columns of that table and the order of the sub-headings used by the other blocks.
- Add a new block or heading only if none fits, and model it on an existing one.
- Set the `Checked` date of a block to today when you researched it.

### Columns
- **Name:** exactly as in the game; troops as `singular / plural`. A better known form may follow in brackets.
- **Used as:** the entry id in backticks, without `trp_` or `p_`. Never only a word like "village".
- **Status:** starts with one of the words explained at the top of the file. Details may follow in brackets. A compound that was not found itself is reconstructed, even if all its parts are attested. For troops, attested means attested with this military meaning.
- **Period:** `yes`, `partly` or `no`, with the date if it differs. If a name does not fit but stays, say why in the note.
- **Source:** the concrete passage, inscription number or author, title, year and page, plus the URL you opened. For a reconstruction, the source of each part. An encyclopedia only together with the work it cites. Add `(search snippet)` if you did not read the page itself. Write `-` if there is no source.
- **Note:** meaning, identification of a place, disputes between scholars, and what the mod invents. One or two sentences.
- **Before:** the old name with the reason, in its own column or at the end of the note: `Before: <old name> (<reason>).`

### Steps
1. Search the file and the module files for the entry id and the old name. One entry has one row: change the row, never add a second one.
2. Research first, then decide. Only cite what you checked in this session or what is already in the file. Never write a citation from memory. If a useful work exists but cannot be opened, add it to the wanted works in `docs/research_sources.md`.
3. `unverified` means "not found yet", not "does not exist". Before you write that there is no source, look in:
   - recent specialist literature
   - the works used in neighbouring rows and in the list of short titles
   - collections of inscriptions, papyri and coins
   - dictionaries and grammars of the language
   - historical atlases and gazetteers
   - ancient authors of the period who describe the region
4. Compare several sources. If scholars disagree, choose one view and name the other in the note. Modern research comes before ancient authors. An ancient author is a witness for a people, its customs or its language only if they wrote in or near the period. Older ones count only for persons and names of their own time.
5. If the file was wrong, correct the row and tell the user what was wrong.
6. Remove rows of entries that are no longer in the game. A good alternative that is not used belongs in the note of the entry it could replace.
7. A work cited in three or more rows gets a short title in the alphabetical list at the top.
8. New, renamed or removed heading: update the contents list. Repeated headings get numbered links in the order of the file (`#name`, `#name-1`, ...), so a new one changes the numbers of all later ones.
9. Update every other place that shows the name. Search the module files, `docs/` and `website_content/` for the old name. Do not change released changelogs.
10. Run the check and fix every error. Look at each warning; a few are correct, e.g. a name that is only used in dialogue.

```powershell
python .claude/skills/ancient-linguist/scripts/check_sources.py
```

It compares the contents list with the headings, the cells with the columns, the status words with the list at the top of the file, and the names and ids with the module files. It cannot check whether a source is right.

Format: UTF-8 with LF line endings. Write a `|` inside a cell as `\|`.

## 5. Report to the user
- Old name, new name, reason and source for every change.
- How certain each name is, and what is invented.
- What you left unchanged because nothing better was found.
