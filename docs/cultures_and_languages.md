# Cultures and languages

Who lived on the campaign map about AD 50-70, what "culture" means in the mod, and which language belongs to which culture. The single names and their sources are in [sources.md](sources.md).

Checked 2026-12-24. This is research and a proposal. **The game itself is unchanged:** it still has its 20 cultures, and no settlement and no name list was touched.

- [1. In short](#1-in-short)
- [2. What culture means](#2-what-culture-means)
- [3. Map and table of cultures](#3-map-and-table-of-cultures)
- [4. Map and table of languages](#4-map-and-table-of-languages)
- [5. The 20 cultures of the game](#5-the-20-cultures-of-the-game)
- [6. Missing cultures](#6-missing-cultures)
- [7. Settlements with the wrong culture](#7-settlements-with-the-wrong-culture)
- [8. Names that fit the language](#8-names-that-fit-the-language)
- [9. How the maps are made](#9-how-the-maps-are-made)
- [10. What is uncertain](#10-what-is-uncertain)
- [11. Slips in the game data](#11-slips-in-the-game-data)
- [12. Sources](#12-sources)

## 1. In short

- **Until now nothing said what a culture is, and the game knows no languages.** A culture is a set of troops, scenes, buildings and names. Most settlements simply have the culture of their first owner, so Lutetia and Alexandria are "Roman".
- **Culture and language are two different things.** Writers of the time already keep them apart. In this document every people has one culture (how it lives) and one main language (what it speaks, and what its people are called).
- **Most of the 20 cultures are a good choice.** 15 can stay. 3 need a better name: Saka, Southern Semitic, Cushitic. 2 cover too many peoples: Roman and Caucasian.
- **8 cultures are missing:** Gallic (25 settlements), Armenian (15), Hispanic (12), Anatolian (10), Illyrian (9), Punic (9), Thracian (6), Aksumite (3).
- **130 of the 447 settlements have a culture that does not fit.** 40 of them can be corrected with cultures the game already has.
- **Some name lists do not fit their culture.** The worst case: the "Sarmatian" names are Tocharian and Buddhist names from Central Asia, more than 300 years too late.
- **Cheapest next step:** choose names by language instead of culture. This needs no new culture. See [section 8](#8-names-that-fit-the-language).

## 2. What culture means

Four things are easily mixed up. The mod should keep them apart:

| | Question | In the game |
|---|---|---|
| **Faction** | Who rules? | `kingdom_1`, `blemmyes`, ... |
| **Culture** | How do the people live? | `culture_dacian`, ... |
| **Language** | What do they speak, and what are they called? | missing |
| **Province** | Where is it? | `slot_center_province`, with a label such as "Gaulish" or "Illyrian" (`subculture_*`) |

**Culture** is the way of life of peoples whom writers of the time treat as one people or describe as alike: clothes, weapons, houses, gods and customs. It decides what the player sees: troops, clothing, town scenes, buildings, religion and music.

**Language** is what these people speak at home. It decides personal names. Some peoples wrote in another language than they spoke. The written language then fits titles and inscriptions. For example, the Nabataeans spoke Arabic and wrote Aramaic.

This is a working definition for the game, not a scientific one. Modern research defines an ethnic group by its belief in a common descent; language and religion are only signs of it (Konstan 1997, on Jonathan Hall). A game cannot show descent, but it can show how people live. So the mod speaks of cultures, not of ethnic groups. Real peoples were mixed, and their borders were never sharp.

### Why culture and language are separate

| Case | Examples |
|---|---|
| Similar life, other language | The Veneti, "differing slightly from the Gauls in customs and costume and speaking another language" (Polybius 2.17.5). The Aestii, who dress and live like the Suebi, but whose language "more resembles the British" (Tacitus, Germania 45) |
| Same language, other life | The Judeans speak Aramaic like the Syrians, but worship one god without images (Strabo 16.2.35) |
| New language, old life | Leptis: "the language alone has been altered", laws and customs are still those of Sidon (Sallust, Jugurtha 78) |
| New life | The Turdetani in Spain "have so entirely adopted the Roman mode of life, as even to have forgotten their own language" (Strabo 3.2.15). The Idumaeans joined the Jews and "adopted their customs" (16.2.34) |

### When a people needs its own culture

All three must be true:

1. Writers of the time treat it as a people of its own, or describe several small peoples as alike.
2. It differs from its neighbours in at least two things that can be seen: clothes and weapons, houses and settlements, gods, customs.
3. It has its own faction or at least 5 settlements.

If only the language differs, it needs its own names, not its own culture. The Irish are an example: Ireland's people are "little different from those of Britain" in manners (Tacitus, Agricola 24), but speak Irish. If only the place differs, the label of the province is enough.

## 3. Map and table of cultures

![Map of the cultures about AD 50-70](maps/cultures.png)

- An open dot is a settlement that has another culture in the game today.
- A dot with a black ring is a town of another people, for example a Roman colony. The land around it stays with the local people.
- \* means that the game does not have this culture yet.

| Culture | Peoples and area | What sets them apart | Languages |
|---|---|---|---|
| Roman | Italy, southern and eastern Spain, Narbonensis, Sardinia, Corsica; colonies and camps everywhere | Roman way of life, also among former Iberians and Gauls (Strabo 3.2.15, 4.1.12). Narbonensis is "a part of Italy" rather than a province (Pliny 3.31) | Latin |
| Greek | Greece, coasts of Anatolia, islands, Sicily, Cyrene; single cities from Massilia to Trapezus | Gymnasium, ephebes and phratries (Strabo 5.4.7, on Neapolis), Greek form of government (17.1.42, on Ptolemais) | Greek |
| Bosporan | Bosporan kingdom, Olbia, Chersonesus, Maeotians | Greek citizens in trousers and black cape, with a cavalry sabre, like Scythians (Dio Chrysostom 36.7, on Olbia) | Greek, Sarmatian, Maeotian |
| Anatolian \* | Galatians, Phrygians, Pisidians, Lycaonians, Cappadocians, Paphlagonians | Temple states: at Comana a priest is master of more than 6,000 temple servants (Strabo 12.2.3). Mother of the Gods at Pessinus (12.5.3) | One per people, and Greek |
| Gallic \* | Gaul, Helvetii, Raetia, Noricum | Cloak (*sagum*), short breeches, coat with sleeves, long hair, long sword on the right side, long shield (Strabo 4.4.3) | Gaulish, Noric, Raetic, and Latin |
| Britonic | Britain without the far north, Ireland | Blue body paint, long hair, moustache (Caesar 5.14), war chariots (4.33) | British, Irish |
| Caledonian | Northern Britain, about today's Scotland | Named apart from the other Britons: red hair, large limbs (Tacitus, Agricola 11) | Caledonian |
| Hispanic \* | Celtiberians, Lusitanians, Gallaeci, Astures, Cantabri, Vascones, Aquitani | Small round shield, dagger, linen armour (Strabo 3.3.6, on the Lusitanians). The mountain peoples from the Gallaeci to the Vascones all live alike (3.3.7-8) | Celtiberian, Lusitanian, Aquitanian, and Latin |
| Germanic | Germania, lower Rhine, Scandinavia, Bastarnae | No cities, every house stands alone (Tacitus, Germania 16), cloak with a clasp (17), a spear called *framea* (6) | Germanic |
| Dacian | Getae and Daci from the Tisza to the Black Sea | Cult of Zamolxis (Strabo 7.3.5) | Dacian |
| Thracian \* | Thracians and Moesi south of the Danube | Fox-skin cap, coloured cloak, deerskin boots, javelin, small round shield, dagger (Herodotus 7.75, 5th c. BC) | Thracian, Dacian (Moesi), and Greek |
| Illyrian \* | Dalmatia, Pannonia, Dardania | Tattoos, poor mountain land (Strabo 7.5.4, on the Iapodes and "the rest of the Illyrians") | Illyrian, and Latin |
| Sarmatian | Steppe from the Danube to beyond the Volga: Iazyges, Roxolani, Siraces, Aorsi | Felt tents on wagons; helmet and armour of raw ox-hide, wicker shield, spear, bow and sword (Strabo 7.3.17) | Sarmatian |
| Scythian | Dahae, Massagetae, Geloni, Scythians of the Crimea | Mostly nomads (Strabo 11.8.2); horses sacrificed to the sun (11.8.6, on the Massagetae) | Scythian, Khwarezmian |
| Caucasian | Iberia, Albania, Colchis, mountain peoples | Towns with tiled roofs in the plain, a life like Scythians in the mountains (Strabo 11.3.1, 11.3.3). Albanians and Iberians wear the same fur helmets (11.4.5). The moon goddess is the main god of the Albanians (11.4.7) | One per people |
| Armenian \* | Armenia | Customs mostly like the Medes (Strabo 11.13.9). Special cult of Anaitis (11.14.16) | Armenian |
| Parthian | Iran | Wide Median dress, horse archers, scale armour for man and horse (Justin 41.2) | Parthian, Median, Persian, Elymaean |
| Syrian | Syria, Osrhoene, Adiabene, Babylonia, Characene | One name for all "from Babylonia as far as the Bay of Issus" (Strabo 16.1.2). Cities with two languages (Gzella 2015) | Aramaic, and Greek |
| Judean | Judea, Samaria, Galilee | One god and no images (Strabo 16.2.35) | Aramaic; Hebrew for religion |
| Arab | Nabataeans, desert tribes, Hijaz, Gerrha | Camel breeders in tents (Strabo 16.4.2). Nabataeans: stone houses, cities without walls, girdle and sandals instead of a tunic (16.4.26) | Old Arabic, North Arabian; Aramaic for writing |
| South Arabian | Himyar with Saba, Hadramawt, Ma'in, Najran | Cities with fine temples and palaces, houses with timber joined as in Egypt (Strabo 16.4.3) | Sabaic, Hadramitic |
| Punic \* | Coast from Utica to Leptis | Laws and customs of Sidon (Sallust, Jugurtha 78). They have a name of their own: Libyphoenices (Pliny 5.24, Strabo 17.3.19) | Punic, and Latin |
| Egyptian | Nile valley down to Syene | Linen clothes, circumcision, shaved priests (Herodotus 2.36-37, 5th c. BC) | Egyptian, and Greek |
| Meroitic | Nile valley south of Egypt | Houses of palm wood or brick, bows four cubits long, armed women (Strabo 17.2.2-3) | Meroitic |
| Blemmyan | Desert between Nile and Red Sea: Blemmyes, Trogodytes | Nomads (Strabo 17.1.53), every tribe under its own tyrant (16.4.17, on the Trogodytes) | Blemmyan |
| Aksumite \* | Axum, Koloe, Adulis | Own ruler, ivory trade, Greek learning at court (Periplus 4-5) | Ge'ez, and Greek |
| Berber | Moors, Numidians, Gaetuli, Nasamones, Marmaridae | Javelin riders without saddles, shields of elephant skin, lion skins, plaited hair (Strabo 17.3.7) | Libyan, Punic near the coast |
| Garamantian | Fazzan | Chariots with four horses (Herodotus 4.183, 5th c. BC) | Unknown |

The Aestii, Venedi, Fenni, Bactrians, Sogdians, Nubae and Barbaroi are on the map only so that their land is not given to a neighbour. None of them has a faction, and only the Barbaroi have a settlement (Avalites). They need no culture.

## 4. Map and table of languages

![Map of the languages about AD 50-70](maps/languages.png)

- Stripes and "+" show a second language that many people used beside the first.
- "?" means that no text and no writer of the time tells us which language it was.

| Language | Main area | What we know |
|---|---|---|
| **Latin** | Italy, southern and eastern Spain, Narbonensis, army and colonies | The Turdetani had "forgotten their own language" (Strabo 3.2.15), and the Cavari on the Rhone spoke like Romans (4.1.12) |
| **Greek** | Greece, coasts of Anatolia, Sicily, Cyrene, Black Sea cities | Also the written language of the whole East. In southern Italy only Neapolis, Rhegium and Tarentum were still Greek (Strabo 6.1.2) |
| **Celtic** | | |
| Gaulish | Gaul, Helvetii, Vindelici | Spoken beside Latin into the 3rd c. (review of Mullen and Willi 2024) |
| Noric | Noricum | Only a few short texts; perhaps no separate language (Wikipedia: Noric language) |
| British | Britain | Britain and Gaul: "The languages of the two nations do not greatly differ" (Tacitus, Agricola 11) |
| Caledonian | Northern Britain | The later Pictish, a "northern sibling of British Celtic" (Stifter and White 2023, p. 206) |
| Irish | Ireland | First texts in the 4th c. One scholar thinks that it came to Ireland only in the 1st c. AD (Stifter and White 2023, p. 210) |
| Celtiberian | Inner Spain; names also in Cantabria and Asturia | Last texts in the 1st c. AD (Beltrán and Jordán 2020, pp. 636, 638). In 25 AD a peasant of Termes still cried out "in the language of his country" (Tacitus, Annals 4.45) |
| Galatian | Ancyra, Gordium, Tavium | The three tribes "spoke the same language" (Strabo 12.5.1). No texts, only names (Wikipedia: Galatian language) |
| **Germanic** | Germania, Scandinavia, Bastarnae | One language with dialects. Pliny counts five groups of peoples (4.99-100) |
| **Other Indo-European languages** | | |
| Lusitanian | Lusitania, Gallaecia | One of the native languages of Spain that were written (Barrett 2023, p. 85). Gallaecia had the same or a similar language (Wikipedia: Lusitanian language) |
| Dacian | Dacia, Moesia | Daci and Getae speak one language (Strabo 7.3.13). The Moesi were moved there from the Getae (7.3.10) |
| Thracian | Thrace | Spoken under Rome, but people wrote Greek. The names form other groups than the Dacian ones (Guijarro Ruano 2019, after Dana) |
| Illyrian | Dalmatia, Pannonia, Dardania | A collective word. The names form four groups (Grbić 2016, p. 58) |
| Phrygian | Phrygia | Inscriptions of the 1st to 3rd c. (Vassileva 2006) |
| Pisidian | Southern Anatolia | One of four languages spoken at Cibyra (Strabo 13.4.17) |
| Lycaonian | Iconium | The people of Lystra shout in it (Acts 14:11) |
| Cappadocian | Cappadocia | Cappadocians and Cataonians share it (Strabo 12.1.1-2) |
| Paphlagonian | Pompeiopolis | Only names, listed by Strabo (12.3.25) |
| Armenian | Armenia | All of Armenia speaks one language (Strabo 11.14.5) |
| Baltic ? | Aestii | "More resembles the British" (Tacitus, Germania 45). The Sudini, a tribe of the Aestii, count as Balts (Jovaiša 2025) |
| Slavic ? | Venedi | Tacitus does not know where they belong (Germania 46). Writers of the 6th c. call them ancestors of the Slavs (Wikipedia: Vistula Veneti) |
| **Iranian** | | |
| Sarmatian | Steppe | "The Scythian tongue", spoken "barbarously" (Herodotus 4.117) |
| Scythian | Dahae, Massagetae, Geloni, Crimea | Strabo calls them all Scythians (7.4.5, 11.8.2). Eastern Iranian (Wikipedia: Scythian languages) |
| Khwarezmian | Kath | Eastern Iranian, on coins from the 2nd c. on (Pandey 2018) |
| Parthian | North-eastern Iran | "Between those of the Scythians and Medes" (Justin 41.2) |
| Median, Persian, Bactrian, Sogdian | Rest of Iran, Bactria, Sogdiana | They "speak nearly the same language" (Strabo 15.2.8) |
| **Semitic** | | |
| Aramaic | Syria, Judea, Mesopotamia | Everyday language, beside Greek in the cities (Gzella 2015). Josephus wrote his War first in "the language of our country" for readers up to Babylon and Adiabene (War, preface 1-2) |
| Punic | Coast of Tunisia and Libya | Spoken there until late antiquity (Conant 2023, p. 40) |
| Old Arabic | Nabataeans, desert east of Syria | The Nabataeans spoke it but wrote Aramaic (Al-Jallad 2020, p. 40) |
| North Arabian | Hijaz, Gerrha | Collective word for several languages that are not Arabic: Dadanitic at Dadan (Al-Jallad 2020, p. 46), Hasaitic in eastern Arabia, so probably at Gerrha (p. 48) |
| Sabaic | Saba, Himyar, Najran | The local language of Himyar (Hatke 2022, p. 43). Ma'in wrote the related Minaic (Wikipedia: Ancient South Arabian) |
| Hadramitic | Hadramawt | Sister of Sabaic (Wikipedia: Ancient South Arabian) |
| Ge'ez | Axum | Common language of the kingdom, known from later inscriptions (Hatke 2022, p. 44). The ruler knew Greek (Periplus 5) |
| **Egyptian, Libyan and Cushitic** | | |
| Egyptian | Egypt | The kings before Cleopatra did not even learn it (Plutarch, Antony 27) |
| Libyan | Africa from the Atlantic to Egypt | Early Berber languages, spoken outside the Latin and Punic areas (Conant 2023, p. 40) |
| Garamantian ? | Fazzan | Written in Libyan letters, mostly unread. Either Libyan or a Saharan language related to Songhay or Teda (Blench, after Wikipedia: Garamantes) |
| Blemmyan | Eastern Desert | Early form of today's Beja (Wikipedia: Blemmyan language) |
| Cushitic ? | Avalites, Horn of Africa | No text and no statement; guessed from the languages spoken there today |
| **Other families and isolated languages** | | |
| Aquitanian | Aquitania south of the Garonne, Vascones | Not Gaulish; the people look more like Iberians (Strabo 4.1.1). Basque is still spoken there |
| Iberian (Spain) | East coast, only as second language | Texts end about the time of Augustus (Barrett 2023, p. 85) |
| Raetic | Tyrol | Last texts in the 1st c. BC; related to Etruscan (Thesaurus Inscriptionum Raeticarum) |
| Iberian (Georgian) | Kartli | Nobles wrote Greek and Aramaic (Wikipedia: Stele of Serapeitis, 150 AD) |
| Albanian (Udi) | Aghwank | Closely related to today's Udi (Gippert and Schulze 2023). Once 26 languages (Strabo 11.4.6) |
| Colchian ? | Colchis | Probably related to today's Mingrelian and Laz (Wikipedia: Kartvelian languages) |
| Dido ? | Diduroi | Guessed from today's Dido (Tsez) language in Dagestan |
| Maeotian ? | Maeotians, Achaei, Zygi | Unknown, probably not Iranian (Wikipedia: Maeotians) |
| Elymaean ? | Susa, Elymais | "Nothing is known of their language"; they wrote Aramaic (Wikipedia: Elymais) |
| Meroitic | Kush | Related to Nubian (Rilly, Dotawo) |
| Nubian ? | Nubae | Guessed from the name of the people (Strabo 17.1.2) |
| Finnic ? | Fenni | Sámi or early Finns (Wikipedia: Fenni) |

## 5. The 20 cultures of the game

| Culture | Factions | Verdict | Names in |
|---|---|---|---|
| Dacian | Getai | Keep | Dacian |
| Britonic | Dumnones, Corieltauvi, Brigantes, Ebdani | Keep. The Irish Ebdani live like Britons but need Irish names | British; Ebdani: Irish |
| Caledonian | Kaledonoi, Piktoi | Keep | Caledonian; British names are close enough |
| Sarmatian | Sauromatae, Sirakoi, Iazyges | Keep, with a new name list | Sarmatian |
| Germanic | Fris, Leugoz, Markommanoz, Rygir, Coadui, Batava, Heruli, Teutones, Geloni | Keep, but the Geloni belong to the Scythians. The game's own text calls them "an ancient Scythian people", and Herodotus says that they speak partly Scythian, partly Greek (4.108) | Germanic; Geloni: Scythian |
| Caucasian | Hayastan, Kartli, Aghwank, Kolcha, Diduroi | **Split.** Hayastan becomes Armenian. The others stay together, but every kingdom has its own language | Hayastan: Armenian; Kartli: Iberian; Aghwank: Albanian; Kolcha: Colchian; Diduroi: Dido |
| Parthian | Parthaion | Keep. Its text says "You are a Persian", but the Persians were only one of the peoples under the Parthians | Parthian |
| Roman | Imperium Romanum, parties of the civil war, Rebelles | **Keep for the Latin-speaking lands only.** Today it also covers Gauls, Hispani, Illyrians, Thracians, Anatolians and Punic towns | Latin |
| Judean | Yehuda, Rebelles Iudaicus | Keep. Gaza and Caesarea were "Grecian" cities (Josephus, War 2.6.3, 2.13.7), Sidon was Syrian | Aramaic and Hebrew |
| Bosporan | Bosporus | Keep, with Greek names first | Greek, then Sarmatian |
| Arab | A'rab, Nabatu, Gerrha, Qaydar | Keep, with a new name list | Old Arabic; Gerrha: Hasaitic |
| Berber | Gaetuli, Baquates, Autololes | Keep. The word is modern; writers of the time say Libyans, Numidians or Moors. The Nasamones belong here | Libyan |
| Garamantian | Garamantes, Nasamones | Keep for the Fazzan only. The Nasamones near the coast are Libyans (Strabo 17.3.23) | Unknown; Nasamones: Libyan |
| Meroitic | Medewi | Keep | Meroitic |
| Saka | Dahae | **Rename to Scythian.** Strabo tells the Daae apart from the Sacae farther east but calls both Scythians (11.8.2). The new name also fits the Geloni | Scythian |
| Syrian | Osrhoene | Keep, with a new name list. Babylonia belongs here too | Aramaic |
| Egyptian | Remetjw-men-Maat | Keep | Egyptian; Greek for officials |
| Greek | none | Keep. Alexandria, Antiochia, Cyrene, Byzantium and others belong here | Greek |
| Southern Semitic | Axum, Himyar, Hadramawt, Ma'in | **Rename to South Arabian.** "Semitic" is a language family to which Arabs, Syrians and Judeans belong as well. Other texts of the game already say "South Arabian". Axum gets its own culture | Himyar: Sabaic; Hadramawt: Hadramitic; Ma'in: Minaic; Axum: Ge'ez |
| Cushitic | Blemmyes | **Rename to Blemmyan.** "Cushitic" is a language family too, not a people. Other texts of the game already say "Blemmyan" | Blemmyan |

## 6. Missing cultures

| Culture | Settlements | Own faction? | Names in |
|---|---|---|---|
| Armenian | 15 | Hayastan, with 10 lords | Armenian |
| Aksumite | 3 | Axum, with 4 lords | Ge'ez |
| Gallic | 25 | no | Gaulish, Noric |
| Hispanic | 12 | rebels (Rebelles Hispanicus) | Celtiberian, Lusitanian, Aquitanian |
| Anatolian | 10 | no | Galatian, Phrygian, Cappadocian and others, many Greek |
| Illyrian | 9 | rebels (Rebelles Illyrius) | Illyrian |
| Punic | 9 | no | Punic |
| Thracian | 6 | no | Thracian |

- **First Armenian and Aksumite,** because two kingdoms with lords wait for them.
- **Then Gallic,** because it is the largest.
- **The others can wait.** The province labels already say "Iberian", "Illyrian", "Thracian" or "Galatian". Anatolian and Hispanic are also the weakest choices: each is a group of several peoples that are too small for a culture of their own.

A new culture is a lot of work: about 20 troops, name lists, titles, texts for buildings, town scenes, and branches in more than 15 scripts. It also moves the numbers of all later factions, so old savegames break. The full list is in the [culture checklist](../.claude/skills/warband-factions/references/culture.md).

## 7. Settlements with the wrong culture

**These 40 can be corrected with cultures the game already has.** Each needs one line in the block "change culture for some occupied centers" in `module_scripts_hardcoded.py`. It works in new games only.

| Should be | Number | Settlements (culture today) |
|---|---|---|
| Greek | 22 | Alexandria, Antiochia, Bithynium, Byzantium, Cyrene, Issus, Massilia, Neapolis, Pergamum, Polemonion, Prusa, Rhegium, Sardes, Tarentum, Tomis (Roman); Caesarea, Gaza (Judean); Trapezus (Caucasian); Tiras (Dacian); Ptolemais (Egyptian); Appolonia (Garamantian); Dioscurias (Sarmatian) |
| Syrian | 6 | Artemita, Babylon, Hira, Kerman (Parthian); Sidon (Judean); Emesa (Roman) |
| Berber | 4 | Arae Philenorum, Gerisa, Paretonium, Samah (Garamantian) |
| Arab | 3 | Ambe, Jurash (Southern Semitic); Elusa (Judean) |
| Britonic | 1 | Dubris (Roman) |
| Caucasian | 1 | Torik (Sarmatian) |
| Egyptian | 1 | Hermopolis (Roman) |
| Germanic | 1 | Mederiacum (Roman) |
| Scythian | 1 | Gelonos (Germanic) |

**These 90 need a culture that the game does not have.** Only Avalites can stay as it is: one settlement is not worth a culture.

| Should be | Number | Settlements (culture today) |
|---|---|---|
| Gallic | 25 | Augusta Vindelicorum, Augustodunum, Augustonemetum, Avaricum, Biolindum, Brigantium, Burdigala, Cenabum, Condivincum, Divodurum, Durocortorum, Iuvavum, Juliobona, Lutetia, Nemetacum, Noviomagus, Novioregum, Sigidun, Teurnia, Treverorum, Veldidena, Vindobona, Virunum, Viviscus, Vorganium (Roman) |
| Armenian | 15 | Alashkert, Amazari, Amida, Arsamosata, Artaxata, Hara, Naxouna, Olana, Randea, Sangara, Satala, Tigranocerta, Zarehavan, Zoaranda (Caucasian); Tushpa (Parthian) |
| Hispanic | 12 | Aquae Tarbellicae, Araceli, Augusta, Cecilionicum, Eburobritium, Egitania, Felicitas Julia, Limia, Paesici, Segobriga, Vendella, Venictia (Roman) |
| Anatolian | 10 | Amasia, Amorium, Ancyra, Eumenia, Gordium, Iconium, Komana, Melitene, Pompeiopolis, Tavium (Roman) |
| Illyrian | 9 | Doclea, Heraclea, Mursa, Naissus, Ratiaria, Segestica, Singidunum (Roman); Lissus, Scodra (Greek) |
| Punic | 9 | Hadaura, Hadrumetum, Leptis Magna, Thapsus (Roman); Sicca Veneria, Siptimunicia, Utica (Berber); Garbia, Sabratha (Garamantian) |
| Thracian | 6 | Durostorum, Nicopolis, Orestia, Philippopolis (Roman); Plotinopolis, Serdica (Greek) |
| Aksumite | 3 | Adulis, Axum, Koloe (Southern Semitic) |
| Barbaroi | 1 | Avalites (Southern Semitic) |

`python tools/culture_maps/draw_maps.py --list` prints all 447 settlements with id, province, culture today, culture and languages.

## 8. Names that fit the language

### How the game chooses names today

Lords have fixed names, see [sources.md](sources.md). Random names are given to the player at the start, to children of lords when they join a kingdom, to household slaves and to a few persons in event texts.

The script for random names, `get_character_name_for_troop`, knows only two things: the sex and the culture. Every culture has one list, and some cultures share one. So all five peoples of the Caucasus get the same names, and Axum gets the same names as Petra.

### What the name lists contain

| List | Used for | What is in it | Fits? |
|---|---|---|---|
| `sarmatian` | Sarmatian, Bosporan | 299 of the 315 names stand in the dictionary of Tocharian B (Adams), for example Arjune, Rahule and Ajatasatru. They come from Buddhist texts of the Tarim Basin, 5th to 8th c. The other 16 look the same | **No.** Same mistake as with 15 lords in [sources.md](sources.md#17-bosporan-and-sarmatian-bosporus-sauromatae-sirakoi-iazyges) |
| `arabian` | Arab, Syrian, Southern Semitic | The men's names are mostly South Arabian. At least 20 of 71 are names of kings of Saba, Himyar and Qataban, for example Karib'il and Yitha'amar | Yes for Himyar, Hadramawt and Ma'in. **No** for Arabs, Syrians and Axum |
| `caucasian` | Caucasian | Armenian names: Tigran, Artashes, Vardan, Ashot | Yes for Hayastan. **No** for Kartli, Aghwank, Kolcha and Diduroi |
| `persian` | Parthian | Mostly Persians of the 6th to 4th c. BC in Greek spelling. At least 44 of 163 stand in Herodotus, and 5 are kings of Urartu. Only 12 are names of Parthian kings | Partly. The Parthian ones fit |
| `garamantian` | Garamantian | Partly words and titles of the Kanuri and Teda, for example *mai* (king), *yerima* (prince), *derde* (chief). They are medieval or modern. 13 names are shared with the Berber list | Doubtful. It follows one theory about the language, but titles are not names |
| `nubian` | Meroitic, Cushitic | Meroitic names from Karanog, see [sources.md](sources.md#random-names) | Yes for Medewi. **No** for the Blemmyes |
| `britannic` | Britonic, Caledonian | British names mixed with Gauls known from Caesar, for example Dumnorix, Orgetorix, Indutiomarus | Mostly, but not for the Irish. A good start for a Gaulish list |
| `saka` | Saka | Saka rulers of north-western India, for example Nahapana, Bhumaka and Aspavarma (in the list with the ending -e) | Roughly: related people, other region |
| `roman` | Roman, and every culture without a list | Latin names | Yes for Romans |
| `dacian`, `germanic`, `greek`, `hebrew`, `berber`, `egyptian` | own culture | Right language, but not checked name by name | Yes. The Germanic names are probably too late, like those of the lords |

### Proposal

1. **Give every faction a name language.** The culture sets the default. Only these factions differ from it: Ebdani, Hayastan, Kartli, Aghwank, Kolcha, Diduroi, Axum, Gerrha, Geloni, Nasamones. One small script can do this, if the script for names also gets the faction. It needs no new culture and moves no numbers.
2. **Replace the worst lists first:** Sarmatian, then Arab and Syrian. After that Parthian, Georgian and Albanian, Irish, Ge'ez and Blemmyan. The Armenian and South Arabian lists already exist under other names.
3. **Correct the 40 settlements** of section 7.
4. **Rename three cultures** (Scythian, South Arabian, Blemmyan) and correct their texts.
5. **Then decide about new cultures.** Lists for Gaulish, Thracian, Illyrian, Punic and the languages of Spain and Anatolia are needed only then.

Two details to decide with it:

- A household slave is named after the culture of the player, not after the slave's own people.
- For Colchian and Dido hardly any names of the time are known. Georgian names are the nearest for Kolcha, Albanian names for the Diduroi.

Where to look for names in each language: [research_sources.md](research_sources.md#where-to-begin-for-each-culture).

## 9. How the maps are made

- `python tools/culture_maps/draw_maps.py` draws both maps in about 15 seconds. It needs Pillow and numpy.
- `tools/culture_maps/data.py` holds every decision: cultures, languages, the default of each province, all exceptions, and the named peoples. To correct something, change it there and draw the maps again. The script names every settlement and province that is missing there.
- Coasts, rivers, mountains and settlements come from the campaign map of the game, so the maps fit the mod and not a real atlas.
- The land belongs to the nearest settlement or named people. Mountains and water count as longer ways. Land far from all of them stays pale.
- Peoples without a settlement stand where ancient writers place them. Their real position was converted to the game map with 96 towns from Pleiades. A test with 126 other settlements gave a mean error of 9 map units, about 90 km. So the borders are only approximate.
- Every settlement has one culture, one main language and at most one second language. Reality was more mixed, above all in cities, ports and border regions.

## 10. What is uncertain

- **Ten languages with a "?"** on the map: Baltic, Slavic, Garamantian, Cushitic of the Horn, Colchian, Dido, Maeotian, Elymaean, Nubian and Finnic. For them the colour shows only a possible family.
- **Ireland:** it is not certain that Irish was already spoken there in the 1st c.
- **Dacian and Thracian:** Strabo says that the Getae speak the same tongue as the Thracians (7.3.10). Scholars disagree whether they are two languages or two dialects. The names differ, so the map keeps them apart.
- **"Illyrian" and "North Arabian"** are collective words for several languages.
- **Old witnesses:** Herodotus wrote in the 5th c. BC, Caesar about 50 BC, Strabo under Augustus and Tiberius, often from older books. Clothes and customs may have changed by 60 AD.
- **Outside view:** nearly all descriptions come from Greeks and Romans. They call many peoples nomads or barbarians from a distance.

## 11. Slips in the game data

Found on the way and not changed:

- **Province label:** Cyrene and its region are shown as "Garamantian" (`subculture_african_cyrenaican`). "Greek" would be right for the cities.
- **Provinces:** Tocolisda lies in Morocco but belongs to Africa. Tavium and Komana belong to Syria, Iconium to Cilicia. All three towns lie in inner Anatolia.
- **Names run together:** "AccoAddedomarus" in the British list and "BagayashBayad" in the Persian list are two names each.
- **Doubled names:** 12 Saka women's names stand in the list twice, the second time with an A at the end ("KhanaA").
- **Places in the wrong region:** Brigetio and Narona lie in Dacia, Sirmium among the Coadui, Kerman in Mesopotamia. Durostor and Durostorum, Toms and Tomis are the same place twice.
- **Text of the Saka culture:** "Yasak" is the law of the Mongols under Genghis Khan (Wikipedia: Yassa).

## 12. Sources

Search results that were not opened are not used here. "(Wikipedia)" in the tables means that only the article was read, not the works behind it.

**Ancient writers**

- Acts of the Apostles, https://en.wikisource.org/wiki/Bible_(World_English)/Acts
- Caesar, Gallic War, https://www.gutenberg.org/ebooks/10657
- Dio Chrysostom, Discourse 36, <http://penelope.uchicago.edu/Thayer/E/Roman/Texts/Dio_Chrysostom/Discourses/36*.html>
- Herodotus, books 1-4 https://www.gutenberg.org/ebooks/2707, books 5-9 https://www.gutenberg.org/ebooks/2456
- Josephus, Jewish War, https://www.gutenberg.org/ebooks/2850
- Justin, book 41, https://www.attalus.org/translate/justin7.html
- Periplus of the Erythraean Sea, https://sourcebooks.fordham.edu/ancient/periplus.asp
- Pliny, Natural History, https://topostext.org/work/148
- Plutarch, Antony, <http://penelope.uchicago.edu/Thayer/E/Roman/Texts/Plutarch/Lives/Antony*.html>
- Polybius, book 2, <http://penelope.uchicago.edu/Thayer/E/Roman/Texts/Polybius/2*.html>
- Sallust, Jugurthine War, https://www.gutenberg.org/ebooks/7990
- Strabo, Geography, https://topostext.org/work/144
- Tacitus, Germania and Agricola https://www.gutenberg.org/ebooks/7524, Annals 4 https://en.wikisource.org/wiki/The_Annals_(Tacitus)/Book_4

**Modern works**

- D. Q. Adams, A Dictionary of Tocharian B (Amsterdam 1999), https://aeb.win.tue.nl/natlang/ie/tochB.html
- A. Al-Jallad, "Pre-Islamic Arabic" (2020), pp. 37-55, https://doi.org/10.5281/zenodo.3744503
- F. Beltrán Lloris and C. Jordán Cólera, "Celtibérico", Palaeohispanica 20 (2020), pp. 631-688, https://zaguan.unizar.es/record/147064/files/texto_completo.pdf
- J. Gippert and W. Schulze, "The Language of the Caucasian Albanians", in: Gippert and Dum-Tragut (eds.), Caucasian Albania. An International Handbook (Berlin 2023, open access), https://doi.org/10.1515/9783110794687
- D. Grbić on the native names of Dalmatia, Rhesis 7.1 (2016), pp. 56-65, https://ojs.unica.it/index.php/rhesis/article/download/5594/5463
- P. Guijarro Ruano on Thracian, Linguarum Varietas 8 (2019), pp. 63-83, https://docta.ucm.es/bitstreams/d31e41da-ab51-42db-823f-1a724dde3bea/download
- H. Gzella, "Aramaic, the English of the Levant in Antiquity" (2015), https://bibleinterp.arizona.edu/articles/2015/01/gze398010
- G. Hatke, "Religious Ideology in the Gəʿəz Epigraphic Corpus from Yemen", Rocznik Orientalistyczny 75.2 (2022), pp. 43-102, https://doi.org/10.24425/ro.2022.143574
- E. Jovaiša on the Sudini, Archaeologia Lituana 26 (2025), pp. 42-67, https://doi.org/10.15388/ArchLit.2025.26.1
- D. Konstan, "Defining Ancient Greek Ethnicity", Diaspora 6.1 (1997), pp. 97-110, https://doi.org/10.1353/dsp.1997.0020
- A. Mullen and G. Woudhuysen (eds.), Languages and Communities in the Late-Roman and Post-Imperial Western Provinces (Oxford 2023, open access), https://doi.org/10.1093/oso/9780198888956.001.0001, with the chapters of Barrett (Spain), Conant (Africa), Stifter and White (Britain and Ireland)
- Review of A. Mullen and A. Willi (eds.), 2024, in: Bryn Mawr Classical Review 2026.02.15, https://bmcr.brynmawr.edu/2026/2026.02.15/
- A. Pandey, "Proposal to encode the Khwarezmian script in Unicode", L2/18-010R (2018), https://www.unicode.org/L2/L2018/18010r-khwarezmian.pdf
- C. Rilly, "Personal Markers and Verbal Number in Meroitic", Dotawo, https://journalpub.escholarship.org/dotawo/article/53835/galley/40735/download
- Thesaurus Inscriptionum Raeticarum, https://tir.univie.ac.at/wiki/The_Raetic_language
- M. Vassileva, "Phrygian Literacy in Context: Continued", Orpheus 16 (2006), https://eprints.nbu.bg/id/eprint/2641/1/8.pdf

**Wikipedia**

- Languages: [Ancient South Arabian](https://en.wikipedia.org/wiki/Ancient_South_Arabian), [Blemmyan](https://en.wikipedia.org/wiki/Blemmyan_language), [Galatian](https://en.wikipedia.org/wiki/Galatian_language), [Kartvelian](https://en.wikipedia.org/wiki/Kartvelian_languages), [Lusitanian](https://en.wikipedia.org/wiki/Lusitanian_language), [Noric](https://en.wikipedia.org/wiki/Noric_language), [Scythian](https://en.wikipedia.org/wiki/Scythian_languages), [Tocharian](https://en.wikipedia.org/wiki/Tocharian_languages), [Tsez](https://en.wikipedia.org/wiki/Tsez_language)
- Peoples and places: [Elymais](https://en.wikipedia.org/wiki/Elymais), [Fenni](https://en.wikipedia.org/wiki/Fenni), [Garamantes](https://en.wikipedia.org/wiki/Garamantes), [Maeotians](https://en.wikipedia.org/wiki/Maeotians), [Stele of Serapeitis](https://en.wikipedia.org/wiki/Stele_of_Serapeitis), [Vistula Veneti](https://en.wikipedia.org/wiki/Vistula_Veneti), [Yassa](https://en.wikipedia.org/wiki/Yassa)
- For the name lists: [Indo-Scythians](https://en.wikipedia.org/wiki/Indo-Scythians), [Kanem-Bornu Empire](https://en.wikipedia.org/wiki/Kanem%E2%80%93Bornu_Empire), [Toubou people](https://en.wikipedia.org/wiki/Toubou_people), [kings of Urartu](https://en.wikipedia.org/wiki/List_of_kings_of_Urartu), [monarchs of Armenia](https://en.wikipedia.org/wiki/List_of_Armenian_monarchs), [monarchs of Parthia](https://en.wikipedia.org/wiki/List_of_monarchs_of_Parthia), [Qataban](https://en.wikipedia.org/wiki/Qataban), [rulers of Saba and Himyar](https://en.wikipedia.org/wiki/List_of_rulers_of_Saba_and_Himyar)
