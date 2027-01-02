# Names and places on the campaign map

Better names, better places and new settlements for the campaign map, for about AD 50-70. Who lived where is in [cultures_and_languages.md](cultures_and_languages.md).

Checked 2026-12-24. **All names and places of sections 2 and 3 are in the game since 2026-12-25**, first and second choice. So are the new settlements of [section 4](#4-new-settlements), except Marakanda. All of it works in new games only. Which villages belong to which town, and which town to which province, was checked and changed after that, see [regions_and_provinces.md](regions_and_provinces.md). Three more changes came from there: Cirta and Iol Caesarea changed places (and Cirta is a castle now), and so did the names of Scodra and Lissus. On 2026-12-27 Zabram (`town_57`) moved from the shore at (154, -147) to (162, -154), inland on the coastal plain, and is no port any more; see [sources.md](sources.md).

- [1. In short](#1-in-short)
- [2. Better names](#2-better-names)
- [3. Same name, better place](#3-same-name-better-place)
- [4. New settlements](#4-new-settlements)
- [5. What should stay](#5-what-should-stay)
- [6. What it cost, and what is left](#6-what-it-cost-and-what-is-left)
- [7. How it was measured](#7-how-it-was-measured)
- [8. Sources](#8-sources)

## 1. In short

- **The settlements were spread well.** From one to the next it is usually about 11 units (1 unit is about 10 km), there are few clusters, and most gaps are deserts.
- **The names were the problem.** Many dots carried the name of a town that lies somewhere else. So a new name was mostly better than a new place: it costs one line and leaves no hole.
- **First choice:** 50 changes. 28 settlements only get a better name, 14 only a better place, 8 both. 4 new settlements close three large gaps, but Marakanda is not in the game yet.
- **Second choice:** 10 more changes and 9 more settlements.

The worst mistakes that are now gone:

1. **Zinkekara and Aghrom Nodharif**, the two villages of Garama, stood on ground that the game calls "Unpassable Desert". By the terrain of the map nobody could walk there.
2. **Kerman** stood in Mesopotamia, almost 1,200 km from its real place.
3. **Heraclea, Singidunum, Ratiaria, Sirmium and Segestica** all stood wrong. Five new names put the towns on the Save and the Danube in order.
4. **Five names stood on the map twice:** Aleria, Durostor (Durostorum), Sabrata (Sabratha), Sigidun (Singidunum) and Toms (Tomis).
5. **Three names were too late:** Tirana is modern, Nicopolis and Plotinopolis were founded by Trajan after AD 98.
6. **Koloe and Axum** stood in the wrong order, and **Ecbatana** almost 200 km from its real place.

| | Before | First choice | With second choice |
|---|---|---|---|
| Settlements | 447 | 451 | 460 |
| Usual distance from the real place (median) | 6.2 units | 5.3 | 5.0 |
| More than 15 units (150 km) off | 76 | 47 | 42 |
| More than 30 units (300 km) off | 15 | 5 | 3 |
| Usual distance to the next settlement (median) | 10.6 units | 10.7 | 10.8 |
| Pairs closer than 7 units | 32 | 28 | 28 |

The table counts the new settlements too, with Marakanda. Without it the game has 459. It was measured before Scodra and Lissus changed names, and Cirta still counts as second choice in it.

**Map 1: all changes and proposals**

![Map of all changes and proposals](maps/proposals.png)

**Map 2: Germania and the Danube**

![Changes in Germania and on the Danube](maps/proposals_danube.png)

**Map 3: Black Sea, Anatolia and Armenia**

![Changes around the Black Sea, in Anatolia and Armenia](maps/proposals_east.png)

## 2. Better names

"Off" is the distance from the real place in map units, before and after the change. The reasons describe the map before the change. "?" means that the place is unknown. The places of the tribes outside the empire are often known from Ptolemy only, so there the name fits the region, but not the exact spot. In free Germania nobody can check his positions (Bekker-Nielsen 2011, pp. 4-6).

### First choice

**Danube and Balkans**

| Id | Now | Proposal | Off | Why |
|---|---|---|---|---|
| `castle_20` | Heraclea | **Singidunum**, moved from (-62, 58) to (-58, 52) | 45 → 0 | Heraclea lies far in the south, in Macedonia. Here is the real place of Singidunum (Belgrade) |
| `castle_39` | Singidunum | **Siscia** | 26 → 6 | A Roman colony on the Save (Pliny 3.147) |
| `village_62` | Ratiaria | **Sirmium** | 30 → 4 | The real Ratiaria lies on the Danube, east of Viminacium. Here is the real place of Sirmium (Pliny 3.148) |
| `village_160` | Segestica | **Hedum** | 16 → 5 | Segestica is the river island at Siscia (Pliny 3.148). Hedum was the fort of the Daesitiates. The road from Salona to it was finished in AD 19/20 (Bojanovski 1974, pp. 133, 183-184) |
| `village_248` | Lissus | **Scodra** | 4 → 1 | Scodra lies north of Lissus (Pliny 3.144-145), on the map it was the other way round. Measured with 11 towns around it, less exactly than the others |
| `village_159` | Scodra | **Lissus** | 12 → 10 | See Scodra |
| `village_158` | Nicopolis | **Prista**, moved from (-19, 45) to (-16, 48) | 4 → 1 | Trajan founded Nicopolis about AD 110 (Poulter 2001, p. 39). Prista is a town on the Danube in Ptolemy (3.10.5) |
| `village_41` | Plotinopolis | **Cypsela** | 1 → 4 | Trajan named Plotinopolis after his wife (Wikipedia: Plotinopolis). Cypsela stands in Pliny (4.43) |
| `village_49` | Durostor | **Buridava** | 25 → 5 | Durostorum again. Buridava was a seat of Dacian princes (Bărbulescu et al. 2022, p. 150) |
| `village_67` | Narona | **Zusidava** | 72 → ? | Narona lies in Dalmatia. Zusidava is a town of Dacia (Ptolemy 3.8.4) |
| `village_22` | Toms | **Harpis** | 19 → ? | Tomis again. Harpis is a town north of the mouth of the Danube (Ptolemy 3.10.7) |
| `village_19` | Tirana | **Rhuconium** | 77 → ? | Tirana is the capital of Albania today. Rhuconium is the first town in Ptolemy's list for Dacia (3.8.4) |
| `castle_19` | Potaissa | **Candanum** | 35 → ? | Potaissa lies in Transylvania, this dot in the plain of the Iazyges. Candanum is one of their towns (Ptolemy 3.7.2) |

**Germania and the Alps**

| Id | Now | Proposal | Off | Why |
|---|---|---|---|---|
| `village_75` | Sigidun | **Boiodurum**, moved from (-128, 89) to (-112, 89) | ? → 1 | Looks like Singidunum again. Boiodurum (Passau) is a town on the Danube in Ptolemy (2.12.4). It changes places with Augusta Vindelicorum, see [section 3](#3-same-name-better-place) |
| `village_16` | Kabillon | **Marobudum** | 74 → ? | Kabillon is Chalon-sur-Saône in France. King Maroboduus had his palace and a fortress among the Marcomanni, with traders from the empire (Tacitus, Annals 2.62). The town stands in Ptolemy (2.11.14) and is looked for in Bohemia, once at Stradonice (Salač 2021, p. 305) |
| `castle_32` | Sirmium | **Meliodunum** | 48 → ? | Sirmium lies on the Save. Meliodunum (Ptolemy 2.11.14) is placed in Bohemia or Moravia (Šimek 1949, p. 13) |
| `castle_33` | Ekolisma | **Eburodunum** | 120 → ? | Ekolisma is Angoulême in France. Eburodunum (Ptolemy 2.11.15) is placed in Bohemia or Moravia too (Šimek 1949, p. 13) |
| `village_46` | Aleria | **Amisia** | 117 → ? | Aleria lies on Corsica, where the map has it as well. Amisia is a town in Ptolemy (2.11.13) and the river where the fleet of Germanicus landed (Tacitus, Annals 2.8) |

**Black Sea, Anatolia, Armenia and Iran**

| Id | Now | Proposal | Off | Why |
|---|---|---|---|---|
| `village_12` | Nymphaion | **Taphrae** | 22 → 2 | Nymphaion lies next to Panticapeum. Taphrae stands "on the very isthmus" of the Crimea (Pliny 4.85), where the dot is |
| `village_63` | Eumenia | **Iconium** | 20 → 4 | "The famous city of Iconium" (Pliny 5.95) |
| `village_85` | Iconium | **Mazaca**, moved from (76, 6) to (68, 15) | 29 → 3 | The main town of Cappadocia, "now called Caesarea" (Pliny 6.8) |
| `village_81` | Amorium | **Archelais** | 24 → 3 | A colony founded by Claudius (Pliny 6.8) |
| `village_163` | Tavium | **Komana** | 28 → 7 | The real place of Komana (Pliny 6.8) |
| `village_199` | Komana | **Zeugma** | 14 → 5 | Famous for its crossing of the Euphrates (Pliny 5.86) |
| `village_83` | Randea | **Nisibis** | 20 → 3 | King Vologeses was here when Corbulo's envoy came to him (Tacitus, Annals 15.5) |
| `village_235` | Amida | **Randea** | 8 → 5 | So the place where the Romans gave up in AD 62 stays on the map. Their camp lay on the Arsanias, not far from Arsamosata (Tacitus, Annals 15.10, 15.15; Wikipedia: Battle of Rhandeia). The dot is 5 units from the real Arsamosata |
| `village_93` | Sabrata | **Gazaca** | ? → 6 | Sabratha lies in Africa, where the map has it as well. "Gazae" was the chief city of Atropatene (Pliny 6.42) |
| `castle_101` (was `village_130`) | Kerman | **Carmana**, moved from (158, -9) to (275, -5) | 118 → 16 | Now in Mesopotamia. Carmana is the main town of Carmania in Ptolemy (6.8.13). The new place lies next to the modern Kerman and fills a thin region |
| `village_251` | Semnan | **Hecatompylos** | 5 → 6 | "The capital of Parthia" (Pliny 6.44) is missing on the map |

**Africa**

| Id | Now | Proposal | Off | Why |
|---|---|---|---|---|
| `castle_43` | Utica | **Ammaedara** | 26 → 8 | The camp of the only legion in Africa, from Augustus to Vespasian (Lex: Ammaedara). Now this inland dot has the name of a coastal town |
| `village_133` | Hadaura | **Utica** | 15 → 7 | A town of Roman citizens on the coast (Pliny 5.24) |
| `town_21` | Cirta | **Iol Caesarea**, moved from (-190, -46) to (-197.4, -33.3) | 28 → 4 | The residence of King Juba and a colony of Claudius (Pliny 5.20), the main town of Mauretania. First Cirta itself moved, but then its villages lay up to 51 units away, see [regions_and_provinces.md](regions_and_provinces.md#4-cirta-and-iol-caesarea) |
| `castle_98` (was `village_106`) | Portus Magnus | **Cirta**, moved from (-197.4, -33.3) to (-168, -38) | 24 → 4 | A colony "of the Sitiani" (Pliny 5.22), at its real place. First a village, now a castle |
| `village_105` | Siga | **Portus Magnus** | 13 → 3 | A port with Roman citizens (Pliny 5.19) |
| `village_108` | Appolonia | **Berenice** | 24 → 7 | One of the five cities of Cyrenaica (Pliny 5.31). The Berenike on the Red Sea (`castle_91`) is another town |
| `nasamones_town_1` | Samah | **Augila**, moved from (-56, -124) to (-36, -109.5) | 35 → 10 | The game says itself that the Nasamones harvest dates at the oasis of Awjila. No ancient place called Samah was found. Pliny (5.26-27) knows the people of the oasis, the Augylae |

### Second choice

| Id | Now | Proposal | Off | Why |
|---|---|---|---|---|
| `castle_27` | Polemonion | **Sinope** | 15 → 6 | A Roman colony on the Black Sea (Pliny 6.6) |
| `castle_59` | Oium | **Amadoca** | ? → ? | Oium is a land in a Gothic legend written down about 551 (Wikipedia: Oium). Amadoca is the neighbour of Azagarium in Ptolemy (3.5.14), as it would be on the map |
| `castle_68` | Derbent | **Albana** | 17 → ? | The name of the town until the 3rd c. (Wikipedia: Derbent; Ptolemy 5.12.2) |
| `dahae_town_1` | Kath | **Asaak** | 39 → 24 | Part of the change of the [Dahae](cultures_and_languages.md#the-saka-culture-becomes-sogdian-and-the-dahae-sarmatian) |
| `village_8` | Pola | **Emona** | 15 → 2 | A Roman colony (Pliny 3.147). Pola lies on the coast of Istria |
| `village_17` | Mursa | **Savaria** | 16 → 9 | A colony of Claudius (Pliny 3.146) |
| `village_48` | Tigisis | **Saldae** | 13 → 4 | A colony of Augustus on the coast (Pliny 5.20) |
| `village_165` | Bithynium | **Amastris** | 18 → 7 | A town on the Black Sea (Pliny 6.5). Bithynium lies inland |
| `village_176` | Galtis | **Pessium** | ? → ? | A town of the Iazyges (Ptolemy 3.7.2), in whose plain the dot stands |
| `village_231` | Brigetio | **Patridava** | 35 → ? | Brigetio lies on the Danube in Pannonia. Patridava is a town of Dacia (Ptolemy 3.8.4). A Dacian fortress stood next to the dot, Malaja Kopanija, which controlled the salt trade on the Tisza (Rustoiu 2019, p. 427) |

## 3. Same name, better place

The reasons describe the map before the change.

| Id | Settlement | From | To | Off | Why |
|---|---|---|---|---|---|
| `castle_9` | Augusta Vindelicorum | (-113, 93) | (-130, 86) | 18 → 1 | Now stands where Boiodurum (Passau) belongs |
| `village_78` | Iuvavum | (-102, 88) | (-114.35, 80.2) | 15 → 0 | Makes room for Boiodurum. Set half a unit beside the real place, because the icon would stand in the Salzach |
| `castle_16` | Colonia Agrippina | (-162, 122) | (-159.5, 114.5) | 9 → 2 | Up the Rhine, to the place of Cologne. The exact place (-157.8, 115.2) is the ford across the Rhine on the game map, so the town stands beside it on the left bank |
| `castle_24` | Mogontiacum | (-160, 114) | (-152, 104) | 14 → 3 | Further up the Rhine, and out of the way of Colonia |
| `village_156` | Serdica | (-28, 22) | (-34, 34) | 13 → 0 | Now only 10 units from Thessalonica |
| `village_117` | Trimonium | (-222, 184) | (-223, 175) | 13 → 7 | Only 3.4 units from Pinnata Castra, the closest pair of the map |
| `town_7` | Chersonesus | (37, 77) | (37.5, 70.5) | 10 → 3 | To the south-western tip of the Crimea, where Sevastopol is today. Now only 5.2 units from Nymphaion |
| `town_39` | Ecbatana | (168, 19) | (185, 11) | 18 → 0 | Then its village Nahavand is next to it, and there is room for Gazaca |
| `village_263` | Zinkekara | (-92, -155) | (-93, -151) | 21 → 17 | Now on "Unpassable Desert". The new place is the nearest good ground |
| `village_264` | Aghrom Nodharif | (-141, -149) | (-125, -151) | 17 → 0 | Now more than 4 units inside the "Unpassable Desert". The new place is the real one of Aghram Nadharif, a settlement of the 1st to 4th c. (Trevisan et al. 2005, summary) |
| `castle_87` | Hegra | (137, -106) | (125, -99) | 14 → 0 | Makes room for Dadan |
| `castle_88` | Dadan | (147, -114) | (136, -106) | 25 → 12 | The two were neighbours. The real distance is even smaller, but then they would stand on top of each other |
| `village_273` | Koloe | (163, -222) | (183, -213) | 21 → 5 | From Adulis it is three days to Koloe and five more to Axum (Periplus 4). So Koloe belongs between them. Now Axum is almost as close to Adulis as Koloe is |
| `town_56` | Axum | (183, -227) | (171, -220) | 12 → 5 | See Koloe |

## 4. New settlements

**Twelve of the thirteen proposals are in the game now**, six castles and six villages. Two of the villages, Ammonium and Ptolemais Theron, became castles later. They fill real gaps. Where it was possible, a castle came together with a village of its own. Only Marakanda is still a proposal.

| Name | Id | Place | Belongs to | Province, owner | Why |
|---|---|---|---|---|---|
| **Volubilis** | `castle_92` | (-269, -48) | castle with Sala | Mauretania Tingitana, Rome | Fought for Rome in the war of Aedemon and was rewarded by Claudius in AD 44 (IAM II 448) |
| **Sala** (Rabat) | `village_290` | (-280.5, -48.5) | Volubilis | the same | A town on the Atlantic near the southern border of the province (Camporeale et al. 2022, pp. 1-2 of the free copy), "upon the very verge of the desert" (Pliny 5.5) |
| **Hibis** (Kharga) | `castle_93` | (62, -128) | castle with Mothis | Aegyptus, Rome | The town of the oasis of Kharga, between Mothis and the Nile |
| **Mothis** (Dakhla) | `village_291` | (49, -136) | Hibis | the same | The "ancient and modern capital of the oasis" (Bagnall et al. 2015, introduction). First choice |
| **Dumatha** (Dumat al-Jandal) | `castle_94` | (139, -66) | castle with Thaima | Arabia Petraea, Nabatu | Closes a gap of 43 units. In AD 45 there were a temple of Dushara and a fort under King Malichos II (Charloux and Loreto). First choice |
| **Thaima** (Tayma) | `village_292` | (128, -88) | Dumatha | the same | An oasis on the way from Hegra to Dumatha (Ptolemy 6.7.29), part of the Nabataean kingdom by the turn of the era at the latest (Watkins 2020, p. 23) |
| **Antiochia Margiana** (Merv) | `castle_95` | (277, 92) | castle, took Sarakhs from Nishapur | Parthia, Parthians | A large oasis town (Pliny 6.46-47) |
| **Forum Iulii** (Fréjus) | `castle_96` | (-161, 39) | castle, took Batiana from Massilia | Narbonensis, Rome | A Roman colony on the coast (Pliny 3.35). A port |
| **Heraclea Pontica** | `castle_97` | (30, 33) | castle, took Amastris from Sinope | Pontus, Rome | A town on the Black Sea with the harbour Acone (Pliny 6.4). A port. It was proposed at (31, 30), but that is inland on the game map |
| **Ammonium** (Siwa) | `castle_99` (was `village_293`) | (10, -97) | castle with Paretonium | Aegyptus, Rome | Famous for the oracle of Hammon (Pliny 5.31). First choice |
| **Lucus Augusti** (Lugo) | `village_294` | (-275.5, 46.5) | Augusta | Tarraconensis, Rome | The seat of a district of north-western Spain (Pliny 3.28) |
| **Ptolemais Theron** | `castle_104` (was `village_106`) | (150.8, -180.2) | castle without a village | Axum, Axum | "A little market-town on the shore", without a harbour (Periplus 3; Schneider 2019). The coast there is empty. No port in the game either |

They use scenes that exist already, from other places of the same culture. The regions are explained in [regions_and_provinces.md](regions_and_provinces.md#3-regions).

**Still a proposal**

| Name | Place | As | Why |
|---|---|---|---|
| **Marakanda** (Samarkand) | (290, 98) | Town of the Sogdians, a new small faction | Closes the largest gap inside the map: 56 units to the next settlement before Antiochia Margiana was added, now 14. The home of the [Sogdians](cultures_and_languages.md#the-saka-culture-becomes-sogdian-and-the-dahae-sarmatian) (Ptolemy 6.11.9) |

**Samarkand itself** cannot be reached: the land north of the Oxus is closed on the game map. So Marakanda stands 37 units south-west of its real place, on this side of the river. To put it right, `map.txt` needs a ford across the Oxus, made with the map editor. Without the editor, Omana in the Gulf, the ports of Oman and Malta are out of reach as well.

## 5. What should stay

Some settlements still stand far off, but moving them would make the map worse:

- **At the real place they would stand on top of a neighbour.** After the first choice, 61 settlements are still more than 12 units off. For 32 of them the real place is less than 7 units from another settlement, for example Edessa (2 units from Samosata), Kish (3 from Ctesiphon), Riskephas (4 from Nisibis), Khaybar (4 from Dadan), Sarmizegetuza (6 from Berzobis) and Sardes (7 from Pergamum).
- **They divide an empty coast:** Paretonium and Arae Philenorum.
- **They fill a gap in the north:** Gelonos (74 units off) and Themiskyra (79 units off). The town of the Amazons stands in the steppe instead of on the south coast of the Black Sea, perhaps on purpose.
- **The Holy Land:** Masada and Elusa (4.8 units) or Jotapata and Tiberias (5.7) are close pairs, but the country is small and the map already stretches it.
- **Truso and Nishapur** are names of a later time: a trading place of the Vikings, and a foundation of King Shapur I in the 3rd c. (Wikipedia: Truso, Nishapur). No better name was found for these places. The age of the other names was not checked one by one.

Some gaps should stay empty too: the Empty Quarter of Arabia (55 units to the next settlement), the Sahara south of Augila (43), the land south of Axum (45), the Atlantic coast south of Sala (about 40) and the far north. No town of the time is known there, or there is no way in.

## 6. What it cost, and what is left

- **A new name** is one line in `module_parties.py`. Scripts use the ids, so nothing else breaks. Three texts in `module_info_pages.py` named some of these places and were changed as well: "Cohors Batavorum" (Ekolisma), "Cohors Thracum" (Nicopolis, Heraclea) and "Cohors Maurorum" (Utika, Cirta).
- **A new place** is the same line. A village belongs to a town and takes its province from it. So four villages got another town:

| Settlement | Belonged to | Belongs to now |
|---|---|---|
| Iuvavum | Vindobona (the line before says Augusta Vindelicorum) | Virunum, the main town of Noricum |
| Mazaca (`village_85`) | Tarsus | Ancyra, province Cappadocia |
| Komana (`village_163`) | Antiochia | Melitene, province Cappadocia |
| Carmana (`castle_101`, then `village_130`) | Ctesiphon | Hormirzad, province Persia; a castle of its own now |

  30 more villages and 15 provinces were changed afterwards, among them Mogontiacum, which is in Germania Superior now. See [regions_and_provinces.md](regions_and_provinces.md).

- **The culture** in the game was not changed. What the research says mostly stays as in [section 7 of the other document](cultures_and_languages.md#7-settlements-with-the-wrong-culture). With the new names it changes for six: Nisibis and Zeugma are Syrian, Candanum and Pessium Sarmatian, Ammaedara Roman, and Carmana can stay Parthian.
- **Chersonesus is a port.** Its harbour still faces the sea: the icon looks to 240 degrees, and the water is 1.2 units away there. It was not tested in the game yet.
- **A new village** needs an elder, a scene and a town it belongs to. **A new castle** also needs a seneschal, a slave trader, a hall and a prison. The twelve new settlements have all of that. The Sogdians need a [small faction](../.claude/skills/warband-factions/references/minor-and-bandit.md): one town, a ruler and raiders. New settlements move the numbers of all later ones.
- **A new game is needed** for all of it, because savegames keep the names and places of the settlements.
- After another change in the game, the names in [sources.md](sources.md) and in `tools/culture_maps/data.py` must follow.

## 7. How it was measured

- **Real places** come from [Pleiades](https://pleiades.stoa.org), the gazetteer of ancient places. 377 of the 447 settlements could be matched. The other names are unknown or invented, or nobody knows where the place was.
- **From degrees to the game map:** 96 well-known towns serve as fixed points. Every one of them was predicted from the other 95. The mean error is 5 units, and 9 of 10 are less than 8.3 units off. So "off" below about 8 means: it fits.
- **Every proposed place** lies on land that can be reached on foot, at least half a unit from water and mountains. That was measured on the terrain of the game map itself (`map.txt`). No proposal makes a new pair closer than 7 units.
- **A gap** is measured from the point on reachable land that is farthest from all settlements.
- The changes stand in `CHANGES`, the new settlements in `ADDED` and the proposed ones in `NEW_SETTLEMENTS` in `tools/culture_maps/data.py`. `python tools/culture_maps/draw_maps.py proposals` draws the three maps.

## 8. Sources

The rules are those of [cultures_and_languages.md](cultures_and_languages.md#12-sources): modern research first, ancient writers only from the time. Ptolemy (about AD 150) is used only for names and places.

**Modern works**

- R. S. Bagnall et al., An Oasis City (New York 2015), introduction, https://dlib.nyu.edu/awdl/isaw/oasis-city/introduction.xhtml
- C. Bărbulescu, G. C. Curcă, M. Roșu, I. Porosnicu et al., "An Anthropological-Multidisciplinary Analysis of the Cinerary Remains Discovered at Ocnița - Buridava", Journal of Ancient History and Archaeology 9.4 (2022), from p. 149, https://doi.org/10.14795/j.v9i4.814
- T. Bekker-Nielsen, review of A. Kleineberg et al., Germania und die Insel Thule, Aigis 11.2 (2011), in Danish, https://tidsskrift.dk/aigis/article/download/146519/189741
- I. Bojanovski, Dolabelin sistem cesta u rimskoj provinciji Dalmaciji (Sarajevo 1974), https://bastina.anubih.ba/items/dd9c3acf-87ac-4d8c-9372-1bc17fc23f58
- S. Camporeale, N. Mugnai and R. Pansini, "The civic district of Sala (Chellah - Rabat, Morocco)", Libyan Studies 53 (2022), pp. 97-116, https://doi.org/10.1017/lis.2022.8; free copy with its own page numbers: https://ora.ox.ac.uk/objects/uuid:dea254e9-e841-47f8-9c12-fbc8bc525732
- G. Charloux and R. Loreto, project page on the oasis of Dumat al-Jandal, https://www.orient-mediterranee.com/program/archeologie-et-histoire-de-loasis-de-dumat-al-jandal/
- Lex, the Danish national encyclopedia, "Ammaedara", https://lex.dk/Ammaedara
- A. Poulter, "Nicopolis ad Istrum", British Academy Review (2001), p. 39, https://www.thebritishacademy.ac.uk/documents/438/19-poulter.pdf
- A. Rustoiu, "Evolution of environment and human habitation in Maramureş from the Neolithic to the Early Middle Age", Študijné zvesti, supplement 1 (2019), pp. 419-430, https://doi.org/10.31577/szausav.2019.suppl.1.25
- V. Salač, "Jak malá byla Marobuda říše?", Památky archeologické 112 (2021), pp. 301-332, https://doi.org/10.35686/PA2021.6
- P. Schneider, "Ptolémaïs des chasses : une fondation urbaine grecque dans l'océan Indien (IIIe siècle a.C. - Ier siècle p.C)", Carnets de Recherches de l'océan Indien 3 (2019), pp. 5-33, https://shs.hal.science/halshs-02300756
- E. Šimek, Velká Germanie Klaudia Ptolemaia III 1 (Brno 1949), pp. 7-93, https://digilib.phil.muni.cz/sites/default/files/pdf/118887.pdf
- G. Trevisan, G. Bosi, L. Forlani and F. Buldrini, "Macroresti vegetali di Aghram Nadharif", Informatore botanico italiano 37 (1-B) (2005), pp. 908-909; summary: https://iris.unimore.it/handle/11380/595333
- L. Watkins, Spatial-functional analysis of the central area of the ancient settlement at Tayma (thesis, Paris 2020), https://theses.hal.science/tel-03330593

**Inscriptions and writers of the time**

- IAM II 448, an inscription from Volubilis, https://droitromain.univ-grenoble-alpes.fr/Constitutiones/Volubilitanorum_IAM.htm
- Periplus of the Erythraean Sea, https://sourcebooks.fordham.edu/ancient/periplus.asp
- Pliny, Natural History, https://topostext.org/work/148
- Ptolemy, Geography, https://topostext.org/work/209
- Tacitus, Annals 2 https://en.wikisource.org/wiki/The_Annals_(Tacitus)/Book_2 and 15 https://en.wikisource.org/wiki/The_Annals_(Tacitus)/Book_15

**Wikipedia**

[Battle of Rhandeia](https://en.wikipedia.org/wiki/Battle_of_Rhandeia), [Derbent](https://en.wikipedia.org/wiki/Derbent), [Nishapur](https://en.wikipedia.org/wiki/Nishapur), [Oium](https://en.wikipedia.org/wiki/Oium), [Plotinopolis](https://en.wikipedia.org/wiki/Plotinopolis), [Truso](https://en.wikipedia.org/wiki/Truso)
