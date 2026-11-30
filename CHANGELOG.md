# Patch notes

## 2026-11-30 · Solo playtest 4.2

- Bound rods have a small open-book mark in the bag, equipped weapon slots, warehouse and smith trays. Press **Select** on a rod to read its spell and level.
- A ready trophy recipe now shows both the preview and payment controls. The amount selector shows how to edit digits and limits the cursor to the size of your balance. The final question shows the exact price for both bank offers and carried stacks. For a bank offer, **B** or **No** at confirmation reopens the same amount and digit. A second **B** returns to the original tray.
- The traveling merchant shows how to reach his ore stock, the grade of each ore and the name of the item he delivered. A full bag can now receive a purchase when paying frees a gold slot.
- Boss choices show an accessory benefit, the alternate stat and the ore before you choose. The receipt names what you took and where it went. The opening prompt now explicitly tells you which answer skips the King.

[Controlled mGBA checks](docs/checks/2026-11-30-ui-polish.md)

### Playtest 4.2 fingerprints

| File | SHA-256 |
| --- | --- |
| ss2-hack.bps | `ebc68d831fdd9454d38aded6f204a650176f217dd150b92d7ce56475ee9fc955` |
| Patched USA ROM | `535398b6109ab523f5cef16dd4f176b9bc9125a410ffed2d55c68a3399f69aa6` |

## 2026-11-30 · Solo playtest 4.1

- The traveling merchant and the smith’s 10G rod services now accept bank gold, just like town shops. They spend carried gold first and cover the balance from the bank.
- The smith now lets you offer gold directly from a ready recipe. Place the three ingredients, press **Down** on any tray with an empty hand, adjust the amount and confirm **Yes** to forge. Canceling keeps your ingredients on the bench and your gold in place. You can still place a carried stack on the scales.

[Bank payment checks](docs/checks/2026-11-30-bank-payments.md)

### Playtest 4.1 fingerprints

| File | SHA-256 |
| --- | --- |
| ss2-hack.bps | `fdd5e3c94b356993303d5f05dfe933e97fb702eeec7ed7745f4203265e51cbdb` |
| Patched USA ROM | `3e40540d9f15934654c696c03c5ed704b33905fd89ce756af10e2df9f2d79ab6` |

## 2026-11-30 · Solo playtest 4

- Inspect a bound rod with **Select** to see the book icon, spell name and level. The rod keeps its own name and stat display.
- Each of the eleven solo campaign bosses offers a wearable accessory, a permanent stat food or grade-100 ore after paying the usual forge trophy. Repeat clears give another choice on Normal and Advance.
- The opening guide can visit the second room of six dungeons. He sells exclusive Trail Gloves for 240G and regional Mithril, Orihalcon or Dark Matter.
- New solo characters can skip the tutorial fight, tournament and first royal audience. Choose **No** at **Play the full opening?** to begin in the throne room with the tutorial EXP and your starting kit.

[Reward table and merchant prices](docs/adventure-rewards.md) · [mGBA checks](docs/checks/2026-11-30-adventure.md)

### Playtest 4 fingerprints

| File | SHA-256 |
| --- | --- |
| ss2-hack.bps | `b9ce20d6c07a01ece30718636826eb309db64485542f15f84cd7bc80f77ecca4` |
| Patched USA ROM | `872996fe31823a9b2138e7edaba5ed0bc5fcb3d57ee7855d58d731f375ce6384` |

## 2026-11-29 · Solo playtest 3

- Rod spellbinding now works directly from the tray where you place the second item. Set an identified rod and a compatible, identified book on any two trays and press **Select**. The bench shows the action, price and result. A bound rod alone offers to return its book.
- Binding, swapping and recovering each cost **10G**, down from 100G. The smith takes payment from your bag. A swap returns the previous book with its upgrades.
- Modders can browse the original USA data alongside the Solo exports, including the boss trophies, new gear and special drop odds. The release also includes the native forge and loot studies, the USA candidate symbol map, and eight technical research reports. [Data index](references/usa-tables/) · [Modding guide](docs/modding.md)

### Playtest 3 fingerprints

| File | SHA-256 |
| --- | --- |
| ss2-hack.bps | `1af3ed095bb475da2581d687ea1f66a507cf573547e05ecb921caa7fc896f093` |
| Patched USA ROM | `d58eb410458a5fb14f349a9af8c690db3c2ab05314db44b4d2a37d40a31af976` |

[Rod binding and forge checks](docs/checks/2026-11-29-rod-binding.md)

## 2026-11-27 · Solo playtest 2

- Inspect any campaign trophy to see three named results. Each has its own ingredient line with carried/required counts. A complete recipe shows **Ready**.
- The Cemetery, Desert pyramid, Demon’s Tower and Unknown Derelict Force puzzles now reveal their original reward chests for a solo character. Face the target from the path and hold attack. The Cemetery gives a positioning clue near its tombstone.
- An attack that makes contact and fails its accuracy roll shows **MISS** for 36 frames, up from 20. A swing out of range stays quiet.
- After the first Advance Goblin Fort clear, a Cinder Rod and another Cinder Crest can become a Quick Cinder Rod with Mithril or a Ward Cinder Rod with Scale. Both keep the original rod’s affix, upgrades and bound book. [Recipe guide](docs/boss-forge-and-sets.md)
- The source release includes a pinned European decompilation, a small USA symbol file, a room inspector and a guide to making an independent patch. [Modding guide](docs/modding.md)

### Playtest 2 fingerprints

| File | SHA-256 |
| --- | --- |
| ss2-hack.bps | `3087c1d383df80d0c40210ac4b0c0f92e0b0077f6c02532e8f054a7c5f84d61b` |
| Patched USA ROM | `e282fa72dc5ea5613a3a3205ae430fbe5ce0056f803f9cadb0aa1710ec43e7b7` |

[Controlled emulator checks](docs/checks/2026-11-27-solo-update.md)

## 2026-11-27 · Solo playtest

First packaged playtest. These notes cover all 35 default patches, including changes developed before this release.

### Spellcasting, classes and combat

- Bind, replace or recover a rod’s spellbook at the smith for 100 gold. A bound rod swings on a tap and casts on a charge using the book’s normal tiers and SP cost.
- Archers start with Summon. Their animal companions attack in more waves, and the Dark Wizard’s Dagger Dance strikes more times. Summoner spell power and costs were adjusted. Player SP regenerates 60% faster.
- Rod attacks can use INT and bows can use DEX when the relevant stat exceeds STR. The Archer’s charged volley gets the full charge bonus. Axes and flails swing sooner and knock targets back less. Dragonute’s flail spin deals more damage.
- Brawler Evade, Warrior Counter and Dragonute Break Armor received fixes. Break Armor refreshes an existing debuff. Evade and Counter still need confirmation under enemy attacks in a dungeon.

### Loot, crafting and equipment

- Each of the eleven campaign bosses awards its own trophy on repeat clears. Three recipes per trophy give **33 guaranteed crafts**, with an item preview before payment. For the final two bosses, leave room in your bag or an unlocked warehouse shelf. [Recipes and bonuses](docs/boss-forge-and-sets.md)
- Valid ordinary smith recipes succeed consistently. Low-grade ores can produce basic results, and high gold payments keep the top upgrade bonus.
- Solo characters get the four-player generic drop rate. Rare set pieces, accessories, souls, cards and certain progression items have improved odds. Advance monsters can drop previously Normal-only set pieces and Tower Keys. Mithril, Orihalcon and Dark Matter are more common in generic monster drops.
- Iron and gold chests can contain **24 new weapons**, three per weapon family. Gear can roll ten utility suffixes, including movement, charge speed and item find.
- All 79 named sets gained utility effects. A further pass added bonuses to 32 sets, including all eight high-level class sets. The Wisdom Ring gives +10% kill EXP and the complete Leather Vest Set gives +20%. When both qualify, the larger bonus applies.

### Dungeons, menus and storage

- A field EXP meter sits beside SOUL. Status shows total EXP and the exact amount still needed. At level 200 it shows MAX. Bosses have a separate HP bar.
- Every class walks 15% faster. Dialogue types faster, returning to town restores HP and SP, and cartridge wait-state settings were adjusted.
- Item and Status menus protect the solo character from damage while enemies continue moving. Select on Status refunds spent stat and skill points.
- Common consumables stack to 99. All eight character slots share town warehouse storage. Keep a backup before importing older characters. [Storage behavior and save checks](docs/checks/README.md#storage)
- The solo Force orb now forms ahead of the character. Its reach was measured in mGBA. Opening each intended secret chest in its actual room still needs verification.

### Release fingerprints

| File | Digest |
| --- | --- |
| Clean USA ROM · SHA-1 | `541469b319a72ef4bc262483745526ac3eddd925` |
| ss2-hack.bps · SHA-256 | `58396e53dde6f9f2b7b191d67e99d1f9b57c5dcbaa9bf8cfe641eb50eb3ec1ae` |
| Patched ROM · SHA-256 | `f65b671c07fa4774c1882343f9bce537dac1722e92eee6a2abc94a7dd99e1800` |
