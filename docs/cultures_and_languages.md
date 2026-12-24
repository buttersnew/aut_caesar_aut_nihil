# Cultures and languages

Who lived on the campaign map about AD 50-70, what "culture" means in the mod, and which language belongs to which culture. The single names and their sources are in [sources.md](sources.md).

Checked 2026-12-24. This is research and a proposal. **The game itself is unchanged:** it still has its 20 cultures, and no settlement and no name list was touched. Proposals for names and places on the campaign map are in [map_proposals.md](map_proposals.md).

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
- **Culture and language are two different things.** In this document every people has one culture (how it lives) and one main language (what it speaks, and what its people are called).
- **Most of the 20 cultures are a good choice.** 15 can stay. 3 need a better name: Saka becomes Sogdian, Southern Semitic becomes South Arabian, Cushitic becomes Blemmyan. 2 cover too many peoples: Roman and Caucasian.
- **No Scythians, no Slavs:** the Geloni fit best as a Germanic people mixed with Sarmatians, the Dahae belong to the Sarmatians, and pointed hats and lamellar armour to the Sogdians. See [section 5](#5-the-20-cultures-of-the-game).
- **8 cultures are missing:** Gallic (25 settlements), Armenian (15), Hispanic (12), Anatolian (10), Punic (9), Illyrian (8), Thracian (7), Aksumite (3).
- **130 of the 447 settlements have a culture that does not fit.** 40 of them can be corrected with cultures the game already has.
- **Some name lists do not fit their culture.** The worst case: the "Sarmatian" names are Tocharian and Buddhist names from Central Asia, more than 300 years too late.
- **Cheapest next step:** choose names by language instead of culture. This needs no new culture. See [section 8](#8-names-that-fit-the-language).
- **Modern research comes first.** An ancient writer is used only if he wrote in or near the period, so not Strabo, Caesar or Herodotus. See [section 12](#12-sources).

## 2. What culture means

Four things are easily mixed up. The mod should keep them apart:

| | Question | In the game |
|---|---|---|
| **Faction** | Who rules? | `kingdom_1`, `blemmyes`, ... |
| **Culture** | How do the people live? | `culture_dacian`, ... |
| **Language** | What do they speak, and what are they called? | missing |
| **Province** | Where is it? | `slot_center_province`, with a label such as "Gaulish" or "Illyrian" (`subculture_*`) |

**Culture** is a way of life that can be seen: clothes, weapons, houses, gods and customs. Peoples share a culture if modern research, or a writer of the time, describes them as one people or as alike. The culture decides what the player sees: troops, clothing, town scenes, buildings, religion and music.

**Language** is what these people speak at home. It decides personal names. Some peoples wrote in another language than they spoke. The written language then fits titles and inscriptions. For example, the Nabataeans spoke Arabic and wrote Aramaic (Al-Jallad 2020, p. 40).

This is a working definition for the game, not a scientific one. Since the 1970s research no longer sees an ethnic group as something fixed that can be read off looks, language or religion. People draw the border between "us" and "them" themselves, and they believe in a common origin (Müller 2014, after Fredrik Barth; Konstan 1997, on Jonathan Hall). A game cannot show what people believed about themselves, but it can show how they lived. So the mod speaks of cultures, not of ethnic groups. Real peoples were mixed, and their borders were never sharp.

### Why culture and language are separate

| Case | Examples |
|---|---|
| Similar life, other language | The Aestii dress and live like the Suebi, but their language "more resembles the British" (Tacitus, Germania 45) |
| One people, several languages | In the land of the Vascones the names are Vasconic, in the west also Celtic, in the east also Iberian (Gorrochategui 2020, pp. 728-729) |
| Same language, other life | Judeans and Syrians both speak Aramaic (Gzella 2015), but the Judeans see themselves as a people with its own land and customs (Mason 2009, after the review) |
| One workshop, two languages | The potters of La Graufesenque in Gaul wrote their lists in Latin, in Gaulish or in a mixture of both, mostly from Nero to the late Flavians (Mullen and Ruiz Darasse 2020, p. 767) |
| New rulers, old identity | The Phoenician towns of southern Spain kept their own traditions under Rome and even used them to strengthen their identity (Machuca Prieto 2019, after the review) |
| New names, same people | In Galatia Greek and Roman names became more common than Celtic ones only in the later 1st c. AD (Coşkun 2012, p. 51) |

### When a people needs its own culture

All three must be true:

1. Modern research, or a writer of the time, treats it as a people of its own, or describes several small peoples as alike.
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
| Roman | Italy, southern and eastern Spain, Narbonensis, Sardinia, Corsica; colonies and camps everywhere | Latin is becoming the mother tongue of nearly everyone, and the native languages are hardly written any more (Beltrán Lloris 2020, pp. 169-170). Narbonensis is "a part of Italy" rather than a province (Pliny 3.31) | Latin |
| Greek | Greece, coasts of Anatolia, islands, Sicily, Cyrene; single cities from Massilia to Trapezus | Cities with a gymnasium and its officials, under the emperors also in Asia Minor and Syria (Scholz and Wiegandt 2015, after the review) | Greek |
| Bosporan | Bosporan kingdom, Olbia, Chersonesus, Maeotians | Greek citizens in trousers and black cape, with a cavalry sabre, like Scythians (Dio Chrysostom 36.7, on Olbia). Since about the turn of the era its rulers sometimes put a Sarmatian clan sign (*tamga*) on their coins (Halamus 2024, section 3). Some tribes of the Maeotians were part of the kingdom (Mordvintseva 2022, p. 83) | Greek, Sarmatian, Maeotian |
| Anatolian \* | Galatians, Phrygians, Pisidians, Lycaonians, Cappadocians, Paphlagonians | Villages, royal forts and temple states are older here than the cities (Bekker-Nielsen 2014 on Pontus, Panichi 2018 on Cappadocia, both after the reviews). In the Galatian countryside most places have either Celtic or Phrygian names (Coşkun 2012, p. 58) | One per people, and Greek |
| Gallic \* | Gaul, Helvetii, Raetia, Noricum | Men wear a hooded cape, "an archetypal Celtic garment". 85 % of the male figures from the shrine of Chamalières, made between Augustus and Nero, wear it, and some also a neck ring (Rothe 2012, p. 168). Women wear one or more dresses and a long, narrow cloak (Denain 2023, p. 32). In Noricum they have a bonnet of their own, a sign of the old Norican kingdom (Rothe 2012, p. 213), and, as in Pannonia, a dress held by two big winged brooches, with a metal belt (Saunderson et al. 2022, pp. 28, 34; Mason and Županek 2018). Gaulish riders kept weapons of their own tradition; the long Roman cavalry sword (*spatha*) comes from theirs (Pernet 2010, p. 188). About the birth of Christ a Norican noble was still buried in the Celtic way, with shield, spear and a bent sword (Hinker 2024, pp. 119-120) | Gaulish, Noric, Raetic, and Latin |
| Britonic | Britain without the far north, Ireland | Round houses (O'Driscoll 2011, p. 76, on Wales), war chariots (Tacitus, Agricola 12). Mela and Pliny also name blue body paint, but no find confirms it so far (Dantas 2023, p. 1) | British, Irish |
| Caledonian | Northern Britain, about today's Scotland | Round houses of stone in the north and west, some as high as towers (*brochs*), of timber in the south and east; houses on artificial islands (*crannogs*); no towns (Hunter and Carruthers 2012, pp. 48, 50, 84). Heavy metal armlets in a style of its own in the north-east (pp. 97, 100). Tacitus sets the people apart from the other Britons: red hair, large limbs (Agricola 11) | Caledonian |
| Hispanic \* | Celtiberians, Lusitanians, Gallaeci, Astures, Cantabri, Vascones, Aquitani | Hill-forts. Graves of Celtiberian nobles with swords, knives, lances and shields. Stone boars and bulls in the land of the Vettones. Statues of warriors in the north-west with small round shields, daggers and neck rings (Lorrio and Ruiz Zapatero 2005, pp. 208, 213-216, 226) | Celtiberian, Lusitanian, Aquitanian, and Latin |
| Germanic | Germania, lower Rhine, Scandinavia, Bastarnae, the Geloni of the game | Long houses with people and cattle under one roof, on the lower Rhine (Roymans et al. 2020, p. 275) as in Scandinavia (Norr 1996, p. 157). On the lower Elbe the dead were burnt. Noble riders had sword, lance, spear, shield and spurs with them, a few also mail, but a helmet is unique (Voß 2007, pp. 58-61, on graves from Claudius on). In a common cemetery shield and lance are the usual weapons and swords are rare (Jonsson 2016, p. 35). Swords and shields were much the same from people to people, spearheads differed (Kontny 2019, p. 168). In Jutland the bones of an estimated 380 or more men, fallen in one battle between 2 BC and AD 54, were gathered and sunk in a lake (Holst et al. 2018). Tacitus adds that they have no cities and wear a cloak with a clasp (Germania 16-17) | Germanic |
| Dacian | Getae and Daci from the Tisza to the Black Sea | Hill-forts with walls of stone and timber (*murus Dacicus*) and tower houses for the nobles (Oltean 2004, pp. 73, 86-87), whole mountains cut into terraces (Pețan 2026). Sarmatians settled between the lower Danube and the Carpathians only from the last decade of the 1st c. on (Oţa 2026, p. 70) | Dacian |
| Thracian \* | Thracians and Moesi south of the Danube | Chamber tombs under mounds, fields of pits (Valeva et al. 2015, after the review). A god or hero on horseback, on more than 2,000 reliefs (Dimitrova 2002, p. 210) | Thracian, Dacian (Moesi), and Greek |
| Illyrian \* | Dalmatia, Pannonia, Dardania | "Illyrian" is what Greeks and Romans called many different peoples (Džino 2008, p. 375). One of them, the Iapodes, has its own art and warlike burials (p. 376). In Pannonia the hats and tunics of the women differ from region to region, and no common identity can be seen (Rothe 2012, pp. 212-213) | Illyrian, and Latin |
| Sarmatian | Steppe from the Danube to the Syr Darya: Iazyges, Roxolani, Siraces, Aorsi, Dahae, Kangju; Scythians of the Crimea | Ancient writers describe armoured riders with a long lance (*contus*), scale or mail armour, helmet, long sword, bow and lasso (Nagy 2007, pp. 152-160). The weapons in graves near the lower Danube are mostly daggers with a ring-shaped or straight pommel, and armour is never found (Oţa 2026, p. 86). Clan signs (*tamga*) marked what the nobles owned; King Pharzoios put his on gold coins about AD 50-75 (Halamus 2024, section 3). The graves of the Dahae are very much like those of the southern Urals (Olbrycht 2015, p. 272), and those of the Kangju nomads like Sarmatian ones (Li Weiwei and Arziyev 2026, p. 76). The nobles of the Crimea lie in chambers dug into the earth, with gold wreaths, sword and bow (Mordvintseva and Trufanov 2017, abstract). That all these tribes are "Sarmatian" is a modern idea (Dan 2017, p. 102) | Sarmatian |
| Sogdian | Sogdians, Khwarezmians | Men in caftan and tall pointed cap, on clay figures from the 1st c. AD on (Omelchenko 2021, pp. 268, 273). Riders in full armour on a belt plaque from Orlat near Samarkand (Suleimanov 2021, p. 64). The land was ruled by the nomads of Kangju. Four of their five minor kings are placed in Sogdiana, the fifth perhaps in Khwarezm (Li Weiwei and Arziyev 2026, p. 69) | Sogdian, Khwarezmian |
| Caucasian | Iberia, Albania, Colchis, mountain peoples | Iberian nobles hunt on horseback, as bone plates from the palace of Dedoplis Gora show (Preud'homme 2022, pp. 407-408). They write Greek and a local form of Aramaic (Preud'homme 2019, p. 55). Many small peoples live in the mountains (p. 22). Albania too was a kingdom of many peoples (Bais 2023, section 3) | One per people |
| Armenian \* | Armenia | Gods such as Vahagn, Anahit and Astghik (Parsamyan 2018, pp. 32-35), clay figures of riders from Artaxata (p. 61) | Armenian |
| Parthian | Iran | Horse archers and armoured lancers, vaulted halls that are open in front (*iwan*), domes, round cities, a hall of ancestors at Nisa (Ellerbrock and Winkelmann 2012, after the review) | Parthian, Median, Persian, Elymaean |
| Syrian | Syria, Osrhoene, Adiabene, Babylonia, Characene | Cities with two languages (Gzella 2015). A man could be a Greek citizen and a Syrian at the same time (Andrade 2013, after the review) | Aramaic, and Greek |
| Judean | Judea, Samaria, Galilee | A people with its own land, law and customs (Mason 2009, after the review). About 850 ritual baths are known, and stone vessels (Adler 2014, after the review) | Aramaic; Hebrew for religion |
| Arab | Nabataeans, desert tribes, Hijaz, Gerrha | Language and customs hold them together, not one way of life: there were Arab farmers, townspeople and shepherds as well as camel nomads (Macdonald 2009, pp. 284-285, 296) | Old Arabic, North Arabian; Aramaic for writing |
| South Arabian | Himyar with Saba, Hadramawt, Ma'in, Najran | Kingdoms with one culture: same script, same irrigation, same way of building, same religion (Schiettecatte 2016, p. 99). A warrior of rank in Hadramawt was buried with a one-edged sword, three fighting knives and a halberd, most likely between AD 50 and 200; not all of it need be local (Kazanski 2026, p. 206) | Sabaic, Hadramitic |
| Punic \* | Coast from Utica to Leptis | They share language, religion and institutions, but have no sharply defined identity (Quinn and Vella 2014, after the review). Pliny calls some of them Libyphoenices (5.24) | Punic, and Latin |
| Egyptian | Nile valley down to Syene | The old religion kept its high rank under Rome, also among the Greek-speaking upper class (Chezum 2014, pp. 3, 27) | Egyptian, and Greek |
| Meroitic | Nile valley south of Egypt | Own script, own gods such as the lion god Apedemak (Rilly and de Voogt 2012, p. 3), pyramids over the graves of the upper class (Francigny 2021, p. 590). Archers had a ring of hard stone, in graves it sits on the left thumb (Zieliński 2015, pp. 796-797) | Meroitic |
| Blemmyan | Desert between Nile and Red Sea: Blemmyes, Trogodytes | Nomads with herds, related to today's Beja (Cooper 2020, abstract). The name covers several southern peoples (Fournet 2018, § 10) | Blemmyan |
| Aksumite \* | Axum, Koloe, Adulis | The town of Aksum arose in the first half of the 1st c. and lived from the ivory trade through the port of Adulis. Pottery was made by hand, without the wheel (Phillipson 2012, pp. 30-31). Others let the state begin about 80 BC (D'Andrea et al. 2023, p. 8 of the manuscript). The ruler knew Greek (Periplus 5) | Ge'ez, and Greek |
| Berber | Moors, Numidians, Gaetuli, Nasamones, Marmaridae | Not one people; language was perhaps the strongest tie (McCarty 2023). Own script with more than 1,200 inscriptions (Ould-Braham and Souag 2022, p. 9). Many were herders and farmers at the same time, and part of the Musulamii lived in farming villages all year (Vanacker 2015, p. 11 of the manuscript). Pliny saw only the nomads, who carried their huts on waggons (5.22) | Libyan, Punic near the coast |
| Garamantian | Fazzan | Oases with fields and underground water channels, hill-forts and fortified villages, riders and chariots, later camels, trade (Mattingly and Sterry 2020, p. 22). Probably a real state (p. 36), at its height under the Roman Empire (p. 21). Large rectangular tombs (Mattingly 2010, after the review) | Unknown |

The Aestii, Venedi, Fenni, Bactrians, Nubae and Barbaroi are on the map only so that their land is not given to a neighbour. None of them has a faction, and only the Barbaroi have a settlement (Avalites). They need no culture.

## 4. Map and table of languages

![Map of the languages about AD 50-70](maps/languages.png)

- Stripes and "+" show a second language that many people used beside the first.
- "?" means that no text and no writer of the time tells us which language it was.

| Language | Main area | What we know |
|---|---|---|
| **Latin** | Italy, southern and eastern Spain, Narbonensis, army and colonies | Under the emperors it became the mother tongue of nearly everyone in Italy, Spain and Gaul. In the 1st c. AD only single texts are still written in the old languages (Beltrán Lloris 2020, pp. 169-170) |
| **Greek** | Greece, coasts of Anatolia, Sicily, Cyrene, Black Sea cities | Also the written language of the whole East. In southern Italy Naples, Rhegium and Tarentum "remained Greek speaking even under Roman rule" (Greek in Italy project) |
| **Celtic** | | |
| Gaulish | Gaul, Helvetii, Vindelici | Still written beside Latin in the time of the mod (Mullen and Ruiz Darasse 2020, p. 767). The last text is of the 3rd or 4th c. (p. 758) |
| Noric | Noricum | Known almost only from names. Latin, Celtic and local ones can often not be told apart, but Celtic names are by far the most common (Prósper 2018, p. 109). A pot of the 2nd or 3rd c. from Ptuj names a man, Artebudz, and a god, Brogdos (Eichner et al. 1994) |
| British | Britain | Close to Gaulish: northern Gaul may have been nearer in language to southern Britain than to southern Gaul (Mullen and Ruiz Darasse 2020, p. 751). Tacitus agrees: "The languages of the two nations do not greatly differ" (Agricola 11) |
| Caledonian | Northern Britain | The later Pictish, a "northern sibling of British Celtic" (Stifter and White 2023, p. 206) |
| Irish | Ireland | Only a few place names are older than the first inscribed stones of about AD 400 (Stifter 2020, pp. 857, 861). Other languages may have been spoken in Ireland too (p. 858). Schrijver thinks that Irish came to Ireland only in the 1st c. AD (Stifter and White 2023, p. 210) |
| Celtiberian | Inner Spain; names also in Cantabria and Asturia | Last texts in the 1st c. AD (Beltrán and Jordán 2020, pp. 636, 638). In 25 AD a peasant of Termes still cried out "in the language of his country" (Tacitus, Annals 4.45) |
| Galatian | Ancyra, Gordium, Tavium | No texts, only names. Celtic names stayed common until the later 1st c. AD and disappear in the 3rd c. (Coşkun 2012, p. 51) |
| **Germanic** | Germania, Scandinavia, Bastarnae | One language with dialects. The language of the oldest inscriptions, from the 2nd c. on, is "remarkable for its uniformity" (Looijenga 2020, pp. 820, 824). About AD 1 it began to split into branches (McColl et al. 2026, p. 1022) |
| **Other Indo-European languages** | | |
| Lusitanian | Lusitania, Gallaecia | A few inscriptions and many names, 2nd c. BC to about 2nd c. AD. The names of Gallaecia agree with it (Wodtko 2020, p. 690) |
| Dacian | Dacia, Moesia | Spoken north of the Danube and in Moesia, closely related to Thracian. Whether it was a language of its own cannot be decided (Sowa 2020, pp. 796-798) |
| Thracian | Thrace | Spoken into Roman times (Sowa 2020, p. 790), but people wrote Greek (p. 802). The names of Thrace and Dacia form different groups (Dana 2020, p. 62) |
| Illyrian | Dalmatia, Pannonia, Dardania | A collective word. Not one text in a native language has been found (Falileyev 2020, p. 897). The names form three groups (p. 900) or four (Grbić 2016, p. 58). Dardania was "extremely mixed", with Thracian names in the east and Illyrian ones in the west (p. 904) |
| Phrygian | Phrygia | Inscriptions of the 1st to 3rd c. (Vassileva 2006), found as far as Iconium (Labarre et al. 2015, p. 102) |
| Pisidian | Southern Anatolia | Still spoken in the 2nd and 3rd c. AD, south-east of Lake Eğirdir. About 35 texts are published (Labarre et al. 2015, p. 102) |
| Lycaonian | Iconium | No text is known, only names, for example Kamata on a gravestone of the imperial period (Alkan 2014, p. 52). The people of Lystra still shout in Lycaonian (Acts 14:11) |
| Cappadocian | Cappadocia | Still spoken at the end of the 4th c., but nothing written in it is known (Panichi 2018, after the review) |
| Paphlagonian ? | Pompeiopolis | No text is known, only names. Some of them resemble names of the older Kaška people (Demir and Aydoğan Demir 2024, p. 76) |
| Armenian | Armenia | Full of Parthian words, because Parthian was "the language of culture and administration" there (Meyer 2016, p. 13 of the manuscript) |
| Baltic ? | Aestii | "More resembles the British" (Tacitus, Germania 45). The Sudini, a tribe of the Aestii, count as Balts (Jovaiša 2025) |
| Unknown | Venedi | No word of their language is known. Tacitus does not know where they belong (Germania 46). Many archaeologists see in them the forefathers of the Slavs, whom they look for on the middle and upper Dnieper (Kazanski 2020; Kara 2022, p. 83). Others think that their name came from the Veneti of Gaul (Shuvalov 2022, pp. 211-212). The first reliable report on the Slavs is of 551: Jordanes says that all of them were once called Veneti (Kara 2022, p. 84) |
| **Iranian** | | |
| Sarmatian | Steppe, Dahae, Crimea | Ancient texts keep only one word of it, the war cry *marha*; the rest are names (Dan 2017, p. 101). Most of them stand in Greek inscriptions of the Roman period, for example Baiorasp(os) in Tanais, "with ten thousands of horses" (Schmitt 2018, p. 79). The languages of the steppe cannot be told apart with certainty (Dan 2017, pp. 101-102), and most of the Dahae spoke much like the Sarmatians (Suleimanov 2021, p. 61). The older Scythian is clearly related to today's Ossetic (Schmitt 2018, p. 77) |
| Khwarezmian | Khwarezm | Eastern Iranian, on coins from the 2nd c. on (Pandey 2018) |
| Parthian | North-eastern Iran | Closest to Bactrian, and perhaps to Sogdian (Korn 2016, pp. 415, 418) |
| Median, Persian, Bactrian, Sogdian | Rest of Iran, Bactria, Sogdiana | Neighbours influenced each other. The old division into a western and an eastern branch no longer holds (Korn 2016, p. 418; Korn 2019, p. 249) |
| **Semitic** | | |
| Aramaic | Syria, Judea, Mesopotamia | Everyday language, beside Greek in the cities (Gzella 2015). Josephus wrote his War first in "the language of our country" for readers up to Babylon and Adiabene (War, preface 1-2). At Hatra 44 % of the 376 known names are Aramaic, 28 % Arab, 8 % Iranian and 2 % Greek (Marcato 2018, p. 140) |
| Punic | Coast of Tunisia and Libya | Spoken there until late antiquity (Conant 2023, p. 40) |
| Old Arabic | Nabataeans, desert east of Syria | The Nabataeans spoke it but wrote Aramaic (Al-Jallad 2020, p. 40). A newer study concludes that Aramaic was spoken in the kingdom too (Suchard 2023, p. 8 of the online version). Their personal names are mostly Arabic: in a sample, those of 127 out of 140 persons (p. 4) |
| North Arabian | Hijaz, Gerrha | Collective word for several languages that are not Arabic: Dadanitic at Dadan (Al-Jallad 2020, p. 46), Hasaitic in eastern Arabia, so probably at Gerrha (p. 48) |
| Sabaic | Saba, Himyar, Najran | The local language of Himyar (Hatke 2022, p. 43). One of the four main forms of Ancient South Arabian, beside Minaic, Qatabanic and Hadramitic (Nebes and Stein 2008, summary) |
| Hadramitic | Hadramawt | Sister of Sabaic (Nebes and Stein 2008, summary) |
| Ge'ez | Axum | Common language of the kingdom, known from later inscriptions (Hatke 2022, p. 44). The ruler knew Greek (Periplus 5) |
| **Egyptian, Libyan and Cushitic** | | |
| Egyptian | Egypt | Greek was the language of the state, but Egyptian contracts (Demotic) were still written under Rome (von Lieven 2018, pp. 340-341) |
| Libyan | Africa from the Atlantic to Egypt | Early Berber languages, spoken outside the Latin and Punic areas (Conant 2023, p. 40) |
| Garamantian ? | Fazzan | Written in Libyan letters (Mattingly and Sterry 2020, p. 22), mostly unread. Either Libyan or a Saharan language related to Songhay or Teda (Blench, after Wikipedia: Garamantes). Berber languages spread over much of the Sahara, but the Teda in the south-east kept their own (Mattingly and Sterry 2020, pp. 20-21). The Tuareg, who live there today, spread only later (Blench 2019, summary) |
| Blemmyan | Eastern Desert | Early form of today's Beja (Cooper 2020, abstract; Rilly 2020, note 118) |
| Cushitic ? | Avalites, Horn of Africa | No text. Speakers of East Cushitic, the branch of Somali and Afar, are thought to have settled the Horn between about 3000 BC and the turn of the era (Ehret, after Hussein 2023, p. 5) |
| **Other families and isolated languages** | | |
| Aquitanian | Aquitania south of the Garonne, Vascones | Closely related to Basque, which is still spoken there (Gorrochategui 2020, p. 724). Bordeaux was Gaulish (p. 728) |
| Iberian (Spain) | East coast, only as second language | The latest texts are mostly from the time of Augustus, a few from the 1st c. AD (Moncunill and Velaza 2020, p. 593) |
| Raetic | Tyrol | Related to Etruscan (Salomon 2020, pp. 264-265). Last texts in the late 1st c. BC (pp. 269-270) |
| Iberian (Georgian) | Kartli | Nobles wrote Greek and Aramaic; no text in a Caucasian language is older than the 5th c. (Preud'homme 2019, p. 55) |
| Albanian (Udi) | Aghwank | Closely related to today's Udi (Gippert and Schulze 2023). Other languages were spoken in the kingdom as well (Bais 2023, section 3) |
| Colchian ? | Colchis | The tribes of the coast are thought to be related to today's Abkhazians, Svans or Megrelians (Karasiewicz-Szczypiorski 2025) |
| Dido ? | Diduroi | Guessed from today's Dido (Tsez) language in Dagestan. Mouraviev takes the Diduri, whom Pliny names near Albania (6.29), for the Dido (after Preud'homme 2019, p. 22, note 42) |
| Maeotian ? | Maeotians, Achaei, Zygi | Perhaps related to Circassian. Hints are the name of a tribe (Chandrasekaran 2013, p. 98) and strange words on Greek vases (pp. 100-101) |
| Elymaean ? | Susa, Elymais | They wrote Aramaic (Wikipedia: Elymais) in a script close to that of the Parthian chancery (Häberl 2006, abstract). The old Elamite language may still have been spoken: a language of early Islamic times is seen as its last remnant (van Bladel 2021, abstract) |
| Meroitic | Kush | Written since the 2nd c. BC (Rilly and de Voogt 2012, p. 6). Related to Nubian (Rilly 2020) |
| Nubian ? | Nubae | The Noba are "the ancestors of the Nubians of later days" (Rilly and de Voogt 2012, p. 3) |
| Finnic ? | Fenni | Tacitus says nothing about their language (Germania 46). Early Sámi was then spoken in southern Finland and Karelia and reached Lapland only about AD 300-800 (Aikio 2012, p. 63). Early Finnic was perhaps spoken on the southern shore of the Gulf of Finland (Aikio 2006, p. 42) |

## 5. The 20 cultures of the game

| Culture | Factions | Verdict | Names in |
|---|---|---|---|
| Dacian | Getai | Keep | Dacian |
| Britonic | Dumnones, Corieltauvi, Brigantes, Ebdani | Keep. The Irish Ebdani live like Britons but need Irish names | British; Ebdani: Irish |
| Caledonian | Kaledonoi, Piktoi | Keep | Caledonian; British names are close enough |
| Sarmatian | Sauromatae, Sirakoi, Iazyges; new: Dahae | Keep, with a new name list | Sarmatian |
| Germanic | Fris, Leugoz, Markommanoz, Rygir, Coadui, Batava, Heruli, Teutones, Geloni | Keep. The Geloni stay here too, see [below](#the-geloni-neither-scythian-nor-slavic) | Germanic; Geloni: also Sarmatian |
| Caucasian | Hayastan, Kartli, Aghwank, Kolcha, Diduroi | **Split.** Hayastan becomes Armenian. The others stay together, but every kingdom has its own language | Hayastan: Armenian; Kartli: Iberian; Aghwank: Albanian; Kolcha: Colchian; Diduroi: Dido |
| Parthian | Parthaion | Keep. Its text says "You are a Persian", but the Persians were only one of the peoples under the Parthians | Parthian |
| Roman | Imperium Romanum, parties of the civil war, Rebelles | **Keep for the Latin-speaking lands only.** Today it also covers Gauls, Hispani, Illyrians, Thracians, Anatolians and Punic towns | Latin |
| Judean | Yehuda, Rebelles Iudaicus | Keep. Gaza and Caesarea were "Grecian" cities (Josephus, War 2.6.3, 2.13.7), Sidon was Syrian | Aramaic and Hebrew |
| Bosporan | Bosporus | Keep, with Greek names first | Greek, then Sarmatian |
| Arab | A'rab, Nabatu, Gerrha, Qaydar | Keep, with a new name list | Old Arabic; Gerrha: Hasaitic |
| Berber | Gaetuli, Baquates, Autololes | Keep. The word is modern; writers of the time say Numidians, Moors or Gaetuli. The Nasamones belong here | Libyan |
| Garamantian | Garamantes, Nasamones | Keep for the Fazzan only. The Nasamones live far away on the coast of the Syrtis (Pliny 5.33) and are Libyans | Unknown; Nasamones: Libyan |
| Meroitic | Medewi | Keep | Meroitic |
| Saka | Dahae | **Becomes Sogdian,** and the Dahae go to the Sarmatians, see [below](#the-saka-culture-becomes-sogdian-and-the-dahae-sarmatian) | Sogdian |
| Syrian | Osrhoene | Keep, with a new name list. Babylonia belongs here too | Aramaic, with Arab and a few Iranian names |
| Egyptian | Remetjw-men-Maat | Keep | Egyptian; Greek for officials |
| Greek | none | Keep. Alexandria, Antiochia, Cyrene, Byzantium and others belong here | Greek |
| Southern Semitic | Axum, Himyar, Hadramawt, Ma'in | **Rename to South Arabian.** "Semitic" is a language family to which Arabs, Syrians and Judeans belong as well. Other texts of the game already say "South Arabian". Axum gets its own culture | Himyar: Sabaic; Hadramawt: Hadramitic; Ma'in: Minaic; Axum: Ge'ez |
| Cushitic | Blemmyes | **Rename to Blemmyan.** "Cushitic" is a language family too, not a people. Other texts of the game already say "Blemmyan" | Blemmyan |

### The Geloni: neither Scythian nor Slavic

In the code this faction is called "slavic", and its text in the game calls the Geloni "an ancient Scythian people". Neither fits AD 50-70.

- **The text describes another time.** It speaks of the 6th century BC and follows Herodotus. His town of Gelonus is mostly looked for in the great hill-fort of Bilsk in Ukraine, mainly because of its size, but there is no good reason to trust his numbers (Bilynskyi 2025, p. 7). Pliny (4.88) and Ptolemy (3.5.10) still list the Geloni, beside other old names from books. Nothing shows that the people still existed in the time of the mod.
- **There were no Slavs yet.** The first reliable report on them is of 551, and in the 6th c. they are clearly formed (Kara 2022, pp. 66, 84). Old DNA fits this: large groups of newcomers from eastern Europe reached the Balkans, Austria, Poland and the Volga between AD 500 and 900 (Gretzinger 2026, p. 38). Many archaeologists see their forefathers in the Venedi (Kazanski 2020). Others think that the Venedi got their name from the Veneti of Gaul, or that they were a people of their own before the Germans (Shuvalov 2022, pp. 211-212; Kazanski 2020b, p. 143, on Wołągiewicz). So there may have been forefathers, but no Slavs.
- **A Germanic people mixed with Sarmatians fits the place very well.** The town stands in the west of today's Belarus, between Germans and Sarmatians. Tacitus describes two such peoples nearby. The Bastarnae are "like Germans in their language, mode of life, and in the permanence of their settlements", but through the marriages of their chiefs they become like the Sarmatians. The Venedi "have borrowed largely from the Sarmatian character", yet he counts them with the Germans, because they have houses, carry shields and go on foot (Germania 46). The troops of the game show the same mix: Germanic shields and spears, Sarmatian helmets and scale armour.
- **It stays a guess.** Tacitus speaks of the neighbours, not of the Geloni. And the hill-forts of the forests a little further north and east are ascribed to the ancestors of the eastern Balts (Lang 2018, p. 16).

**Proposal:** the culture stays Germanic, and so do troops and equipment. The names become Germanic, those of the nobles partly Sarmatian. For the people there are three possible names:

| Name | For it | Against it |
|---|---|---|
| **Geloni** (as today) | Nothing to change, and Ptolemy puts the name into this forest region | A name from old books |
| **Bastarnae** | The mix is described for them, and they were well known in the time of the mod | They lived almost 500 km further south. The town would have to move and would leave a hole in the north |
| **Venedi** | At home in these forests, and known to Pliny (4.97), Tacitus and Ptolemy | Their language is unknown, and many players would take them for Slavs |

Keeping "Geloni" is the smallest change. In any case "Slavic Raiders" and King "Karovit" need new names, for example "Gelonian Raiders" and **Deldo**, after a king of the Bastarnae who fell against Rome in 29 BC (Cassius Dio 51.24). The text needs a new beginning, for example: "The Geloni live in the forests between the Germanic tribes and the Sarmatians. Old books know their name, but little is said about them. Like their neighbours, the Bastarnae, they speak and build like the Germans, while their nobles take wives, horses and armour from the Sarmatians."

### The Saka culture becomes Sogdian, and the Dahae Sarmatian

The equipment of this culture is good. Only its name points to the wrong time and the wrong people: "Saka" is what the Persians called all Scythians (Schmitt 2018, p. 78), and King Skunkha with his "Saka with pointed hats" was a prisoner of Darius, more than 500 years before the mod (Olbrycht 2015, p. 270).

- **The lamellar armour** most likely goes back to the bone plaque from **Orlat**, a cemetery near Samarkand, found in 1981. It belonged to the belt of a nomad of Kangju, a people "along the borders of Sogdiana in the 1st-2nd century A.D." (Ilyasov 2012, p. 127). Others date it between the 1st c. BC and the 1st c. AD (Olbrycht 2024, p. 137). Its armoured riders are compared with the cataphracts of the Dahae, Sarmatians and Parthians (Suleimanov 2021, p. 64). So the armour fits the period, and its place is Sogdiana.
- **The pointed hats are no anachronism.** On clay figures of Sogdiana, men in caftans and tall pointed caps appear after the turn of the era, and this cap (*kuloh*) is traditional for Sogdians and Saka alike (Omelchenko 2021, pp. 268, 273). A plate with the dress of Sogdian men of the 1st to 3rd c. shows seven kinds of headgear, and five of them are pointed (Yatsenko 2003, plate 4, after Meshkeris).
- **The Dahae fit the Sarmatians.** "Almost all scholars believe in the common origin of the Dahae and the Sarmatians, and the unity of their material culture" (Suleimanov 2021, p. 61). Their graves are very much like those of the southern Urals (Olbrycht 2015, p. 272).

**Proposal:**

1. **The culture "Saka" becomes Sogdian.** It keeps its troops, hats and armour. Only names and texts change. No numbers move, so old savegames do not break.
2. **The Dahae get the Sarmatian culture** with its troops and names (in new games only). Their camp needs another name, because Kath was the capital of Khwarezm and is known only from Islamic times (Borjian 2013). One possible name is **Asaak**, "in which Arsaces was first proclaimed king" (Isidore, Parthian Stations 11). His family, the kings of Parthia, came from the Dahae (Olbrycht 2015, p. 258). The town itself can stay where it is.
3. **The Sogdians become a new small faction** with the town Marakanda (Samarkand), a king and raiders. The best place is at (290, 98), see [map_proposals.md](map_proposals.md#4-new-settlements). A good name for the king is **Ashtat**. It stands on silver coins of a ruler of Samarkand, probably of the 1st to 3rd c., though the reading is not quite certain (Lurje 2010, pp. 112-113). The same book has more than 1,600 Sogdian names and is free online. Most of them are of the 4th c. or later (pp. 6-9). King "Skunxa" and the names with "Saka" and "Sacae" have to go. Like every new faction, this needs a new game.

If a new faction is too much work, points 1 and 2 also work alone. The Sogdian culture then belongs to mercenaries and raiders only.

## 6. Missing cultures

| Culture | Settlements | Own faction? | Names in |
|---|---|---|---|
| Armenian | 15 | Hayastan, with 10 lords | Armenian |
| Aksumite | 3 | Axum, with 4 lords | Ge'ez |
| Gallic | 25 | no | Gaulish, Noric |
| Hispanic | 12 | rebels (Rebelles Hispanicus) | Celtiberian, Lusitanian, Aquitanian |
| Anatolian | 10 | no | Galatian, Phrygian, Cappadocian and others, many Greek |
| Punic | 9 | no | Punic |
| Illyrian | 8 | rebels (Rebelles Illyrius) | Illyrian |
| Thracian | 7 | no | Thracian |

- **First Armenian and Aksumite,** because two kingdoms with lords wait for them.
- **Then Gallic,** because it is the largest.
- **The others can wait.** The province labels already say "Iberian", "Illyrian", "Thracian" or "Galatian". Anatolian, Hispanic and Illyrian are also the weakest choices: each is a group of several peoples that are too small for a culture of their own.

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
| Sarmatian | 1 | Kath (Saka) |

**These 90 need a culture that the game does not have.** Only Avalites can stay as it is: one settlement is not worth a culture.

| Should be | Number | Settlements (culture today) |
|---|---|---|
| Gallic | 25 | Augusta Vindelicorum, Augustodunum, Augustonemetum, Avaricum, Biolindum, Brigantium, Burdigala, Cenabum, Condivincum, Divodurum, Durocortorum, Iuvavum, Juliobona, Lutetia, Nemetacum, Noviomagus, Novioregum, Sigidun, Teurnia, Treverorum, Veldidena, Vindobona, Virunum, Viviscus, Vorganium (Roman) |
| Armenian | 15 | Alashkert, Amazari, Amida, Arsamosata, Artaxata, Hara, Naxouna, Olana, Randea, Sangara, Satala, Tigranocerta, Zarehavan, Zoaranda (Caucasian); Tushpa (Parthian) |
| Hispanic | 12 | Aquae Tarbellicae, Araceli, Augusta, Cecilionicum, Eburobritium, Egitania, Felicitas Julia, Limia, Paesici, Segobriga, Vendella, Venictia (Roman) |
| Anatolian | 10 | Amasia, Amorium, Ancyra, Eumenia, Gordium, Iconium, Komana, Melitene, Pompeiopolis, Tavium (Roman) |
| Punic | 9 | Hadaura, Hadrumetum, Leptis Magna, Thapsus (Roman); Sicca Veneria, Siptimunicia, Utica (Berber); Garbia, Sabratha (Garamantian) |
| Illyrian | 8 | Doclea, Heraclea, Mursa, Ratiaria, Segestica, Singidunum (Roman); Lissus, Scodra (Greek) |
| Thracian | 7 | Durostorum, Naissus, Nicopolis, Orestia, Philippopolis (Roman); Plotinopolis, Serdica (Greek) |
| Aksumite | 3 | Adulis, Axum, Koloe (Southern Semitic) |
| Barbaroi | 1 | Avalites (Southern Semitic) |

`python tools/culture_maps/draw_maps.py --list` prints all 447 settlements with id, province, culture today, culture and languages. The tables use the names of today; [map_proposals.md](map_proposals.md) proposes better names for some of them.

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
| `saka` | Saka | Saka rulers of north-western India, for example Nahapana, Bhumaka and Aspavarma (in the list with the ending -e) | **No** for Sogdians, and not for the Dahae either |
| `roman` | Roman, and every culture without a list | Latin names | Yes for Romans |
| `dacian`, `germanic`, `greek`, `hebrew`, `berber`, `egyptian` | own culture | Right language, but not checked name by name | Yes. The Germanic names are probably too late, like those of the lords |

### Proposal

1. **Give every faction a name language.** The culture sets the default. Only these factions differ from it: Ebdani, Hayastan, Kartli, Aghwank, Kolcha, Diduroi, Axum, Gerrha, Nasamones. One small script can do this, if the script for names also gets the faction. It needs no new culture and moves no numbers.
2. **Replace the worst lists first:** Sarmatian, then Arab and Syrian. After that Parthian, Sogdian, Georgian and Albanian, Irish, Ge'ez and Blemmyan. The Armenian and South Arabian lists already exist under other names. One Arabic list fits the desert tribes and the Nabataeans. For Syria and Osrhoene there are free lists of names from Hatra (Marcato 2018) and Palmyra, for the Sogdians the book of Lurje (2010).
3. **Correct the 40 settlements** of section 7.
4. **Rename three cultures** (Sogdian, South Arabian, Blemmyan) and correct their texts and that of the Geloni.
5. **Then decide about new cultures.** Lists for Gaulish, Thracian, Illyrian, Punic and the languages of Spain and Anatolia are needed only then.

Two details to decide with it:

- A household slave is named after the culture of the player, not after the slave's own people.
- For Colchian and Dido hardly any names of the time are known. Georgian names are the nearest for Kolcha, Albanian names for the Diduroi.

Where to look for names in each language: [research_sources.md](research_sources.md#where-to-begin-for-each-culture).

## 9. How the maps are made

- `python tools/culture_maps/draw_maps.py` draws these two maps and the maps of [map_proposals.md](map_proposals.md) in about half a minute. It needs Pillow and numpy.
- `tools/culture_maps/data.py` holds every decision: cultures, languages, the default of each province, all exceptions, and the named peoples. To correct something, change it there and draw the maps again. The script names every settlement and province that is missing there.
- Coasts, rivers, mountains and settlements come from the campaign map of the game, so the maps fit the mod and not a real atlas.
- A town that stands in the wrong region of the game map (see [section 11](#11-slips-in-the-game-data)) gets the culture of that region, not of the real town.
- The land belongs to the nearest settlement or named people. Mountains and water count as longer ways. Land far from all of them stays pale.
- Peoples without a settlement stand where writers of the 1st c. AD and modern works place them; `data.py` names the source of each. Their real position was converted to the game map with 96 towns from Pleiades. A test with 126 other settlements gave a mean error of 9 map units, about 90 km. So the borders are only approximate.
- Every settlement has one culture, one main language and at most one second language. Reality was more mixed, above all in cities, ports and border regions.

## 10. What is uncertain

- **Ten languages with a "?"** on the map: Baltic, Garamantian, Cushitic of the Horn, Colchian, Dido, Maeotian, Elymaean, Nubian, Finnic and Paphlagonian. For them the colour shows only a possible family. For the language of the Venedi not even that can be said.
- **Ireland:** it is not certain that Irish was already spoken there in the 1st c.
- **Dacian and Thracian:** research cannot decide whether they are two languages or two dialects (Sowa 2020, pp. 796-798). The names differ, so the map keeps them apart.
- **"Illyrian", "Sarmatian", "Maeotian" and "North Arabian"** are collective words for several peoples and languages. Greeks, Romans or modern scholars put them together.
- **The Aquitani** stand between Gaul and Spain. The south-west of Gaul had a mixed culture in which the ties to the Celts of the continent prevail, but the land from the Landes to the Pyrenees had a strong character of its own (Gardes et al. 2020, pp. 257, 261). The map puts it with Hispanic because of its language and its neighbours, the Vascones.
- **Khwarezm** stands with the Sogdians only because both obeyed the kings of Kangju. It had its own language (Pandey 2018).
- **Ma'in** had probably ceased to be a kingdom when the mod begins: it disappears about AD 1-50, and its last known kings ruled until about 1 BC (Arbach and Schiettecatte 2020, p. 271). The people were still there: about AD 70 a Minaean owned houses and fields in the two old towns, Qarnaw and Yathill (p. 268).
- **Peoples that left no writing** are known from graves, houses and names, and from Greeks and Romans who looked at them from outside.
- **Not every book could be opened.** "(after the review)", "(abstract)" and "(summary)" say what was read instead. The books themselves are on the [list of wanted works](research_sources.md#wanted-works-that-could-not-be-read).

## 11. Slips in the game data

Found on the way and not changed:

- **Province label:** Cyrene and its region are shown as "Garamantian" (`subculture_african_cyrenaican`). "Greek" would be right for the cities.
- **Provinces:** Tocolisda lies in Morocco but belongs to Africa. Tavium and Komana belong to Syria, Iconium to Cilicia. All three towns lie in inner Anatolia.
- **Names run together:** "AccoAddedomarus" in the British list and "BagayashBayad" in the Persian list are two names each.
- **Doubled names:** 12 Saka women's names stand in the list twice, the second time with an A at the end ("KhanaA").
- **Places in the wrong region:** Brigetio and Narona lie in Dacia, Sirmium among the Coadui, Kerman in Mesopotamia. Ratiaria lies west of Viminacium in Pannonia; the real town stood east of it on the Danube, in Moesia ([Pleiades](https://pleiades.stoa.org/places/207376)). Durostor and Durostorum, Toms and Tomis are the same place twice. Zinkekara and Aghrom Nodharif stand on ground that the game itself calls "Unpassable Desert". Better names and places: [map_proposals.md](map_proposals.md).
- **Text of the Saka culture:** "Yasak" is the law of the Mongols under Genghis Khan (Wikipedia: Yassa).

## 12. Sources

**Which sources count**

1. Modern research comes first. Every work below was opened, and the page given in the text was read.
2. An ancient writer is used only if he wrote in or near the period: Mela (about AD 43), the Periplus (about AD 50), Pliny (AD 77), Josephus (from about AD 75), the Acts (late 1st c.), Tacitus (from AD 98) and Dio Chrysostom (about AD 100). Isidore (between 26 BC and AD 77), Ptolemy (about AD 150) and Cassius Dio (early 3rd c.) only help with names and places.
3. Strabo, Caesar and everything older are not used. They describe the peoples one to six centuries before the mod, and Strabo often copied still older books. Relying on him for the "barbarians" of his own time is already "a risky matter" (Džino 2008, p. 377). They are only named where a name list of the game took its names from them ([section 8](#8-names-that-fit-the-language)).
4. "(after the review)", "(abstract)", "(summary)" and "(Wikipedia)" mean that only this was read, not the work itself.
5. Works that could not be opened are on the [list of wanted works](research_sources.md#wanted-works-that-could-not-be-read).

**Modern works**

PH 20 stands for the journal Palaeohispanica 20 (2020), a survey of all old written languages of western Europe, open access.

- D. Q. Adams, A Dictionary of Tocharian B (Amsterdam 1999), https://aeb.win.tue.nl/natlang/ie/tochB.html
- Y. Adler on ritual baths and stone vessels, in: S. Fine and A. Koller (eds.), Talmuda de-Eretz Israel (Berlin 2014); review: https://bmcr.brynmawr.edu/2015/2015.04.27/
- A. Aikio, "On Germanic-Saami Contacts and Saami Prehistory", Journal de la Société Finno-Ougrienne 91 (2006), pp. 9-55, https://doi.org/10.33340/susa.81944; "An Essay on Saami Ethnolinguistic Prehistory", in: R. Grünthal and P. Kallio (eds.), A Linguistic Map of Prehistoric Northern Europe (Helsinki 2012), pp. 63-117, https://doi.org/10.33341/sus.1918.3233
- A. Al-Jallad, "Pre-Islamic Arabic" (2020), pp. 37-55, https://doi.org/10.5281/zenodo.3744503
- M. Alkan, "Some Isaurian and Lycaonian Inscriptions in the Museum of Karaman", Gephyra 11 (2014), pp. 51-63, https://dergipark.org.tr/en/pub/gephyra/article/194069
- N. J. Andrade, Syrian Identity in the Greco-Roman World (Cambridge 2013); review: https://bmcr.brynmawr.edu/2015/2015.01.22/
- M. Arbach and J. Schiettecatte, "La chronologie du royaume de Maʿīn (VIIIe-Ier s. av. J.-C.)", in: Arabian Antiquities. Studies Dedicated to Alexander Sedov (2020), pp. 233-284, https://hal.science/hal-03043012
- M. Bais, "Caucasian Albania in Greek and Latin Sources", in: J. Gippert and J. Dum-Tragut (eds.), Caucasian Albania. An International Handbook (Berlin 2023), from p. 3, https://hdl.handle.net/11573/1686705
- T. Bekker-Nielsen (ed.), Space, Place and Identity in Northern Anatolia (Stuttgart 2014); review: https://bmcr.brynmawr.edu/2015/2015.04.32/
- F. Beltrán Lloris, "El final de las lenguas y de las culturas epigráficas paleoeuropeas", PH 20, pp. 167-196, https://doi.org/10.36707/palaeohispanica.v0i20.397
- F. Beltrán Lloris and C. Jordán Cólera, "Celtibérico", PH 20, pp. 631-688, https://zaguan.unizar.es/record/147064/files/texto_completo.pdf
- O. O. Bilynskyi, "Processes of Early Iron Age Urbanisation in the Eastern European Forest-Steppe: Introduction to the Topic", Arheologia 2025, no. 2, from p. 5, https://arheologia.com.ua/index.php/arheologia/article/download/412/422
- R. Blench, "The Linguistic Prehistory of the Sahara", in: M. C. Gatto et al. (eds.), Burials, Migration and Identity in the Ancient Sahara and Beyond (Cambridge 2019), pp. 431-463 (summary), https://doi.org/10.1017/9781108634311.014
- H. Borjian, "Kāṯ", Encyclopaedia Iranica XVI 2 (2013), pp. 119-121, https://www.iranicaonline.org/articles/kat-city/
- S. Chandrasekaran, "Identifying the Tribes of the Eastern Black Sea Region", in: M. Manoledakis (ed.), Exploring the Hospitable Sea (Oxford 2013), pp. 95-117, https://www.abkhazworld.com/aw/Pdf/Chandrasekaran_2013_Identifying_the_tribes_of_the_Eastern_Black_sea_region.pdf. Her pp. 100-101 follow A. Mayor, J. Colarusso and D. Saunders (2012)
- T. Chezum, On the Endurance of Indigenous Religious Culture in Ptolemaic and Roman Egypt (PhD Oxford 2014), https://ora.ox.ac.uk/objects/uuid:d6bee2aa-49a5-42db-9617-394ea1f73cf5
- J. Cooper, "A Nomadic State? The 'Blemmyean-Beja' Polity of the Ancient Eastern Desert", Journal of African History 61.3 (2020), pp. 383-407 (abstract), https://doi.org/10.1017/S0021853720000602
- A. Coşkun, "Intercultural Anthroponomy in Hellenistic and Roman Galatia", Gephyra 9 (2012), pp. 51-68, https://dergipark.org.tr/en/download/article-file/172212
- A. Dan, "The Sarmatians: Some Thoughts on the Historiographical Invention of a West Iranian Migration", in: F. Wiedemann, K. P. Hofmann and H.-J. Gehrke (eds.), Vom Wandern der Völker (Berlin 2017), pp. 97-134, https://shs.hal.science/halshs-01615459
- A. C. D'Andrea et al., "The Pre-Aksumite Period: Indigenous Origins and Development in the Horn of Africa", Azania 58.3 (2023), pp. 329-392, read as manuscript, https://repositori.upf.edu/bitstreams/c8680c9a-b4d8-4205-87d1-64c73d1d1e8c/download
- D. Dana, "Les noms d'assonance thrace : des miroirs culturels" (2020), pp. 61-79, https://hal.science/hal-03066597
- D. Dantas, "Britons in Blue", Studia historica. Historia antigua 41 (2023), e31320, https://doi.org/10.14201/shha31320
- O. Demir and S. Aydoğan Demir, "Paphlagonian Rulers in Ancient Literature", TAD 43/76 (2024), pp. 75-103, https://dergipark.org.tr/en/download/article-file/3492201
- L. Denain, "Le costume gaulois féminin", Bulletin de l'AFEAF 41 (2023), pp. 31-34, https://hal.science/hal-04991464
- N. Dimitrova, "Inscriptions and Iconography in the Monuments of the Thracian Rider", Hesperia 71 (2002), pp. 209-229, https://www.ascsa.edu.gr/uploads/media/hesperia/3182007.pdf
- D. Džino, "'The people who are Illyrians and Celts': Strabo and the identities of the 'barbarians' from Illyricum", Arheološki vestnik 59 (2008), pp. 371-380, https://ojs.zrc-sazu.si/av/article/view/8194
- H. Eichner, J. Istenič and M. Lovenjak on a pot with an inscription from Ptuj, Arheološki vestnik 45 (1994), https://ojs.zrc-sazu.si/av/article/view/8949
- U. Ellerbrock and S. Winkelmann, Die Parther (Darmstadt 2012); review: https://bmcr.brynmawr.edu/2013/2013.06.19/
- A. Falileyev, "The Silent Europe", PH 20, pp. 887-919, https://doi.org/10.36707/palaeohispanica.v0i20.372
- J.-L. Fournet, "Le désert Oriental dans l'Antiquité tardive" (2018), https://hal.science/hal-01991135
- V. Francigny, "Death and Burial in the Kingdom of Meroe", in: The Oxford Handbook of Ancient Nubia (2021), pp. 589-603, https://shs.hal.science/halshs-03070236
- P. Gardes et al., "De la Garonne aux Pyrénées : identité(s) culturelle(s) du sud-ouest de la France au second âge du Fer", in: G. Pierrevelcin, J. Kysela and S. Fichtl (eds.), Unité et diversité du monde celtique (2020), pp. 243-261, https://shs.hal.science/halshs-03262150
- J. Gippert and W. Schulze, "The Language of the Caucasian Albanians", in: J. Gippert and J. Dum-Tragut (eds.), Caucasian Albania. An International Handbook (Berlin 2023, open access), https://doi.org/10.1515/9783110794687
- J. Gorrochategui, "Aquitano y Vascónico", PH 20, pp. 721-748, https://doi.org/10.36707/palaeohispanica.v0i20.405
- D. Grbić on the native names of Dalmatia, Rhesis 7.1 (2016), pp. 56-65, https://ojs.unica.it/index.php/rhesis/article/download/5594/5463
- J. Gretzinger, "The Dead don't speak: Connecting language and ancient DNA" (Reichert Verlag 2026), from p. 25, https://reichert-verlag.de/de/file/9783752003659_003.pdf
- Greek in Italy, research project, University of Cambridge, https://www.classics.cam.ac.uk/research/projects/greek-in-italy
- H. Gzella, "Aramaic, the English of the Levant in Antiquity" (2015), https://bibleinterp.arizona.edu/articles/2015/01/gze398010
- C. G. Häberl, "Iranian Scripts for Aramaic Languages: The Origin of the Mandaic Script", Bulletin of the American Schools of Oriental Research 341 (2006), pp. 53-62 (abstract), https://doi.org/10.1086/basor25066933
- M. Halamus, "Royal Tamga Signs and Their Significance for the Epigraphic Culture of the Bosporan Kingdom", Arts 13.3 (2024), 95, https://doi.org/10.3390/arts13030095
- G. Hatke, "Religious Ideology in the Gəʿəz Epigraphic Corpus from Yemen", Rocznik Orientalistyczny 75.2 (2022), pp. 43-102, https://doi.org/10.24425/ro.2022.143574
- C. Hinker, "The 'Warrior Grave' from Rassach (Austria) Reconsidered", Fundberichte aus Österreich 63 (2024), pp. 106-127, https://austriaca.at/0xc1aa5572_0x0041def6.pdf
- M. K. Holst et al., "Direct evidence of a large Northern European Roman period martial event and postbattle corpse manipulation", PNAS 115.23 (2018), pp. 5920-5925, https://pmc.ncbi.nlm.nih.gov/articles/PMC6003345/
- F. Hunter and M. Carruthers (eds.), Iron Age Scotland: ScARF Panel Report (2012), https://scarf.scot/wp-content/uploads/sites/15/2015/12/ScARF%20Iron%20Age%20Sept%202012.pdf
- S. M. Shidad Hussein, "Social and Economic Developments in Pre-Islamic Somalia: Introducing African-Arabian-Mediterranean Interaction" (2023), https://doi.org/10.5772/intechopen.110866
- J. Ya. Ilyasov, "The Vulture on the Bone Plaque from the Orlat Cemetery", Anabasis 3 (2012), from p. 127, https://journals.ur.edu.pl/anabasis/article/view/10174
- R. Jonsson, Separated by gender? A contribution to the debate on Roman Imperial Period burial grounds in northern Germany (Master's thesis Stockholm 2016), https://su.diva-portal.org/smash/get/diva2:936311/FULLTEXT01.pdf
- E. Jovaiša on the Sudini, Archaeologia Lituana 26 (2025), pp. 42-67, https://doi.org/10.15388/ArchLit.2025.26.1
- M. Kara, "Archaeology, Mainly Polish, in the Current Discussion on the Ethnogenesis of the Slavs", Slavia Antiqua 63 (2022), https://doi.org/10.14746/sa.2022.63.3
- R. Karasiewicz-Szczypiorski, "Neighbours of the Apsaros Fort", Cambridge Archaeological Journal 35.1 (2025), pp. 169-187, https://doi.org/10.1017/S0959774324000271
- M. Kazanski, "Archaeology of the Slavic Migrations", Encyclopedia of Slavic Languages and Linguistics Online (2020), https://hal.science/hal-02902087; on the Slavs and the Venedi, Scripta Antiqua 8 (2020), pp. 131-146, in Russian, cited as 2020b, https://hal.science/hal-02505724; on the weapons from a grave in the Wadi Dura, in: E. O. Stoyanov and V. B. Trubnikova (eds.), Military Archaeology (St. Petersburg 2026), pp. 205-209, in Russian, https://hal.science/hal-05899339
- D. Konstan, "Defining Ancient Greek Ethnicity", Diaspora 6.1 (1997), pp. 97-110, https://doi.org/10.1353/dsp.1997.0020
- B. Kontny, "Not only the Tisa River basin. The martial activities of the Przeworsk culture peoples and their allies in the Roman Period", Acta Archaeologica Carpathica 54 (2019), pp. 159-190, https://etalpykla.lituanistika.lt/fedora/objects/LT-LDB-0001:J.04~2019~1658238507611/datastreams/DS.002.1.01.ARTIC/content
- A. Korn, "A partial tree of Central Iranian", Indogermanische Forschungen 121 (2016), pp. 401-434, https://shs.hal.science/halshs-01333448; "Isoglosses and subdivisions of Iranian", Journal of Historical Linguistics 9.2 (2019), pp. 239-281, https://shs.hal.science/halshs-02266255
- G. Labarre, M. Özsait, İ. Güceren and Ö. Çomak, "Colonisation et interculturalité en Pisidie et Phrygie Parorée", Epigraphica Anatolica 48 (2015), pp. 87-114, https://ifa.phil-fak.uni-koeln.de/sites/IfA/EpiAna_pdfs/087-114_labarre.pdf
- V. Lang, "Fortified Settlements in the Eastern Baltic: From Earlier Research to New Interpretations", Archaeologia Lituana 19 (2018), pp. 13-33, https://doi.org/10.15388/ArchLit.2018.19.2
- Li Weiwei and K. Arziyev on the tombs of the Kangju culture in Sogdiana, O'zbekiston arxeologiyasi 2 (35) (2026), from p. 68, https://archeouz.com/index.php/journal/article/download/230/158
- T. Looijenga on the runes, PH 20, pp. 819-853, https://doi.org/10.36707/palaeohispanica.v0i20.371
- A. J. Lorrio and G. Ruiz Zapatero, "The Celts in Iberia: An Overview", e-Keltoi 6 (2005), pp. 167-254, https://rua.ua.es/dspace/handle/10045/20403
- P. B. Lurje, Personal Names in Sogdian Texts, Iranisches Personennamenbuch II 8 (Wien 2010), free chapter by chapter, https://austriaca.at/6838-6inhalt
- M. C. A. Macdonald, "Arabs, Arabias, and Arabic before Late Antiquity", Topoi 16 (2009), pp. 277-332, https://www.persee.fr/doc/topoi_1161-9473_2009_num_16_1_2306
- F. Machuca Prieto, Una forma fenicia de ser romano (Sevilla 2019); review: https://bmcr.brynmawr.edu/2020/2020.08.15/
- E. Marcato, Personal Names in the Aramaic Inscriptions of Hatra (Venice 2018, open access), https://doi.org/10.30687/978-88-6969-231-4, read at https://hdl.handle.net/10278/3700879
- P. Mason and B. Županek, "Being Roman: Rethinking Ethnic and Social Boundaries in the Roman South-Eastern Alpine World", Theoretical Roman Archaeology Journal 1.1 (2018), 6, https://doi.org/10.16995/traj.354
- S. Mason, Josephus, Judea, and Christian Origins (Peabody 2009); review: https://bmcr.brynmawr.edu/2011/2011.06.25/
- D. J. Mattingly (ed.), The Archaeology of Fazzān 3 (London 2010); review: https://bmcr.brynmawr.edu/2011/2011.09.52/
- D. J. Mattingly and M. Sterry, "Introduction to the Themes of Sedentarisation, Urbanisation and State Formation in the Ancient Sahara and Beyond", in: M. Sterry and D. J. Mattingly (eds.), Urbanisation and State Formation in the Ancient Sahara and Beyond (Cambridge 2020), pp. 3-50, https://doi.org/10.1017/9781108637978
- M. McCarty, "The Libyans", Peopling the Past, blog 92 (2023), https://peoplingthepast.com/2023/11/24/blog-92-the-libyans-with-matthew-mccarty/
- H. McColl et al., "Tracing the spread of Germanic languages using ancient genomics", Nature 659 (2026), pp. 1022-1030, https://hal.science/hal-05894963
- R. Meyer, "Morphosyntactic Alignment, Pattern Replication, and the Classical Armenian Periphrastic Perfect", in: Proceedings of the 26th Annual UCLA Indo-European Conference (Bremen 2016), pp. 117-133, read as manuscript, https://ora.ox.ac.uk/objects/uuid:074059fb-cbdc-4e3e-afef-ee3f163f4eb9
- N. Moncunill and J. Velaza on Iberian, PH 20, pp. 591-629, https://doi.org/10.36707/palaeohispanica.v0i20.370
- V. Mordvintseva, "Maioten und Maiotische archäologische Kultur", Studia UBB Historia 67.2 (2022), from p. 81, https://doi.org/10.24193/subbhist.2022.2.03; "Scholarly Traditions in the Studies of the 'Late Scythian Culture of the Crimea' and 'Crimean Scythia'", in: V. Cojocaru et al. (eds.), Advances in Ancient Black Sea Studies (Cluj-Napoca 2019), from p. 179, https://publications.hse.ru/pubs/share/direct/307072949.pdf
- V. Mordvintseva and A. Trufanov, "A Warrior Burial from the Ust'-Al'ma Necropolis (Mid-1st Cent. AD)", Ancient Civilizations from Scythia to Siberia 23 (2017), pp. 42-62 (abstract), https://publications.hse.ru/en/articles/239271379
- A. Mullen and C. Ruiz Darasse, "Gaulish", PH 20, pp. 749-783, https://doi.org/10.36707/palaeohispanica.v0i20.383
- A. Mullen and G. Woudhuysen (eds.), Languages and Communities in the Late-Roman and Post-Imperial Western Provinces (Oxford 2023, open access), https://doi.org/10.1093/oso/9780198888956.001.0001, with the chapters of Conant (Africa) and of Stifter and White (Britain and Ireland)
- C. Müller, "Introduction : La fin de l'ethnicité ?", Dialogues d'histoire ancienne (2014), https://hal.science/hal-01667286
- K. Nagy, "The arms terminology of the Sarmatian army in the written sources", Chronica (Szeged) 7-8 (2007-2008), pp. 151-160, https://ojs.bibl.u-szeged.hu/index.php/chronica/article/view/10740
- N. Nebes and P. Stein, "Ancient South Arabian", in: R. D. Woodard (ed.), The Ancient Languages of Syria-Palestine and Arabia (Cambridge 2008), pp. 145-178 (summary), https://www.cambridge.org/core/books/abs/ancient-languages-of-syriapalestine-and-arabia/ancient-south-arabian/3A8879EA1495E6C7702F71A2CCC258C2
- S. Norr, "A Place for Proletarians?", Current Swedish Archaeology 4 (1996), from p. 157, https://publicera.kb.se/csa/article/download/1105/1060/1270
- K. O'Driscoll, Daily Life and Emergent Identities: Western Britain in the Late Iron Age and Roman Period (PhD Sheffield 2011), https://etheses.whiterose.ac.uk/id/eprint/14557/
- M. J. Olbrycht, "Persia Beyond the Imperial Frontiers", Anabasis 6 (2015), from p. 257, https://journals.ur.edu.pl/anabasis/article/download/10273/9359; "Parthian Weapons and Military Equipment: Some Remarks", Anabasis 14-15 (2023-2024), cited as 2024, https://journals.ur.edu.pl/anabasis/article/download/12303/11191
- I. A. Oltean, Later Prehistoric and Roman Rural Settlement and Land-use in Western Transylvania (PhD Glasgow 2004), http://theses.gla.ac.uk/971/
- A. V. Omelchenko, "On the terracotta plastics of antique Sogdiana", Arkheologicheskie vesti 32 (2021), pp. 255-273, in Russian with an English summary, https://doi.org/10.31600/1817-6976-2021-32-255-273
- L. Oţa, "Sarmatian Graves with Weapons Discovered in Wallachia and Moldavia", Archaeology and Early History of Ukraine 59 (2026), pp. 70-95, https://doi.org/10.37445/adiu.2026.02.06
- O. Ould-Braham and L. Souag, "Pour une histoire de la langue berbère dans sa diversité et sa complexité", Études et documents berbères 45-46 (2022), pp. 5-35, https://shs.hal.science/halshs-03908049
- A. Pandey, "Proposal to encode the Khwarezmian script in Unicode", L2/18-010R (2018), https://www.unicode.org/L2/L2018/18010r-khwarezmian.pdf
- S. Panichi, La Cappadocia ellenistica sotto gli Ariaratidi (Firenze 2018); review: https://bmcr.brynmawr.edu/2019/2019.05.16/
- A. Parsamyan, Les sanctuaires antiques en Arménie avant la christianisation (PhD Normandie 2018), https://theses.hal.science/tel-02292739
- L. Pernet, Armement et auxiliaires gaulois (Montagnac 2010), https://shs.hal.science/halshs-00749372
- A. Pețan, "Shaping the Landscape in Late Iron Age Europe: The Terraced Mountains of the Dacians", Humans 6 (2026), 19, https://doi.org/10.3390/humans6020019
- D. W. Phillipson, "Aksum and the Northern Horn of Africa", Archaeology International 15 (2011-2012), pp. 29-32, https://doi.org/10.5334/ai.1502
- N. Preud'homme, Rois et royauté en Ibérie du Caucase (PhD Sorbonne 2019), https://theses.hal.science/tel-05676142; "Short Aramaic Inscriptions from Ancient Southern Caucasia", Epigraphica 84 (2022), pp. 391-433, https://hal.science/hal-04861337
- B. M. Prósper, "The Indo-European Personal Names of Pannonia, Noricum and Northern Italy", Voprosy onomastiki 15.2 (2018), pp. 108-138, https://doi.org/10.15826/vopr_onom.2018.15.2.017
- J. C. Quinn and N. C. Vella (eds.), The Punic Mediterranean (Cambridge 2014); review: https://bmcr.brynmawr.edu/2015/2015.09.53/
- C. Rilly, "Personal Markers and Verbal Number in Meroitic", Dotawo 7 (2020), https://journalpub.escholarship.org/dotawo/article/53835/galley/40735/download
- C. Rilly and A. de Voogt, The Meroitic Language and Writing System (Cambridge 2012), excerpt pp. 1-9, https://assets.cambridge.org/97811070/08663/excerpt/9781107008663_excerpt.pdf
- U. Rothe, "Clothing in the Middle Danube Provinces. The Garments, Their Origins and Their Distribution", Jahreshefte des Österreichischen Archäologischen Institutes 81 (2012), pp. 137-231, https://austriaca.at/0xc1aa5572_0x003f6c6a.pdf
- N. Roymans, T. Derks and S. Heeren, "Roman Imperialism and the Transformation of Rural Society in a Frontier Province: Diversifying the Narrative", Britannia 51 (2020), pp. 265-294, https://doi.org/10.1017/S0068113X20000148
- C. Salomon, "Raetic", PH 20, pp. 263-298, https://doi.org/10.36707/palaeohispanica.v0i20.380
- K. Saunderson, K. Grömer and L. C. Formato, "Missing Link: Early Roman textiles and Norican-Pannonian female dress from Potzneusiedl, Austria", Archaeological Textiles Review 64 (2022), from p. 28, https://tidsskrift.dk/atr/article/view/166601
- J. Schiettecatte, "La civilisation sudarabique", in: G. Charloux and J. Schiettecatte (eds.), Yémen. Terre d'archéologie (Paris 2016), pp. 99-111, https://shs.hal.science/halshs-01387552
- R. Schmitt, "Die Sprache der Skythen", Nartamongæ 13 (2018), pp. 77-86, https://doi.org/10.23671/vnc.2018.1-2.37869
- P. Scholz and D. Wiegandt (eds.), Das kaiserzeitliche Gymnasion (Berlin 2015); review: https://bmcr.brynmawr.edu/2016/2016.09.34/
- P. V. Shuvalov, "One Boudini Beaver for a Celtic Grivna? On the Question of the Prehistory of Commercial Hunting and Fur Trade in Eastern Europe", Stratum plus 2022, pp. 191-219, in Russian, https://doi.org/10.55086/SL22191219
- W. Sowa, "Thracian", PH 20, pp. 787-817, https://doi.org/10.36707/palaeohispanica.v0i20.377
- D. Stifter on Ogam, PH 20, pp. 855-885, https://doi.org/10.36707/palaeohispanica.v0i20.381
- B. D. Suchard, "What can Nabataean Aramaic tell us about Pre-Islamic Arabic?", Arabian Archaeology and Epigraphy 34.1 (2023), pp. 158-172, https://hdl.handle.net/1887/3716330
- R. H. Suleimanov, "Traces of the Dahaean and Sarmatian Cultural Legacy in Ancient Turan and Old Rus", Archaeology, Ethnology and Anthropology of Eurasia 49.3 (2021), pp. 60-74, https://doi.org/10.17746/1563-0110.2021.49.3.060-074
- J. Valeva, E. Nankov and D. Graninger (eds.), A Companion to Ancient Thrace (Malden 2015); review: https://bmcr.brynmawr.edu/2016/2016.12.23/
- W. Vanacker, "Adhuc Tacfarinas. Causes of the Tiberian war in North Africa (AD ca. 15-24) and the impact of the conflict on Roman imperial policy", Historia 64.3 (2015), pp. 336-356, read as manuscript, https://biblio.ugent.be/publication/4338639/file/4338652.pdf
- K. T. van Bladel, "The Language of the Xūz and the Fate of Elamite", Journal of the Royal Asiatic Society 31.3 (2021), from p. 447 (abstract), https://www.cambridge.org/core/journals/journal-of-the-royal-asiatic-society/article/language-of-the-xuz-and-the-fate-of-elamite/C5ECAD489020B8323C6ADEA46139E09A
- M. Vassileva, "Phrygian Literacy in Context: Continued", Orpheus 16 (2006), https://eprints.nbu.bg/id/eprint/2641/1/8.pdf
- A. von Lieven, "Some Observations on Multilingualism in Graeco-Roman Egypt", in: J. Braarvig and M. J. Geller (eds.), Studies in Multilingualism, Lingua Franca and Lingua Sacra (Berlin 2018), https://mprl-series.mpg.de/media/studies/10/15/Studies10Chap12.pdf
- H.-U. Voß, "From the Baltic to the Danube: Early Roman Iron Age Warriors from Hagenow, Mecklenburg, and their Relations with the Barbarian and Roman Worlds", Archaeologia Baltica 8 (2007), pp. 58-68, https://e-journals.ku.lt/journal/AB/article/1276
- D. S. Wodtko, "Lusitanisch", PH 20, pp. 689-719, https://doi.org/10.36707/palaeohispanica.v0i20.379
- S. A. Yatsenko, "The Late Sogdian Costume (the 5th - 8th cc. AD)", in: Ērān ud Anērān. Webfestschrift Marshak (2003), http://www.transoxiana.org/Eran/Articles/yatsenko.html
- Ł. Zieliński, "New insights into Nubian archery", Polish Archaeology in the Mediterranean 24.1 (2015), pp. 791-801, https://www.asor.org/wp-content/uploads/2022/04/Zielinkski_New_insights_into_Nubian_archery.pdf

**Ancient writers**

- Acts of the Apostles, https://en.wikisource.org/wiki/Bible_(World_English)/Acts
- Cassius Dio, Roman History 51.24, only for the name Deldo, https://lexundria.com/dio/51.24
- Dio Chrysostom, Discourse 36, <http://penelope.uchicago.edu/Thayer/E/Roman/Texts/Dio_Chrysostom/Discourses/36*.html>
- Isidore of Charax, Parthian Stations, https://topostext.org/work/583; on his date: R. Schmitt, "Isidorus of Charax", Encyclopaedia Iranica XIV 2 (2007), https://www.iranicaonline.org/articles/isidorus-of-charax
- Josephus, Jewish War, https://www.gutenberg.org/ebooks/2850
- Mela, only after Dantas 2023
- Periplus of the Erythraean Sea, https://sourcebooks.fordham.edu/ancient/periplus.asp
- Pliny, Natural History, https://topostext.org/work/148
- Ptolemy, Geography, https://topostext.org/work/209
- Tacitus, Germania and Agricola https://www.gutenberg.org/ebooks/7524, Annals 4 https://en.wikisource.org/wiki/The_Annals_(Tacitus)/Book_4

**Wikipedia**

- Languages: [Tocharian](https://en.wikipedia.org/wiki/Tocharian_languages), [Tsez](https://en.wikipedia.org/wiki/Tsez_language)
- Peoples and places: [Elymais](https://en.wikipedia.org/wiki/Elymais), [Garamantes](https://en.wikipedia.org/wiki/Garamantes), [Yassa](https://en.wikipedia.org/wiki/Yassa)
- For the name lists: [Indo-Scythians](https://en.wikipedia.org/wiki/Indo-Scythians), [Kanem-Bornu Empire](https://en.wikipedia.org/wiki/Kanem%E2%80%93Bornu_Empire), [Toubou people](https://en.wikipedia.org/wiki/Toubou_people), [kings of Urartu](https://en.wikipedia.org/wiki/List_of_kings_of_Urartu), [monarchs of Armenia](https://en.wikipedia.org/wiki/List_of_Armenian_monarchs), [monarchs of Parthia](https://en.wikipedia.org/wiki/List_of_monarchs_of_Parthia), [Qataban](https://en.wikipedia.org/wiki/Qataban), [rulers of Saba and Himyar](https://en.wikipedia.org/wiki/List_of_rulers_of_Saba_and_Himyar)
