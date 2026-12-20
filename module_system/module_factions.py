from __future__ import absolute_import
from header_factions import *

#from compiler import *
####################################################################################################################
#  Each faction record contains the following fields:
#  1) Faction id: used for referencing factions in other files.
#     The prefix fac_ is automatically added before each faction id.
#  2) Faction name.
#  3) Faction flags. See header_factions.py for a list of available flags
#  4) Faction coherence. Relation between members of this faction.
#  5) Relations. This is a list of relation records.
#     Each relation record is a tuple that contains the following fields:
#    5.1) Faction. Which other faction this relation is referring to
#    5.2) Value: Relation value between the two factions.
#         Values range between -1 and 1.
#  6) Ranks
#  7) Faction color (default is gray)
####################################################################################################################

default_kingdom_relations = [("outlaws", -0.20), ("deserters", -0.20), ("judean_rebels", -0.10), ("forest_bandits", -0.10)]
factions = [
("no_faction", "No Faction", 0, 0.9, [], []),
("commoners", "Commoners", 0, 0.1, [("player_faction", 0.1)], []),
("outlaws", "Outlaws", max_player_rating(-30), 0.3, [("commoners", -0.6), ("player_faction", -0.15), ("deserters", -0.6), ("forest_bandits", -0.10), ("judean_rebels", -0.10), ("autololes", -0.30)], [], 0x888888),

("neutral", "Neutral", 0, 0.1, [("player_faction", 0.0)], [], 0xFFFFFF),
("innocents", "Innocents", ff_always_hide_label, 0.5, [("outlaws", -0.20)], []),
("merchants", "Merchants", ff_always_hide_label, 0.5, [("outlaws", -0.5),], []),

("culture_dacian", "Dacian", 0, 0.9, [], [], 0xAC9673),
("culture_celtic", "Britonic", 0, 0.9, [], [], 0x558EAC),
("culture_caledonian", "Caledonian", 0, 0.9, [], [], 0x008dac),
("culture_sarmatian", "Sarmatian", 0, 0.9, [], [], 0xACAC3B),
("culture_germanic", "Germanic", 0, 0.9, [], [], 0xAC5050),
("culture_caucasian", "Caucasian", 0, 0.9, [], [], 0x8AAC98),
("culture_parthian", "Parthian", 0, 0.9, [], [], 0x9255AC),
("culture_roman", "Roman", 0, 0.9, [], [], 0xAC080A),
("culture_judean", "Judean", 0, 0.9, [], [], 0x1FAC5A),
("culture_bosporan", "Bosporan", 0, 0.9, [], [], 0x3429AC),
("culture_arabian", "Arab", 0, 0.9, [], [], 0x8AAC4B),
("culture_berber", "Berber", 0, 0.9, [], [], 0xAC811B),
("culture_garamantian", "Garamantian", 0, 0.9, [], [], 0xAC7E3E),
("culture_nubian", "Meroitic", 0, 0.9, [], [], 0x8AAC71),
("culture_saka", "Saka", 0, 0.9, [], [], 0xAC7B6A),
("culture_syrian", "Syrian", 0, 0.9, [], [], 0x670B96),
("culture_egyptian", "Egyptian", 0, 0.9, [], [], 0xFFFF00),
("culture_greek", "Greek", 0, 0.9, [], [], 0x5260CC),
("culture_south_semitic", "Southern Semitic", 0, 0.9, [], [], 0x2E6B4F),
("culture_cushitic", "Cushitic", 0, 0.9, [], [], 0x8C6A3F),

("player_faction", "Player Faction", 0, 0.9, [], [], 0xED1C24),
("player_supporters_faction", "Player's Supporters", 0, 0.9, [("furor_teutonicus", -0.15), ("egypt", -0.15), ("roman_rebells", -0.9), ("picton", -0.20), ("player_faction", 1.00), ("outlaws", -0.15), ("alans", -0.15), ("deserters", -0.15), ("judean_rebels", -0.15), ("forest_bandits", -0.15), ("illyrian_bandits", -0.15), ("arabian_bandits", -0.15), ("autololes", -0.30)], [], 0xED1C24), #changed name so that can tell difference if shows up on map

("kingdom_1", "Getai", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xCE9246),
("kingdom_2", "Kaledonoi", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", 0.5), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x6AB2FF),
("kingdom_3", "Basileion tou Bosporou", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x4462A2),
("kingdom_4", "Fris", 0, 0.9, [("furor_teutonicus", 0.2), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xB82949),
("kingdom_5", "Hayastan", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x01796F),
("kingdom_6", "Basileia ton Parthaion", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xFE28A2),
("kingdom_7", "Imperium Romanum", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("roman_rebells", -0.9), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xED1C24),
("kingdom_8", "Dumnones", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x5A1C10),
("kingdom_9", "Corieltauvi", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x214829),
("kingdom_10", "Brigantes", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x365AFF),
("kingdom_11", "Sauromatae", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xD6E386),
("kingdom_12", "Sirakoi", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x38FF95),
("kingdom_13", "Leugoz", 0, 0.9, [("furor_teutonicus", 0.2), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x6B4963),
("kingdom_14", "Markommanoz", 0, 0.9, [("furor_teutonicus", 0.2), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x350012),
("kingdom_15", "Rygir", 0, 0.9, [("furor_teutonicus", 0.2), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xFF5C00),
("kingdom_16", "Coadui", 0, 0.9, [("furor_teutonicus", 0.2), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", -0.20), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x249301),
("kingdom_17", "Yehuda", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x19DA60),
("kingdom_18", "Iazyges", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.75), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x988F84),
("kingdom_19", "Batava", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xA1D193),
("kingdom_20", "Kartli", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x9C695A),
("kingdom_21", "Aghwank", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x3c7549),
("kingdom_22", "Kolcha", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x9C96A5),
("kingdom_23", "Osrhoene", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.10), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x845D6B),
("kingdom_24", "Imperium Romanum Pars Otho", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x102810),
("kingdom_25", "Imperium Romanum Pars Vespasianus", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x4A103A),
("kingdom_26", "Imperium Romanum Pars Vitellius", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x4A0400),
("kingdom_27", "Imperium Romanum Pars Galba", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x081429),
("kingdom_28", "Gaetuli", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xBD6C59),
("kingdom_29", "Garamantes", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xDB931F),
("kingdom_30", "Medawi", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x7E420E),
("kingdom_31", "Ahl al-Badiyah", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x215924),
("kingdom_32", "Axum", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0xAAA79F),
("kingdom_33", "Nabatu", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x841819),
("kingdom_34", "Himyar", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x1E3616),
("kingdom_35", "Hadramawt", 0, 0.9, [("furor_teutonicus", -0.10), ("egypt", -0.10), ("alans", -0.10), ("roman_rebells", -0.9), ("picton", -0.20), ("outlaws", -0.15), ("deserters", -0.10), ("judean_rebels", 0.5), ("forest_bandits", -0.20), ("illyrian_bandits", -0.20), ("arabian_bandits", -0.20), ("autololes", -0.30)], [], 0x00396B),

("kingdoms_end", "{!}kingdoms_end", 0, 0, [], []),

("roman_rebells", "Rebelles", 0, 0.5, [("player_faction", -0.9), ("outlaws", -0.10), ("deserters", -0.10), ("forest_bandits", -0.10), ("judean_rebels", -0.10), ("kingdom_7", -0.9), ("kingdom_24", -0.9), ("kingdom_25", -0.9), ("kingdom_26", -0.9), ("kingdom_27", -0.9)], [], 0x401344),

("deserters", "Deserters", 0, 0.05, [("merchants", -0.5), ("player_faction", -0.1), ("outlaws", -0.6), ("forest_bandits", -0.10), ("judean_rebels", -0.10)], [], 0xE3E7CC),
("judean_rebels", "Rebelles Iudaicus", 0, 0.5, [("commoners", -0.2), ("roman_rebells", -0.10), ("merchants", -0.5), ("player_faction", -0.15), ("outlaws", -0.10), ("forest_bandits", -0.10), ("deserters", -0.10), ("kingdom_17", 0.5),], [], 0xE7AAC2),
("forest_bandits", "Rebelles Hispanicus", 0, 0.5, [("commoners", -0.2), ("merchants", -0.5), ("player_faction", -0.15), ("outlaws", -0.10), ("judean_rebels", -0.10), ("deserters", -0.10),], [], 0xE7C36E),
("illyrian_bandits", "Rebelles Illyrius", 0, 0.5, [("commoners", -0.2), ("merchants", -0.5), ("player_faction", -0.15), ("outlaws", -0.6), ("judean_rebels", -0.10), ("deserters", -0.10),], [], 0xC1AAE7),
("arabian_bandits", "Qaydar", 0, 0.5, [("commoners", -0.2), ("merchants", -0.5), ("player_faction", -0.15), ("outlaws", -0.6), ("judean_rebels", -0.10), ("deserters", -0.10),], [], 0xADE7A0),

("alans", "Alanna", 0, 0.5, [("commoners", -0.2), ("merchants", -0.5), ("player_faction", -0.15), ("outlaws", -0.6), ("roman_rebells", -0.6), ("judean_rebels", -0.10), ("forest_bandits", -0.10), ("deserters", -0.10),], [], 0xAAE7A3),
("furor_teutonicus", "Teutones", 0, 0.5, [("alans", -0.2), ("commoners", -0.2), ("merchants", -0.5), ("player_faction", -0.15), ("outlaws", -0.6), ("roman_rebells", -0.6), ("judean_rebels", -0.10), ("forest_bandits", -0.10), ("deserters", -0.10),], [], 0xA19D8F),

("egypt", "Remetjw-men-Maat", 0, 0.5, [("commoners", -0.2), ("merchants", -0.5), ("player_faction", -0.15), ("outlaws", -0.6), ("roman_rebells", -0.6),
    ("judean_rebels", -0.10), ("forest_bandits", -0.10), ("deserters", -0.10),], [], 0xFFFF00),

("picton", "Piktoi", 0, 0.9, [("player_supporters_faction", -0.20), ("merchants", -0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("deserters", -0.10), ("player_faction", -0.4),], [], 0x6AB2FF),
("autololes", "Autololes", 0, 0.9, [("player_supporters_faction", -0.30), ("merchants", -0.5), ("outlaws", -0.30), ("judean_rebels", -0.10), ("deserters", -0.10), ("player_faction", -0.4), ("nasamones", -0.4), ("baquates", -0.8)], [], 0x786E3B),
##minor factions begin
("nasamones", "Nasamones", 0, 0.9, [("kingdom_29", -0.5), ("merchants", -0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10),], [], 0xDBDBDB),
("baquates", "Baquates", 0, 0.9, [("kingdom_28", -0.5), ("merchants", -0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10),], [], 0x599DBD),
("gerrha", "Gerrha", 0, 0.9, [("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10), ("kingdom_31", -0.5),], [], 0x2E7D7A),
("blemmyes", "Blemmyes", 0, 0.9, [("egypt", -0.10), ("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10), ("kingdom_7", -0.5), ("kingdom_30", -0.5),], [], 0x8C6A3F),
("irish", "Ebdani", 0, 0.9, [("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10),], [], 0x34ebbd),
("danish", "Heruli", 0, 0.9, [("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10),], [], 0x917bb6),
("slavic", "Geloni", 0, 0.9, [("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10),], [], 0xb6a551),
("georgians", "Diduroi", 0, 0.9, [("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10),], [], 0xA2E774),
("dahae", "Dahae", 0, 0.9, [("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10),], [], 0x639652),
("ma_in", "Ma'in", 0, 0.9, [("merchants", 0.5), ("outlaws", -0.6), ("judean_rebels", -0.10), ("roman_rebells", -0.10), ("deserters", -0.10), ("kingdom_34", -0.5),], [], 0xC08A1E),

("minor_kingdoms_end", "Greek", 0, 0, [], []), #use this as greek culture dummy for items
#minor factions end

("gladiators", "Gladiators", 0, 0.1, [], [], 0x888888),
]

##diplomacy start+ Define these for convenience
dplmc_factions_begin = 1 #As mentioned in the notes above, this is hardcoded and shouldn't be altered.  Deliberately excludes "no faction".
dplmc_non_generic_factions_begin = [x[0] for x in enumerate(factions) if x[1][0] == "merchants"][0] + 1
dplmc_factions_end   = len(factions)
##diplomacy end+
