---
name: warband-exterior-scenes
description: Plan, build, rework, review or fix exterior scenes of Mount & Blade Warband (castles, towns, villages, courts, gardens, markets, fields, camps, tombs) from terrain, props and plants in a .sco file, including layout, terrain, walls, stairs, cliffs, AI limiters and barriers, ground paint, entry points, AI mesh, checks and installing. Use whenever the user wants a new outdoor scene, a castle or town exterior changed, props, fields, gardens or stairs placed outdoors, or reports floating props, gaps between walls, houses or cliffs, soldiers falling off walls, getting stuck or being blocked, or wrong ground textures. Not for indoor rooms (warband-interior-scenes) or for generated battlefields without buildings (warband-scene-gen).
---

# Exterior scenes from props

The tools are in `tools/exteriors/` (see its `README.md`). The example is `nabatean_castle.py` (`castle_nabatean_exterior`), which the user reviewed five times in December 2026 until it was right; the rules below come from those reviews. It shows how the parts work together and is no template for looks.

Load `warband-aimesh` for AI mesh problems, `warband-scene-props` for new props, `historical-picture-research` for pictures. `find_props.py` and `scene_file.py` are in `tools/interiors/`.

## Workflow
1. **Look first.** Find the scene in `module_scenes.py`, who uses it, and `scene_file.py dump` it: empty, or somebody's work? Look at the interiors that belong to it and at one or two scenes of the culture.
2. **Plan before building** when the scene is new: how such a place looked c. 50-70 AD (say what is a find and what is your own design), a layout sketch, the prop sets with pictures, what is missing, what you leave out. **Change nothing before the user agrees.**
3. **Choose the props** by material (`find_props.py material`), so that walls, stairs, towers and fillers share one plaster or stone.
4. **Build** a scene script with `exterior.py` in this order: terrain, walls, buildings, stairs, limiters, clutter, plants, entry points, paint. Keep the script in `tools/exteriors/` when the scene is finished, because the user will come back to it.
5. **Check:** `build_scene.py` must say `AI mesh checks: OK`; go through every `<<<` of `check_exterior.py` and `prop_heights.py --check`.
6. **Look** at pictures from eye height: every stair foot, fence end, wall-to-cliff joint, garden, field and terrace; and `--top` plans of stairs, wall walks and gates with AI mesh and limiters.
7. **Install** and tell the user what to look at, what is a guess, and what was not tested in the game.

```powershell
python tools/exteriors/build_scene.py tools/exteriors/my_scene.py castle_x_exterior <tmp>/x.sco --png <tmp>/ai.png
python tools/exteriors/check_exterior.py <tmp>/x.sco --code castle_x_exterior
python tools/exteriors/prop_heights.py --check <tmp>/x.sco --code castle_x_exterior
python tools/exteriors/render_exterior.py <tmp>/x.sco <tmp>/x.png --code castle_x_exterior --view=262,188,27,248,176,20 --top 249.5,159,9 --cut 18,290,398,60,285
python tools/interiors/scene_file.py install <tmp>/x.sco castle_x_exterior --over <file the new one was made from>
```

## What the user wants

**Heights: nothing floats, nothing is sunk by accident**
- **Take the height of a prop from hand-made scenes** (`prop_heights.py`), not from its bounding box. Many houses have a deep base: `arabian_village_*` stand with their origin on the ground, but by the bounding box they were placed 2.9 m too high. Market stands have their origin 1.5 above the ground, except `market_stand_food_b` and `_cloth_b` (0).
- **Every stair ends in the ground**, also small wooden ones: the lowest step and the beams at its sides (`mp_stairs_small` at a 1.2 m platform: z +0.11, z scale 0.65).
- **Fences:** `crude_fence_small` has a post at one end only. The open end needs a post of its own (`Exterior.fence` does it), or the rails hang in the air.
- **No steps in low walls.** On a slope, separate level pieces look like stairs: tilt every piece with the ground, one top line (`garden_wall`).

**Walls, stairs, buildings**
- **Stairs in the same plaster as the wall.** Not `arabian_castle_stairs_2` (stucco_6_new) at a stucco_5 wall; `arabian_village_stairs` is stucco_5.
- **Stairs lead somewhere**, their landing is level with the walk and runs a little into the wall: no gap.
- **Between two levels use broad stairs**, not an earth ramp with side walls.
- **Connect every walk with the ground**, also a low inner wall: stairs from the higher court on both sides of its gate.
- **A keep is a massive building joined to walls, stairs and cliff**, never a lone tower.
- **Every open side of a terrace has a parapet.** Small `house_extension_*` props with a door give such a terrace an entry.
- **High places are reachable on foot:** a cliff top with an altar gets a wall behind the keep that runs into the rock, its top at the height of the walk.
- **Fill narrow gaps** between houses and walls with a wall prop of the same plaster (`egy_wall_tower4` there; the inner wall itself only from `egy_wall_tower5`).

**Rock**
- **Cliff props fit together:** the face of each piece ends inside the next one (`cliff_chain`). Never close a gap with a barrier.
- **Close the gap between wall and cliff** by letting the wall run on into the rock.
- **Rock keeps its rock texture**, no stucco on it. A cave gets a black shadow circle (`shadow_circle_1`, `_2`) inside, so that it looks dark from outside.

**Fields and gardens**
- **Date fields (`desert_field`) lie in the ground:** lower the terrain (`sink_field`, a pit with an earth bank), scale the prop 1.15 so that all its edges end inside the bank, and paint **`path`** at full strength around and between the fields: it blends with the mesh.
- **Wheat:** single `wheat` plants, 50 or more (`Exterior.wheat`), or the field prop turned with the slope.
- **Gardens are symmetric:** the same palm variant at matching places, flowers in every parterre that fit into it. **Parterres stand at least 2 m away from a pool**, with 2.5 m between two of them, so that the AI mesh gets clean faces.
- **Palace courts and gardens are painted `village`** (`paint_solid`).

**Life**
- **Boxes, benches, jars, sacks and carts stand beside walls and buildings**, never in the middle of a court.
- **Give empty corners a purpose** that fits the place. The user asked for an archery range between garden, palace and cliff, more fields in a corner of the map, and a slave market (platform against a house, posts with chains, awning, pen).

**Materials and style**
- The user names the plasters and prop sets. No new materials when existing ones do; retexture or vary props instead, and use vertex colours for painted parts. The richer plaster (`stucco_byz` in the Nabataean castle) is for noble buildings.
- Props the user ruled out for one scene (there: `dacian_wall`, buildings called "persian") belong to that scene. Ask when unsure.

## Soldiers: limiters and barriers
- **AI limiters on both sides of every wall walk**, parapet and inner edge, turned inwards, so that nobody falls off. The closed side has a direction (local -y of `ai_limiter_4m_double` is where the soldiers walk): `limiter(a, b, z)` has the walkable side on the right of a to b. Gaps only where stairs and ladders arrive. For a walk with towers build once, then `walkway_outline()`.
- **Inner edges are straight lines.** No little detours around a merlon.
- **Stairs:** limiters on the open side and behind the landing, never across the steps. They **start where the steps are 1.6 m above the ground and follow the steps**: a limiter that reaches the ground or stands beyond the foot blocks people who walk past (`stair`, `stair_limiters`).
- **Every market and weapon stand gets a barrier cube** (`Exterior.stand`), or soldiers get stuck inside. Pools and flower beds are closed too.
- **Barriers and limiters have a direction**, which their colour in the editor shows. A barrier turned the wrong way lets people in and not out. Use as few as possible.

## Techniques
- **Terrain** is a grid (3 m in the example, from the terrain code). `e.level(distance, height, fade)` with `e.rect` or `e.path` shapes it; put edges between two heights under a wall. Level the ground under tents and houses. Rock needs terrain at full height behind its face and below its foot in front.
- **AI mesh:** `build_scene.py` builds it on a flat variant: date fields level, `block` boxes closed, `ai_floor` as an even floor on bumpy cliff tops. Building it on the real pits and rocks gave hundreds of tiny faces or failed checks. A "face thinner than 0.1 m" often comes from a limiter that leaves only a narrow walk: move it to the merlons or to the outer edge.
- **Paint:** `paint` has soft, noisy edges, which also thin out the layer; `paint_solid` keeps it at full strength.
- **Buried stairs:** `arabian_village_stairs` is 7.6 m high; for a 1 m step most of it lies in the ground. The code stops when its foot would end above it.
- **Platforms on the wall and other heights** come from the mesh (`find_props.py planes`), then `walk height = z + height * scale`.
- **Many plants cost frame rate:** 2300 plants, 1900 of them wheat, are in the example; ask the user to watch it.
- `mud_wall_low` scaled to 0.14 x 0.2 is used as garden wall and loads in the editor, although small scales of props with collision have crashed the game indoors. Do not go smaller.

## Entry points and passages
Yaw 0 looks north, 90 west. All must stand on the AI mesh. This is what the castle missions use; check the mission before relying on it.

| Entry | Use |
|-------|-----|
| 0, 1 | travellers outside; player in the court |
| 2, 7 | in front of the hall (a castle guard stands there) and of the prison; the player comes out there |
| 9, 12, 32-39 | walkers of the castle; 8-31 other visitors and guards |
| 16-19 | defenders at the four ladders |
| 20-23 | attackers |
| 24-27 | defenders' reinforcements |
| 40-47 | defenders' archers (40-46 are also the party members in a visit): gate towers, wall, and **one on each side of the inner gate** |
| 60-65 | attackers' archers |

Passages (type 5): menu item 2 at the hall door, 7 at the prison door. The siege missions have archer entries 40-47 only: move one instead of inventing 48, or change the missions, which all castles share.

**Open:** the user wants adjustments for sieges (said on 25.12.2026, not yet described). The siege of the example has not been played.

## Files and the user's edits
- **Work directly on `develop`** (no pull requests for scenes) and put the `.sco` into the **dev module folder** (`[dev]` in `compile_config.ini`), then the same file into the repository. Commit with a `Changelog:` trailer. When only a `.sco` changed, no compile is needed.
- **Never overwrite the user's edits.** Before writing compare the file in the module with the one you made (`--over`; from the cloud: size and date). If it changed, `scene_file.py diff` it, and either change their file or take their edits over into the script first.
- Ask the user to **reload the scene without saving** the open one, or the editor writes the old version back.
- New props must be compiled before the scene is opened in the editor.
- When a review point is unclear or cut off, do the most likely thing, say so, and ask.

## Mistakes already made (do not repeat)
- Checked "touches the ground" only: the houses passed, because their deep base reached down while their doors hung 2.9 m high. `prop_heights.py --check` finds that.
- Checked the lowest point of a stair or fence only: the posts stood, the foot of the stair and the open rail floated. Look at both ends.
- Limiters over the whole outline of a walk ran across the stairs; limiters down to the foot of a stair blocked the court.
- A cave that was only a gap between two cliff pieces got a barrier instead of being closed.
- Placed walls by the size from memory: a 0.25 m gap between the inner wall and its gateway stayed unseen for several versions. `--cut` and `NARROW GAP` show it.
