---
name: warband-interior-scenes
description: Build, furnish, review or fix interior scenes of Mount & Blade Warband (castle halls, prisons, taverns, houses, palaces, temples) by putting together normal props in a .sco file, including research, room concept, matching materials, light, food and wine, NPC entry points, checks, engine pictures and safe installing. Use whenever the user wants a new interior, an empty indoor scene filled, an existing hall or prison changed, props placed or removed in an indoor scene, NPCs to stand or face differently, or reports overlapping, floating, badly matching or too dark props indoors.
---

# Interior scenes from props

The user builds interiors out of normal props, not out of ready interior meshes: houses and walls turned inward as walls, floor slabs, a platform or wall as ceiling. The tools are in `tools/interiors/` (see its `README.md`). Scenes to learn the technique from: `castle_nabatean_interior` (built by `nabatean_hall.py`), `castle_nabatean_prison`, and the user's own scenes: Alexandria (`town_20_*`), Thebae (`town_48_*`, `theben_*`), `castle_berber_prison`, `castle_berber_interior`.

Load `warband-scene-props` for new props, `historical-picture-research` for pictures and `warband-testing` for engine runs. Interiors need no AI mesh.

## Workflow
1. **Look first.** Find the scene in `module_scenes.py` and where it is used (`grep` its name in `module_scripts*.py`), and `scene_file.py dump` it: is it empty (28 bytes)? Look at one or two scenes of the same culture.
2. **Research and concept** for anything but a plain cellar: how did such a room look c. 50-70 AD? Say what is a find and what is your own design. Then propose shape, walls, floor, ceiling, door, furniture and light in a short table. **When the user asks for a plan, change nothing before they agree.**
3. **Choose the props** with `find_props.py` (`used` shows what the user already uses for that purpose). Check that the materials belong together before building.
4. **Build** a script with `place.py`, with `nabatean_hall.py` as an example of the calls, not of the look. Keep the script and its `.sco` in the scratchpad.
5. **Check** with `check_scene.py` and **look** with `render_scene.py`: whole room from both ends, each corner, the plan, and close views of new things from a low angle. Fix everything marked `<<<`, `CUTS`, `HOLE` or `SMALL COLLISION PROP`.
6. **Show the picture** before installing when the look is new or was criticised.
7. **Install** with `scene_file.py install`, then take engine pictures and judge the light and colours there.
8. **Tell the user** what to look at and what was not tested (usually entering through the castle menu, real lords, the exit).

```powershell
python tools/interiors/find_props.py used "door|gate"
python <scratch>/my_scene.py <scratch>/my_scene.sco
python tools/interiors/check_scene.py <scratch>/my_scene.sco
python tools/interiors/render_scene.py <scratch>/my_scene.sco <scratch>/my_scene.png --view 0,6,1.8,0,-6,1.4 --top 16
python tools/interiors/scene_file.py install <scratch>/my_scene.sco castle_x_interior
python tests/check.py engine shot --scene scn_castle_x_interior --size 1 --at 4 --camera=-30,-5,2.3,-5,0
```

A script in the scratchpad needs `sys.path.insert(0, r"<repo>\tools\interiors")` before `from place import Scene`. The camera of the engine shot uses world coordinates (room origin -30,0), pitch and yaw.

## What the user wants
From reviews of real results; keep them.

**Style**
- **No fixed style.** Each room gets its own look from its culture, purpose, owner's wealth and the user's wishes. Props and colours the user suggested for one scene belong to that scene only; do not carry them over to the next, and do not treat the example scenes as templates for looks.
- **Materials of one room belong together** in richness, stone type and colour: walls, floor, ceiling, door, columns and furniture. In one hall, fine columns next to a plank ceiling, rough stone and a plank door were rejected. Decide the level of richness first, then choose every part for it.
- **Everything must be recognisable.** If the user has to ask what a construction is meant to be, change it or take it out.
- **As much detail as the room's purpose asks for:** a cellar can stay plain, a hall in use shows signs of life (food, drink, storage, whatever fits).
- When several looks are possible, propose two or three and let the user choose.

**Placement**
- **No overlaps**, also not with parts of big props that reach into the room (posts, beams, plinths).
- **Nothing floats and nothing pokes through** (food through its plate, fruit heaps on flat plates: heaps only in bowls, filled to the wall).
- **Pointed amphorae (`x_amphorae_1`, `_2`) cannot stand alone:** they lean on a wall or a big jar, foot away from it. A leaning sack also has its **top towards the wall**. `check_scene.py` prints the direction of the top; after turning a prop by about 180 degrees the sign of the tilt changes.
- **Never scale props with a collision object to tiny sizes** (the user has seen crashes). Limit used here: 0.5. Take a prop of the right size, or sink a big one into the floor or wall.

**Entry points**
- The arrow is the direction the NPC looks. **NPCs stand as if they were talking:** groups of two or three, about 1.2 m apart, facing each other (`Scene.talk`). Lords fill the entries in order, so a group uses consecutive numbers.
- Guards and the player look into the room; the lord and spouse stand half turned to each other and to the player.

**The user's edits come first**
- Never overwrite a scene the user has changed with a rebuilt one. `diff` their version against yours, keep their changes, and learn from them. "Do not change the scene" means look only.
- If Warband is open with the scene, the user's next save brings the old version back. Install only when it is closed (`install` checks this), and ask the user to reopen the scene.

## Techniques
- **Place:** build around a room origin away from the scene mesh at (0, 0); `place.py` uses (-30, 0). The scene mesh of `module_scenes.py` stays there unseen.
- **Walls:** `find_props.py planes` gives the plain faces of houses and walls. `Scene.face(name, side, dist, off, z)` puts such a face at a distance from the middle; sink ugly bases below the floor and let tops end above the ceiling. Walls may run on behind the corners.
- **Two-part walls** (painted or panelled lower part): a second wall prop sunk to the wanted height, a few cm in front of the first, as one continuous band.
- **Ceiling:** for example a plain wall lying on its face, or a platform turned upside down.
- **Built-in benches and podiums:** a wall prop sunk until only the wanted height looks out of the floor (a seat is about 0.5 m).
- **Tilted props:** the third row of the rotation is where the top points.
- **Light is per vertex** (`calculate_point_lights_diffuse`, colour / distance squared, no shadows). A 50 m slab or a 34 m wall stays bluish or black because its corners are far outside. Let four slabs meet in the middle of the room, use smaller props, or put lights near the corners of big faces. Lamps close to a finely divided wall burn it out to yellow-green: `light_red` at 0.5, a little off the wall.
- **Shadows:** `shadow_circle_2` under columns, jars and tables, `shadow_square_2` along benches and walls.
- **Header and tail** of an indoor `.sco` without AI mesh are in `place.py`. The engine finds props by name; the numbers in the file may be old.

## Entries and exits
Check the menu and script that fill the scene before relying on this; it is what the castle scenes use.

| Scene | Entries |
|-------|---------|
| Castle hall (`mt_visit_town_castle`, `script_enter_court`) | 0 player; 1 special visitor; 6, 7 guards; 8 companion; 10 lord or spouse, 11; 16-31 lords, spouse, ministers in order; 32 bard; 5, 9, 33, 34, 35 other guests. Town halls of Rome also use 40, 60-62, 70-77. |
| Castle prison | 0 player; 16-31 prisoners; 32, 34 others; 33 torturer |

Exit = passage (type 5) in front of the door. Halls: entry 2, menu item 8. Castle prisons: entry 7, menu item 8 ("To the courtyard"); towns use menu item 3. The entry number is where the player arrives in the courtyard.

## New props, compiling, files
- New prop meshes go into `props_acan.brf` and to the end of `module_scene_props.py` (skill `warband-scene-props`). **Compile before the scene is opened or saved in the editor**, or the unknown props can get lost. Say so to the user. Compile only when they agree: it also mirrors the module to Steam.
- When only a BRF or a `.sco` changed, no compile is needed: copy the file to the module, the Steam copy and the repository, and ask for a restart of the game.
- Do not use `sync_assets.py pull` when `status` lists files that are not yours; copy only your own.
- Compare a changed BRF with the old one mesh by mesh. The user edits props by hand (food on `roman_palace_table_large_meal_b` lies 5 cm lower than in `design.py`); keep that.
- Commit only when asked. Example: `Changelog: New: The Nabataean castles have their own banquet hall and prison.`

## Mistakes already made (do not repeat)
- Checked jars against walls and spawn points only: one stood 57 cm inside a corner post.
- Judged a new prop from above only: hovering dates and cheese poking through the plate were seen only from a low angle.
- Scaled fruit heaps to fit a bowl: their uneven outline always leaves gaps; the heap has to be shaped (`filled()` in `tools/scene_props/design.py`).
- Replacing a block of a script by "up to the next bracket" silently removed a prop (`plate_gold_wine`) the scene used: compare the list of names before and after.
- Trusted preview colours: the red wall was black and the floor blue in the engine.
