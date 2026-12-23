#!/usr/bin/env python3
"""Vegetation zones: which plants grow where in the ancient world, and where each zone lies on the
campaign map.

    python tools/scene_gen/flora_zones.py                    # list the zones, check the table
    python tools/scene_gen/flora_zones.py --at -140 119      # zone at a campaign map position
    python tools/scene_gen/flora_zones.py --map zones.png    # the zones drawn on the campaign map

PLANTS groups the flora meshes by what they really show (flora_catalogue.py draws them; the kind
names are misleading).  A plant names its kind and meshes, never an index, so a changed
flora_kinds.txt is noticed.  ZONES says how many of them grow in each habitat.  Natural vegetation
only: no fields, vineyards or orchards.

Left out on purpose: `tree_7` and `small_plant` (skeletons), `aspen` (rocks), `beech`, `tree_f`
and `tree_15` (autumn leaves all year), `desert_flora_a` (looks like prickly pear, an American
plant), palms c, d, e and g and the other s_tree meshes (2,300-4,600 vertices without LODs), and
all grass kinds (the engine grows the grass; thousands of grass objects crashed the game).
"""
import argparse
import os
import sys

import numpy as np

# rt_* terrain types of the campaign map (header_terrain_types.py)
STEPPE, PLAIN, MED, DESERT = 2, 3, 4, 5
STEPPE_FOREST, FOREST, MED_FOREST, DESERT_FOREST = 10, 11, 12, 13
IMPASSABLE = (0, 1, 7, 8, 9)               # water, mountains, rivers


def _p(role, height, spacing, *meshes):
    """role tree|bush; height above the ground in metres (tallest stem); spacing to other plants of the role."""
    return {"role": role, "height": height, "spacing": spacing, "meshes": meshes}


# (kind name, mesh, mesh, ...) entries
PLANTS = {
    # conifers
    "spruce": _p("tree", (14, 24), 4.0, ("tree_new_1", "tree_a01"), ("tree_new_2", "tree_b01"),
                 ("tree_new_3", "tree_c01")),
    "spruce_group": _p("tree", (15, 22), 9.0, ("pine_1", "pine_1_a", "pine_1_b"),
                       ("pine_2", "pine_2_a"), ("pine_3", "pine_3_a")),
    "spruce_dead": _p("tree", (11, 18), 5.0, ("tree_1", "tree_1_b")),
    "spruce_young": _p("bush", (2.5, 5), 3.0, ("bushes09_a", "bushes09_a", "bushes09_b", "bushes09_c")),
    "scots_pine": _p("tree", (17, 25), 9.0, ("pine_4", "pine_4_a"), ("tree_plane", "tree_18_a"),
                     ("tall_tree", "tall_tree_a")),
    "juniper_group": _p("tree", (7, 11), 9.0, ("tree_12", "tree_12_a", "tree_12_b", "tree_12_c")),
    "juniper": _p("bush", (3, 6), 3.5, ("bushes07_a", "bushes07_a", "bushes07_b", "bushes07_c")),
    # broadleaf trees
    "broadleaf": _p("tree", (16, 24), 6.0, ("tree_8", "tree_8_a", "tree_8_c")),
    "broadleaf_single": _p("tree", (10, 16), 7.0, ("broadleaf_single", "s_tree_j")),
    "broadleaf_dry": _p("tree", (7, 12), 7.0, ("broadleaf_dry", "olive_tree")),
    "broadleaf_grove": _p("tree", (18, 27), 11.0, ("tree_16", "tree_16_a", "tree_16_b")),
    "young_wood": _p("tree", (13, 21), 10.0, ("tree_10", "tree_10_a", "tree_10_b", "tree_10_c"),
                     ("tree_11", "tree_11_a", "tree_11_b", "tree_11_c")),
    "birch": _p("tree", (13, 20), 5.0, ("tree_5", "tree_5_b", "tree_5_c", "tree_5_d"),
                ("tree_17", "tree_17_d")),
    "birch_group": _p("tree", (14, 21), 10.0, ("tree_17", "tree_17_a", "tree_17_b", "tree_17_c")),
    "birch_young": _p("bush", (3.5, 6.5), 3.5,
                      ("bushes10_a", "bushes10_a", "bushes10_b", "bushes10_c")),
    "poplar": _p("tree", (15, 24), 5.0, ("tree_14", "tree_14_a", "tree_14_b", "tree_14_c")),
    "willow": _p("tree", (3, 5), 4.0, ("tree_3", "tree_3_a", "tree_3_b"), ("tree_19", "tree_19_a")),
    # southern trees
    "cypress": _p("tree", (8, 14), 3.0,
                  ("cypress_new", "cypress_new_a", "cypress_new_b", "cypress_new_c")),
    "olive": _p("tree", (4.5, 8), 6.0, ("oliv_tree", "oliva_tree_a", "oliva_tree_b", "oliva_tree_c",
                                        "oliva_tree_d", "oliva_tree_e")),
    "stone_pine": _p("tree", (9, 14), 8.0, ("acacia_a", "acacia_savana_a")),
    "acacia": _p("tree", (4.5, 9), 8.0, ("acacia_a", "acacia_savana_a")),
    "pale_tree": _p("tree", (7, 11), 10.0, ("acacia_a", "acacia_a")),
    "palm": _p("tree", (8, 15), 4.0, ("palm", "palm_a", "palm_b", "palm_h")),
    "palm_short": _p("tree", (3.5, 6), 4.0, ("palm", "palm_f")),
    # shrubs and tall herbs
    "hazel": _p("bush", (3, 5.5), 4.0, ("bushes02_a", "bushes02_a", "bushes02_b", "bushes02_c")),
    "green_shrub": _p("bush", (1.4, 2.6), 2.5, ("big_bush", "big_bush"), ("bush_new_2", "bush_new_a"),
                      ("bush_new_1", "bush_a01")),
    "flower_shrub": _p("bush", (0.9, 1.6), 2.0, ("buddy_plant", "buddy_plant", "buddy_plant_b"),
                       ("blue_flower", "blue_flower")),
    "low_juniper": _p("bush", (0.9, 1.8), 2.0,
                      ("bushes03_a", "bushes03_a", "bushes03_b", "bushes03_c")),
    "creeper": _p("bush", (0.9, 1.5), 2.5, ("bushes11_a", "bushes11_a", "bushes11_b", "bushes11_c")),
    "heath": _p("bush", (0.6, 1.0), 1.8, ("bushes04_a", "bushes04_a", "bushes04_b", "bushes04_c")),
    "nettle": _p("bush", (0.9, 1.5), 1.8, ("bushes08_a", "bushes08_a", "bushes08_b", "bushes08_c")),
    "tall_herb": _p("bush", (1.0, 1.8), 1.8, ("bushes06_a", "bushes06_a", "bushes06_b", "bushes06_c")),
    "meadow_flower": _p("bush", (0.4, 0.7), 1.8,
                        ("yellow_flower", "yellow_flower", "yellow_flower_b")),
    "reed": _p("bush", (1.6, 2.6), 1.4, ("basak", "basak")),
    "dry_grass": _p("bush", (0.6, 1.2), 1.8,
                    ("bushes12_a", "bushes12_a", "bushes12_b")),
    "dry_tuft": _p("bush", (0.6, 1.1), 1.8, ("common_plant", "common_plant"),
                   ("bushes05_a", "bushes05_a")),
    "thorn": _p("bush", (1.6, 3.2), 3.0, ("thorn_a", "thorn_a", "thorn_b", "thorn_c", "thorn_d")),
    "bare_shrub": _p("bush", (1.2, 2.2), 2.5, ("dry_bush", "dry_bush"), ("bush_new_1", "bush_a02")),
    "maquis": _p("bush", (1.3, 2.7), 2.5, ("med_bushes_2", "crusader_big_bush_c_1",
                                          "crusader_big_bush_c_2", "crusader_big_bush_c_3")),
    "laurel": _p("bush", (2.2, 3.6), 2.5, ("med_bushes_2", "crusader_big_bush_b_1",
                                          "crusader_big_bush_b_2", "crusader_big_bush_b_3")),
    "palm_bush": _p("bush", (1.2, 2.8), 2.5, ("bushes_palm", "bushes_palm_a", "bushes_palm_b")),
    "palm_bush_dry": _p("bush", (1.0, 2.2), 2.5, ("bushes_palm", "bushes_palm_c", "bushes_palm_d")),
    "spurge": _p("bush", (0.6, 1.3), 2.0, ("desert_bush2", "desert_flora_b_1", "desert_flora_b_2",
                                          "desert_flora_b_3", "desert_flora_b_4", "desert_flora_b_5")),
    "desert_tuft": _p("bush", (0.5, 1.4), 2.0,
                      ("desert_bush2", "desert_flora_c_1", "desert_flora_c_2", "desert_flora_c_3")),
}

HABITATS = ("forest", "edge", "open", "water", "rocky")


def _h(trees, tree_mix, bushes, bush_mix):
    """Objects per hectare and their mix {plant: weight}; one object may be a group of stems."""
    return {"tree": (trees, tree_mix), "bush": (bushes, bush_mix)}


# outer: horizon; biome: the scene's ground and engine grass; cover: share of the land under trees when no forest
# mask is given; rocks per hectare
ZONES = {
    "atlantic": {
        "outer": "outer_terrain_plain",
        "area": "Gaul, Britain, northern Spain and Italy", "biome": "plain", "cover": 0.30, "rocks": 6,
        "forest": _h(34, {"broadleaf": 5, "broadleaf_grove": 3, "young_wood": 1, "broadleaf_single": 1,
                          "birch": 1}, 14, {"hazel": 4, "nettle": 2, "creeper": 2, "green_shrub": 2}),
        "edge": _h(9, {"broadleaf_single": 3, "birch": 2, "broadleaf": 2},
                   22, {"hazel": 4, "green_shrub": 4, "thorn": 2, "nettle": 2}),
        "open": _h(0.8, {"broadleaf_single": 3, "broadleaf": 1},
                   4, {"heath": 4, "flower_shrub": 2, "meadow_flower": 2, "green_shrub": 1}),
        "water": _h(18, {"willow": 5, "poplar": 2, "birch": 1},
                    110, {"reed": 6, "nettle": 2, "tall_herb": 1}),
        "rocky": _h(3, {"birch": 2, "broadleaf_single": 1}, 9, {"heath": 4, "thorn": 1})},
    "central_european": {
        "outer": "outer_terrain_forest",
        "area": "Germania, Bohemia, the northern Balkans, Scandinavia", "biome": "plain",
        "cover": 0.55, "rocks": 6,
        "forest": _h(40, {"broadleaf": 5, "broadleaf_grove": 3, "young_wood": 2, "spruce": 2,
                          "birch": 1, "scots_pine": 0.5},
                     10, {"hazel": 3, "spruce_young": 1, "nettle": 2, "creeper": 2}),
        "edge": _h(11, {"birch": 3, "birch_group": 1, "broadleaf_single": 2, "broadleaf": 2},
                   22, {"hazel": 4, "green_shrub": 3, "birch_young": 2, "thorn": 1, "nettle": 2}),
        "open": _h(0.8, {"broadleaf_single": 2, "birch": 2},
                   4, {"meadow_flower": 3, "heath": 2, "green_shrub": 1, "flower_shrub": 1}),
        "water": _h(22, {"willow": 5, "birch": 2, "poplar": 1},
                    110, {"reed": 6, "nettle": 2, "tall_herb": 1}),
        "rocky": _h(9, {"spruce": 3, "birch": 2, "scots_pine": 0.5}, 7, {"creeper": 2, "heath": 2})},
    "mountain": {
        "outer": "outer_terrain_mountain",
        "area": "Alps, Pyrenees, Carpathians, Bohemian ranges", "biome": "plain", "cover": 0.45,
        "rocks": 14,
        "forest": _h(44, {"spruce": 10, "spruce_group": 1.5, "scots_pine": 0.7, "birch": 0.6,
                          "spruce_dead": 0.6}, 7, {"spruce_young": 4, "creeper": 2, "heath": 1}),
        "edge": _h(12, {"spruce": 5, "birch": 1}, 14, {"spruce_young": 4, "low_juniper": 3, "heath": 2}),
        "open": _h(0.8, {"spruce": 1}, 5, {"low_juniper": 2, "heath": 4, "meadow_flower": 3}),
        "water": _h(16, {"spruce": 2, "willow": 3, "birch": 2}, 35, {"nettle": 2, "heath": 2}),
        "rocky": _h(9, {"spruce": 4, "spruce_dead": 1, "scots_pine": 0.4},
                    8, {"low_juniper": 4, "creeper": 2})},
    "humid_caucasus": {
        "outer": "outer_terrain_forest",
        "area": "Colchis, the southern Caspian shore", "biome": "plain", "cover": 0.60, "rocks": 7,
        "forest": _h(42, {"broadleaf": 5, "broadleaf_grove": 3, "young_wood": 1, "broadleaf_single": 2,
                          "spruce": 1}, 24, {"laurel": 4, "hazel": 3, "green_shrub": 2, "nettle": 2}),
        "edge": _h(12, {"broadleaf_single": 4, "broadleaf": 2, "broadleaf_dry": 1},
                   30, {"laurel": 3, "green_shrub": 4, "hazel": 3, "thorn": 1}),
        "open": _h(1.5, {"broadleaf_single": 3, "broadleaf_dry": 1},
                   8, {"green_shrub": 2, "meadow_flower": 2, "tall_herb": 2, "nettle": 1}),
        "water": _h(24, {"willow": 4, "poplar": 2, "broadleaf_single": 1},
                    120, {"reed": 5, "nettle": 2, "laurel": 1}),
        "rocky": _h(9, {"spruce": 3, "juniper_group": 0.5, "broadleaf_single": 1},
                    12, {"low_juniper": 3, "laurel": 1, "creeper": 2})},
    "pontic_steppe": {
        "outer": "outer_terrain_steppe",
        "area": "Pannonia, the steppe north of the Danube, the Black Sea and the Caspian",
        "biome": "steppe", "cover": 0.03, "rocks": 1.5,
        "forest": _h(24, {"broadleaf_single": 3, "young_wood": 1, "birch": 2, "poplar": 1},
                     14, {"thorn": 3, "green_shrub": 3, "tall_herb": 2}),
        "edge": _h(5, {"broadleaf_single": 2, "birch": 1},
                   18, {"thorn": 4, "green_shrub": 2, "dry_grass": 3, "tall_herb": 2}),
        "open": _h(0.05, {"broadleaf_single": 1},
                   9, {"dry_grass": 5, "dry_tuft": 3, "tall_herb": 2, "thorn": 0.4}),
        "water": _h(20, {"willow": 5, "poplar": 3}, 120, {"reed": 8, "tall_herb": 2, "thorn": 1}),
        "rocky": _h(0.3, {"broadleaf_single": 1}, 7, {"thorn": 2, "dry_tuft": 3})},
    "mediterranean": {
        "outer": "outer_terrain_plain_2",
        "area": "Italy, Greece, the coasts of Spain, Africa and Anatolia", "biome": "mediterranean",
        "cover": 0.22, "rocks": 7,
        "forest": _h(28, {"stone_pine": 3, "broadleaf_dry": 3, "olive": 2, "cypress": 2},
                     26, {"maquis": 5, "laurel": 2, "green_shrub": 1, "thorn": 1}),
        "edge": _h(9, {"olive": 4, "cypress": 2, "stone_pine": 2, "broadleaf_dry": 1},
                   26, {"maquis": 5, "low_juniper": 2, "laurel": 1, "spurge": 1}),
        "open": _h(1.6, {"olive": 4, "cypress": 2, "stone_pine": 1, "broadleaf_dry": 1},
                   10, {"maquis": 3, "dry_tuft": 3, "flower_shrub": 2, "dry_grass": 2, "spurge": 1}),
        "water": _h(16, {"poplar": 3, "willow": 3, "broadleaf_dry": 1},
                    75, {"reed": 6, "laurel": 2, "maquis": 1}),
        "rocky": _h(3, {"stone_pine": 2, "cypress": 1, "olive": 1},
                    12, {"low_juniper": 3, "maquis": 3, "spurge": 2})},
    "dry_mediterranean": {
        "outer": "outer_terrain_steppe_2",
        "area": "Inner Spain, the uplands of Numidia and Mauretania", "biome": "mediterranean",
        "cover": 0.10, "rocks": 9,
        "forest": _h(18, {"broadleaf_dry": 4, "olive": 2, "stone_pine": 2, "juniper_group": 0.5},
                     20, {"low_juniper": 3, "maquis": 3, "thorn": 2}),
        "edge": _h(6, {"broadleaf_dry": 3, "olive": 3},
                   18, {"low_juniper": 3, "thorn": 3, "palm_bush": 1, "bare_shrub": 1}),
        "open": _h(1.1, {"broadleaf_dry": 3, "olive": 2},
                   10, {"dry_tuft": 4, "dry_grass": 3, "low_juniper": 1, "thorn": 1, "palm_bush": 1}),
        "water": _h(14, {"poplar": 4, "willow": 3}, 65, {"reed": 5, "thorn": 1, "green_shrub": 1}),
        "rocky": _h(1.5, {"olive": 1, "stone_pine": 1},
                    12, {"low_juniper": 3, "spurge": 2, "thorn": 1, "palm_bush": 1})},
    "anatolian_iranian": {
        "outer": "outer_terrain_steppe_3",
        "area": "Inner Anatolia, Armenia, Media, Persis", "biome": "steppe", "cover": 0.05, "rocks": 7,
        "forest": _h(16, {"broadleaf_dry": 3, "juniper_group": 2, "broadleaf_single": 1},
                     16, {"juniper": 3, "thorn": 3, "low_juniper": 2}),
        "edge": _h(4, {"broadleaf_dry": 2, "juniper_group": 0.5},
                   16, {"juniper": 2, "thorn": 3, "low_juniper": 3}),
        "open": _h(0.2, {"broadleaf_dry": 1},
                   10, {"dry_tuft": 5, "dry_grass": 3, "thorn": 1, "low_juniper": 1, "spurge": 1}),
        "water": _h(18, {"poplar": 5, "willow": 3}, 75, {"reed": 5, "tall_herb": 2, "thorn": 1}),
        "rocky": _h(0.6, {"juniper_group": 1, "broadleaf_dry": 1},
                    10, {"low_juniper": 4, "spurge": 2, "bare_shrub": 1})},
    "levant_margin": {
        "outer": "outer_terrain_steppe_3",
        "area": "Syria, Palestine, northern Mesopotamia", "biome": "mediterranean", "cover": 0.06,
        "rocks": 9,
        "forest": _h(15, {"olive": 3, "broadleaf_dry": 2, "cypress": 1, "stone_pine": 1},
                     18, {"maquis": 3, "thorn": 2, "low_juniper": 2}),
        "edge": _h(5, {"olive": 4, "broadleaf_dry": 1, "cypress": 1},
                   16, {"maquis": 2, "thorn": 3, "spurge": 2}),
        "open": _h(0.6, {"olive": 3, "broadleaf_dry": 1, "acacia": 1},
                   9, {"dry_tuft": 5, "dry_grass": 2, "thorn": 2, "spurge": 1, "bare_shrub": 1}),
        "water": _h(20, {"poplar": 3, "willow": 3, "palm": 1, "palm_short": 0.5},
                    75, {"reed": 5, "laurel": 1, "thorn": 1}),
        "rocky": _h(0.6, {"olive": 1, "acacia": 1}, 9, {"spurge": 3, "thorn": 2, "low_juniper": 1})},
    "desert": {
        "outer": "outer_terrain_desert_b",
        "area": "Sahara, Arabia, the deserts of Iran", "biome": "desert", "cover": 0.0, "rocks": 5,
        "forest": _h(12, {"palm": 3, "acacia": 2, "palm_short": 1},
                     14, {"palm_bush": 2, "thorn": 1, "desert_tuft": 2}),
        "edge": _h(3, {"acacia": 2, "palm": 1}, 9, {"desert_tuft": 3, "thorn": 1, "palm_bush_dry": 1}),
        "open": _h(0.12, {"acacia": 1}, 2.5, {"desert_tuft": 5, "spurge": 2, "bare_shrub": 1}),
        "water": _h(28, {"palm": 5, "palm_short": 1, "acacia": 1},
                    60, {"reed": 3, "palm_bush": 2, "desert_tuft": 1}),
        "rocky": _h(0.1, {"acacia": 1}, 2.5, {"spurge": 3, "desert_tuft": 2})},
    "river_oasis": {
        "outer": "outer_terrain_beach_desert_flat",
        "area": "Nile valley and delta, lower Mesopotamia, oases", "biome": "mediterranean",
        "cover": 0.12, "rocks": 1.5,
        "forest": _h(30, {"palm": 6, "palm_short": 1, "acacia": 1, "willow": 1},
                     20, {"palm_bush": 5, "green_shrub": 1, "reed": 2}),
        "edge": _h(8, {"palm": 4, "acacia": 2, "palm_short": 1},
                   18, {"palm_bush": 4, "reed": 2, "dry_grass": 2}),
        "open": _h(1.0, {"palm": 3, "acacia": 2},
                   8, {"dry_grass": 3, "palm_bush": 2, "dry_tuft": 2, "tall_herb": 1}),
        "water": _h(28, {"palm": 5, "willow": 2, "palm_short": 1}, 155, {"reed": 10, "palm_bush": 1}),
        "rocky": _h(0.4, {"acacia": 1}, 4, {"desert_tuft": 3, "spurge": 1})},
    "savanna": {
        "outer": "outer_terrain_steppe",
        "area": "Nubia, Meroe, Aksum", "biome": "steppe", "cover": 0.08, "rocks": 3,
        "forest": _h(15, {"acacia": 6, "pale_tree": 1, "broadleaf_dry": 1},
                     16, {"thorn": 4, "dry_tuft": 3, "green_shrub": 1}),
        "edge": _h(6, {"acacia": 5, "pale_tree": 0.5}, 15, {"thorn": 4, "dry_grass": 3, "bare_shrub": 1}),
        "open": _h(1.6, {"acacia": 6, "pale_tree": 0.5},
                   12, {"dry_grass": 5, "dry_tuft": 4, "thorn": 1, "bare_shrub": 1}),
        "water": _h(22, {"palm": 2, "acacia": 3, "broadleaf_dry": 1},
                    85, {"reed": 5, "green_shrub": 1, "palm_bush": 1}),
        "rocky": _h(0.8, {"acacia": 1}, 7, {"spurge": 2, "thorn": 2, "dry_tuft": 2})},
}


# ---- resolving the table against the module ------------------------------------------------------

def resolve(kinds, sizes=None):
    """PLANTS -> {plant: [(kind index, kind name, variant, mesh, height, vertices), ...]}.

    kinds come from flora.read_kinds, sizes ({mesh: {"height", "vertices"}}) from
    flora_catalogue.measure.  Raises ValueError listing everything that is missing.
    """
    out, missing = {}, []
    for plant, p in PLANTS.items():
        out[plant] = []
        for name, *meshes in p["meshes"]:
            for mesh in meshes:
                hit = [k for k in kinds if k["name"] == name and mesh in k["variants"]]
                if not hit:
                    missing.append(f"{plant}: no mesh {mesh} in a kind {name}")
                    continue
                size = (sizes or {}).get(mesh)
                if sizes is not None and not size:
                    missing.append(f"{plant}: mesh {mesh} is in no .brf")
                    continue
                out[plant].append((hit[0]["index"], name, hit[0]["variants"].index(mesh), mesh,
                                   size["height"] if size else 1.0, size["vertices"] if size else 0))
    if missing:
        raise ValueError("flora_zones.PLANTS does not match the module:\n  " + "\n  ".join(missing))
    return out


def check_table():
    """Errors in the zone table itself (unknown plants, wrong roles, missing habitats)."""
    errors = []
    for zone, z in ZONES.items():
        for habitat in HABITATS:
            if habitat not in z:
                errors.append(f"{zone}: no habitat {habitat}")
                continue
            for role, (rate, mix) in z[habitat].items():
                if rate < 0 or not mix:
                    errors.append(f"{zone}/{habitat}/{role}: rate {rate}, {len(mix)} plants")
                for plant in mix:
                    if PLANTS.get(plant, {}).get("role") != role:
                        errors.append(f"{zone}/{habitat}: {plant} is not a {role}")
    used = {p for z in ZONES.values() for h in HABITATS for _, mix in z[h].values() for p in mix}
    errors += [f"{p}: used in no zone" for p in PLANTS if p not in used]
    return errors


# ---- campaign map --------------------------------------------------------------------------------

def zone_at(x, y, terrain, z=0.0):
    """Zone of a campaign map position (map units, rt_* terrain type, map height), or None on water
    and impassable mountains.  Terrain decides first, the area second; the areas follow
    script_get_region_of_pos22 and add the regions it leaves out."""
    def box(x0, x1, y0, y1):
        return x0 <= x < x1 and y0 <= y < y1

    if terrain in IMPASSABLE:
        return None
    if terrain == DESERT:
        return "desert"
    if terrain == DESERT_FOREST:
        return "river_oasis"
    if box(200, 300, -222, -130):
        return "levant_margin"                                   # highlands of South Arabia
    if terrain in (STEPPE, STEPPE_FOREST):
        if y < -130:
            return "savanna"
        if y < -46:
            return "levant_margin"
        if box(5, 116, -46, 51) or box(82, 420, -46, 49):
            return "anatolian_iranian"
        return "pontic_steppe"

    # plain and Mediterranean terrain, with or without forest
    if box(31, 67, -81, -63) or box(47, 93, -133, -63) or box(59, 164, -251, -133):
        return "river_oasis"                                     # Nile
    if box(0, 47, -175, -75) or box(-100, 47, -175, -98):
        return "river_oasis"                                     # lakes and oases of the Sahara
    if y < -175:
        return "savanna"
    if box(100, 230, -60, -5):
        return "river_oasis"                                     # lower Mesopotamia, the Gulf
    if box(73, 185, -65, 14) or terrain in (MED, MED_FOREST) and box(73, 185, 14, 26):
        return "levant_margin"
    if terrain in (PLAIN, FOREST):
        if box(70, 185, 34, 92) or box(185, 235, 18, 45):
            return "humid_caucasus"
        if box(5, 116, -13, 51):
            return "anatolian_iranian"
        if y > 24 and z >= 2.75 and x < 20:
            return "mountain"
        if box(-300, -205, -30, 38):
            return "dry_mediterranean"                           # inner Spain
        if y > 34:
            if x < -180 or x < -150 and y < 140 or box(-150, -95, 34, 66):
                return "atlantic"                                # Gaul, Britain, the Po valley
            return "central_european"
    if box(-276, -224, -2, 36):
        return "dry_mediterranean"
    if y < -48:
        return "dry_mediterranean" if x < 0 else "levant_margin"
    return "mediterranean"


def map_position(module, x, y):
    """(terrain type, height) of the campaign map at x, y: the nearest face of map.txt."""
    vert, face, terrain = _load_map(module)
    c = vert[face].mean(axis=1)
    i = int(np.argmin((c[:, 0] - x) ** 2 + (c[:, 1] - y) ** 2))
    return int(terrain[i]), float(c[i, 2])


def _load_map(module):
    import paths
    sys.path.insert(1, os.path.join(paths.REPO, "tools", "map_icons"))
    import mapinfo
    return mapinfo.load(os.path.join(module, "map.txt"))


COLOURS = {"atlantic": (110, 190, 90), "central_european": (30, 120, 50), "mountain": (150, 150, 170),
           "humid_caucasus": (0, 160, 130), "pontic_steppe": (215, 205, 110),
           "mediterranean": (150, 90, 170), "dry_mediterranean": (205, 130, 90),
           "anatolian_iranian": (170, 150, 80), "levant_margin": (230, 130, 160),
           "desert": (245, 225, 175), "river_oasis": (240, 60, 60), "savanna": (240, 160, 30)}


def draw_map(module, path, scale=2.5):
    """The zones on the campaign map (north up) with the towns; returns {zone: share of the land}."""
    import re
    from PIL import Image, ImageDraw
    import paths
    vert, face, terrain = _load_map(module)
    lo, hi = vert[:, :2].min(axis=0), vert[:, :2].max(axis=0)

    def px(p):
        return (float((p[0] - lo[0]) * scale), float((hi[1] - p[1]) * scale))
    img = Image.new("RGB", (int((hi[0] - lo[0]) * scale), int((hi[1] - lo[1]) * scale)), (60, 90, 130))
    draw, area = ImageDraw.Draw(img), {}
    for f, t in zip(face, terrain):
        p = vert[f]
        c = p.mean(axis=0)
        zone = zone_at(c[0], c[1], int(t), c[2])
        if zone is None and t not in (1, 9):
            continue
        draw.polygon([px(v) for v in p], fill=COLOURS.get(zone, (95, 85, 80)))
        if zone:
            a, b = p[1, :2] - p[0, :2], p[2, :2] - p[0, :2]
            area[zone] = area.get(zone, 0.0) + abs(a[0] * b[1] - a[1] * b[0]) / 2.0
    with open(os.path.join(paths.REPO, "module_system", "module_parties.py"), encoding="utf-8",
              errors="replace") as fh:
        text = fh.read()
    for m in re.finditer(r'^\s*\("town_\d+",\s*"([^"]+)".*?\((-?[\d.]+),\s*(-?[\d.]+)\)', text, re.M):
        x, y = px((float(m.group(2)), float(m.group(3))))
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(0, 0, 0))
        draw.text((x + 4, y - 5), m.group(1), fill=(0, 0, 0))
    for i, (zone, colour) in enumerate(COLOURS.items()):
        draw.rectangle((8, 8 + 16 * i, 22, 20 + 16 * i), fill=colour)
        draw.text((28, 8 + 16 * i), zone, fill=(255, 255, 255))
    img.save(path)
    total = sum(area.values())
    return {k: v / total for k, v in sorted(area.items(), key=lambda kv: -kv[1])}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--at", nargs=2, type=float, metavar=("X", "Y"), help="campaign map position")
    ap.add_argument("--map", metavar="PNG", help="draw the zones on the campaign map")
    ap.add_argument("--module", help="module folder (default: the current branch's export folder)")
    a = ap.parse_args()
    import flora
    import flora_catalogue
    import paths
    module = a.module or paths.export_dir()
    if not module:
        ap.error("no export folder found, use --module")
    if a.at:
        terrain, z = map_position(module, *a.at)
        print(f"terrain {terrain}, height {z:.2f}: {zone_at(a.at[0], a.at[1], terrain, z)}")
        return 0
    if a.map:
        for zone, share in draw_map(module, a.map).items():
            print(f"{zone:18s} {100 * share:5.1f}% of the passable land")
        return 0
    errors = check_table()
    kinds = flora.read_kinds(os.path.join(module, "Data", "flora_kinds.txt"))
    used = [k for k in kinds if any(k["name"] == m[0] for p in PLANTS.values() for m in p["meshes"])]
    try:
        resolve(kinds, flora_catalogue.measure(used, os.path.join(module, "Resource"))[0])
    except ValueError as e:
        errors.append(str(e))
    for zone, z in ZONES.items():
        print(f"{zone:18s} {z['biome']:14s} {z['area']}")
    print("\n".join(errors) if errors else "table OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
