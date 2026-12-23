# World map performance plan

Status: steps 0 to 6 are done (December 2026). Open ideas are under "Possible future improvements".

Plan for the next optimizations of campaign (world map) script time, based on a 120-game-day headless campaign
profile (`python tests/check.py engine campaign --hours 2880`, December 2026, with the trigger-rate and
war/peace changes already applied).

**Hard rule for every step: the game outcome must not change.** Same decisions, same values written, same
number and order of random rolls, same register and string-register values that callers read. Anything that
changes timing or results is listed separately under "Needs approval" and is not part of this plan.

## Baseline (120 game days, before step 1)

Total module script time: **138.6 s** (about 48 ms per game hour).

| Area | Total | Worst single call | Share |
|---|---|---|---|
| `process_alarms` (hourly) | 38.6 s | 28.6 ms | 28 % |
| Faction/lord AI recalculation (trigger [46], 532 real runs) | 27.6 s | 77.9 ms | 20 % |
| Engine callbacks (speed, sight, wage, skill modifier) | ~18 s | 1-2 ms | 13 % |
| Realm stability + faction strength (trigger [8]) | 6.7 s | 51.5 ms | 5 % |
| Lady locations (`get_kingdom_lady_social_determinants`) | 3.4 s | < 2 ms | 2 % |
| Trade good prices (every 72 h) | 2.9 s | **99.0 ms** | 2 % |
| Merchant inventories (`refresh_center_inventories`, weekly) | 1.3 s | **98.7 ms** | 1 % |
| Daily war/peace + `find_neighbors` (trigger [47]) | 3.0 s | 41.3 ms | 2 % |
| Food consumption (trigger [69]) / tournaments (trigger [83]) | < 1 s | 23 / 21 ms | - |

Worst frames of the run: 170, 123, 122, 120, 110 ms. They are always a combination of
`update_trade_good_price_for_party` / `refresh_center_inventories` (economy), the nearby-strength search of the AI
recalculation, and `process_alarms`.

Two goals follow from this:
1. **Total time** (smooth fast-forward on the map): `process_alarms`, AI recalculation, engine callbacks.
2. **Spikes** (visible stutters): economy (99 ms), AI recalculation (78 ms), realm stability (52 ms).

## Step 0: reusable differential test (done)

Implemented as `python tests/check.py engine campaign --diff <scripts> [--diff-base <ref>] --hours 2880`
(`tests/mstest/difftest.py`, documented in the `warband-testing` skill). Differences to the outline below: the
build is a sandbox copy instead of a git worktree; outputs are compared in Lua tables instead of a WSE2
dictionary, with details (call, object, slot, old and new value) instead of invalid troop ids; slots are
recorded while they are written, so computed slot arrays are covered; state-changing operations are compared
as a sequence, inventories are restored, and party/quest operations do not run in the old version (a difference
after them can be a false alarm, the report names them). `--diff-selftest` checks that each kind of
difference is reported.

Original outline: every step below is verified the same way as the war/peace refactor, which found 0
differences in 3,661 calls over 120 days. Turn that one-off setup into a reusable helper so each step costs
minutes, not hours:

- Build the test version in a temporary git worktree (never in the working tree).
- Keep the old script unchanged as `<name>_old` (taken from `HEAD`), the new one as `<name>_new`, and make
  `<name>` a wrapper that draws a seed, runs old with `(set_random_seed)`, saves all outputs, reseeds, runs new, and
  raises a script error (a distinct invalid troop id per output) on any difference. The new result is kept.
- Save string outputs in a WSE2 dictionary (`dict_create` / `dict_set_str`), not in string registers: game
  scripts write registers such as `s72` (`troop_get_player_relation`), which produced a false difference once.
- Compare at least: `reg0`-`reg4` (or every register the callers read), the strings the script writes, every slot
  the script writes (per center / party / faction / troop), and one extra random draw after each version (proves
  the same number of random rolls).
- Sanity checks per test build: seeding repeats the sequence, and a deliberately broken comparison is reported.
- Run 120 game days, then a 120-day profile run for the spike numbers.

## Step 1: `process_alarms` (largest total, low risk) - done

Done (December 2026): one collecting pass into `trp_temp_array_c` (player, lords, steppe hordes), then each center
scans that list. Differential test against the horde version: 0 differences in 2,678 calls over 120 days.
Profile, 120 days, same savegame: `process_alarms` 63.2 s -> 9.6 s (23.4 -> 3.5 ms per call, worst 50.3 -> 10.7
ms); all module code 171.0 s -> 92.9 s; worst frame 181.9 -> 82.9 ms. (The horde check had raised the old cost
above the 38.6 s baseline below.) The sortie block cannot add, remove or retype lords or hordes: no script it
reaches writes `slot_party_type` or creates parties, and its `remove_party` only removes quest parties.

The 120-day differential run also showed a pre-existing error in the trigger:
`module_simple_triggers.py:11687` (line 11799 at the time) passed the port's party ID to
`party_set_ai_target_position`, which expects a position register, producing 31 `Invalid Register ID` script errors.
The call was redundant (`party_set_ai_object` follows it) and was removed in `5412019`.

`module_scripts.py:16204`. Every hour, for one third of all 437 centers (`$g_alarm_modula`), it runs
`try_for_parties` over **all** parties and keeps only active lord parties and the player (about 300 of several
thousand). About 146 × all parties ≈ 300k-450k iterations per hour, almost all of them failing the same filter.

**Change:** one `try_for_parties` before the center loop collects the qualifying parties (same filter, ascending
party id) into a scratch array; the center loop iterates that array. The body stays unchanged, including the live
reads of `slot_party_cached_strength` and the faction.

**Why identical:** the filter only reads `party_is_active`, `slot_party_type` and the party id; the array contains
the same parties in the same order, so `slot_center_last_spotted_enemy` (last match wins) is unchanged. The scan
calls no scripts and rolls no random numbers.

**To verify first:** the sortie block of one center (`party_detach`, `script_party_set_ai_state`,
`script_add_notification_menu`) runs before later centers are scanned. Confirm that nothing it calls can
deactivate a party, change `slot_party_type`, or create a lord party. If unsure, keep the faction read live
(already planned) and re-check `party_is_active` per array entry.

**Expected:** about 8-10× faster, roughly **-30 s** of 138 s and about -20 ms in the worst frames.
**Scratch storage:** slots on a dedicated troop or party, checked free with the faction-slot style scan used for
`slot_faction_temp_peace_or_war_ally`.

## Step 2: economy spikes (largest spikes) - done

Done (December 2026): `build_bound_village_index` lists the villages of every center (counting sort, ascending
village order, no size limit) on `trp_temp_array_a` (list start), `trp_temp_array_b` (list end) and
`trp_temp_array_c` (village ids). `update_trade_good_prices` and `refresh_center_inventories` build it at the start
and set `$g_bound_village_index_ready` for their run; the raw-material average and
`good_price_affects_good_production` use the list only while the flag is 1 and keep the original scan otherwise
(menus, dialogs). The refresh stores the second loop's production per good in the first loop (after the village
ids on `trp_temp_array_c`) and leaves `reg0` as the old second loop did. 2c's terrain hoist was dropped (small gain,
needs a new parameter). Differential test: 0 differences in 40 price runs and 17 refreshes over 120 days; selftest
detected every kind of difference (the random mutation is missed on the very first call of a run, a quirk of the
tool). Profile, 120 days: `update_trade_good_prices` 3.2 s -> 2.0 s, worst 119.2 -> 63.3 ms (what remains is the
production and consumption per center and good); `refresh_center_inventories` 1.5 s -> 0.35 s, worst 117.5 -> 29.5
ms. The worst frames are now led by the nearby-strength search (step 3).

Original plan:

### 2a. Bound-village lists instead of 287-village scans
`update_trade_good_price_for_party` (`module_scripts.py:5662`), `good_price_affects_good_production` (`:32634`) and
`refresh_center_inventories` (`:50491`, `:50532`) each loop over all 287 villages to find the ones bound to one
town, per good and per center: about 1.6 million iterations per inventory refresh and about 1.1 million per price
update.

**Change:** at the start of each run, one pass over the villages builds per-town lists (count + village ids, in
ascending order) in scratch slots; the scan sites loop over the list.

**Why identical:** `slot_village_bound_center` is only written by `give_village_to_center` and the latifundium
creation, neither of which runs inside these scripts; same villages, same order, same per-village integer
divisions. The list is rebuilt every run, never cached across runs.

### 2b. `refresh_center_inventories`: compute production once
Loop 1 and loop 2 compute the same town and village production per good. Store the three values loop 2 needs
in loop 1. Nothing read by production changes inside the refresh. The per-town random roll and the
`troop_add_merchandise` order stay where they are.

### 2c. Smaller items
- Skip the bound-village scan when the center itself is a village (it can never match), after a one-off check
  that no village is bound to a village.
- Hoist `party_get_current_terrain` out of `center_get_consumption` per center.

**Not allowed inside one price run:** caching production across goods or centers. Prices written earlier in the
same run feed into later production (for example tools read the new iron price, ale reads the old grain price).
2a keeps every read and write in the original order.

**Expected:** the 99 ms spikes of both scripts drop to roughly 40-60 ms. These are estimates; measure.

## Step 3: AI recalculation (trigger [46]) - done

Done (December 2026): 3a and 3b as one change. After phase 1, `init_ai_calculation` collects the counted lords once
(same filter, hero order, then the player) on `trp_temp_array_c` and groups them by faction on `trp_temp_array_a`
(6 slots per lord: party, commander or -1, `str`, `str/2`, `str/4`, `str/8`), with the factions on
`trp_temp_array_b`. Per target, one `store_relation` per faction skips neutral factions as a whole, the divided
strength is read at offset `2 + distance / 5` (exact for integer distances below 20), and each faction's sum goes
to friend or enemy. Centers and party targets have their own inner loop (no follower check for centers). The old
script `party_calculate_and_set_nearby_friend_enemy_follower_strengths` is removed.
Differential test: 0 differences in 540 calls over 120 days. (The first run found a bug in the faction lookup,
which compared stale group slots, and a false alarm of the tool: `troop_inventory_slot_get_*` now counts as a
reading operation in `tests/mstest/difftest.py`.)
Profile, 120 days: the nearby search went from 21.6 ms per recalculation (1,768 ms over 82 runs in a 20-day
profile of `HEAD`) to 9.2 ms (`init_ai_calculation` self time, 4,970 ms over 541 runs, including the phase 1 loops):
about -58 %, roughly -6.7 s per 120 days and -12 ms in the frames of the recalculation.

3c dropped: `lord_get_home_center` costs 2.3 s per 120 days in total (about 2.2 calls per checklist run); caching
inside the checklist would save well under 1 s, and the scripts called between the call sites would all have to be
proven not to change its inputs.

New candidate found in the profiles: `cohort_describe_strength_to_s5_and_refil` (13.9 s per 120 days including
`cohort_mark_claimed_troops` 3.0 s and `cohort_count_troop` 1.9 s, 80k calls). Not yet analysed.

Original plan:

`init_ai_calculation` (`module_scripts.py:19995`) calls
`party_calculate_and_set_nearby_friend_enemy_follower_strengths` (`:19919`) for about 665 targets (all centers,
all lord parties, the player). Each call loops over all 305 heroes plus the player and repeats the same per-lord
work (occupation, led party, active, faction, cached strength). 353,845 calls, 14.7 s.

**3a. Compact lord list.** After phase 1 of `init_ai_calculation`, collect (party, faction, cached strength,
AI state, AI object) of every qualifying lord once; the nearby search loops over that list.
Why identical: the search is a pure function of a snapshot. It only writes the three nearby-strength slots of
the target, which nothing inside the search reads. Sums are integer additions, so order does not matter.

**3b. Inline the nearby search** into `init_ai_calculation` (removes about 665 script calls per run and the
`heroes_end` player special case).

**3c. Cache `lord_get_home_center` per checklist run** in `npc_decision_checklist_party_ai` (called again in up to
8 fall-through branches). Only after reading the rest of `lord_get_home_center` for side effects; the cached path
must set `reg0` as the call did.

**Must stay untouched:** `calculate_troop_ai` → `party_set_ai_state` → `troop_does_business_in_center` rolls random
numbers and changes wealth and slots, and each lord reads the AI state set by the previous lord. Never skip,
reorder or merge these calls.

**Expected:** roughly -7 to -10 s and about -30 ms on the 78 ms spike (estimate).

## Step 4: engine callbacks (many tiny calls) - done

Done (December 2026), 4a-4f plus one larger item found in the profile after step 3: a cohort refill
(`cohort_describe_strength_to_s5_and_refil` with `refil_y` = 1) computed the upkeep with `cohort_members_wage` for
every troop that needed no soldiers, although only the description (`refil_y` = 0) shows it. That call led through
`game_get_troop_wage` and the leader's skills to most of the 7.0 M `cf_is_high_officer` calls. It is now skipped for
refills; `reg0`-`reg2` differ after such a refill, no caller reads them.
Differential tests over 120 days, 0 differences: refill 83,466 calls (without `reg0`-`reg2` and
`set_trigger_result`), wage 154,206, skill modifier 156,977, party speed 3,767,113, party sight 4,048,009,
production 1,721,328. Not covered by the headless run: cohort screens, party window, sailing of the player.
Profile, 120 days: all module code 115.9 s -> 107.0 s (-8.9 s, about -8 %). Including called scripts: refill
13.9 -> 8.3 s, party sight 5.2 -> 3.1 s, party speed 6.0 -> 5.5 s, production 2.8 -> 2.6 s. One run each, so small
differences are within the noise.

Original plan:

Each is a small saving per call, but they run millions of times.

| Item | Where | Change | Why identical |
|---|---|---|---|
| 4a | `game_get_skill_modifier_for_troop`, leadership loop (`module_scripts_hardcoded.py:8463`, also `:8440`) | Range prefilter on the officer troop ids before `call_script, "script_cf_is_high_officer"` / `cf_is_low_officer` (4.79 M calls) | The prefilter is a superset of the officer list; the scripts have no side effects; failing either way fails the same iteration. Use symbolic `trp_` names, never numbers |
| 4b | `game_get_troop_wage` (`:5226`) | Compute persuasion only when level > 23; drop the dead first `store_faction_of_party` | Value only used there; `reg0` is overwritten at the end |
| 4c | `game_get_party_speed_multiplier` (`:8618`) | Read `slot_party_on_water` and `slot_party_type` once after the land/water block; one `get_party_ai_behavior` read for both lord branches | Nothing writes those slots after the block; the two behaviours are exclusive |
| 4d | `game_check_party_sees_party` (`:8544`) | Inline `get_relation_between_parties` | Same factions → relation 100, never < 0; `reg0` is restored by the script |
| 4e | `game_get_skill_modifier_for_troop` | Move the intelligence read into the book-skill branches | Pure read, only used there |
| 4f | `center_get_production` | Cheap pre-check before the second `good_price_affects_good_production` chain | Branches are exclusive |

Loop breaks use the module's existing idiom of assigning the loop's end variable (for example
`module_scripts.py:7959`), never the loop counter. **Expected:** roughly -4 to -6 s total (estimate).

Excluded until tested: replacing `get_troop_item_amount` with `store_item_kind_count` (stack counting and `reg0`
may differ), and caching `cohort_count_troop` (`party_add_template` may roll random numbers).

## Step 5: realm stability and lady locations - done

Done (December 2026). 5a and 5b are one change inside `evaluate_realm_stability`: faction and
liege are resolved once per realm, the members with their relation to the liege are collected once
(`trp_temp_array_a`: relation slot, `trp_temp_array_b`: weight), and each lord sums over that list. There is no
fallback for the player as liege as planned below: that case was the worst spike. Only `$cheat_mode` 1 and 2 keep
the full script, for its messages. `calculate_troop_political_factors_for_liege` stays for dialogs; its FACTOR 2 and
`evaluate_realm_stability` must be changed together (noted in both).
5c: the search for a lady's home ends at a relation of 20 (spouse, the maximum). Skipping centers of a lord that was
already checked was dropped: at most about 2 s per 120 days are left, and it needs a new troop slot and a global.
Differential tests, 0 differences: 120 days as a vassal, 60 days independent, 30 days as ruler of Rome (player set as
leader at the start), and about 4,250 realm and 6,900 lady calls per save in forced states (ruler, co-ruler, vassal,
no leader, foreign leader, talk troop, all cheat modes, random relations, families and owners), with every lord's
score compared through a hash. Of seven planted bugs six were reported; the seventh changes nothing (a leader's
relation with himself is 0). Not compared, because no caller reads them: `reg2`-`reg17`, `reg56`, `reg57`, `s11`,
`s14`, `s15`, `s60`, `s72`, `s73`; and `s31`, the lady's name after a renaming that the old run does not execute.
Profile, 60 days as ruler of Rome, one run each: `evaluate_realm_stability` 3,528 -> 168 ms, worst call 52.8 -> 2.5
ms; `get_kingdom_lady_social_determinants` 2,029 -> 1,514 ms; all module code 54.0 -> 50.5 s.

Original plan:


**5a. Political score only.** `evaluate_realm_stability` (`module_scripts.py:39631`) calls
`calculate_troop_political_factors_for_liege` for every lord of the realm but only uses `reg3`. The script also
computes security (two loops over all centers), morality, ideology (`rebellion_arguments`) and more, and does
O(members²) relation calls. A dedicated helper that computes only the `reg3` path (`:40189-40253`), with a fallback
to the full script for the player as liege, `fac_player_faction` and `$cheat_mode` ≠ 0.
**Risk: medium.** The full script leaves `reg1`-`reg17`, `s15` and others set; all callers of
`evaluate_realm_stability` must be checked to ignore them (6 call sites). The differential test must compare
`reg3` for every (lord, liege) pair and all registers callers read.

**5b. `rel(member, liege)` once per realm** instead of once per (lord, member).

**5c. Lady locations.** `get_kingdom_lady_social_determinants` (`:41036`) calls
`troop_get_family_relation_to_troop(lady, castle_lord)` for every walled center of the faction; centers held by
the same lord repeat the identical call. Only the first center of each lord can win (strict `gt`), so later ones
can be skipped. Keep the call when `$cheat_mode` is 2 (`s11` is displayed).

**Expected:** the 51 ms stability spike drops to roughly 10 ms; about -5 s total (estimate).

## Step 6: small spikes - done

Done (December 2026):
6a: `build_close_center_list` lists the pairs of centers closer than 25 once on `trp_province_array` (slots from 1000),
in the original order; `find_neighbors` builds it when it is missing and otherwise only checks the factions.
6b: `sort_tournament_participant_troops` calculates the points once per participant (`trp_temp_array_a`) and swaps them
with the troops.
6c: the daily food moved from trigger [69] into `player_party_consume_food`. It lists the available food once (owner and
inventory slot, mules of the follower party first) and again after a stack ran out or after the "nothing to eat"
branch. `consume_food` is removed.
Bug fixed before 6c, the only change of the outcome: `consume_food` searched the mules with the inventory size of the
player, so food in the slots beyond it was counted as available but never eaten.
Differential tests, 0 differences (6c against the version with the mule fix): 120 days, and about 480 forced states per
script (up to 350 men, double consumption, follower party, rotten food, only drinks, no food, food only in the last
mule slots, rations of a lord; tied points and empty places; random owners of the centers). All six planted bugs were
reported. Not compared: `slot_item_is_checked`, which every reader resets first.
Profile, 120 days, one run each, average / worst per day: `find_neighbors` 8.2 / 16.2 -> 0.3 / 5.8 ms (the worst is the
one run that builds the list), tournaments (trigger [83]) 0.9 / 14.2 -> 0.1 / 2.0 ms, food (trigger [69]) 3.2 / 13.8 ->
0.4 / 0.9 ms. All module code 107.0 -> 102.9 s (includes step 5). The slowest frames are still 77-123 ms: they come from
the trade good prices and the AI recalculation, not from this step.
New candidate: `randomly_start_war_peace_new` (trigger [47]), 19.5 ms per day, worst 34.6 ms. Not yet analysed.

Original plan:

| Item | Spike | Change | Note |
|---|---|---|---|
| 6a `find_neighbors` (`:61080`) | 15 ms daily | Precompute once the list of center pairs closer than 25; daily only re-evaluate factions on that list | Verify centers never move; keep the final `reg0` |
| 6b tournaments (trigger [83]) | 21 ms | Cache `get_troop_priority_point_for_tournament` per participant before the exchange sort (8,000 → 128 calls) | Same comparisons and swaps; keep the final `reg0` |
| 6c food (trigger [69]) | 23 ms | Recompute available food only after a stack ran out | Exactly one random roll per man must stay; **medium-high risk**, last |

## Order and checkpoints

| Order | Step | Risk | Main gain |
|---|---|---|---|
| 1 | Step 0 helper | - | Fast, repeatable verification |
| 2 | Step 1 `process_alarms` | Low | ~-30 s total, ~-20 ms in worst frames |
| 3 | Step 2 economy | Low-medium | 99 ms spikes → ~50 ms |
| 4 | Step 3 AI recalculation | Low (3a/3b), medium (3c) | ~-8 s, 78 ms → ~50 ms |
| 5 | Step 4 callbacks | Low | ~-5 s |
| 6 | Step 5 stability | Medium | 52 ms → ~10 ms |
| 7 | Step 6 small spikes | Low-high | 15-23 ms spikes |

Per step: implement → `python tests/check.py` → differential 120-day run (0 differences) → 120-day profile run
compared with this baseline → one commit per step with `Changelog: Changed: ...` describing the smoother map.

Result (December 2026, all steps done): all module code 171.0 s before step 1 (hordes already counted, see step 1) ->
102.9 s per 120 days, about -40 %. The five slowest frames went from 170-110 ms (baseline) to 123-77 ms.

## Possible future improvements

From the profile after step 6 (120 days, 102.9 s in module code). Total times are for 120 days. Nothing here is
implemented; the ideas come from reading the code and the gains are not measured. The hard rule above applies to all
of them, except where "changes the outcome" is noted.

**Spikes (visible stutters)**

| Candidate | Now | Idea | Watch out |
|---|---|---|---|
| F1 `update_trade_good_prices` (trigger [62], every 72 h) | 49 ms per run, worst 60 ms; leads four of the five slowest frames | Read what does not depend on the good (terrain, faction, bound center) once per center; inline `center_get_consumption` | Prices written earlier in the run feed later production: keep the order of centers and goods, never cache production |
| F2 AI recalculation (trigger [46]) | 36 ms per recalculation (622 runs, 22.4 s in total), worst 57 ms | Look at `npc_decision_checklist_party_ai` (8.8 s) and `find_center_to_attack_alt` (2.6 s) for work repeated for lords of one faction | Lords read the AI state of earlier lords and roll random numbers: no reordering |
| F3 `randomly_start_war_peace_new` (trigger [47], daily) | 19.5 ms per day, worst 34.6 ms | `npc_decision_checklist_peace_or_war` (0.58 ms, about 32 calls a day) loops over all parties of the map each time. Collect the kingdom parties with value, faction, original and former faction once per daily run | A declared war or peace runs scripts between the calls: check that they do not change parties or factions, or collect again after one. Dialogs and menus call the script too and need the full scan |

**Total time (smoother fast-forward)**

| Candidate | Now | Idea | Watch out |
|---|---|---|---|
| F4 `process_alarms` | 12.6 s, still the largest script | Group the collected lords by faction, as in step 3, and test the relation once per center and faction | `slot_center_last_spotted_enemy` keeps the last match in party order, so grouping must still find the highest position in the list |
| F5 `count_parties_of_faction_and_party_type` | 3.6 s, 29,500 calls of 0.12 ms | Each call scans all parties for one faction and type. `module_triggers.py:548` and `:553` call it per kingdom: count both types for all factions in one scan at the first call of an hour | Each faction and type is asked at most once per run, so a new caravan does not change a later count; confirm that creating one creates no other party of these types. Menus use the script as well |
| F6 Cohorts: `cohort_describe_strength_to_s5_and_refil` with its helpers | 8.3 s | `cohort_mark_claimed_troops` (3.1 s, 147,000 calls) builds a party from every cohort template just to list its troops. Keep the troops of each template in a list | `party_add_template` may roll random numbers; first test whether the sequence stays the same |
| F7 Trigger [55], lords attach to towns (every 0.1 h) | 2.3 s | Loops over all heroes 10 times per game hour; test the cheapest condition that rejects most lords first | The conditions have no side effects, but keep the order of the lords |
| F8 Trigger [122], scouts (every 0.2 h) | 2.2 s | Loops over all parties to find a few scouts. Keep a list or a count of scouts and skip the loop when there are none | Scouts are created and destroyed in several places |
| F9 `script_execude_debug_message` | 0.5 s, 1.25 M calls | Called at the start of every trigger, but its body is commented out. Remove the call from the triggers that run every frame, or everywhere | Smallest gain, no risk for the game; the calls are handy to find a crashing trigger |

Suggested order: F3 (clear cause, daily stutter), F5 (simple), F4, F1, then F6. F2 has the largest total but the highest
risk. Engine callbacks (`game_get_party_speed_multiplier`, `game_check_party_sees_party`, 8.5 s) cost 0.8-1.5 us per
call; little is left to gain there without calling them less often, which the engine decides.

Beyond that, larger gains need changes of the outcome (next section). The most useful one would be spreading the price
update (F1) over several frames, because it causes most of the remaining slowest frames.

**For the next tests:** a normal run covers rare states badly (large player army, follower party, rations of a lord). For
steps 5 and 6 a temporary compiler plugin with an extra trigger put the game into random states and called the
tested scripts through the wrappers of the differential test, followed by planted bugs to prove that the test sees
them. That driver is not in the repository; making it an option of `tests/check.py engine campaign --diff` would save
time in every further step. Runs with a large player army should be profiled as well.

## Needs approval (would change the outcome, not part of this plan)

- Spreading periodic work over several frames or hours: price updates in batches, staggered merchant restocking,
  `process_alarms` with a larger modula, the daily war/peace run spread over the day. Changes when things happen
  and the random sequence.
- Lower frequencies: AI recalculation throttling, realm stability every few days, lady relocation less often.
- Skipping work: villages in the nearby-strength search (their values are read in battle code), unchanged
  factions in realm stability, goods without production in the price update.
- Caching across runs: production, party strengths, family relations, priority points between tournaments.
- Approximations: cheaper distance checks, spatial grids with different rounding, capping tournament size.

## Bugs found in the original code (not fixed)

Found while reading the code for steps 4 and 5 (December 2026). They are older than the optimizations and were left
as they are, because no step may change results. Found by reading, not tried in the game, except 4.

1. **Recruiting argument "can unify the world" ignores the player's lands** (`rebellion_arguments` in
   `module_scripts.py`, `argument_victory`). The strength should be 5 per center of the candidate's side minus 40, but
   `(assign, ":argument_strength", -40)` stands inside the loop over the centers, so only the last center counts: the
   result is always -40 or -35. Fix: move the line in front of the loop. Changes balance: recruiting gets easier
   for a player with many centers.
2. **Commoners may use the wrong title for the player** (`dplmc_print_commoner_at_arg1_says_sir_madame_to_s0` in
   `module_scripts_dplmc.py`). `(store_faction_of_party, ":party_faction")` lacks the party, so the checks for
   membership, recognition and hostility use a wrong faction. About 35 dialog lines call it. Fix: add `":party_no"`,
   after the check that it is valid (`ge 0`).
3. **Unkept promises of land do not count** (`rebellion_arguments`, `argument_benefit`; very likely a bug). Every lord
   still waiting for a promised fief should cost 20, but the loop tests `(neq, ":lord", "$g_talk_troop")`, which always
   fails for the lord being recruited. Probably meant: `":lord_promised_fief"`. Changes balance: recruiting gets harder
   for a player who breaks promises.
4. **Script error for a realm without a leader** (`rebellion_arguments`, `store_faction_of_troop` with candidate -1:
   "Invalid Troop ID: -1"). Seen only in the stress test that forced this state, never in normal campaign runs.
   `evaluate_realm_stability` no longer reaches it outside cheat modes 1 and 2;
   `calculate_troop_political_factors_for_liege` still does for its other callers. Fix: skip the arguments without a
   liege.
5. **Wrong operation for some heroes' title** (`dplmc_print_commoner_at_arg1_says_sir_madame_to_s0` in
   `module_scripts_dplmc.py:4437`). `(assign, ":title_level", "str_dplmc_sirmadame")` assigns a string ID to the title
   level instead of storing the string in `s0`. It should be `(str_store_string, s0, "str_dplmc_sirmadame")`, as in the
   subordinate script at line 4341. The title stays `sir/madam` instead of `sir/madame`, and `reg0` returns a string
   ID instead of 1. Separate from item 2 in the same script.
6. **Stale `reg6` in the refill cost debug message** (`module_simple_triggers.py:1512`). After
   `script_cohort_describe_strength_to_s5_and_refil` with `refil_y = 1`, the trigger adds `reg6` to `:refill_costs`.
   On the AI-lord path the script never writes `reg6` (only for the player at `module_scripts.py:78565`, or in
   description mode at `:78628`), so the sum is garbage. It is only shown with `$cheat_mode >= 1`
   (`module_simple_triggers.py:1520`), so gameplay is not affected. Fix: return the actual refill cost in a defined
   register, or set `reg6` in refill mode.

## Related bugs fixed while the optimizations ran

Found in nearby bug reports, not while reading for an optimization step, and fixed in the same period.

1. **Steppe hordes did not fight and were invisible to the campaign AI** (`module_party_templates.py`,
   `header_parties.py`, `module_scripts.py`, `module_scripts_hardcoded.py`). Both horde templates used
   `merchant_personality` (aggressiveness 0), carried goods, and spawned without `slot_party_type`, so they never
   attacked and settlements, nearby-strength checks and lords' sight checks ignored them. Fixed in `5412019` with
   `horde_personality`, `spt_horde`, `script_horde_init`, visible hordes and no goods flag. Hordes in older saves
   still do not get `spt_horde`; left open.
2. **Horde cached strength was calculated only at spawn** (`script_horde_init`). The value froze at the spawn terrain
   and never followed losses. The calculation was removed and hordes were left out of `process_alarms`.
3. **The player's faction was neutral to the Alans** (`module_factions.py:53`). `fac_player_supporters_faction` had no
   `("alans", -0.15)` entry, so as Emperor Roman armies ignored Alan Raiders and did not join battles against them.
   Fixed in `7a35f01`.
4. **Upgraded custom legion troops were not counted in their cohort**
   (`script_cohort_describe_strength_to_s5_and_refil`, `script_cohort_refill_garrison`). A hardcoded whitelist missed
   custom troops, so AI generals recruited replacements indefinitely. Fixed in `5412019`.

## Open questions to settle during implementation

- `process_alarms`: can the sortie block change a party's active state, type or faction? (Step 1)
- Maximum number of villages bound to one town (size of the scratch lists). (Step 2a)
- ~~Full read of `decide_faction_ai` and `lord_get_home_center` (side effects, registers). (Step 3)~~ Not needed:
  3c was dropped.
- Callers of `evaluate_realm_stability`: which registers and strings they read afterwards. (Step 5a)
- ~~Do centers ever change position (`find_neighbors` precompute)? (Step 6a)~~ No: no script moves a center.
- Free slot ranges for all scratch arrays (check with `tests/check.py` `slot-overlap` and a usage scan).
