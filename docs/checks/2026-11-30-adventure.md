# Solo playtest 4 checks

These checks used the USA build in headless mGBA. The opening test created a new Warrior. The inventory and encounter tests used isolated character and room fixtures. [Playtest 4 fingerprints](../../CHANGELOG.md#playtest-4-fingerprints)

## Rod inspection

Opened Item from the field menu, highlighted a prepared Wooden Staff of Skill and pressed Select. The detail header showed a rod, the Dagger Dance book icon and Dagger Dance Lv2. The bottom kept the rod name. The smith detail screen also displayed the correct icon and spell for a Blaze Lv1 binding. An ordinary rod and a sword with stale book bytes showed only their own icons. The bench regression placed, swapped and recovered books with controller input for 10G per service.

## Campaign boss choices

Entered all eleven arenas through the native room transition in Normal and Advance. The fixture supplied lethal damage to active enemies. The game ran the phase changes, trophy delivery, reward questions and confirmation. All 22 runs paid the matching trophy and selected reward. The checks rotated the three answers across arenas, exercised all three at Gobovich, and checked the ending prompt in the Chaos arena. The ore had grade 100. Calling the ordinary item-use routine for each of the four foods raised the corresponding base stat by exactly one.

With a full bag, the extra Ruby Charm went into the first slot of the second unlocked shelf when shelf one was full. Filling both shelves instead added one free stat point. This check filled the inventory after the trophy had been delivered to isolate the extra reward.

## Traveling merchant

Entered the second room of all six designated dungeons, varying the game's RNG state. Each room produced both a visit and an absence. From the room entrance, directional input and A opened the guide's offers at all six locations. Purchases deducted 150G, 600G or 1,000G and delivered the matching regional ore and grade. In Goblin Fort, buying Trail Gloves took 240G. Declining both offers, trying to buy Mithril with 149G, and trying with a full bag preserved the gold. Native item valuations were checked against the town resale calculation when setting merchant prices.

## Opening and save

On a fresh file, the default Yes continued the opening road conversation. Choosing No reached Klantol's throne room and returned movement control. Compared the character with a Warrior who fought the tutorial Paste and played through the tournament and King. Both had 9 EXP, level 2, four unspent stat points, one skill point, the starting inventory and 400G. The skipped character moved, used the game's Save command and reloaded from battery data in a fresh emulator process. The tutorial-complete flag persisted. Controller input then took that character through town and the world map to Goblin Fort, where dungeon play resumed.

## Scope

The opening and merchant built as independent patches. The boss and rod changes also built with only their parent feature enabled. This release used the full 38-feature build for gameplay checks. A full natural campaign, long-run stat-food balance, multiplayer and Android hardware or emulator testing remain open.
