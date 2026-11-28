# Patch notes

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
