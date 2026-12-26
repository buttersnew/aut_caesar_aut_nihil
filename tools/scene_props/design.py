"""Scene props of this mod built from existing meshes (one submesh per material).

    python design.py <module folder> <props_acan.brf> <preview folder> [prop name...]

<module folder> is the export folder (its Resource/ and Textures/ are read). The built props are
added to <props_acan.brf> (created if missing); a prop already in it is replaced, every other mesh
in it is kept. Without prop names all props of PROPS are built. A prop over MAX_VERTS vertices
stops the run before anything is written. One preview PNG per prop goes to <preview folder>.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brfany  # noqa: E402
import prop  # noqa: E402
from weapons import WEAPONS  # noqa: E402

SOURCES = ["native_props.brf", "native_trade_goods.brf", "native_weapons.brf", "mod_weapons.brf", "weapons_acan.brf",
           "mod_weapons_missle.brf", "mod_shields.brf", "mod_hellenic_items.brf", "roman_legions_shields.brf",
           "native_castles.brf", "native_interiors.brf", "roman_buildings_palace.brf", "mod_additional_props.brf"]
MAX_VERTS = 5000  # rule: at most 5000 vertices per prop, all submeshes together

# village_stand: origin 1.54 above the ground, 2.7 x 2.4, plank wall on the +y side, open side -y.
G = -1.54           # ground
TABLE_SCALE = 0.8
TT = G + 0.91 * TABLE_SCALE  # top of the scaled table_trestle_small

ABOVE_RIM = 0.03  # a heap may rise this much over the rim of its basket or bowl


def fruit(basket, heap, x, y, base, rot=0, above=ABOVE_RIM):
    """A basket or bowl with a heap of fruit (or dye, olives...) inside. The heap is scaled and lifted
    by fit_heaps() before building so that it fills the cavity without clipping through the floor or
    walls (prop.fit_heap); overlaps() checks it against the real surface of the container."""
    g = f"{basket}@{x},{y}"
    return [dict(item=basket, at=[x, y], base=base, rz=rot, group=g),
            dict(item=heap, at=[x, y], base=base, rz=rot, group=g, inside=True, fit_in=(basket, base, above))]


def fit_heaps(meshes, pieces, cache={}):
    """Scale and lift of every heap made by fruit() / basket_of() (pieces with "fit_in")."""
    for p in pieces:
        if "fit_in" in p:
            container, base, above = p["fit_in"]
            k = (container, p["item"], p.get("rz", 0), above)
            if k not in cache:
                cache[k] = prop.fit_heap(meshes, container, p["item"], p.get("rz", 0), above)
                print(f"  fit {p['item']} in {container} (rz {p.get('rz', 0)}): scale, lift = {cache[k]}")
            p["scale"], lift = cache[k]
            p["base"] = base + lift


BEAM = 0.97  # just under the top front beam (y -1.1, z 1.0) and the awning edge, for hanging goods

STAND = [dict(src="village_stand.4", parts="all"),
         dict(src="village_stand.24", parts="all"),
         # selling table on the open side: x -1.21..1.21, y -0.89..-0.21, top at TT
         dict(src="table_trestle_small.1", at=[0.0, -0.55], base=G, scale=TABLE_SCALE)]


def hang(src, x, rot=0, scale=1.0, y=-1.02):
    return dict(src=src, at=[x, y], top=BEAM, rot=rot, scale=scale)


# Cloth merchant: bolts of linen, velvet and wool on the table, drapes over its edge, wool and furs behind.
MARKET_STAND_CLOTH = STAND + [
    dict(src="cloth_a", at=[-0.62, -0.86], top=TT + 0.03, rot=180),
    dict(src="cloth_b", at=[0.55, -0.86], top=TT + 0.03, rot=180),
    dict(src="linen.24", at=[-0.62, -0.70], base=TT, rot=90, scale=0.6),
    dict(src="velvet.24", at=[-0.62, -0.42], base=TT, rot=90, scale=0.6),
    dict(src="linen.24", at=[-0.60, -0.56], base=TT + 0.14, rot=92, scale=0.6),
    dict(src="wool_cloth.lod2", at=[0.55, -0.55], base=TT, rot=90, scale=0.85),
    # stock
    dict(src="wool_sack.24", at=[-0.95, 0.80], base=G, rot=0, scale=0.9),
    dict(src="wool_sack.24", at=[-0.40, 0.85], base=G, rot=100, scale=0.85),
    dict(src="fur_pack.24", at=[0.25, 0.75], base=G, rot=90, scale=0.7),
    dict(src="raw_flax", at=[1.0, 0.85], base=G),
    dict(src="velvet.24", at=[0.95, 0.15], base=G, rot=0, scale=0.75),
    dict(src="linen.24", at=[0.90, 0.15], base=G + 0.19, rot=8, scale=0.75),
]

# Food seller: olives, bread and fresh fish on the table, smoked meat and fish hanging from the
# front beam, wine or oil amphorae and grain behind.
MARKET_STAND_FOOD = STAND + (
    fruit("bowl_big", "olive_plane", -0.85, -0.58, TT)
    + [dict(src="bread_a", at=[-0.38, -0.70], base=TT, rot=10),
       dict(src="bread_b", at=[-0.32, -0.42], base=TT, rot=-35),
       dict(src="bread_a", at=[0.05, -0.60], base=TT, rot=60),
       dict(src="fish_a", at=[0.50, -0.68], base=TT + 0.02, rot=80),
       dict(src="fish_a", at=[0.62, -0.52], base=TT + 0.02, rot=95),
       dict(src="fish_a", at=[0.78, -0.66], base=TT + 0.02, rot=70),
       hang("smoked_meat.24", -1.02, rot=20, scale=0.55),
       hang("smoked_meat.24", -0.78, rot=-30, scale=0.5),
       hang("smoked_fish.24", 0.80, rot=10, scale=0.75),
       hang("smoked_fish.24", 0.95, rot=-40, scale=0.75),
       hang("smoked_fish.24", 1.10, rot=70, scale=0.75),
       # stock
       dict(src="amphora_slim.24", at=[-1.05, 0.85], base=G, rot=0),
       dict(src="amphora_slim.24", at=[-0.55, 0.88], base=G, rot=140),
       dict(src="wheat_sack.24", at=[0.20, 0.82], base=G, rot=90, scale=0.85),
       dict(src="sack", at=[0.85, 0.80], base=G, rot=20)]
)

# Spice and luxury trader: dyes, pigments, amber and ivory on the table, spice and salt sacks behind.
MARKET_STAND_SPICES = STAND + (
    [dict(src="dyes", at=[-0.82, -0.55], base=TT, rot=20)]
    + fruit("bowl_small", "raw_dye_red", -0.30, -0.70, TT)
    + fruit("bowl_big", "raw_dye_blue", -0.30, -0.40, TT)
    + [dict(src="raw_dye_yellow", at=[0.08, -0.68], base=TT),
       dict(src="raw_dye_green", at=[0.08, -0.42], base=TT, rot=90),
       dict(src="tradegood_amber.lod1", at=[0.40, -0.58], base=TT, rot=30),
       dict(src="tradegood_walrusIvory.lod1", at=[0.88, -0.55], base=TT, rot=0, scale=0.7),
       # an open spice sack in front, the rest behind
       dict(src="spice_sack.24", at=[-1.0, -1.0], base=G, rot=30, scale=0.8),
       dict(src="spice_sack.24", at=[-0.95, 0.85], base=G, rot=90),
       dict(src="spice_sack.24", at=[-0.42, 0.88], base=G, rot=60, scale=0.9),
       dict(src="salt_sack.24", at=[0.15, 0.85], base=G, rot=10, scale=0.9),
       dict(src="amphora_slim.24", at=[1.0, 0.82], base=G, rot=200)]
)

PROPS = {"market_stand_cloth": MARKET_STAND_CLOTH,
         "market_stand_food": MARKET_STAND_FOOD,
         "market_stand_spices": MARKET_STAND_SPICES}


# ---------------------------------------------------------------- variations with other stands
# stand_thatched (native_castles): ground at its origin (posts reach 1.4 below for slopes), posts at
#   x +-2.45 / y +-1.85 and x +-2.5 / y 0, eaves 2.5, front beam y -1.85 z ~2.6, open front (-y) and back.
# wooden_stand: ground -1.54, walls on the back and sides (top -0.58), a crate counter at the front
#   left (x -1.07..0.27, y -0.88..-0.25, top -0.66), entrance at the front right, roof edge z 0.75.
G_TH = 0.0
TH_BEAM_Y, TH_BEAM = -1.80, 2.55
G_WD = -1.54
WD_CRATE = -0.66


def top_of(meshes, name, scale=1.0, base=0.0):
    """Height of the top of an item placed with its lowest point at base."""
    ms = prop.item_meshes(meshes, name)
    zs = [meshes_z for m in ms for meshes_z in (prop.bbox(m)[0][2], prop.bbox(m)[1][2])]
    return base + (max(zs) - min(zs)) * scale


def it(name, x, y, base=None, top=None, rz=0, scale=1.0, lod=0, rx=0, group=None):
    d = dict(item=name, at=[x, y], rz=rz, scale=scale, lod=lod, rx=rx)
    if group is not None:
        d["group"] = group
    if base is not None:
        d["base"] = base
    if top is not None:
        d["top"] = top
    return d


def basket_of(basket, heap, x, y, base, rz=0, above=ABOVE_RIM):
    """A container with a heap inside, fitted to its cavity (see fruit())."""
    return fruit(basket, heap, x, y, base, rz, above)


def filled(bowl, heap, x=0.0, y=0.0, base=0.0, depth=0.03, dome=0.015, rz=0):
    """A bowl filled to its inner wall with a heap of fruit (prop.fill_cavity)."""
    g = f"{bowl}@{x},{y}"
    return [it(bowl, x, y, base=base, rz=rz, group=g),
            dict(item=heap, at=[x, y], base=base, rz=rz, group=g,
                 fill=dict(container=bowl, base=base, rz=rz, depth=depth, dome=dome))]


def bolts(x, y, base, rz=90, scale=0.6, kinds=("linen.24", "velvet.24", "linen.24"), group=None):
    """Two cloth bolts side by side and one on top."""
    a, b, c = kinds
    g = group or f"bolts@{x},{y}"
    k = scale / 0.6
    return [it(a, x, y - 0.14 * k, base=base, rz=rz, scale=scale, group=g),
            it(b, x, y + 0.14 * k, base=base, rz=rz, scale=scale, group=g),
            it(c, x + 0.02, y, base=base + 0.14 * k, rz=rz + 2, scale=scale, group=g)]


def thatched_cloth(meshes):
    ct = top_of(meshes, "counter_tavern", 1.0, G_TH)
    return ([dict(item="stand_thatched"), it("counter_tavern", -1.0, -1.05, base=G_TH, group="counter l"),
             it("counter_tavern", 1.0, -1.05, base=G_TH, rz=180, group="counter r"),
             # drapes over the counter fronts and over the front beam
             it("cloth_a", -1.3, -1.68, top=ct + 0.03, rz=180, group="counter l"),
             it("cloth_b", 1.25, -1.68, top=ct + 0.03, rz=180, group="counter r"),
             it("cloth_b", -1.6, TH_BEAM_Y, top=TH_BEAM, rz=180), it("cloth_a", 1.55, TH_BEAM_Y, top=TH_BEAM, rz=180)]
            + bolts(-1.0, -1.0, ct, group="counter l")
            + [it("wool_cloth.lod2", 1.0, -1.05, base=ct, rz=90, scale=0.85, group="counter r"),
               it("wool_sack.24", -1.6, 1.2, base=G_TH, scale=0.9), it("wool_sack.24", -0.75, 1.35, base=G_TH, rz=100),
               it("fur_pack.24", 0.25, 1.2, base=G_TH, rz=90, scale=0.75),
               it("raw_flax", 1.0, 1.35, base=G_TH), it("raw_flax", 1.65, 1.05, base=G_TH, rz=60)]
            + bolts(1.5, 0.3, G_TH, scale=0.8, kinds=("velvet.24", "linen.24", "velvet.24")))


def thatched_food(meshes):
    tt = top_of(meshes, "table_trunk_a", 1.0, G_TH)
    return ([dict(item="stand_thatched"), it("table_trunk_a", 0.0, -1.05, base=G_TH)]
            + basket_of("basket_large", "date_fruit_plane", -1.15, -1.05, tt)
            + [it("bread_a", -0.55, -1.3, base=tt, rz=10), it("bread_b", -0.5, -0.85, base=tt, rz=-35),
               it("bread_a", -0.1, -1.1, base=tt, rz=60),
               it("fish_a", 0.45, -1.35, base=tt + 0.02, rz=80), it("fish_a", 0.62, -1.15, base=tt + 0.02, rz=95),
               it("fish_a", 0.8, -1.35, base=tt + 0.02, rz=70),
               it("bowl_big", 1.2, -0.95, base=tt), it("bread_slice_a", 0.3, -0.75, base=tt),
               # smoked goods hanging from the front beam
               it("smoked_meat.24", -1.75, TH_BEAM_Y + 0.05, top=TH_BEAM, rz=20, scale=0.6),
               it("smoked_meat.24", -1.25, TH_BEAM_Y + 0.05, top=TH_BEAM, rz=-30, scale=0.55),
               it("smoked_fish.24", 1.35, TH_BEAM_Y + 0.05, top=TH_BEAM, rz=10, scale=0.8),
               it("smoked_fish.24", 1.55, TH_BEAM_Y + 0.05, top=TH_BEAM, rz=-40, scale=0.8),
               # stock at the back
               it("amphora_slim.24", -1.65, 1.2, base=G_TH), it("amphora_slim.24", -1.05, 1.35, base=G_TH, rz=140),
               it("wheat_sack.24", 0.2, 1.25, base=G_TH, rz=90, scale=0.9), it("sack", 0.9, 1.2, base=G_TH, rz=20)])


def wooden_spices(meshes):
    return ([dict(item="wooden_stand"),
             it("dyes", -0.80, -0.56, base=WD_CRATE, rz=20)]
            + basket_of("bowl_small", "raw_dye_red", -0.38, -0.72, WD_CRATE)
            + basket_of("bowl_big", "raw_dye_blue", -0.38, -0.42, WD_CRATE)
            + [it("raw_dye_yellow", -0.06, -0.72, base=WD_CRATE), it("raw_dye_green", -0.06, -0.44, base=WD_CRATE, rz=90),
               it("tradegood_amber.lod1", 0.16, -0.58, base=WD_CRATE, rz=30, scale=0.6),
               # ivory leaning against the outside of the right wall, sacks inside
               it("tradegood_walrusIvory.lod1", 1.3, -0.1, base=G_WD, rz=90, scale=0.7),
               it("spice_sack.24", -0.8, 0.75, base=G_WD, rz=0), it("spice_sack.24", -0.22, 0.8, base=G_WD, rz=60, scale=0.9),
               it("salt_sack.24", 0.28, 0.75, base=G_WD, rz=10, scale=0.75),
               it("amphora_slim.24", 0.79, 0.7, base=G_WD, rz=200),
               it("spice_sack.24", 0.7, -0.95, base=G_WD, rz=30, scale=0.75)])


def wooden_cloth(meshes):
    return ([dict(item="wooden_stand"),
             it("cloth_b", -0.45, -0.86, top=WD_CRATE + 0.03, rz=180, group="crate"),
             # drapes over the side walls
             it("cloth_a", -1.12, 0.15, top=-0.55, rz=90), it("cloth_b", 1.12, -0.25, top=-0.55, rz=-90)]
            + bolts(-0.6, -0.56, WD_CRATE + 0.03, scale=0.5, group="crate")
            + [it("wool_cloth.lod2", 0.06, -0.56, base=WD_CRATE + 0.03, rz=0, scale=0.45, group="crate"),
               it("wool_sack.24", -0.63, 0.7, base=G_WD, scale=0.85), it("wool_sack.24", -0.05, 0.75, base=G_WD, rz=10, scale=0.85),
               it("fur_pack.24", 0.62, 0.7, base=G_WD, rz=90, scale=0.6),
               it("raw_flax", 0.6, 0.1, base=G_WD)])


def village_food(meshes):
    s = 0.72
    tt = top_of(meshes, "table_trunk_a", s, G)
    return (list(STAND[:2]) + [it("table_trunk_a", 0.0, -0.55, base=G, scale=s)]
            + basket_of("basket_big", "grapes_plane", -0.8, -0.55, tt)
            + [it("bread_a", -0.25, -0.76, base=tt, rz=10, scale=0.85), it("bread_b", -0.2, -0.37, base=tt, rz=-35, scale=0.85),
               it("fish_a", 0.35, -0.7, base=tt + 0.02, rz=80), it("fish_a", 0.5, -0.5, base=tt + 0.02, rz=95),
               it("bowl_big", 0.85, -0.6, base=tt),
               hang("smoked_fish.24", 0.80, rot=10, scale=0.75), hang("smoked_fish.24", 0.95, rot=-40, scale=0.75),
               hang("smoked_fish.24", 1.10, rot=70, scale=0.75),
               it("amphora_slim.24", -0.9, 0.85, base=G), it("sack", 0.05, 0.8, base=G, rz=20),
               it("wheat_sack.24", 0.8, 0.8, base=G, rz=90, scale=0.85)])


def village_spices(meshes):
    s = 0.85
    ct = top_of(meshes, "counter_tavern", s, G)
    return (list(STAND[:2]) + [it("counter_tavern", -0.4, -0.55, base=G, scale=s),
                               it("end_table_a", 0.85, -0.6, base=G)]
            + [it("dyes", -0.75, -0.55, base=ct, rz=20)]
            + basket_of("bowl_small", "raw_dye_red", -0.2, -0.75, ct)
            + basket_of("bowl_big", "raw_dye_blue", -0.2, -0.38, ct)
            + [it("raw_dye_yellow", 0.2, -0.6, base=ct),
               it("tradegood_amber.lod1", 0.85, -0.6, base=top_of(meshes, "end_table_a", 1.0, G), rz=30),
               it("tradegood_walrusIvory.lod1", 0.65, 0.27, base=G, rz=0, scale=0.7),
               it("spice_sack.24", -0.95, 0.85, base=G, rz=90), it("spice_sack.24", -0.3, 0.88, base=G, rz=60, scale=0.9),
               it("salt_sack.24", 0.25, 0.88, base=G, rz=10, scale=0.8), it("spice_sack.24", 1.0, 0.85, base=G, rz=40, scale=0.8)])


# ---------------------------------------------------------------- tavern tables with a meal
# table_tavern: 1.5 x 0.85, origin in the middle, ground -0.45, top 0.42.
# tavern_table_a / _b: 4.0 x 0.6 bar tables, x -1.90..2.09, y -0.27..0.33, ground 0, top 0.89.
# A place setting faces the diner's side of the table (side -1: diner at -y, +1: at +y).
TT_SMALL, G_SMALL = 0.42, -0.45
TT_LONG = 0.89
PLATE_H = 0.025


def setting(x, y, side, food, top, cup=True, rz=0, cup_dx=None, slice_in=False):
    """Plate (or stew bowl) with food; spoon to the diner's right, bread slice to the left (slice_in:
    in front of the bowl, towards the middle of the table), cup to the right (or cup_dx from the plate)."""
    p = []
    g = f"place@{x},{y}"  # the dish and what lies on it
    right = -side  # diner at -y looks to +y: right is +x
    if food == "stew":
        p += [it("plate_b", x, y, base=top, rz=rz, group=g),
              it("spoon", x + 0.14 * right, y, base=top, rz=90 + rz),
              it("bread_slice_a", x, y - 0.17 * side, base=top, rz=80 + rz) if slice_in else
              it("bread_slice_a", x - 0.17 * right, y, base=top, rz=rz)]
    else:
        p.append(it("plate_a", x, y, base=top, rz=rz, scale=0.85, group=g))
        on = top + PLATE_H
        if food == "chicken":
            p.append(it("chicken_roasted", x, y, base=on, rz=40 + rz, scale=0.75, group=g))
        elif food == "fish":
            p.append(it("fish_roasted_a", x, y, base=on, rz=25 + rz, group=g))
        elif food == "cheese":
            p += [it("cheese_slice_a", x - 0.04, y, base=on, rz=10 + rz, scale=0.8, group=g),
                  it("bread_slice_a", x + 0.05, y + 0.02, base=on, rz=-40 + rz, scale=0.8, group=g),
                  it("apple_a", x + 0.06, y - 0.06, base=on, group=g)]
    if cup:
        p.append(it("cup", x + (cup_dx if cup_dx is not None else 0.27 * right), y, base=top))
    return p


def small_table(meal):
    t = [dict(item="table_tavern")]
    if meal == "a":  # two guests: roast chicken, bread, cheese and wine
        t += (setting(-0.3, -0.2, -1, "chicken", TT_SMALL) + setting(0.3, 0.24, 1, "chicken", TT_SMALL)
              + [it("jug", 0.19, -0.04, base=TT_SMALL), it("bread_a", -0.45, 0.2, base=TT_SMALL, rz=20, scale=0.8),
                 it("cheese_a", 0.5, -0.18, base=TT_SMALL, scale=0.6), it("cheese_slice_a", 0.62, -0.02, base=TT_SMALL, rz=70, scale=0.7),
                 it("apple_a", -0.62, -0.1, base=TT_SMALL), it("apple_b", -0.6, -0.25, base=TT_SMALL)])
    else:  # four guests: stew and fish, olives in the middle; cups at the table ends
        t += (setting(-0.4, -0.22, -1, "stew", TT_SMALL, cup_dx=-0.26, slice_in=True) + setting(0.4, -0.22, -1, "fish", TT_SMALL, cup_dx=0.26)
              + setting(-0.4, 0.26, 1, "fish", TT_SMALL, rz=180, cup_dx=-0.26)
              + setting(0.4, 0.26, 1, "stew", TT_SMALL, rz=180, cup_dx=0.26, slice_in=True)
              + basket_of("bowl_big", "olive_plane", 0.0, 0.02, TT_SMALL))
    return t


def long_table(table, meal):
    """Diners on both sides, their places staggered; shared dishes in the gaps."""
    t = [dict(item=table)]
    ya, yb = -0.13, 0.19
    if meal == "a":  # bread, cheese, roast chicken and wine
        foods = ["chicken", "cheese", "chicken", "cheese"]
        for k, x in enumerate((-1.45, -0.45, 0.55, 1.55)):
            t += setting(x, ya, -1, foods[k], TT_LONG)
        for k, x in enumerate((-0.95, 0.05, 1.05)):
            t += setting(x, yb, 1, foods[k + 1], TT_LONG, rz=180)
        t += [it("jug", -1.6, yb, base=TT_LONG), it("bread_a", 1.6, yb, base=TT_LONG, rz=20, scale=0.8),
              it("cheese_a", -0.45, yb + 0.02, base=TT_LONG, scale=0.55), it("bowl_a", 0.55, yb, base=TT_LONG, scale=0.6),
              it("jug", 0.05, ya, base=TT_LONG), it("bread_b", -0.95, ya, base=TT_LONG, rz=-30, scale=0.7),
              it("apple_a", 0.97, ya - 0.03, base=TT_LONG), it("apple_b", 1.12, ya + 0.03, base=TT_LONG)]
    else:  # stew, roast fish, bread and grapes
        foods = ["stew", "fish", "stew", "fish"]
        for k, x in enumerate((-1.45, -0.45, 0.55, 1.55)):
            t += setting(x, ya, -1, foods[k], TT_LONG)
        for k, x in enumerate((-0.95, 0.05, 1.05)):
            t += setting(x, yb, 1, foods[k + 1], TT_LONG, rz=180)
        t += [it("bowl_wood", -1.55, yb, base=TT_LONG, scale=0.8), it("bread_a", 1.6, yb, base=TT_LONG, rz=60, scale=0.8),
              it("jug", -0.45, yb, base=TT_LONG),
              it("roman_palace_plate_real", 0.5, yb, base=TT_LONG, scale=0.75, group="fish platter"),
              it("fish_roasted_a", 0.5, yb - 0.05, base=TT_LONG + 0.025, rz=5, group="fish platter"),
              it("fish_roasted_a", 0.5, yb + 0.05, base=TT_LONG + 0.025, rz=185, group="fish platter"),
              it("bread_b", -0.95, ya, base=TT_LONG, rz=-30, scale=0.7), it("jug", 1.05, ya, base=TT_LONG)]
    return t


def tavern_tables(meshes):
    return {"table_tavern_meal_a": small_table("a"), "table_tavern_meal_b": small_table("b"),
            "tavern_table_a_meal_a": long_table("tavern_table_a", "a"),
            "tavern_table_a_meal_b": long_table("tavern_table_a", "b"),
            "tavern_table_b_meal_a": long_table("tavern_table_b", "a"),
            "tavern_table_b_meal_b": long_table("tavern_table_b", "b")}


# ---------------------------------------------------------------- noble tables (Roman palace)
# roman_palace_table_large: round table 2.2 across, ground 0, top 0.57 (collision bo_table_round_a).
# roman_palace_table_small: side table 0.66 across, ground 0, top 0.78 (collision bo_end_table_a).
# The golden plates, bowls, cups and jugs are modelled with their origin below the table, so they are
# placed by base. The golden bowl (roman_palace_plate_1) is a solid pedestal with a small cavity on top
# (floor 0.24 above its base, 0.2 across); the stone cup (x_amphorae_9) stands on a stem, its floor
# 0.13 up, rising to the rim. basket_of() fits the heap to the real surface (prop.fit_heap).
PT_L, PT_S = 0.57, 0.78


def palace_fish(meshes):
    """Dinner: a platter of two roasted fish, a golden bowl heaped with grapes, bread and cheese."""
    t = PT_L
    return ([dict(item="roman_palace_table_large")]
            + [it("roman_palace_plate_real", 0.0, 0.10, base=t, group="platter"),
               it("fish_roasted_a", -0.06, 0.06, base=t + 0.03, rz=80, group="platter"),
               it("fish_roasted_a", 0.08, 0.14, base=t + 0.03, rz=100, group="platter")]
            + basket_of("roman_palace_plate_1", "grapes_plane", -0.63, -0.10, t, rz=15)
            + [it("roman_palace_jug", 0.66, -0.28, base=t),
               it("roman_palace_cup_1", 0.60, 0.34, base=t), it("roman_palace_cup_1", 0.28, 0.78, base=t),
               it("bread_a", -0.34, -0.72, base=t, rz=25),
               it("cheese_a", 0.14, -0.80, base=t, rz=-15, scale=0.8)])


def palace_chicken(meshes):
    """Feast: a stone mixing bowl heaped with grapes, a platter of roast chicken, bread and cheese."""
    t = PT_L
    return ([dict(item="roman_palace_table_large")]
            + filled("x_amphorae_9", "grapes_plane", -0.34, -0.04, t, depth=0.05, dome=0.03, rz=10)
            + [it("roman_palace_plate_real", 0.44, 0.46, base=t, group="chicken"),
               it("chicken_roasted", 0.44, 0.46, base=t + 0.03, rz=30, scale=1.2, group="chicken"),
               it("roman_palace_cup_1", 0.10, -0.80, base=t), it("roman_palace_cup_1", 0.66, 0.10, base=t),
               it("bread_a", -0.44, -0.72, base=t, rz=-20),
               it("cheese_a", 0.42, -0.60, base=t, rz=30, scale=0.75)])


def palace_olives(meshes):
    """Dessert: a golden bowl heaped with olives, cheese and bread, fruit and the tall golden jug."""
    t = PT_L
    return ([dict(item="roman_palace_table_large")]
            + basket_of("roman_palace_plate_1", "olive_plane", -0.62, 0.02, t, rz=10)
            + [it("roman_palace_plate_real", 0.30, 0.50, base=t, group="cheese platter"),
               it("cheese_a", 0.30, 0.55, base=t + 0.03, rz=-15, scale=0.85, group="cheese platter"),
               it("bread_slice_a", 0.28, 0.42, base=t + 0.03, rz=100, group="cheese platter"),
               it("roman_palace_jug_2", 0.70, -0.22, base=t),
               it("roman_palace_cup_1", 0.34, -0.72, base=t), it("roman_palace_cup_1", 0.62, 0.02, base=t),
               it("apple_a", -0.24, -0.66, base=t), it("apple_b", -0.36, -0.74, base=t)])


def palace_small_wine(meshes):
    """Side table: a bowl of dates, two golden goblets and a wine amphora on the floor beside it."""
    t = PT_S
    return ([dict(item="roman_palace_table_small")]
            + filled("bowl_small", "date_fruit_plane", -0.10, 0.10, t, depth=0.02, dome=0.01)
            + [it("roman_palace_cup_1", 0.17, -0.17, base=t), it("roman_palace_cup_1", -0.03, -0.22, base=t),
               it("x_amphorae_12", 0.62, 0.22, base=0.0, rz=200)])


PROP_GROUND = {"market_stand_cloth_b": G_TH, "market_stand_food_b": G_TH,  # preview ground, default G
               "table_tavern_meal_a": G_SMALL, "table_tavern_meal_b": G_SMALL,
               "tavern_table_a_meal_a": 0, "tavern_table_a_meal_b": 0, "tavern_table_b_meal_a": 0, "tavern_table_b_meal_b": 0,
               "roman_palace_table_large_meal_a": 0, "roman_palace_table_large_meal_b": 0,
               "roman_palace_table_large_meal_c": 0, "roman_palace_table_small_meal_a": 0}


def stand_variations(meshes):
    return {"market_stand_cloth_b": thatched_cloth(meshes), "market_stand_cloth_c": wooden_cloth(meshes),
            "market_stand_food_b": thatched_food(meshes), "market_stand_food_c": village_food(meshes),
            "market_stand_spices_b": wooden_spices(meshes), "market_stand_spices_c": village_spices(meshes)}


def palace_tables(meshes):
    return {"roman_palace_table_large_meal_a": palace_fish(meshes),
            "roman_palace_table_large_meal_b": palace_chicken(meshes),
            "roman_palace_table_large_meal_c": palace_olives(meshes),
            "roman_palace_table_small_meal_a": palace_small_wine(meshes)}


PLATE_GOLD, PLATE_WOOD = "roman_palace_plate_real", "plate_a"


def served(plate, *food, scale=1.0, lift=0.009):
    """A plate standing on z = 0 with its middle at the origin; food = it() arguments (base is set here)."""
    return ([it(plate, 0.0, 0.0, base=0.0, scale=scale, group="plate")]
            + [it(n, x, y, base=lift + up, rz=rz, scale=s, group="plate") for n, x, y, up, rz, s in food])


def food_plates(meshes):
    """Plates and bowls with food, to be put on any table, bench or floor (no collision body)."""
    return {
        "plate_gold_fruit": served(PLATE_GOLD, ("grape_a", -0.07, 0.0, 0, 10, 0.75), ("apple_a", 0.10, 0.07, 0, 0, 1),
                                   ("apple_b", 0.12, -0.04, 0, 70, 1), ("apple_a", 0.03, -0.10, 0, 140, 0.95)),
        "plate_gold_chicken": served(PLATE_GOLD, ("chicken_roasted", 0, 0, 0, 25, 1.1)),
        "plate_gold_fish": served(PLATE_GOLD, ("fish_roasted_a", 0, 0.06, 0, 8, 1), ("fish_roasted_a", 0.01, -0.01, 0, -5, 1),
                                  ("fish_roasted_a", 0, -0.08, 0, 6, 1)),
        "plate_gold_bread_cheese": served(PLATE_GOLD, ("bread_b", -0.075, 0.0, 0, 200, 0.45), ("cheese_b", 0.085, 0.05, 0, 150, 0.34),
                                          ("cheese_slice_a", 0.075, -0.075, 0, 80, 0.5)),
        "plate_wood_bread": served(PLATE_WOOD, ("bread_b", 0, 0, 0, 30, 0.62), scale=1.3, lift=0.008),
        "plate_wood_cheese_grapes": served(PLATE_WOOD, ("cheese_b", -0.055, 0.01, 0.01, 20, 0.36), ("grape_b", 0.09, -0.01, 0.005, 10, 0.6),
                                           scale=1.4, lift=0.008),
        # heaps are open shells with uneven edges: only in bowls, on a flat plate they hover
        "bowl_gold_dates": filled("roman_palace_plate_1", "date_fruit_plane"),
        "bowl_clay_grapes": filled("x_amphorae_10", "grapes_plane", depth=0.05, dome=0.03),
        "bowl_clay_dates": filled("x_amphorae_10", "date_fruit_plane", depth=0.05, dome=0.03),
        "bowl_gold_olives": filled("roman_palace_plate_1", "olive_plane"),
        "plate_gold_wine": served(PLATE_GOLD, ("roman_palace_jug_2", -0.08, 0, 0, 0, 0.6), ("roman_palace_cup_1", 0.09, 0.07, 0, 0, 0.6),
                                  ("roman_palace_cup_1", 0.10, -0.08, 0, 40, 0.6)),
    }


# Weapon stand, one per culture (weapons.py). In game a single placeable prop "weapon_stand" is
# replaced at mission start by the stand of the town's culture (script_set_weapon_stands).
RACK_Y = 0.70          # weapon_rack behind the table, in front of the plank wall
RACK_FLOOR = G + 0.04
HEADROOM = 0.80        # spears and bows stay below the awning (0.88)
SHIELD_UP = 90         # turns the shield's x axis to y before it is stood up
SHIELD_UP_OVERRIDE = {"vae_h_shield1": 0, "vae_h_shield3": 0}  # Pictish H-shields: notches top and bottom
LEAN_BACK = 0.40       # how far a spear may lean back towards the plank wall
TABLE_SLOTS = [(-0.58, -0.72), (0.58, -0.42), (-0.58, -0.42), (0.58, -0.72), (0.0, -0.57)]


def auto_lod(meshes, name, limit=450):
    """lod1 for heavy items (only the main mesh has LODs)."""
    m = meshes.get(name)
    return 1 if m and len(m["verts"]) > limit and f"{name}.lod1" in meshes else 0


def weapon_stand(meshes, w):
    import math
    pieces = list(STAND) + [dict(item="weapon_rack", at=[0.0, RACK_Y], base=G, group="rack")]
    # shields lean against the front of the table, face to the street; a shield's long (upright)
    # axis is x in the item mesh, its face points to +z
    xs = [-0.62, 0.62] if len(w["shields"]) > 1 else [-0.62]
    for k, (s, x) in enumerate(zip(w["shields"], xs)):
        pieces.append(dict(item=s, lod=auto_lod(meshes, s), rz0=SHIELD_UP_OVERRIDE.get(s, SHIELD_UP), rx=75,
                           rz=(-6, 8)[k % 2],
                           at=[x, -1.05], base=G, group="table front"))
    # blades, axes, a falx or a long sword lie on the table
    flat = w["blades"] + [e for e in w["extra"] if "bow" not in e]
    for k, (b, (x, y)) in enumerate(zip(flat, TABLE_SLOTS)):
        # group: the shields lean in front of the table edge (at table height y <= -0.9), their
        # bounding boxes reach over the table only above it
        pieces.append(dict(item=b, lod=auto_lod(meshes, b), rz=-90 + (8, -6, 4, -10, 2)[k], at=[x, y], base=TT,
                           group="table front"))
    # spears and bows stand in the rack, tilted back just enough to stay under the awning
    # long ones (more than LEAN_BACK reach) would poke through the plank wall: they lean sideways
    # across the stall instead, the butt near a corner post
    upright = w["spears"] + [e for e in w["extra"] if "bow" in e]
    n = len(upright)
    side = 0
    for k, sp in enumerate(upright):
        x = -0.6 + 1.2 * k / (n - 1) if n > 1 else 0.0
        lo, hi = prop.bbox(meshes[sp])
        length = hi[1] - lo[1]
        tilt = max(6.0, math.degrees(math.acos(min(1.0, (HEADROOM - RACK_FLOOR) / length))))
        reach = length * math.sin(math.radians(tilt))
        if reach <= LEAN_BACK:
            pieces.append(dict(item=sp, lod=auto_lod(meshes, sp), rx=90 - tilt, rz=(5, -7, 3, -4, 8)[k % 5],
                               at=[x, RACK_Y + 0.05], base=RACK_FLOOR, group="rack"))
        else:
            d = 1 if side % 2 == 0 else -1  # first from the left corner to the right, then back
            butt = -1.1 * d
            pieces.append(dict(item=sp, lod=auto_lod(meshes, sp), rx=90 - tilt, rz=-90 * d,
                               at=[butt + d * reach / 2, RACK_Y + 0.25 - 0.12 * side], base=RACK_FLOOR, group="rack"))
            side += 1
    return pieces


def weapon_stands(meshes):
    return {f"weapon_stand_{c}": weapon_stand(meshes, w) for c, w in WEAPONS.items()}
VIEWS = ((150, 25), (180, 8), (0, 89), (-35, 30))


def main(mod, out_brf, preview_dir, names=None):
    res = os.path.join(mod, "Resource")
    meshes = brfany.load([os.path.join(res, f) for f in SOURCES])
    mats = prop.materials(res)
    PROPS.update(stand_variations(meshes))
    PROPS.update(tavern_tables(meshes))
    PROPS.update(palace_tables(meshes))
    plates = food_plates(meshes)
    PROPS.update(plates)
    PROP_GROUND.update({n: 0 for n in plates})
    PROPS.update(weapon_stands(meshes))
    if names:  # wildcards: "weapon_stand_*", "market_stand_*_b"
        import fnmatch
        names = [n for pat in names for n in PROPS if fnmatch.fnmatchcase(n, pat)]
    names = names or list(PROPS)
    built, over, overview = [], [], []
    os.makedirs(preview_dir, exist_ok=True)
    for name in names:
        fit_heaps(meshes, PROPS[name])
        subs = prop.build(meshes, name, PROPS[name])
        built.extend(subs)
        nv = sum(len(m["verts"]) for m in subs)
        for m in subs:
            print(f"  {m['name']:26s} {m['material']:16s} verts={len(m['verts']):5d} tris={len(m['tris'])}")
        print(f"{name}: {nv} vertices, {sum(len(m['tris']) for m in subs)} triangles, {len(subs)} submeshes")
        if nv > MAX_VERTS:
            over.append(f"{name} ({nv})")
        for o in prop.overlaps(meshes, PROPS[name]):
            print(f"  OVERLAP {o}")
        ground = PROP_GROUND.get(name, G)
        views = [prop.render(subs, mats, [os.path.join(mod, "Textures")], az=az, el=el, ground=ground)
                 for az, el in VIEWS]
        png = os.path.join(preview_dir, name + ".png")
        prop.sheet(png, views, [f"{name} {az}" for az, el in VIEWS])
        overview.append((name, views[0][::2, ::2]))
        print("  preview", png)
    # overview: the first view of every prop, 5 per row, 10 per sheet
    for s in range(0, len(overview), 10):
        part = overview[s:s + 10]
        rows = [part[r:r + 5] for r in range(0, len(part), 5)]
        blank = np.zeros_like(part[0][1])
        img = np.concatenate([np.concatenate([v for _, v in row] + [blank] * (5 - len(row)), 1) for row in rows], 0)
        for i, (n, v) in enumerate(part):
            prop.text(img, (i % 5) * v.shape[1] + 4, (i // 5) * v.shape[0] + 4, n)
        prop.png(os.path.join(preview_dir, f"_overview_{s // 10 + 1}.png"), img)
    if over:
        sys.exit(f"over the limit of {MAX_VERTS} vertices per prop, nothing written: {', '.join(over)}")
    prop.append(out_brf, built)
    print("written", out_brf)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:] or None)
