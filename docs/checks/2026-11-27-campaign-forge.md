# Campaign forge, set details and summon checks

The default USA build has 33 recipes across 11 campaign bosses. Two were present in the previous build. The player guide lists every ingredient, item and set bonus. [Boss forge and set guide](../boss-forge-and-sets.md)

## Boss rewards and forging

The mGBA test loaded a copy of the town save, entered the individual arenas through the native scene transition, and supplied lethal incoming damage to active boss actors. The game ran its own phase, death and completion scripts. This isolates reward delivery from combat difficulty. Each of the eleven final completion calls in the USA ROM was traced before patching it. The area and floor numbers were cross-checked against the [Japanese autosplitter’s boss table](https://github.com/lIlIl-IlIlIlIl/speedrun-shining-soul-II/blob/main/Shining_Soul_II_Autosplitter.lua).

- All eleven encounters delivered one matching trophy in Normal and again with Advance mode active (22 runs). Multi-actor fights including Wizari, Vaitali and Deatharte paid once. Gobovich with a full bag left his crest on the ground, where the player picked it up after making space. In the Chaos ending a full bag sent the splinter to the first open slot on warehouse shelf two. Existing bag and shelf-one items were preserved.
- At the smith, the fixture supplied the ingredients and positioned the bag cursor. The harness used controller buttons to carry the three items onto the bench, pay and confirm. All 33 crafts consumed the ingredients and produced their expected item. The native recipe routine recognized every distinct ingredient permutation. Duplicate trophies and invalid pairs disabled payment.
- Select on a completed recipe opened the native result detail screen and B returned to the bench with all three ingredients intact. The Rift Claw preview displayed its skill requirement, charge time and leech. Inspecting a loose Chaos Splinter displayed all three ingredient pairs.
- Three ordinary ores produced the same item bytes as the original synthesis routine at the same RNG state. Rod binding, replacement, recovery, insufficient funds and incompatible books passed on the expanded build. Native flash save and a fresh boot retained a Chaos Splinter and Rift Claw.

## Set effects

The build now changes all 142 named set records across 79 distinct set names. This pass added effects to 65 records across 32 names, including all eight high-level class sets. Blank records have no requirements or effects.

For each of the 65 records the harness equipped its required items, invoked the native player-stat rebuild with and without the extra modifiers, then removed a required item. Every complete set produced a measurable stat difference. Every partial set lost the added effects. For example the Knight Set gained 60 max HP and 5 charge speed. Its set screen displayed attack, defence and block on the first page and the two new values while R was held. Screenshots are in `build/run/exp-set-first.png` and `build/run/exp-set-extra.png`.

## Summoned companions

The earlier Archer patch changed one counter initialization. The enemy-target search at USA `0x710D4` still used rank plus four. In Goblin Fort, one rank-one cast produced five attacks against two native enemies held within reach. This build applies rank plus twelve on both targeting paths.

| One cast in Goblin Fort | Rank 1 | Rank 7 |
|---|---:|---:|
| Archer Summon, attack waves | 13 | 19 |
| Dark Wizard Dagger Dance, individual strikes | 7 | 13 |

The harness sent the attack and charge-release buttons, raised the two targets’ HP, kept them in range and recorded each HP decrease. Each Archer wave damaged both targets in this setup. These controlled counts verify duration and targeting. Late-game combat balance and Android Pizza Boy still need human playtesting.

## Artifacts

Decoding the BPS from the original USA image reproduced the packaged ROM exactly. The source, target and patch CRCs passed. The ROM is 16,781,096 bytes. The additional 3,880 bytes hold the ten new consumable records. Built ROM SHA-256 is `b770d2355b666689748719a4372eb9a05cc491f89796e87c5e072f2580efb8ea`.
