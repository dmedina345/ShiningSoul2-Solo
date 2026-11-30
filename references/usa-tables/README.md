# Shining Soul II data tables

The files here reproduce all 17 CSVs from the original USA research. The [Solo directory](solo/) contains 13 exports from the full November 30 playtest. IDs are decimal. ROM offsets are hexadecimal file positions. The GBA bus address is the file offset plus `0x08000000`.

## Items, monsters and drops

| Records | Original USA | Solo playtest 4 |
| --- | --- | --- |
| Weapons, rods and spellbooks | [747 slots](weapons.csv) | [747 slots](solo/weapons.csv), including Cinder, Quick Cinder and Ward Cinder Rods |
| Armor | [Armor](armor.csv) | [Armor](solo/armor.csv) |
| Helmets | [Helmets](helmets.csv) | [Helmets](solo/helmets.csv) |
| Gloves, shields and orbs | [Gloves](gloves.csv) | [Gloves](solo/gloves.csv), including the merchant’s Trail Gloves at ID 174 |
| Accessories | [Accessories](accessories.csv) | [Accessories](solo/accessories.csv) |
| Consumables and quest items | [100 slots](consumables.csv) | [110 slots](solo/consumables.csv), including Cinder Crest at ID 73 and ten trophies at IDs 100–109 |
| Materials | [Materials](materials.csv) | [Materials](solo/materials.csv) |
| Monster cards | [Cards](monster_cards.csv) | [Cards](solo/monster_cards.csv) |
| Souls | [Souls](souls.csv) | [Souls](solo/souls.csv) |
| Equipment suffixes | [71 slots](suffixes.csv) | [88 slots](solo/suffixes.csv), with ten new suffixes at IDs 71–80 |
| Equipment sets | [168 records](sets.csv) | [168 records](solo/sets.csv), including the second page of set effects |
| Monsters in Normal and Advance | [394 slots](monsters.csv) | [394 slots](solo/monsters.csv) |
| Monster-specific drop slots and odds | [630 entries](drops.csv) | [722 entries](solo/drops.csv) |

Join records by table and ID. Some slots have an empty name, and several set records share a name. The `b00`, `b01` and subsequent columns are the bytes after the language-name block. Read little-endian multibyte fields using the [USA ROM map](../../docs/rom-map.md). The Solo set export also decodes the three signed type/amount pairs at record offset `0x100`. Type zero means the slot is free. The [set implementation](../../hack/sets.py) and [item effect research](../../docs/research/item-effects.md) explain the modifiers.

The drop CSVs cover the monster-specific roll. A failed roll can lead to a separate generic area drop. Boss trophies are awarded by a separate game hook. For those awards, the 33 Solo recipes and the two Advance rod specializations, see the [player recipe guide](../../docs/boss-forge-and-sets.md) and [recipe definitions](../../hack/boss_recipes.py).

## Original forging and loot research

| File | Contents |
| --- | --- |
| [Forge recipes](forge_recipes.csv) | 452 native smith outcome slots across 24 material patterns. Includes the grade row, item type, ID, name and ROM address. Each ingredient combination can have several outcomes. |
| [Loot tiers](loot_tiers.csv) | 100 Normal and Advance generic loot rows. Includes class-list pointers, ore weights and conditional odds. Family names are inferred. The historical enchant column stores the comparison value plus one for nonzero rows, so 101 means guaranteed. |
| [Monster ore edits](ore_boost_patch.csv) | Fourfold monster ore weights, the option used in the Solo build. Each of the 345 rows gives the expected and replacement bytes. |
| [Monster and chest ore edits](ore_boost_patch_monsters_x4_chests_x2.csv) | An alternative proposal that also doubles eligible chest ore. Contains 5,865 proposed edits. The Solo build uses the monster-only option. |

The two ore files are alternatives against the clean USA base. The [patch registry](../../hack/patches.py) defines what the Solo build applies. The [loot and forge investigation](../../docs/research/usa-loot-and-forge.md) documents the roll order, grade brackets and pool addresses.

## Reproduce the exports

Run from the project root with Python 3.10 or newer. Use a clean USA dump with SHA-1 `541469b319a72ef4bc262483745526ac3eddd925`. The final two commands use the full Solo build produced by [the builder](../../tools/build.py).

```sh
python tools/ss2data.py clean-usa.gba build/tables/usa
python tools/dump_drops.py clean-usa.gba build/tables/usa/drops.csv
python tools/dump_forge_loot.py clean-usa.gba build/tables/usa
python tools/ss2data.py build/ss2-hack.gba build/tables/solo --solo
python tools/dump_drops.py build/ss2-hack.gba build/tables/solo/drops.csv
```

For code and other data, start with the [pinned European decompilation and USA research guide](../../docs/modding.md). The [text decoder](../../tools/ss2text.py) and [room object inspector](../../tools/room_objects.py) read directly from your own dump.
