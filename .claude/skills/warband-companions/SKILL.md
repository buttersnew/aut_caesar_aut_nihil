---
name: warband-companions
description: Create, modify, and balance companions (npcN heroes) in Aut Caesar Aut Nihil, including their slots, dialog strings, tavern placement, relationships, and docs/companions.md. Use for any companion request.
---

# Companions

Design and implement new or updated companions for the *Aut Caesar Aut Nihil* mod, following the existing data conventions and maintaining roster balance.

## Companion Reference
Always read `docs/companions.md` first. It is the overview of all existing companions: their name, culture, age, personality, morality, background, and like/hate relationships. The module files are authoritative; if they disagree with the overview, correct the overview. **After every change to companions, update `docs/companions.md` accordingly.**

## Key Files
| Purpose | File |
|---------|------|
| Companion overview (kept in sync with the module files) | `docs/companions.md` |
| Companion slots initialization | `module_system/module_scripts.py` → script `initialize_npcs` |
| Tavern / town placement | `module_system/module_scripts.py` → script `spawn_companion` |
| Companion ID range | `module_system/module_constants.py` → `companions_begin`, `companions_end` |
| Dialog string drafts | `companion_dialogues_input/npcN.py` |
| Dialog strings (intro, backstory, signup, morality speeches) | `module_system/module_strings.py` |
| Troop definitions (name, faction, stats, equipment) | `module_system/module_troops.py` |
| Slot constants | `module_system/module_constants.py` |
| Personality constants (`lrep_*`) | `module_system/module_constants.py` |
| Morality constants (`tmt_*`) | `module_system/module_constants.py` |
| Culture faction IDs (`fac_culture_*`) | `module_system/module_factions.py` |

## Troop ID Range
Companions are the troops from `companions_begin` up to (excluding) `companions_end`, in `module_troops.py` order. Most are `trp_npcN`; some use names (e.g. `trp_mathildiz`, `trp_turakina`). A new companion takes the number after the highest existing `npcN` and goes at the end of the companion block, unless explicitly assigned otherwise. Check `module_troops.py` instead of relying on a remembered number.

## Companion Data Checklist
Every companion requires all of the following to be set in `initialize_npcs`:

**Slots to set (via `troop_set_slot`):**
- `slot_troop_morality_type` — primary morality (`tmt_*` constant or 0 if unset)
- `slot_troop_morality_value` — strength of primary morality (1–4; negative = the companion *approves* of that type instead of objecting)
- `slot_troop_2ary_morality_type` — secondary morality, or -1 to disable it; must differ from the primary, which is checked first
- `slot_troop_2ary_morality_value` — strength, or 0 if the type is -1

**Disabling a morality:** set the *type* to -1 and the value to 0. The companion then neither complains about nor approves of an action. Do not use -1 as the *value* for this: a negative value with a valid type means approval, and the companion's speech must then be an approval line ("Pro-..." in the overview), not a complaint. Approval companions: npc1, npc3, npc4, npc14, npc16, npc34, npc36 (secondary slots only).
- `slot_troop_personalityclash_object` — troop they hate (or -1)
- `slot_troop_personalityclash2_object` — second hate (or -1)
- `slot_troop_personalitymatch_object` — troop they like (or -1)
- `slot_troop_home` — home party/town/village
- `slot_troop_payment_request` — upfront joining payment
- `slot_troop_kingsupport_argument` — argument type for kingdom support
- `slot_troop_kingsupport_opponent` — opponent in kingdom support (or -1)
- `slot_troop_town_with_contacts` — town where they have contacts
- `slot_lord_reputation_type` — personality (`lrep_*` constant)
- `slot_troop_age` — age in years
- `slot_troop_culture` — culture faction (`fac_culture_*`)

Optional: `slot_troop_renown` — for companions who are already known (existing values are 10–200).

**String order matters.** The end of `initialize_npcs` assigns strings by **position**, not by name: `str_npc1_intro + group index * number_of_companions + companion index`. Therefore:
- Strings are grouped by type (all `_intro`, then all `_intro_response_1`, ...), in the order listed below, which must match the slots from `slot_troop_intro` to `slot_troop_strings_end`.
- Every group needs exactly one entry per companion, in troop order, with no other strings in between. Use `"{!}"` as a placeholder for unused strings; never leave one out.
- Companions with a named troop ID use their position as the string number: `npc39_*` for `trp_mathildiz`, `npc41_*` for `trp_turakina`.
- `number_of_companions` is computed from `IDs/`. After adding or removing a companion, **compile twice**, or every companion's strings are shifted.

**Strings to add in `module_strings.py`** (all indexed by npcN):
- `npcN_intro` — opening line in the tavern
- `npcN_intro_response_1` / `npcN_intro_response_2`
- `npcN_backstory_a` / `npcN_backstory_b` / `npcN_backstory_c`
- `npcN_backstory_later` — if player meets them a second time
- `npcN_backstory_response_1` / `npcN_backstory_response_2`
- `npcN_signup` / `npcN_signup_2`
- `npcN_signup_response_1` / `npcN_signup_response_2`
- `npcN_payment` / `npcN_payment_response`
- `npcN_morality_speech` / `npcN_2ary_morality_speech`
- `npcN_personalityclash_speech` / `npcN_personalityclash_speech_b` - first troop they hate
- `npcN_personalityclash2_speech` / `npcN_personalityclash2_speech_b` - second troop they hate
- `npcN_personalitymatch_speech` / `npcN_personalitymatch_speech_b` - troop they like
- `npcN_retirement_speech` - when they leave the party
- `npcN_rehire_speech` - when they rejoin after retirement
- `npcN_home_intro` / `npcN_home_description` / `npcN_home_description_2` - description of their home location
- `npcN_home_recap` - if player asks them later about their home
- `npcN_honorific` - how they call the player, i.e. "Captain"
- `npcN_kingsupport_1` / `npcN_kingsupport_2` / `npcN_kingsupport_2a` / `npcN_kingsupport_2b` / `npcN_kingsupport_3`
- `npcN_kingsupport_objection` - if they oppose the player's support choice (player sends other companion on mission)
- `npcN_intel_mission`
- `npcN_fief_acceptance`
- `npcN_woman_to_woman`
- `npcN_turn_against`

## Balance Rules
Derive the current state from `docs/companions.md` before applying these.
1. **Culture diversity** — prefer cultures that are underrepresented in the roster.
2. **Personality spread** — prefer underrepresented personalities; do not enlarge an already dominant bloc.
3. **Like/hate web** — every companion must have at least one like or hate, except quest companions (e.g. Mathildiz, Turakina). Hook into existing relationships without further isolating companions who are already widely disliked.
4. **Morality type must be set** — morality_type = 0 is unfinished. Ursus (npc35) is the only intended exception.
5. **No duplicate backstory text** — do not reuse another companion's backstory.

## Dialog String Workflow
`aux_functions/update_companion_dialogues.py` inserts the strings from `companion_dialogues_input/npcN.py` into `module_system/module_strings.py`. It rewrites that file, so review the diff afterwards. Run from the repository root, naming the companion:

```powershell
python aux_functions/update_companion_dialogues.py npc44
```

`aux_functions/visualize_companions.py` (needs `pyvis`) regenerates the relationship graph in `website/content/companion_graph.html`.

## Naming Conventions
- Troop identifier: `trp_npcN` (lowercase, underscores)
- String identifiers: `npcN_intro`, `npcN_backstory_a`, etc. (no spaces, no capitals)
- Use the **ancient-linguist** skill for historically accurate names matching the companion's culture and period (c. 50–70 AD).

## docs/companions.md Update Protocol
After any companion addition or modification:
1. Add or update the companion's row in the table in `docs/companions.md`.
2. Columns: `# | Name | ♀ | Culture | Age | Personality | Morality | Background | Notes`
3. The Notes column must include likes/hates and any special join conditions.
4. Mark female companions with ♀ in the ♀ column.
