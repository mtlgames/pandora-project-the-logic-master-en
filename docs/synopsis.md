# Synopsis

A tactics game without direct control. The player buys LMS battle units, writes their "battle logic" from palettes
(program tiles on a 2D page: conditions, arithmetic, searches, actions, arrows) and watches three units a side
fight by it. There is no cast and almost no plot. The text is menu help, tutorials, a palette manual, unit cards and
mission briefings.

What little story there is sits in SC17's Mission rank, in this order: convoy raids by unknown attackers, military
test units hacked into running wild, terrorists in the desert, a nuclear plant taken by a hacker, an attack on a
city, a duel asked for by a beaten rival, a false report that is a trap, bioweapons on a highway and in a forest, an
unknown squad in the plains, two mystery machines, the bioweapon factory, a landing on the terrorists' island, a
huge demon-like unit, two last defense lines, three "oni" machines and a grotesque last weapon. The hacker, the
terrorists, the mystery units and the bioweapons turn out to have one source, which only the last briefing says.

Terms: a dock is a player's team and save (1P and 2P). Deployed units are the three chosen to fight. A sector is one
of 24 directions around a unit (0 ahead, 6 right, 12 behind, 18 left). Unit stats are power points or "Total Level".

Story-pass chapters (`tools/batches.py chapters`), in the order a player meets the screens:

## 1 Menus, dock and shop
scripts: SC25.json SC00.json SC16.json SC06.json SC03.json SC12.json SC04.json SC18.json SC19.json SC11.json SC10.json SC09.json SC29.json

## 2 Logic editor and palette manual
scripts: SC08.json SC07.json SC20.json SC13.json

## 3 Training Center
scripts: TRA0*.json

## 4 Event battles
scripts: SC17.json SC15.json RANK0*.json

## 5 Unit cards
scripts: U*.json
