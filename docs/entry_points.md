# Entry points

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
| 60 | Guard (tier 1 troop) |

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
