---
name: historical-picture-research
description: Find, download, check and document reference pictures of real ancient objects for the mod - shield patterns, symbols, weapons, armour, clothing, jewellery, buildings, coins, reliefs, rock art - and save them with a source list in the research folder. Use whenever the user wants research on how something of a culture looked, asks for pictures, patterns, symbols or references for equipment or clothing, or names the picture library or the old _Research folder, even if they only say "find me something for the Dacians". Not for writing image generation prompts (historical-image-prompts) or for names and titles (ancient-linguist).
---

# Historical Picture Research

Goal: pictures of real ancient evidence that an artist can model or paint from, each with an honest note on what it proves. The pictures are the result. A text without saved pictures does not answer the request.

The period of the mod is in the setting line of `AGENTS.md`.

`scripts/picture_tool.py` (Python 3 with Pillow) does the mechanical steps. Paths below are relative to this skill's folder. Run it with `python -I`.

## 1. Before searching
1. **Research folder:** the one the user names, else the culture's subfolder of `Pictures` in their library (the Library of Alexandria, which replaced the old `_Research` folder). If you do not know the path, ask. It is outside the repository. The subfolders of `Pictures` have the same names as the topic folders of the library: use an existing name, or make the missing one with exactly the library's name.
2. **Look at what is there:** search `_PICTURE_INDEX.json` in the library's main folder, which lists every picture with its source, list the folder and the related ones (e.g. Syrian material next to Arabian), read existing `*_sources.txt` files, and open the pictures that touch the topic. Do not collect the same thing twice, and follow the naming already in use.
3. **Look at what the mod has:** search `module_items.py` and `docs/sources.md` for the culture.
4. Write down the groups and how many options each needs. "Two symbols for each group" is a checklist: every cell gets filled or is reported as not found.

## 2. Find the evidence
Work down this list for every group and stop when the need is met:

1. The thing itself, or an ancient picture of it: a surviving shield, a relief of a warrior carrying one.
2. The same symbol or form on another object of the same culture and period: coins, altars, tombs, weapons.
3. The same culture at another time.
4. A close neighbour of the same period.

Everything below level 1 is a reconstruction, and the source list must say so. An artist cannot see from a coin photo that nobody ever found the symbol on a shield.

Search several groups at once, with several searches per message. Useful places by kind of evidence:

| Evidence | Where |
|---|---|
| Reliefs, statues, small finds | museum online collections, Wikimedia Commons categories, national virtual museums |
| Coins (dated, sharp, full of emblems) | auction houses and coin archives, museum coin cabinets, old catalogues with plates |
| Rock art and inscriptions | inscription databases such as OCIANA, open-access articles |
| Excavation finds | heidICON, open-access journals and excavation reports |
| Old catalogues and books | archive.org |

**A search summary is only a lead.** It mixes up museums, dates and object numbers, and names objects that do not exist. Open the page that holds the picture and take place, date, museum number and description from there. If two sources disagree, note both.

**An empty search proves nothing.** The Commons search is often overloaded and fails, and titles are in many languages. Try again later, use fewer words, or open the category pages (`Category:Reliefs in Petra`) before you write that something was not found.

Ways to get a better picture:
- `picture_tool.py page URL --text shield relief` lists the images of a page and the text lines with these words.
- WordPress sites: the name without `-800x627` is the original size. The tool lists it as well.
- archive.org: `https://archive.org/download/<id>/page/n<number>_w1400.jpg` gives one page. Plates are at the end. Load two small ones (`_w300`), read their plate numbers and calculate the page of the one you need. The full text is `<id>_djvu.txt`.
- Articles as PDF: `pdfimages -list`, then `pdfimages -all -f <page> -l <page>`. Take date and place from the figure caption (`pdftotext -layout`).

**Respect the sites.** If a site shows a bot check or refuses the request, leave it and use another source; do not try to get around it. If it answers 429, stop asking it for a while. The built-in browser is fine for reading a normal page.

## 3. Download
A request to save pictures in a folder is the permission to download them. Load into a new folder in the scratchpad first, never straight into the research folder: many downloads turn out to be useless.

```
python -I scripts/picture_tool.py commons "Palmyra relief shield" "Nabataean coin"
python -I scripts/picture_tool.py fetch list.tsv OUTDIR
```

`list.tsv` has one `name<TAB>url` per line. For Wikimedia Commons, `commons:File name.jpg` works as url. The tool loads from different sites at the same time and from one site one after the other, checks that each file is an image, and reports bot checks and refusals.

## 4. Look at every picture
This step finds the mistakes that no search shows.

1. `picture_tool.py sheet OUT.png FILES...` makes a labelled overview. Open it and sort out.
2. Open each picture that stays at full size. Check that it shows what the source claims, that nothing is cut off, and that the important detail is readable.
3. If the detail is small, make a close-up: `picture_tool.py crop IN OUT X0 Y0 X1 Y1`. Keep the full picture too, because it shows the context.
4. Separate what the source says from what you see. If you read worn marks as studs and the museum does not say so, write that it is your interpretation.

Prefer few strong pictures. Two clear symbols are worth more than ten similar coins.

## 5. Save and document
File names: `<topic>_<group>_<nn>_<what it shows>_<place>.<ext>`, lowercase, for example `shield_nabataean_01_medusa_shield_petra.jpg`. Number 01 is the best one. Close-ups end in `_DETAIL`. Add `_LATE` or `_EARLY` if the object clearly does not fit the period of the mod, so that it is visible without opening the list.

```
python -I scripts/picture_tool.py save RESEARCHFOLDER source.jpg=new_name.jpg ...
```

It never overwrites a file. Do not rename, change or delete files of the user.

Then add each new picture to `pictures` in `_PICTURE_INDEX.json` and update `picture_count` and `updated`: `name` (file name without its ending), `file` (path from the library's main folder, with `/`) and `source` (as in the source list, with the link). Leave the other entries as they are.

Write one list per topic, `<topic>_sources.txt`, in the same folder. Use plain text, since the user reads it next to the pictures:

```
SHIELD PATTERNS FOR ...: SYMBOLS AND SOURCES
Collected <date>. Target period of the mod: ...

<what the grades mean, and what was not found at all>

SHORT LIST
  <group>   1 <symbol> (<grade>)   2 <symbol> (<grade>)

============================================================
<GROUP>
============================================================

<file name>   (close-up: <file name>)        <grade>
  What:   What it shows and what to use it for. Mark the best reference.
  From:   Find place; museum and number
  Date:   As given by the source, or "Not given"
  Source: Author, title, year, figure, or museum
  Link:   Page that you opened
  Rights: Licence and credit, or "private reference only"
```

- **Grades:** `ON A SHIELD` (or the object in question) for level 1, `SYMBOL ONLY` for a reconstruction, `EXTRA` for more options.
- **Date:** never fill a gap with a guess. If a page gives no date, write "Not given" and add dated parallels.
- **Rights:** auction, press and most journal pictures are private reference only. They may guide a new texture, but must not be copied into the mod. Only write a free licence that you read on the page.

Then check it. `--fix` also sets the line endings and encoding that Windows programs need:

```
python -I scripts/picture_tool.py check RESEARCHFOLDER/shield_patterns_sources.txt --prefix shield_ --fix
```

It reports pictures without an entry, entries without a picture, and missing fields.

## 6. Report
- Lead with a table: one row per group, its options, and which ones are really attested on the object.
- Then only what changes a decision: missing evidence, own interpretations, dates outside the period, rights.
- Say plainly when a group has no direct evidence. The user decides whether a reconstruction is good enough.
- Offer the next step once, for example clean patterns drawn from the symbols. Textures and materials are covered by `warband-brf`.
