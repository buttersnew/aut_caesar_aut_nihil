# Regions and provinces

Does every village belong to the right town, and every town to the right province? Checked for about AD 50-70, after the names and places of [map_proposals.md](map_proposals.md) were changed.

Checked 2026-12-25. **These are proposals. No region and no province was changed yet**, apart from the four villages that moved with their new place ([map_proposals.md, section 6](map_proposals.md#6-what-it-cost-and-what-is-left)).

- [1. In short](#1-in-short)
- [2. What the two words mean in the game](#2-what-the-two-words-mean-in-the-game)
- [3. Regions](#3-regions)
- [4. The region of Cirta](#4-the-region-of-cirta)
- [5. Provinces](#5-provinces)
- [6. What the changes would touch](#6-what-the-changes-would-touch)
- [7. How it was checked](#7-how-it-was-checked)
- [8. Sources](#8-sources)

## 1. In short

- **Regions: mostly good, some need a change.** 198 of 287 villages belong to the nearest town or castle, and the usual distance is 14 units (1 unit is about 10 km). 25 villages should get another center, 4 more could.
- **Cirta needs a decision.** Since the town stands at its real place, its region is stretched along the whole coast of Algeria. The way out is one more change of names, see [section 4](#4-the-region-of-cirta).
- **Provinces: mostly good, some need a change.** 15 of 160 towns and castles (with the towns of the minor peoples) stand in the wrong province, 1 more could change. Four labels need a correction.
- **The two belong together.** A village always takes the province of its center. So a wrong region also makes a wrong province, for example Emona in Dalmatia.
- **Three things need care with the new provinces:** the hint of the Rhodogune quest, the strength of the Batavian revolt, and ships to Tocolisda. See [section 6](#6-what-the-changes-would-touch).

| | Today | First choice | With second choice |
|---|---|---|---|
| Usual distance from a village to its center (median) | 13.9 units | 13.4 | 13.4 |
| Villages more than 25 units away | 42 | 28 | 28 |
| Villages more than 30 units away | 19 | 10 | 10 |
| Longest distance | 67 units | 51 | 51 |
| Villages that belong to the nearest center | 198 | 218 | 218 |
| Centers without a village | Vindobona, Berenike | Berenike | none |

## 2. What the two words mean in the game

**A region** is a town or castle ("center") with the villages that are bound to it. It decides:

- who owns the village: a village always has the faction of its center, also after a siege;
- the province of the village.

It does **not** decide where the peasants trade. The market town is always the nearest town of the same owner.

**A province** is all centers with the same province number. It decides, among other things, the governor, the side in the Roman civil war, some mercenaries, spices, small bonuses, prices of property, landing places of ships, and the label of the people ("Gaulish", "Illyrian").

## 3. Regions

Red is the center of today, blue the better one.

**Map 1: all regions**

![Map of all regions](maps/regions.png)

**Map 2: the West**

![Regions in Britain, Gaul, Spain and Africa](maps/regions_west.png)

**Map 3: Germania, Danube and Balkans**

![Regions in Germania, on the Danube and in the Balkans](maps/regions_middle.png)

**Map 4: the East**

![Regions in the East and in Egypt](maps/regions_east.png)

### First choice

All of these keep the owner they have at the start of the game. The distance is in map units, before and after.

**Hispania, Gaul and the Rhine**

| Village | Center today | Better | Distance | Why |
|---|---|---|---|---|
| Vendella (`village_23`) | Augusta | **Araceli** | 27 → 15 | Much nearer |
| Egitania (`village_140`) | Corduba | **Augusta Emerita** | 28 → 15 | Much nearer. The peoples on the Tagus belong to Lusitania (Pliny 4.116) |
| Carca (`village_147`) | Tarraco | **Carthago Nova** | 31 → 18 | Changes places with Palma |
| Palma (`village_229`) | Carthago Nova | **Tarraco** | 37 → 23 | Changes places with Carca |
| Cenabum (`village_54`) | Lugdunum | **Lutetia** | 34 → 12 | Much nearer, same province |
| Viviscus (`village_70`) | Lugdunum | **Vindonissa** | 18 → 15 | Both lie in the land of the Helvetii, whom Pliny (4.106) counts with the Rhine, not with Lugdunensis |
| Argentorate (`village_84`) | Vindonissa | **Mogontiacum** | 15 → 8 | Next to it on the Rhine |
| Treverorum (`village_61`) | Mogontiacum | **Colonia Agrippina** | 12 → 10 | Then the Treveri still take part in the Batavian revolt, as in history (Tacitus, Histories 4.37). By the book they belong to Belgica (Pliny 4.106), so Durocortorum (15) would be right too |

**Free Germania and Dacia**

| Village | Center today | Better | Distance | Why |
|---|---|---|---|---|
| Talavium (`village_114`) | Truso | **Lupfurdum** | 33 → 13 | The two are simply mixed up: each lies next to the center of the other |
| Vidrium (`village_112`) | Lupfurdum | **Truso** | 31 → 14 | See Talavium |
| Carrodunum (`village_224`) | Kalissia | **Silingum** | 26 → 15 | Much nearer |
| Patridava (`village_231`) | Sarmizegetuza | **Porulissum** | 23 → 11 | Much nearer. The event of the Iazyges treats it as a village of Porulissum already: it gives both the Sarmatian culture. But only the villages of Porulissum change the owner, so today Patridava stays with the Dacians |

**Danube and Balkans**

| Village | Center today | Better | Distance | Why |
|---|---|---|---|---|
| Emona (`village_8`) | Salona | **Siscia** | 33 → 21 | Emona and Siscia are the two colonies of Pannonia in Pliny (3.147). Today Emona is in Dalmatia |
| Savaria (`village_17`) | Siscia | **Carnuntum** | 13 → 12 | Makes room, see Poetovio. Both lay on the Amber Road (Tóth 1980, summary) |
| Poetovio (`village_195`) | Carnuntum | **Vindobona** | 16 → 14 | Vindobona has no village since Iuvavum moved to its real place |
| Hedum (`village_160`) | Doclea | **Salona** | 18 → 11 | The Roman road to it started at Salona (Bojanovski 1974, pp. 133, 183-184) |
| Lissus (`village_248`) | Dyrrachium | **Doclea** | 18 → 12 | Nearer, and Dalmatia reached down to Lissus (Pliny 3.144-145). See the note on Scodra |
| Serdica (`village_156`) | Thessalonica | **Philippopolis** | 19 → 19 | Serdica came to the province Thracia, not to Macedonia (World History Encyclopedia: Roman sites in Bulgaria) |

**Scodra and Lissus have changed places.** Pliny (3.144-145) comes from the north, names Scodra first and then Lissus, where Macedonia begins. On the map Scodra stands south of Lissus. So `village_248` should be called Scodra and `village_159` Lissus. This was missed in [map_proposals.md](map_proposals.md).

**Black Sea, Anatolia, Iran and Egypt**

| Village | Center today | Better | Distance | Why |
|---|---|---|---|---|
| Tanais (`village_25`) | Chersonesus | **Phanagoria** | 45 → 23 | The other side of the Sea of Azov |
| Amastris (`village_165`) | Nicomedia | **Sinope** | 32 → 23 | On the coast of Pontus (Pliny 6.5) |
| Gazaca (`village_93`) | Ecbatana | **Meyaneh** | 29 → 12 | The chief city of Atropatene (Pliny 6.42). Goes together with the [provinces](#5-provinces) |
| Ghazwin (`village_256`) | Meyaneh | **Ecbatana** | 15 → 12 | Changes places with Gazaca |
| Syrazur (`village_136`) | Ecbatana | **Arbela** | 30 → 19 | Much nearer |
| Birjand (`village_253`) | Rhagae | **Nishapur** | 67 → 45 | The longest way of the map. Tabae (41) is a little nearer, but Birjand and Nishapur both lie in Khorasan |
| Memphis (`village_207`) | Thebae | **Alexandria** | 45 → 19 | Much nearer |

### Second choice

| Village | Center today | Better | Distance | Why, and what speaks against it |
|---|---|---|---|---|
| Avaricum (`village_47`) | Lugdunum | **Lutetia** | 25 → 13 | Nearer. But then Lugdunum keeps only two villages. By the book Avaricum belongs to Aquitania (Pliny 4.109) |
| Seria Fama Iulia (`village_2`) | Augusta Emerita | **Gades** | 8 → 12 | A town of Baetica (Pliny 3.14), but Emerita is nearer |
| Cecilionicum (`village_6`) | Corduba | **Augusta Emerita** | 28 → 26 | Land of the Vettones in Lusitania (Pliny 4.116), but hardly nearer |
| Syene (`village_206`) | Thebae | **Berenike** | 22 → 27 | Berenike has no village at all, but the way gets longer |

### What should stay

- **The province is right, although another town is nearer:** Vienna and Tolosa with Massilia (Pliny 3.36-37 for Narbonensis), Vorganium with Lutetia, Rhegium with Tarentum, Paretonium with Cyrene, Zusidava with Drobeta (once Drobeta is in Dacia).
- **Another owner:** Tazagourt, Zabi and Charef lie 27 to 50 units from Larbas, but the Gaetuli have nothing nearer.
- **The center would lose its last village:** Shaporan, Toreta, Avionum, Calancorum and Boiodurum.
- **Rhodos** is the worst case that stays: 48 units from Salamis on Cyprus. Cnossus (24) would be better, but then Cyprus has no village. This needs a new village there first, for example Paphos. It should **not** go to Miletus, although that is nearest, see [section 6](#6-what-the-changes-would-touch).
- **Panticapeum** lies 7 units from Phanagoria, but with Tanais gone Chersonesus would keep only one village.

## 4. The region of Cirta

The town of Cirta moved to its real place, 23 units to the east. Now it is close to Ammaedara, and Portus Magnus (51 units) and Iol Caesarea (30) are far away. The province does not fit either: Mauretania ends at the river Ampsaga, and Cirta lies east of it, in Numidia (Pliny 5.21-22), which belongs to Africa.

**Proposal:** the town and the village change places. The town becomes **Iol Caesarea**, the residence of King Juba and a colony of Claudius (Pliny 5.20), the real main town of Mauretania.

| Id | Today | Proposal |
|---|---|---|
| `town_21` | Cirta (-168, -38) | **Iol Caesarea** (-197.4, -33.3), with Portus Magnus (23) and Saldae (23) |
| `village_106` | Iol Caesarea (-197.4, -33.3) | **Cirta** (-168, -38), village of Ammaedara (13) |
| `village_104` | Hippo Regius, village of Cirta (11) | village of Ammaedara (13) |

- The longest way falls from 51 to 23 units, and all six places stand in their right province: Portus Magnus, Iol Caesarea and Saldae in Mauretania, Cirta, Hippo Regius and Ammaedara in Africa (Pliny 5.19-22).
- `town_21` is the home of the Legio III Augusta (`slot_legion_home_begin` + 2). It should go to `castle_43` Ammaedara, its real camp (Lex: Ammaedara).
- `town_21` is also the home of a companion (`npc31`), sells grain in the grain quest and has trade routes. All of this uses the id and works with the new name too.

**Or** Cirta goes back to its old place, (-190.2, -45.9). Then its four villages are 14 to 34 units away, but the town stands 28 units off, and in the wrong province.

## 5. Provinces

**Map 5: provinces today**

![Provinces of today](maps/provinces.png)

**Map 6: provinces with the proposed changes** (without section 4)

![Provinces with the proposed changes](maps/provinces_proposed.png)

### First choice

| Center | Province today | Better | Why |
|---|---|---|---|
| Mogontiacum (`castle_24`) | Germania Inferior | **Germania Superior** | Later the seat of its governor (Livius: Mogontiacum); in AD 70 the camp of the army on the Upper Rhine (Tacitus, Histories 4.59). Touches the Batavian revolt |
| Uburzis (`town_45`) | Germania Superior | **Magna Germania** | A town of the free Marcomanni east of the Rhine, like Tulifurdum of the same owner |
| Alabu (`danish_town_1`) | Hercynia | **Magna Germania** | Lies in Jutland. Hercynia is Bohemia |
| Lavatinae (`town_44`) | Caledonia | **Britannia** | A town of the Brigantes. Their other center, Eboracum, is in Britannia |
| Vindobona (`castle_4`) | Noricum | **Pannonia** | Under Claudius the land from Vindobona to Poetovio went from Noricum to Pannonia (LEIZA; Tóth 1980). Noricum had a procurator and no legion (Tacitus, Histories 1.11), but in the game a legion stands here |
| Singidunum (`castle_20`) | Pannonia | **Moesia Superior** | Moesia begins where the Save flows into the Danube (Pliny 3.148-149), and that is here. Its village Sirmium is in Pannonia by the book and comes along |
| Drobeta (`town_9`) | Moesia Superior | **Dacia** | North of the Danube, and owned by the Dacians |
| Netindava (`castle_7`) | Sarmatia | **Dacia** | Owned by the Dacians, next to Petrodava |
| Hara (`castle_54`) | Media Atropatene | **Armenia** | Owned by Armenia. The Araxes separates Atropatene from Armenia (Pliny 6.42) |
| Ecbatana (`town_39`) | Media Atropatene | **Media Magna** | The capital of Media (Pliny 6.43). Atropatene has Gazaca (6.42). Touches the Rhodogune quest |
| Meyaneh (`castle_80`) | Media Magna | **Media Atropatene** | Changes places with Ecbatana. Gazaca is its nearest neighbour |
| Dura Europos (`town_40`) | Osrhoene | **Mesopotamia** | Osrhoene is the small kingdom around Edessa, which exists in the game. Dura is Parthian |
| Turres (`castle_81`) | Mauretania | **Africa Proconsularis** | Far east of the Ampsaga, where Mauretania ends (Pliny 5.21-22) |
| Larbas (`town_53`) | Mauretania Tingitana | **Mauretania (Caesariensis)** | East of the Mulucha, the border between the two (Wikipedia: Mauretania Tingitana). Only its village Tazagourt lies in the west |
| Tocolisda (`baquates_town_1`) | Africa Proconsularis | **Mauretania Tingitana** | Lies in Morocco; Tocolosida was a camp near Volubilis (Wikipedia: Mauretania Tingitana). Touches the ships |

**Second choice:** Candanum (`castle_19`) from Pannonia to **Dacia**. It lies beyond the Danube and is owned by the Dacians. But a comment in the module says "give it to pannonia", so this was done on purpose.

### Labels

| Label in the game | Better | Why |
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
- **Caledonia** has the Irish town Dun Ailinne. There is no better province.
- **Garamantia** has Augila. The oasis belonged to the Nasamones, and nobody knows where the border of Cyrenaica was there.
- **Single villages:** Condivincum, Avaricum, Augustonemetum, Tushpa and Sirmium lie in another province than their center. A village cannot have its own province in the game.

## 6. What the changes would touch

- **A region** is one line, `script_give_village_to_center` in `module_scripts_hardcoded.py`. **A province** is one line, `slot_center_province` in `initialize_government_types` in `module_scripts.py`. A new game is needed for both.
- **A province line for a village has no effect.** The villages 265 to 289 have one, but `game_start` overwrites it with the province of the center a little later. Here both are the same, so nothing is wrong today.
- **Rhodogune quest.** The player shall ask the elders "in the province of Media Atropatene (villages near Ecbatana)". After the change only Gazaca and Tushpa would answer, 29 and 47 units from Ecbatana. So either the hint names Gazaca, or the elders of Media Magna may answer too (`module_dialogs.py`, talk of the village elder and of Pamphile).
- **Batavian revolt.** The rebels take every settlement in Germania Inferior. If Mogontiacum leaves the province, they start with one castle (Colonia Agrippina) and two villages, instead of two castles and two villages. In history they did take Mogontiacum for a short time in AD 70 (Tacitus, Histories 4.59; Livius: Mogontiacum). So the script of the revolt can also name `castle_24` directly. Treverorum only stays with the rebels if it goes to Colonia Agrippina, as proposed.
- **Ships** choose the landing place by the province (`get_closest_port` in `module_scripts.py`). For 48 of the 49 settlements that would get another province, the landing place stays the same. Two places need care:
  - **Tocolisda:** ships land 29 units away, at the jetty of Tingis. Everything in the two Mauretanias is sent to Carthago, 133 units away, except the surroundings of Tingis and Rusaddir. So Tocolisda needs an exception like theirs. Tazagourt has this problem today already.
  - **Rhodos** must not get the province Asia. All targets in Asia are sent to the jetty near Miletus before the special rule for Rhodos is reached, so armies would never arrive on the island.
- **Iazyges.** Their event asks whether Rome holds a center in Pannonia. This stays true with Vindobona, Carnuntum and Siscia.
- **Senate and governors.** In the game Baetica, Asia, Macedonia, Epirus and Africa belong to the senate. So Egitania, Cecilionicum, Amastris, Serdica and Lissus leave a province of the senate, and Seria Fama Iulia enters one. Ecbatana, Drobeta, Turres and the others outside the empire only matter when Rome conquers them. Then they go to the governor of the new province.

**A mistake found on the way** (not changed): the Batavian revolt should give the rebel settlements the Germanic culture. But the line names `p_castle_67`, which is Porulissum in Dacia, instead of the settlement. So Porulissum becomes Germanic, and Colonia Agrippina and the others stay as they are (`module_scripts.py`, the loop over `p_germ_inf`).

## 7. How it was checked

- `tools/culture_maps/draw_regions.py` reads the regions, owners and provinces from the module, checks the proposals and draws the six maps. The proposals stand in `REGIONS` and `NEW_PROVINCES` in `tools/culture_maps/data.py`.
- It stops if a proposed center has another owner than the village, or if a center would lose its last village.
- `--far` prints every village that is far away or nearer to another center, `--list` prints all regions.
- Distances are straight lines. The areas on the maps are measured as travel over the terrain, so their borders are approximate.
- **Not tested in the game:** none of the proposals was built in. The landing places were read from the script and measured, not sailed.

## 8. Sources

The rules are those of [cultures_and_languages.md](cultures_and_languages.md#12-sources): modern research first, ancient writers only from the time.

- I. Bojanovski, Dolabelin sistem cesta u rimskoj provinciji Dalmaciji (Sarajevo 1974), https://bastina.anubih.ba/items/dd9c3acf-87ac-4d8c-9372-1bc17fc23f58
- LEIZA (Leibniz Centre for Archaeology, Mainz), "Pannonia: Development of the Roman Provincial Structure", https://www1.leiza.de/transformation/noricum/nw_struktur/pannonia_nordwest_struktur_eng.htm
- Lex, the Danish national encyclopedia, "Ammaedara", https://lex.dk/Ammaedara
- J. Lendering, "Mogontiacum (Mainz)", Livius, https://www.livius.org/articles/place/mogontiacum-mainz
- E. Tóth, "Die Entstehung der gemeinsamen Grenzen zwischen Pannonien und Noricum", Arheološki vestnik 31 (1980), pp. 80 ff., https://ojs.zrc-sazu.si/av/article/download/9348/8439/25435. He dates the new border to Claudius, others earlier
- World History Encyclopedia, "Top 10 Roman Sites in Bulgaria", https://www.worldhistory.org/article/3005/top-10-roman-sites-in-bulgaria/ (only the summary of a search was read)
- Pliny, Natural History, https://topostext.org/work/148
- Tacitus, Histories 1 https://en.wikisource.org/wiki/The_Histories_(Tacitus)/Book_1 and 4 https://en.wikisource.org/wiki/The_Histories_(Tacitus)/Book_4
- Wikipedia: [Arabia Petraea](https://en.wikipedia.org/wiki/Arabia_Petraea), [Mauretania Tingitana](https://en.wikipedia.org/wiki/Mauretania_Tingitana), [Moesia](https://en.wikipedia.org/wiki/Moesia)
