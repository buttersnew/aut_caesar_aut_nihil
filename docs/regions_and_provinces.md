# Regions and provinces

Does every village belong to the right town, and every town to the right province? Checked for about AD 50-70, after the names and places of [map_proposals.md](map_proposals.md) were changed.

Checked and changed on 2026-12-25. **The first choice of all proposals is in the game now**, with the corrections to the scripts it needed, and so are twelve [new settlements](map_proposals.md#4-new-settlements) and more [ports](#7-ports). It works in new games only. The second choice is still open, and the [plan for the big provinces](#8-plan-for-the-big-provinces) is only a plan.

- [1. In short](#1-in-short)
- [2. What the two words mean in the game](#2-what-the-two-words-mean-in-the-game)
- [3. Regions](#3-regions)
- [4. Cirta and Iol Caesarea](#4-cirta-and-iol-caesarea)
- [5. Provinces](#5-provinces)
- [6. What the changes do in the game](#6-what-the-changes-do-in-the-game)
- [7. Ports](#7-ports)
- [8. Plan for the big provinces](#8-plan-for-the-big-provinces)
- [9. Open points](#9-open-points)
- [10. How it was checked](#10-how-it-was-checked)
- [11. Sources](#11-sources)

## 1. In short

- **Regions were mostly good.** 198 of 287 villages belonged to the nearest town or castle, and the usual distance was 14 units (1 unit is about 10 km). 30 villages got another center: 25 from the check, two around Cirta, and three because a new castle needed a village. 3 more could change.
- **Cirta and Iol Caesarea changed places.** The town is Iol Caesarea now, Cirta is a village of Ammaedara, see [section 4](#4-cirta-and-iol-caesarea).
- **Provinces were mostly good.** 15 of 160 towns and castles (with the towns of the minor peoples) stood in the wrong province and got another one. With their villages, 42 settlements have a new province. 1 more could change. Four labels were corrected.
- **The two belong together.** A village always takes the province of its center. So a wrong region also makes a wrong province. Emona, for example, was in Dalmatia.
- **Three scripts were adapted:** the Rhodogune quest, the Batavian revolt, and the landing places of ships. See [section 6](#6-what-the-changes-do-in-the-game).
- **Some provinces are very big:** Magna Germania has 20 settlements, Britannia and Dacia 19 each, but half of all provinces have 6 or fewer. [Section 8](#8-plan-for-the-big-provinces) has a plan.

| | Before | Now |
|---|---|---|
| Villages | 287 | 293 |
| Usual distance from a village to its center (median) | 13.9 units | 13.4 |
| Villages more than 25 units away | 42 | 29 |
| Villages more than 30 units away | 19 | 12 |
| Longest distance | 67 units | 76 (Ammonium) |
| Villages that belong to the nearest center | 198 | 216 |
| Centers without a village | Vindobona, Berenike | none |

The second choice hardly changes these numbers.

## 2. What the two words mean in the game

**A region** is a town or castle ("center") with the villages that are bound to it. It decides:

- who owns the village: a village always has the faction of its center, also after a siege;
- the province of the village.

It does **not** decide where the peasants trade. The market town is always the nearest town of the same owner.

**A province** is all centers with the same province number. It decides, among other things, the governor, the side in the Roman civil war, some mercenaries, spices, small bonuses, prices of property, landing places of ships, and the label of the people ("Gaulish", "Illyrian").

## 3. Regions

Red is the center before, blue the center now. A white point with a dashed blue line could still change.

**Map 1: all regions**

![Map of all regions](maps/regions.png)

**Map 2: the West**

![Regions in Britain, Gaul, Spain and Africa](maps/regions_west.png)

**Map 3: Germania, Danube and Balkans**

![Regions in Germania, on the Danube and in the Balkans](maps/regions_middle.png)

**Map 4: the East**

![Regions in the East and in Egypt](maps/regions_east.png)

### What was changed

All villages keep the owner they have at the start of the game. The distance is in map units, before and after.

**Hispania, Gaul and the Rhine**

| Village | Center before | Now | Distance | Why |
|---|---|---|---|---|
| Vendella (`village_23`) | Augusta | **Araceli** | 27 → 15 | Much nearer |
| Egitania (`village_140`) | Corduba | **Augusta Emerita** | 28 → 15 | Much nearer. The peoples on the Tagus belong to Lusitania (Pliny 4.116) |
| Carca (`village_147`) | Tarraco | **Carthago Nova** | 31 → 18 | Changes places with Palma |
| Palma (`village_229`) | Carthago Nova | **Tarraco** | 37 → 23 | Changes places with Carca |
| Cenabum (`village_54`) | Lugdunum | **Lutetia** | 34 → 12 | Much nearer, same province |
| Batiana (`village_39`) | Massilia | **Forum Iulii** | 14 → 19 | The new castle needs a village. Same province |
| Viviscus (`village_70`) | Lugdunum | **Vindonissa** | 18 → 15 | Both lie in the land of the Helvetii, whom Pliny (4.106) counts with the Rhine, not with Lugdunensis |
| Argentorate (`village_84`) | Vindonissa | **Mogontiacum** | 15 → 8 | Next to it on the Rhine |
| Treverorum (`village_61`) | Mogontiacum | **Colonia Agrippina** | 12 → 10 | So the Treveri still take part in the Batavian revolt, as in history (Tacitus, Histories 4.37). By the book they belong to Belgica (Pliny 4.106), so Durocortorum (15) would be right too |

**Free Germania and Dacia**

| Village | Center before | Now | Distance | Why |
|---|---|---|---|---|
| Talavium (`village_114`) | Truso | **Lupfurdum** | 33 → 13 | The two are simply mixed up: each lies next to the center of the other |
| Vidrium (`village_112`) | Lupfurdum | **Truso** | 31 → 14 | See Talavium |
| Carrodunum (`village_224`) | Kalissia | **Silingum** | 26 → 15 | Much nearer |
| Patridava (`village_231`) | Sarmizegetuza | **Porulissum** | 23 → 11 | Much nearer. The event of the Iazyges treats it as a village of Porulissum already: it gives both the Sarmatian culture. But only the villages of Porulissum change the owner, so Patridava stayed with the Dacians. Now it goes along |

**Danube and Balkans**

| Village | Center before | Now | Distance | Why |
|---|---|---|---|---|
| Emona (`village_8`) | Salona | **Siscia** | 33 → 21 | Much nearer. Both are in the province Dalmatia now, see [section 5](#5-provinces) |
| Savaria (`village_17`) | Siscia | **Carnuntum** | 13 → 12 | Makes room, see Poetovio. Both lay on the Amber Road (Tóth 1980, summary) |
| Poetovio (`village_195`) | Carnuntum | **Vindobona** | 16 → 14 | Vindobona had no village since Iuvavum moved to its real place |
| Hedum (`village_160`) | Doclea | **Salona** | 18 → 11 | The Roman road to it started at Salona (Bojanovski 1974, pp. 133, 183-184) |
| Scodra (`village_248`, was called Lissus) | Dyrrachium | **Doclea** | 18 → 12 | Nearer, and Dalmatia reached down to Lissus (Pliny 3.144-145). See the note below |
| Serdica (`village_156`) | Thessalonica | **Philippopolis** | 19 → 19 | Serdica came to the province Thracia, not to Macedonia (World History Encyclopedia: Roman sites in Bulgaria) |

**Scodra and Lissus have changed names.** Pliny (3.144-145) comes from the north, names Scodra first and then Lissus, where Macedonia begins. On the map Scodra stood south of Lissus. So `village_248` is called Scodra now and `village_159` Lissus. Lissus stays with Dyrrachium.

**Black Sea, Anatolia, Iran and Egypt**

| Village | Center before | Now | Distance | Why |
|---|---|---|---|---|
| Tanais (`village_25`) | Chersonesus | **Phanagoria** | 45 → 23 | The other side of the Sea of Azov |
| Amastris (`village_165`) | Nicomedia | **Heraclea Pontica** | 32 → 14 | The next town on the coast of Pontus (Pliny 6.4-5). The new castle needs a village |
| Sarakhs (`village_250`) | Nishapur | **Antiochia Margiana** | 27 → 36 | The new castle needs a village, and Sarakhs lies on the way from Nishapur to it |
| Gazaca (`village_93`) | Ecbatana | **Meyaneh** | 29 → 12 | The chief city of Atropatene (Pliny 6.42). Goes together with the [provinces](#5-provinces) |
| Ghazwin (`village_256`) | Meyaneh | **Ecbatana** | 15 → 12 | Changes places with Gazaca |
| Syrazur (`village_136`) | Ecbatana | **Arbela** | 30 → 19 | Much nearer |
| Birjand (`village_253`) | Rhagae | **Nishapur** | 67 → 45 | The longest way of the map. Tabae (41) is a little nearer, but Birjand and Nishapur both lie in Khorasan |
| Memphis (`village_207`) | Thebae | **Alexandria** | 45 → 19 | Much nearer |
| Syene (`village_206`) | Thebae | **Berenike** | 22 → 27 | Berenike had no village. The way on foot is longer than the line: about 46 units instead of 23 |

### Second choice, still open

| Village | Center now | Better | Distance | Why, and what speaks against it |
|---|---|---|---|---|
| Avaricum (`village_47`) | Lugdunum | **Lutetia** | 25 → 13 | Nearer. But then Lugdunum keeps only two villages. By the book Avaricum belongs to Aquitania (Pliny 4.109) |
| Seria Fama Iulia (`village_2`) | Augusta Emerita | **Gades** | 8 → 12 | A town of Baetica (Pliny 3.14), but Emerita is nearer |
| Cecilionicum (`village_6`) | Corduba | **Augusta Emerita** | 28 → 26 | Land of the Vettones in Lusitania (Pliny 4.116), but hardly nearer |

### Villages per town and castle

59 towns have 178 villages (on average 3.0), 97 castles have 115 (on average 1.2). Every center has at least one.

| | Villages | Number | Which |
|---|---|---|---|
| **Towns** | 5 | 3 | **Alexandria, Augusta Emerita, Tarraco** |
| | 4 | 10 | Ancyra, Augusta, Axum, Burdigala, Carthago, Dura Europos, Lutetia, Medewi, Tulifurdum, Uburzis |
| | 3 | 32 | |
| | 2 | 13 | |
| | 1 | 1 | Byzantium |
| **Castles** | 3 | 1 | **Ammaedara** |
| | 2 | 16 | Araceli, Arbela, Carthago Nova, Charax Spasinu, Colonia Agrippina, Cyrene, Durocortorum, Hormirzad, Melitene, Nuithonum, Petra, Phanagoria, Porulissum, Salona, Silingum, Virunum |
| | 1 | 80 | |

`python tools/culture_maps/draw_regions.py --sizes` prints this and the size of every province.

### What should stay

- **The province is right, although another town is nearer:** Vienna and Tolosa with Massilia (Pliny 3.36-37 for Narbonensis), Vorganium with Lutetia, Rhegium with Tarentum, Paretonium with Cyrene, Zusidava with Drobeta.
- **Another owner:** Tazagourt, Zabi and Charef lie 27 to 50 units from Larbas, but the Gaetuli have nothing nearer.
- **The center would lose its last village:** Shaporan, Toreta, Avionum, Calancorum and Boiodurum.
- **Rhodos** is the worst case that stays: 48 units from Salamis on Cyprus. Cnossus (24) would be better, but then Cyprus has no village. This needs a new village there first, for example Paphos. So it stays, by decision of the author. Miletus (19) is nearest, and nothing in the scripts speaks against it any more, see [section 6](#6-what-the-changes-do-in-the-game).
- **Panticapeum** lies 7 units from Phanagoria, but without Tanais Chersonesus would keep only one village.
- **Ammonium** is the farthest village of all: 76 units from Thebae. Alexandria (43) would be nearer, but it has five villages already. Its market town is Alexandria, so the peasants walk there.
- **Thaima** lies 11 units from Hegra, but the new castle Dumatha (25) needs a village.

## 4. Cirta and Iol Caesarea

The town of Cirta had moved to its real place, 23 units to the east. There it was close to Ammaedara, and its villages Portus Magnus (51 units) and Iol Caesarea (30) were far away. The province did not fit either: Mauretania ends at the river Ampsaga, and Cirta lies east of it, in Numidia (Pliny 5.21-22), which belongs to Africa.

So the town and the village changed places. The town is **Iol Caesarea** now, the residence of King Juba and a colony of Claudius (Pliny 5.20), the real main town of Mauretania.

| Id | Before | Now |
|---|---|---|
| `town_21` | Cirta (-168, -38) | **Iol Caesarea** (-197.4, -33.3), with Portus Magnus (23 units) and Saldae (23) |
| `village_106` | Iol Caesarea (-197.4, -33.3) | **Cirta** (-168, -38), village of Ammaedara (13) |
| `village_104` | Hippo Regius, village of Cirta (11) | village of Ammaedara (13) |

All six places stand in their right province now: Portus Magnus, Iol Caesarea and Saldae in Mauretania, Cirta, Hippo Regius and Ammaedara in Africa (Pliny 5.19-22).

What moved with them:

- **Legio III Augusta** has its headquarters in Ammaedara (`castle_43`) instead of the town, its real camp (Lex: Ammaedara). The text of the legion in the game says the same. The castle has barracks from the start, like most other headquarters. The town keeps its own barracks and its auxiliaries.
- **Fishing boats** belong to the town on the coast now, not to the village inland. The village of Cirta has an inland scene.
- **Goods of the villages** depend on the nearest town. Portus Magnus trades with Iol Caesarea instead of Corduba and gets silver and dates. Hippo Regius trades with Carthago instead of Cirta and becomes a large producer of grain, without silver.
- **The companion Ra Karak** (`npc31`), the grain quest and the trade routes use the id, so they belong to Iol Caesarea now.

The icon of the town stands 1.3 units from the sea. Roma stands 2.6 units away, Carthago 1.2.

## 5. Provinces

**Map 5: provinces before the changes**

![Provinces before the changes](maps/provinces_before.png)

**Map 6: provinces now**

![Provinces now](maps/provinces.png)

### What was changed

| Center | Province before | Now | Why |
|---|---|---|---|
| Mogontiacum (`castle_24`) | Germania Inferior | **Germania Superior** | Later the seat of its governor (Livius: Mogontiacum); in AD 70 the camp of the army on the Upper Rhine (Tacitus, Histories 4.59). See the Batavian revolt in [section 6](#6-what-the-changes-do-in-the-game) |
| Uburzis (`town_45`) | Germania Superior | **Magna Germania** | A town of the free Marcomanni east of the Rhine, like Tulifurdum of the same owner |
| Alabu (`danish_town_1`) | Hercynia | **Magna Germania** | Lies in Jutland. Hercynia is Bohemia |
| Lavatinae (`town_44`) | Caledonia | **Britannia** | A town of the Brigantes. Their other center, Eboracum, is in Britannia |
| Vindobona (`castle_4`) | Noricum | **Pannonia** | Under Claudius the land from Vindobona to Poetovio went from Noricum to Pannonia (LEIZA; Tóth 1980). Noricum had a procurator and no legion (Tacitus, Histories 1.11), but in the game a legion stands here |
| Singidunum (`castle_20`) | Pannonia | **Moesia Superior** | Moesia begins where the Save flows into the Danube (Pliny 3.148-149), and that is here. Its village Sirmium is in Pannonia by the book and comes along |
| Drobeta (`town_9`) | Moesia Superior | **Dacia** | North of the Danube, and owned by the Dacians |
| Netindava (`castle_7`) | Sarmatia | **Dacia** | Owned by the Dacians, next to Petrodava |
| Hara (`castle_54`) | Media Atropatene | **Armenia** | Owned by Armenia. The Araxes separates Atropatene from Armenia (Pliny 6.42) |
| Ecbatana (`town_39`) | Media Atropatene | **Media Magna** | The capital of Media (Pliny 6.43). Atropatene has Gazaca (6.42) |
| Meyaneh (`castle_80`) | Media Magna | **Media Atropatene** | Changes places with Ecbatana. Gazaca is its nearest neighbour |
| Siscia (`castle_39`) | Pannonia | **Dalmatia** | Emona belongs to it and was in Dalmatia before. The author decided so; Pliny (3.147) counts both colonies with Pannonia. Savaria and the legions stay in Pannonia |
| Turres (`castle_81`) | Mauretania | **Africa Proconsularis** | Far east of the Ampsaga, where Mauretania ends (Pliny 5.21-22) |
| Larbas (`town_53`) | Mauretania Tingitana | **Mauretania Caesariensis** | East of the Mulucha, the border between the two (Wikipedia: Mauretania Tingitana). Only its village Tazagourt lies in the west |
| Tocolisda (`baquates_town_1`) | Africa Proconsularis | **Mauretania Tingitana** | Lies in Morocco; Tocolosida was a camp near Volubilis (Wikipedia: Mauretania Tingitana) |

**Second choice, still open:** Candanum (`castle_19`) from Pannonia to **Dacia**. It lies beyond the Danube and is owned by the Dacians. But a comment in the module says "give it to pannonia", so this was done on purpose.

### Labels

| Label before | Now | Why |
|---|---|---|
| Cilica | **Cilicia** | Spelling |
| Narabonensis | **Narbonensis** | Spelling |
| Osreon | **Osrhoene** | Spelling; the faction is called Osrhoene already |
| Mauretania | **Mauretania Caesariensis** | There are two, and the other one has its full name |

### What should stay

Some provinces are not right by the book, but fit the game:

- **Later provinces:** Germania Superior and Inferior were districts of the army at this time and became provinces only under Domitian (Livius: Mogontiacum). Moesia was divided in AD 86, Arabia Petraea was founded in AD 106 (Wikipedia: Moesia, Arabia Petraea). The names help the player, and in the game Arabia belongs to the free Nabataeans.
- **Asia** has Nicomedia and Prusa, which belong to Bithynia (Pliny 5.148). But without Nicomedia the province Asia would have no town.
- **Cyprus et Creta** were two separate islands of two provinces. One label for both is a good compromise.
- **Osrhoene** has Dura Europos, on purpose. The town is Parthian, but the province is small without it.
- **Caledonia** has the Irish town Dun Ailinne. There is no better province.
- **Garamantia** has Augila. The oasis belonged to the Nasamones, and nobody knows where the border of Cyrenaica was there.
- **Single villages:** Condivincum, Avaricum, Augustonemetum, Tushpa and Sirmium lie in another province than their center. A village cannot have its own province in the game.

## 6. What the changes do in the game

**Scripts that were adapted**

- **Batavian revolt.** The rebels take every settlement in Germania Inferior. Mogontiacum is no longer there, but in history they did take it for a short time in AD 70 (Tacitus, Histories 4.59; Livius: Mogontiacum). So the script now names Mogontiacum and its villages too. The rebels get Colonia Agrippina, Mogontiacum, Mederiacum, Treverorum and, new, Argentorate. The message at the start says so.
- **A mistake in the same script** was corrected: it should give the rebel settlements the Germanic culture, but it named Porulissum in Dacia (`p_castle_67`) instead. So Porulissum became Germanic, and the rebel towns did not.
- **Rhodogune quest.** The elders of Media Magna answer too now, and the hint names both provinces. Otherwise only Gazaca and Tushpa would be left, 29 and 47 units from Ecbatana.
- **Ships to Mauretania and Numidia** land at the nearest place of that coast: the jetty of Tingis, Portus Magnus, Saldae, Hippo Regius or Carthago. Before, almost all of them went to Carthago, up to 149 units away. See [section 7](#7-ports).
- **Door to the Domus Augusti.** The delegation of the Iazyges comes only when the empire holds a center in Pannonia. The menu asked for that, but did not use the answer.

**What else is different**

- **Civil war of the Romans.** The sides go by province. Singidunum and Siscia change from the side of Otho (Pannonia) to that of Vitellius (Moesia Superior, Dalmatia). Which province is on which side was chosen on purpose.
- **Senate and governors.** In the game Baetica, Asia, Macedonia, Epirus and Africa belong to the senate. Egitania, Amastris, Serdica and Scodra leave it, Cirta and Hippo Regius enter it. A governor or usurper of a province gets the new set of towns.
- **Wars of Rome.** An empire claims every town in a province where it holds another one, and its armies prefer targets in provinces that have a governor of its own. So Rome loses its claim to Drobeta and Uburzis and wins one to Lavatinae.
- **Mercenaries.** Ecbatana and Meyaneh change theirs: cataphracts are in Meyaneh, Indians in Ecbatana.
- **Spices** grow in both Mauretanias, but not in Africa. So Turres and its region lose them, Tocolisda gets them.
- **Iazyges.** Their event asks whether Rome holds a center in Pannonia. This stays true with Vindobona and Carnuntum.
- **Culture.** Nothing changed. Every settlement has its own line for it, so Scodra and Serdica are still Greek villages of Roman towns, and Syrazur is a Parthian village of Syrian Arbela.

**For later changes**

- **A region** is one line, `script_give_village_to_center` in `module_scripts_hardcoded.py`. **A province** is one line, `slot_center_province` in `initialize_government_types` in `module_scripts.py`. A new game is needed for both.
- **A province line for a village has no effect.** The villages 265 to 289 have one, but `game_start` overwrites it with the province of the center a little later. Here both are the same, so nothing is wrong today.
- **Rhodos could belong to Miletus now.** Before, all armies for the province Asia landed at the jetty near Miletus and would never have reached the island. Now the rule for its own harbour comes first.

## 7. Ports

22 more places are ports now, 58 in all. At a port you can buy ships and set sail, and armies land there.

| Coast | New ports |
|---|---|
| Hispania and Gaul | Emporiae, Palma, Narbo Martius, **Forum Iulii** (castle) |
| Italy and the islands | Aleria, Ravenna, Brundisium, Rhegium, Lilybaeum |
| Greece and Anatolia | Patrae, Ephesus, Rhodos, Attalia, **Heraclea Pontica** (castle) |
| Syria and Egypt | Sidon, Gaza, Paretonium |
| Africa | Berenice, Sabratha, Hippo Regius, Saldae, Portus Magnus |

**How they were chosen:** a harbour of the time, on the coast of the game map, and not too close to another port.

**What had to change in the scripts** (all in `module_scripts.py`):

- **`add_ports_jetty_and_ferry_system`** makes a place a port and gives it a point in open water where the ships appear. The points were measured on `map.txt`.
- **`get_closest_port`** decides where an army lands. A village harbour serves only what is up to 11 units away (Rhodos 7). Without this limit Ravenna would have got the armies for Germania and Gaza those for Arabia. Everything else lands where it did before, except the coast from Tingis to Carthago, see [section 6](#6-what-the-changes-do-in-the-game).
- **Armies for Ravenna** that come from the west still land in Rome. The way around Italy is long.
- **The list of ports** had room for 50 and has room for 80 now (`p_port_centers_end` in `module_constants.py`).

**Not chosen**

| Place | Why |
|---|---|
| Iol Caesarea | The royal harbour of Mauretania, but a town. It would need the harbour icon and a landing rule. Portus Magnus and Saldae serve its coast |
| Gades | On the Atlantic, and a castle |
| Corinthus, Utica, Hadrumetum, Kidonia, Olynthus, Iader, Ancona, Velia, Thapsus, Pelusium | Too close to another port, or small |

Village harbours keep the normal village icon. Icons with a harbour exist only for Arab and South Arabian villages.

## 8. Plan for the big provinces

**Nothing of this is in the game yet.** The names in this section are working names.

### The problem

| Province | Settlements | Towns, castles | Owners at the start |
|---|---|---|---|
| Magna Germania | **20** | 6, and Alabu | Markommanoz, Fris |
| Britannia | **19** | 7 | Brigantes, Dumnones, Corieltauvi, Rome |
| Dacia | **19** | 6 | Getai |
| Tarraconensis | 17 | 4 | Rome |
| Africa Proconsularis | 15 | 4 | Rome, Gaetuli |
| Aegyptus | 14 | 4 | Rome |
| Armenia | 14 | 5 | Hayastan |
| Suebia | 14 | 5 | Rygir, Leugoz |
| Arabia Felix | 13 | 4, and Qarnaw | Himyar, Hadramawt |

The median of all 61 provinces is 6. What a big province does in the game:

- **One governor gets everything.** When an empire conquers a town, it goes to the governor of the province. After the conquest of Britain one lord holds seven towns and castles.
- **One foothold is a claim to the whole.** An empire claims every town and castle of a province where it holds one, and the province of its governor counts double as a target. So Rome claims all of Britain from the first day, because it holds Londinium.
- **Recruits are shared.** The cohorts you raise in a town are filled from all own settlements of its province, so a big province has many more recruits.

For free peoples a province is mostly a label. So the size matters most where Rome is or goes: first Britain, then Dacia and Germania.

### Three ways

| | What | For | Against |
|---|---|---|---|
| A | **Divide the big ones** (recommended) | Solves all three points, and conquest goes step by step as in history | Every new province needs entries in about 10 scripts |
| B | Move some centers to a neighbour | One line for each center | Most were moved out of there before, because it was wrong. Uburzis to Germania Superior: Rome would claim it. Lavatinae and Eboracum to Caledonia: 12 there, 13 left in Britannia |
| C | Leave the provinces, change the rules, for example two governors in one province | No new names | The scripts for the senate, governors and claims all expect one governor for each province. Much more work and risk |

### The plan: divide in steps

**Map 7: all steps**

![Plan for the provinces](maps/provinces_plan.png)

**Step 1: Britannia** (19 → 8, 6 and 5). The most useful step, because Rome is already there.

| Province | Centers | Settlements | Why |
|---|---|---|---|
| Britannia | Londinium, Camulodunum, Durnovaria | 8 | The south and east, the part that Rome took first |
| **Brigantia** | Lavatinae, Eboracum | 6 | Exactly the land of the kingdom of the Brigantes, who were allies of Rome under Queen Cartimandua (Tacitus, Annals 12.40) |
| **Ordovicia** | Deva, Venonis | 5 | The west. The Ordovices and Silures fought Rome in the 50s (Annals 12.31-33). The form of the name is made like Suebia and is not attested |

**Step 2: Dacia** (19 → 8, 7 and 4)

| Province | Centers | Settlements | Why |
|---|---|---|---|
| Dacia | Sarmizegetuza, Drobeta | 8 | The heart of the kingdom |
| **Dacia Porolissensis** | Porulissum, Dacidava | 7 | The later Roman province of the north, named after Porolissum. It is of about AD 120-124, so too late, like Moesia Superior |
| **Getia** | Petrodava, Netindava | 4 | The east, beyond the Carpathians. Rome never held it. The form of the name is not attested |

**Step 3: Germania** (Magna Germania 20 → 8, 7 and 5, Suebia 14 → 8 and 6)

| Province | Centers | Settlements | Why |
|---|---|---|---|
| **Ingaevonia** | Flevum, Treva, Nuithonum, Alabu | 8 | The coast. Pliny (4.99-100) calls the peoples of the coast, with the Chauci, Cimbri and Teutoni, Ingaevones. "Frisia" would be easier for players |
| Magna Germania | Tulifurdum, Tulisurquium | 7 | The inland |
| **Agri Decumates** | Uburzis | 5 | The land between Rhine and Danube (Tacitus, Germania 29). Its villages Lupoduman and Solicinium really lay there |
| Suebia | Lupfurdum, Budorgis, Truso | 8 | All of the Rygir |
| **Lugia** | Kalissia, Silingum | 6 | All of the Leugoz. The Lugii were the largest group of peoples there (Germania 43) |

**Step 4, only if you like it**

| Province | Centers | Settlements | Why |
|---|---|---|---|
| **Numidia** | Ammaedara, Turres | 6, Africa keeps 9 | Since Caligula the legion of Africa was not under the proconsul, but under a legate of its own (Tacitus, Histories 4.48). It stands in Ammaedara. Needs a governor |
| **Asturia et Callaecia** | Augusta | 5, Tarraconensis keeps 12 | The north-west. It had a procurator of its own, probably since the Flavians. Needs a governor |
| **Sophene** | Tigranocerta, Arsamosata | 6, Armenia keeps 8 | In AD 54 Nero gave Sophene its own king, Sohaemus (Tacitus, Annals 13.7) |
| **Hadramautum** | Sabwat | 4, Arabia Felix keeps 9 | Exactly the kingdom of Hadramawt |

**Aegyptus** (14) should stay whole. One prefect ruled all of it.

| | Now | After steps 1 to 3 | After step 4 |
|---|---|---|---|
| Provinces | 61 | 68 | 72 |
| Largest province | 20 | 17 (Tarraconensis) | 14 (Aegyptus) |
| Provinces with more than 12 settlements | 9 | 5 | 1 |

### What one new province needs

1. A number at the end of the list in `module_constants.py` and a label at the end of the list in `module_strings.py`. There is room for 99 provinces.
2. One line for each town and castle in `initialize_government_types`. The villages follow by themselves.
3. Its number next to that of the old province in the scripts with lists of provinces: `print_province_abbreviation_to_s32`, `get_region_modifier`, `get_province_relation_modifier`, `cf_can_hire_cohort`, `start_year_of_four`, `activate_main_story_civil_war` and `get_party_subculture_string_id`, and for some also `get_closest_port` (Britain), `init_desert_cities` (Alabu) and `cf_can_have_earthquake`. If one is forgotten, nothing breaks loudly: the province just has no mercenaries, or no side in the civil war, or ships land in the wrong place.
4. A label for the people, as "Dacian" has one now.
5. A governor, if Rome holds a center there at the start: only Numidia and Asturia et Callaecia. Free lords exist, for example Q. Petillius Cerialis and P. Petronius Turpilianus. In history both governed Britain.

Lists on the screen, the page with all provinces, the senate and the census read the numbers by themselves. A new game is needed.

**What changes for the player:** Rome claims two towns and castles in Britain at the start instead of six. It must win a foothold in Brigantia before it claims that. Conquered land is shared among more governors, and a town has the recruits of fewer villages.

**Questions for the author**

- Which steps? Step 1 alone already solves the most visible case.
- The names: Ordovicia, Getia and Ingaevonia, or easier ones?

## 9. Open points

- **Test in the game**, in a new game: the twelve new settlements and their icons, a trip by ship to some of the new ports and back, an army that sails to Mauretania, the icon of Iol Caesarea on the coast, the scene of Cirta, the Batavian revolt, the elders in the Rhodogune quest, and the door to the Domus Augusti.
- **Second choice:** 3 villages ([section 3](#second-choice-still-open)) and Candanum ([section 5](#what-was-changed-1)).
- **The big provinces:** the plan in [section 8](#8-plan-for-the-big-provinces) needs a decision.
- **Tazagourt** lies in the far west of Morocco, 50 units from its town Larbas. So Mauretania Caesariensis has a second part there. A town of the Gaetuli in the west would solve it. Ships to it land at Tingis now.
- **Pontus** has two parts as well: the coast from Heraclea to Sinope is Roman, Colchis belongs to the Kolcha.
- **Iol Caesarea is no port** in the game, although it was one, see [section 7](#7-ports).

## 10. How it was checked

- `tools/culture_maps/draw_regions.py` reads the regions, owners and provinces from the module and draws the seven maps. The end of `tools/culture_maps/data.py` holds what was changed (`REGIONS`, `NEW_PROVINCES`), what is still open (`OPEN_REGIONS`, `OPEN_PROVINCES`) and the plan (`PLANNED_PROVINCES`).
- It stops if this list does not fit the module, if an open change would give a village a center of another owner, or if a center would lose its last village.
- `--far` prints every village that is far away or nearer to another center, `--list` prints all regions, `--sizes` counts the villages of each center and the settlements of each province.
- Distances are straight lines. The areas on the maps are measured as travel over the terrain, so their borders are approximate.
- `python tests/check.py` reports no new error. **It was not tested in the game.** The landing places were read from the script and measured, not sailed.

## 11. Sources

The rules are those of [cultures_and_languages.md](cultures_and_languages.md#12-sources): modern research first, ancient writers only from the time.

- I. Bojanovski, Dolabelin sistem cesta u rimskoj provinciji Dalmaciji (Sarajevo 1974), https://bastina.anubih.ba/items/dd9c3acf-87ac-4d8c-9372-1bc17fc23f58
- LEIZA (Leibniz Centre for Archaeology, Mainz), "Pannonia: Development of the Roman Provincial Structure", https://www1.leiza.de/transformation/noricum/nw_struktur/pannonia_nordwest_struktur_eng.htm
- Lex, the Danish national encyclopedia, "Ammaedara", https://lex.dk/Ammaedara
- "Priests, conuentus and provincial organization in Hispania Citerior", in: La vie publique des cités dans l'Occident romain (Rennes), chapter 18, https://books.openedition.org/pur/47880 (only the summary of a search was read, for Asturia et Callaecia)
- J. Lendering, "Mogontiacum (Mainz)", Livius, https://www.livius.org/articles/place/mogontiacum-mainz
- E. Tóth, "Die Entstehung der gemeinsamen Grenzen zwischen Pannonien und Noricum", Arheološki vestnik 31 (1980), pp. 80 ff., https://ojs.zrc-sazu.si/av/article/download/9348/8439/25435. He dates the new border to Claudius, others earlier
- World History Encyclopedia, "Top 10 Roman Sites in Bulgaria", https://www.worldhistory.org/article/3005/top-10-roman-sites-in-bulgaria/ (only the summary of a search was read)
- Pliny, Natural History, https://topostext.org/work/148
- Tacitus, Annals 12 and 13 https://en.wikisource.org/wiki/The_Annals_(Tacitus)/Book_12, https://en.wikisource.org/wiki/The_Annals_(Tacitus)/Book_13; Germania https://www.gutenberg.org/ebooks/7524
- Tacitus, Histories 1 https://en.wikisource.org/wiki/The_Histories_(Tacitus)/Book_1 and 4 https://en.wikisource.org/wiki/The_Histories_(Tacitus)/Book_4
- Wikipedia: [Arabia Petraea](https://en.wikipedia.org/wiki/Arabia_Petraea), [Mauretania Tingitana](https://en.wikipedia.org/wiki/Mauretania_Tingitana), [Moesia](https://en.wikipedia.org/wiki/Moesia), [Roman Dacia](https://en.wikipedia.org/wiki/Roman_Dacia)
