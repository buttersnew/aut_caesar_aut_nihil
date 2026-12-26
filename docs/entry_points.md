# Entry points

## Table of contents

- [Minor faction capitals](#minor-faction-capitals)
  - [Visiting the capital](#visiting-the-capital)
  - [Attacking the capital](#attacking-the-capital)
- [Castle and town lord hall interiors](#castle-and-town-lord-hall-interiors)
- [Castle exteriors](#castle-exteriors)
- [Town centers](#town-centers)
- [Town walls](#town-walls)
- [Town taverns](#town-taverns)
- [Town stores](#town-stores)
- [Town arenas](#town-arenas)
- [Town and castle prisons](#town-and-castle-prisons)
- [Villages](#villages)
- [Pagan holy sites](#pagan-holy-sites)

## Minor faction capitals

Minor faction capitals are the towns from `p_baquates_town_1` to `p_hanging_gardens`. They use one scene (the town center) with 61 entry points, numbered 0 to 60.

### Visiting the capital

| Entry point | Belongs to |
|-------------|------------|
| 0 | Player |
| 1–11 | Guards (tier 2 troops) |
| 12 | Guard (tier 3 troop) |
| 13–25 | Seated townspeople |
| 26–45 | Town walkers |
| 46 | Poor merchant |
| 47 | Tavern keeper |
| 48 | Rich merchant |
| 49 | King (faction leader) |
| 50 | Queen (or a special character) |
| 60 | Tavern NPC |

### Attacking the capital

| Entry point | Belongs to |
|-------------|------------|
| 0 | Player (attacker) |
| 1–50 | Defenders |
| 51–53 | Attackers |
| 54–57 | Defenders |
| 58–59 | Attackers |

Notes:

- The capital menu fills entry points 26–44 with walkers; entry point 45 is only treated as a walker by the shared mission template.
- When sneaking into the capital, nothing is placed at entry point 49 (the king).
- The peaceful layout comes from the `desert_town` menu in `module_game_menus.py`; the battle layout comes from the `charge_desert_town` mission template.

## Castle and town lord hall interiors

| Entry point | Belongs to |
|-------------|------|
| 0 | Player, on every visit to a town or castle hall. |
| 1–4 | Nobody. In the Roman court only, slaves walk to 1–9. |
| 5 | Sittius, when visiting the hall of Carthage (`p_town_28`). |
| 6, 7 | Two guards, on every visit; the nurse on 7 instead when meeting a lady. |
| 8 | A companion, when visiting the hall of Vindobona (`p_castle_4`). |
| 9 | Nobody. In the Roman court only, slaves walk to it. |
| 10, 11 | Consort (10) and ruler (11) in Rome, including the Roman feast; after a capture, Nero is placed on 10 and Poppaea on 11. |
| 16 | First seat, on every visit: the troop you were sent to speak to, otherwise the first of the time-sorted heroes; the lady when meeting her. |
| 17–31 | Further seats, on every visit and feast: spouse, minister, chamberlain, constable, chancellor, inactive lords, heroes and ladies, in that order. |
| 32 | Bard, during a feast at the center. |
| 33 | Nobody in a hall; the torturer in the prison mission. |
| 34 | One slave, during court talk in Rome. |
| 35 | Iuvenal, when visiting `p_town_20`; Martial in Rome. |
| 40 | Praefectus Urbi in Rome; Tigellinus when talking to him after a capture. |
| 47–59 | Nobody; these entry points exist only in the Roman hall. |
| 60 | Sporus in Rome, if he is betrothed. |
| 61, 62 | Crispinilla and Locusta in Rome. |
| 70–77 | Supplicants in Rome. |

## Castle exteriors

| Entry point | Belongs to |
|-------------|------------|
| 1 | Player (courtyard, plunder); lower-ranking side at the gate meeting |
| 2 | Player coming from the hall; castle guard; higher-ranking side at the gate meeting |
| 7 | Player coming from the prison or escaping |
| 9, 10, 12 | Walker destinations |
| 16–19 | Siege defenders |
| 20–23 | Siege attackers; 23 is also the lower-ranking side at the gate meeting |
| 24 | Prison guard, bodyguards; siege defender reinforcements |
| 25–27 | Siege defender reinforcements |
| 28 | Companion |
| 30–39 | Plunder defenders |
| 32–39 | Town walkers |
| 40–46 | Garrison; siege defender archers |
| 47 | Siege defender archers |
| 60–63 | Siege attacker archers |

## Town centers

| Entry point | Belongs to |
|-------------|------------|
| 0 | Player (night, later visits, fights); attackers in the street battle after the walls |
| 1 | Player on the first daytime walk and at plunder; lower-ranking side at the gate meeting if unaffiliated |
| 2 | Higher-ranking side at the gate meeting; street battle defenders |
| 3 | Merchant in the start quest fight |
| 7 | Player escaping when caught sneaking |
| 8 | Pamphile (Athens) |
| 9 | Armorer; walker destination |
| 10 | Weaponsmith; walker destination |
| 11 | Town elder; rebels (riot, tax revolt) |
| 12 | Horse merchant; walker destination |
| 13 | Player at the Alexandria lighthouse |
| 23 | Castle guard; lower-ranking side at the gate meeting; street battle defenders |
| 24 | Prison guard; freed prisoners and bodyguards in a prison break; street battle defenders |
| 25–28 | Town guards; street battle defenders; 27, 28 night bandits |
| 29 | Companion |
| 30, 31 | Plunder defenders |
| 32–39 | Town walkers and walker destinations; plunder defenders |
| 48 | Petronius (Rome) |
| 49 | Merchant (Rome, Ctesiphon); Werdheri; Joseph of Arimathea |
| 50 | Merchant (Rome); Thusnelda |
| 51, 52 | Merchants (Rome) |
| 53 | Slave attacked by Christians (Rome) |
| 55, 56 | Antonia and Otho or Vitellius (Rome, Year of the Four Emperors) |

## Town walls

| Entry point | Belongs to |
|-------------|------------|
| 16–19 | Siege defenders |
| 20–23 | Siege attackers |
| 24–27 | Siege defender reinforcements |
| 40–47 | Siege defender archers |
| 60–63 | Siege attacker archers |

## Town taverns

| Entry point | Belongs to |
|-------------|------------|
| 0 | Player; exit for leaving NPCs |
| 1–8, 10 | Seated guests |
| 9 | Tavern keeper |
| 17–26 | Tavern NPCs (drunk, recruiter, companion, ransom broker, traveller, minstrel, bookseller and others); 17 also bodyguards and the town elder |
| 41 | Healer; Agrippina in the ambush |
| 42 | Quest NPC; Sittius in the ambush |
| 43, 44 | Town events |
| 45 | Agrippina; hired blades in the ambush |

## Town stores

| Entry point | Belongs to |
|-------------|------------|
| 0 | Player |
| 9 | Merchant |

## Town arenas

| Entry point | Belongs to |
|-------------|------------|
| 0–31 | Tournament fighters, one team per 8 entries; 0 and 16 lord duel |
| 32–39 | Arena training, player and opponents |
| 35, 36 | Veteran fighter, hired blade after training |
| 41, 42, 45–49, 54, 55 | Spectators (Roman arenas) |
| 43, 44 | Veteran fighter, hired blade |
| 50 | Player |
| 52 | Arena master |
| 56, 57 | Nero and his wife at a tournament in Rome |

## Town and castle prisons

| Entry point | Belongs to |
|-------------|------------|
| 0 | Player |
| 16–31 | Imprisoned lords |
| 33 | Torturer, if you own the center and it has a prison tower |

## Villages

Village center scenes (`scn_village_*`) use up to 48 entry points, numbered 0–47. Visits, fights and training reuse the same scene with different mission templates, so some entry points serve different roles depending on the mission.

| Entry point | Belongs to |
|-------------|------------|
| 0 | Player (ordinary visit, default start in riots) |
| 1 | Player side and armed villagers (bandit fight); opposing side in a raid (raiders, hostile villagers or rebels) |
| 2 | Player start in a night ambush; player's spawn record in peasant training |
| 3 | Bandits (bandit fight); player side and any allied village party in a raid |
| 4 | Night bandits; trainee peasants in peasant training |
| 9 | Chamberlain when you own the village and have appointed one; walker destination |
| 10, 12 | Walker destinations |
| 11 | Village elder; bodyguards when enabled; player start in peasant training |
| 25 | Tristitia at Patrae (`p_village_162`) during `qst_amor_quest` in states 8, 10 and 11 |
| 30–39 | Ghost (`trp_asturias_veteran`) during `qst_blank_quest_13`, on a random entry at night |
| 32–39 | Village walkers (1–4 per entry depending on prosperity, plus boys and girls at some entries); walker destinations; 32 and 34 hold 22 and 8 armed rebels in a riot; 32, 33 and 34 are possible daytime targets of `qst_blank_quest_10` |
| 45 | Fugitive during `qst_hunt_down_fugitive` by day |

Notes:

- `set_visitor`, `set_visitors`, `add_visitors_to_current_scene` and `add_reinforcements_to_entry` take a 0-based mission template spawn record index, not a scene entry point. Each record's first number is the scene entry point where its agents appear. The 48 records of `mt_village_center` correspond one-to-one with entry points 0–47, so its menu calls (`set_visitor 11` for the elder, `set_visitor 9` for the chamberlain, `set_visitors 4` for night bandits, `set_visitors 32` and `34` for rioters) land on those same entry points.
- In `mt_village_attack_bandits`, record 0 is at entry 3 (bandits), record 1 is at entry 1 (player side, also the reinforcement target) and record 2 is at entry 1 (villagers). In `mt_village_raid`, records 0 and 1 are at entry 3 and records 2 and 3 are at entry 1; reinforcements add 45 troops to record 0 for team 0 and to record 3 for team 1.
- Only spawn records flagged `mtef_visitor_source` can be filled with `set_visitor` and `set_visitors`. In `mt_village_center`, records 0–7 are scene sources and records 8–47 are visitor sources.
- `set_jump_entry` chooses the scene entry point where the player starts, not a spawn record: 2 for the night ambush and 11 for peasant training.
- `mt_village_raid` is used both when you defend a village, when you raid one and when you put down a village insurgency. When you raid the village during `qst_hunt_down_fugitive`, `trp_fugitive` is added to the village party and fights on the opposing side at entry 1.
- Bandit lairs use `mt_visit_bandit_lair` and separate `scn_lair_*` scenes, so they do not use these entry points.

## Pagan holy sites

Pagan holy sites are the 19 parties from `p_german_temple_1` to `p_end_temple`: the three Germanic sanctuaries, Sleza (`p_slavic_holy_side_1`), the two stone circles, the Dacian, Sarmatian, Caucasian and Persian sites, the three African sites, the Arabian temple and the South Semitic temple. `script_init_barbarian_holy_sides` assigns each party its scene. Visits use `mnu_paganholysites_visit` with `mt_paganholysite` (48 spawn records, entry points 0–47); raids use `mnu_are_you_sure` with `mt_paganholysites_atacado`.

| Entry point | Visiting (`mt_paganholysite`) | Raiding (`mt_paganholysites_atacado`) |
|-------------|------------------------------|--------------------------------------|
| 0 | Player (default entry); bodyguards from the shared bodyguard triggers | Nobody |
| 1 | Priest of the site | Player side (team 0), records 0 and 3 |
| 2, 4–7 | Priests of the site | Nobody |
| 3 | Scene source, unused by the menu | Defender spawn record (team 1, record 2), left empty by the menu |
| 10–17 | Priests of the site | Nobody |
| 11, 12 | Culture's male town walker, in addition to the priest placed there by the 10–17 range | Nobody |
| 13 | Culture's tier 5 troop (guard), in addition to the priest placed there by the 10–17 range | Nobody |
| 19–24 | Culture's tier 1 troops (guards) | Nobody |
| 26–31 | Women (female peasants of the nearest center's subculture) | Nobody |
| 30 | Visitor source, unused by the menu | Defenders (team 1, record 1): culture's tier 5, tier 4 and tier 3 troops, each `5 + player level / 5` (player level capped at 63, minimum 1 additional) |
| 33 | Rich merchant | Nobody |
| 34 | Poor merchant | Nobody |
| 41 | Leaving door | Nobody |

Notes:

- On a visit, visitors are only placed by day; at night (`$all_doors_locked` is set) the sanctuary is empty.
- Records 0–7 and 41 of `mt_paganholysite` are scene sources; the rest are visitor sources. Records 8, 9, 35–40 and 42–47 are never filled by the menu.
- `mt_paganholysite` lets agents placed on entries 2–18 and 25–32 walk: every 8 seconds each of them has a 40% chance to head for a random destination on entries 4–18 or 25–32.
- At the Temple of Al-Lat (`p_arabian_holy_side_1`), once its goddess statue has been stolen (`slot_holy_side_event` is 1), the scene prop `spr_x_goddess_of_fertility` is replaced with `spr_empty` before the mission starts.
- At the Altar of Armazi (`p_caucasian_holy_side_2`), the menu also offers "Visit the holy forest of Seraca". That opens `scn_sacred_forests_seraca` with `mt_explore_secret_place`: entry point 0 is the player and entry point 1 holds the ascetic (`trp_ascetic`), unless his `slot_troop_age` is 1. Entries 2–5 are unused.
- On a raid, `mt_paganholysites_atacado` has four spawn records: records 0 and 3 are team 0 at entry point 1, record 1 is a team 1 visitor source at entry point 30, and record 2 is a team 1 visitor source at entry point 3.
- `mnu_raid_delphi` uses the same raid mission template on `scn_delphi` and fills record 1 (entry point 30) with Greek peasants twice and hired blades once, each in the same count.
