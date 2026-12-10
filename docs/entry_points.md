# Minor faction capital entry points

Minor faction capitals are the towns from `p_baquates_town_1` to `p_hanging_gardens`. They use one scene (the town center) with 61 entry points, numbered 0 to 60.

## Visiting the capital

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

## Attacking the capital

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
