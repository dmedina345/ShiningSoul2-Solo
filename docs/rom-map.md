# Shining Soul II (USA) ROM map

Working notes from our own reverse-engineering. Offsets are file offsets; add `0x08000000` for the
address the game sees. Everything here was read from the ROM with the scripts in `tools/`.

## The ROM

| Fact | Value |
|---|---|
| File | `Shining Soul II (USA).gba`, 16 MB (`0x1000000`) |
| Header | title `SHININGSOUL2`, code `AU2E`, maker `EB` (Atlus USA), version 0, header checksum OK |
| SHA-1 | `541469b319a72ef4bc262483745526ac3eddd925` |
| Save type | Flash 64 KB (`FLASH512_V131` at `0x3664E0`) |
| Entry | ARM boot stub at `0xC0`, then `main` at `0x618` (Thumb) |
| Compiler | GCC-style Thumb code (literal pools after each function, `bx r0` returns) |
| Sound | Standard Nintendo m4a engine according to the Europe decompilation; sample blocks are tagged `Smsh` (first at `0xB5FC8`) |

## Rough layout

| Range | What |
|---|---|
| `0x000000`-`0x0B9174` | Program code (Thumb). BIOS call wrappers sit near `0xB7FE8` |
| `0x0B9174`-`0x2A0000` | Sound and sample data |
| `0x2A0000`-`0x390000` | Mixed data (fonts, small tables, Flash library at `0x3664E0`) |
| `0x38F7C0`-`0x3DC47C` | Script text and its pointer tables |
| `0x3DC47C`-`0x4DD000` | Name + stat tables (below), EXP curve |
| `0x4F0000`-`0xFFFFFC` | Graphics, maps, palettes (not yet mapped) |

Free space: the ROM is full to the last byte, but every name record keeps four empty 62-byte slots
(the European languages that the USA release left blank), and there are 40+ zero-filled gaps of
4 KB to 32 KB. Room for new code is not a problem.

## Text

- Characters are 16-bit. `0x01`-`0x1A` = A-Z, `0x21`-`0x3A` = a-z, `0x51` space, `0x4F` `.`,
  `0x50` `,`, `0x20` `'`, `0x3B` `!`, `0x3C` `?`, `0x53` `"`, `0x4D` `-`, `0x56`/`0x57` `(` `)`.
  Codes `0x5x`-`0xFx` are Japanese kana (the JP names are still in the ROM).
- Control words: `0xFFFF` line break, `0xFFFE` end of a message box, `0xFFFD` end of a message
  with a new speaker following. Each message starts with two words (speaker / portrait ids).
- A language variable lives at RAM `0x03003590` (0-5). The engine supports six languages; the USA
  ROM only fills Japanese (slot 0) and English (slot 1). Script banks per language:
  `0x38F7C0`, `0x3D8D18`, `0x3DBC6C`, `0x3DC470`, `0x3DAC64`, `0x3DB468`.
- A debug menu label table in plain ASCII sits around `0x56DB00` ("Appraisal", "Power up",
  "Message 1"...). Not yet known whether the menu is still reachable.

## Name + stat tables

One lookup function (jump table around `0x08006A7C`-`0x08006C80`) returns a record for a
(table, id) pair. Every record is six 62-byte name slots (`0x174` bytes) followed by stats.

| Table | Offset | Record size | Slots | Stat bytes |
|---|---|---|---|---|
| Forge materials | `0x3DC47C` | `0x180` | 5 | 12 |
| Monster cards (the 145 collectables) | `0x3DCBFC` | `0x17C` | 145 | 8 |
| Accessories + bags | `0x3EA338` | `0x18C` | 96 | 24 |
| Body armor | `0x3F37B8` | `0x194` | 158 | 32 |
| Helmets | `0x403110` | `0x194` | 150 | 32 |
| Gloves, shields, orbs | `0x411DC8` | `0x198` | 183 | 36 |
| Consumables, key items | `0x424170` | `0x184` | 100 | 16 |
| Souls | `0x42D900` | `0x188` | 40 | 20 |
| Weapons + spell books | `0x431640` | `0x19C` | 747 | 40 |
| Item suffixes ("of Power"...) | `0x47C874` | `0x188` | 71 | 20 |
| Monsters (real stats) | `0x487BC0` | `0x24C` | 394 | 216 |
| Equipment sets | `0x4DCB14` | `0x18C` | 168 | 24 |

Weapon stat block (40 bytes, little-endian 16-bit unless noted):

| Offset | Meaning (confidence) |
|---|---|
| `+0x00` | Weapon class: 1 sword, 2 axe, 7 bow, 9 spell book... (sure) |
| `+0x02` | Attack (sure: Short Sword 8, Iron Blade 11...) |
| `+0x04` | Price, 32-bit (sure: 160, 280, 400...) |
| `+0x08`-`+0x0F` | Timing bytes shared by a weapon class. `+0x08` = attack delay and `+0x0D` = recoil (sure: sword 8 / 6, axe 12 / 15, matching the guides) |
| `+0x10` | Tier 0-7, most likely the skill level needed to equip (guess) |
| `+0x12` | Who can use it, as bit flags (guess) |
| `+0x14`-`+0x1F` | Up to three (bonus type, amount) pairs (sure they are bonuses; types not named yet) |
| `+0x20` | Element 0-5 (guess) |
| `+0x22` | Icon / graphic id |

Consumable stat block (16 bytes): price (32-bit), effect type, effect amount, flags, 0, icon id,
description id. Example: Herb = 20 gold, effect 1 (heal HP), amount 20.

## Other tables

- EXP curve: `0x4DC7F8`, 199 x 32-bit totals (9, 280, 680, 1360 ... 23,413,400), so levels up to 200.
- Monsters: ids 0-196 are the normal game, 197-393 the same monsters for Advance mode (Paste goes
  from STR 8 / VIT 10 to STR 82 / VIT 120). Stat block, 16-bit each: STR, DEX, INT, VIT, speed, DEF,
  0, 0, EXP (32-bit), then six resistances (fire, ice, thunder, light, dark, poison). These match the
  GameFAQs bestiary exactly; HP on screen is VIT x 3 and SP is INT x 2. The remaining ~180 bytes
  hold graphics ids, behaviour and, most likely, the drop entries (not decoded yet).

## Drops (read from the game's own drop code)

Each monster record holds three drop entries from stat `+0x2C`: (item type, item id, threshold),
8 bytes each. Entry 0 is always that monster's card. The drop function (USA about `0x0805C5CC`,
Europe name `GenerateActorDropRecord`) rolls one number from 0 to 65,535 per kill; an entry wins when
the roll is above the previous entry's threshold and at or below its own, so the odds are exact:

| What | Odds per kill |
|---|---|
| The monster's card (all 145) | 1 in 128 |
| Forge materials (Bone, Scale) | 1 in 128 |
| Souls | 1 in 1,024 |
| Family accessories (Bat Ring, Speed Ring, Chaos Ring...) | 1 in 512 |
| Labyrinth Map (Reaper family), Goblin Axe | 1 in 256 |
| Tower Key (Gargoyle, Lesser Demon; Normal mode only) | 1 in 64 |
| The 100 class-set pieces (Mercenary, Robin's, Ryujin's, Witch's, Knight, Holy, Darkness, Fuuma's...) | **1 in 4,096**, and **Normal mode only** |

Advance-mode monster records carry different entries: no set pieces and no Tower Keys at all, so
a character who has moved on to Advance can never finish those sets or open the tower chest there.

When no entry wins, a second roll gives a generic area item:
chance = (the character's item-appearance stat + 16) / 256 solo, with 21, 26 or 32 instead of 16
for two, three or four linked players. The stat is one byte, which is why the "Unlucky Hood" trick
works: minus one wraps round to 255 and nearly every kill drops something.

Item type codes: 1 consumable, 2 weapon, 3 armor, 4 helmet, 5 gloves/shield, 6 accessory, 7 soul,
8 monster card, 9 forge material, 10 gold. Full table: `python tools/dump_drops.py <rom> build/data/drops.csv`.

## Classes and the character record

Class starting table: `0x4DC2EC`, 32 bytes per class, 16-bit STR, DEX, INT, VIT, walk speed
(read by `InitializeNewCharacterStatsAndItems`, USA `0x0801A888`, which copies the 32 bytes into
the new character record at `+0x1C`). Nine classes, so the secret ninth character is real:

| Id | STR | DEX | INT | VIT | Walk speed | Class |
|---|---|---|---|---|---|---|
| 0 | 15 | 15 | 5 | 15 | 416 | Warrior (confirmed in-game) |
| 1 | 9 | 9 | 23 | 9 | 400 | caster (name not confirmed) |
| 2 | 12 | 18 | 8 | 12 | 432 | not confirmed |
| 3 | 16 | 13 | 5 | 16 | 384 | not confirmed (slowest) |
| 4 | 12 | 10 | 15 | 13 | 400 | not confirmed |
| 5 | 16 | 17 | 5 | 12 | 432 | not confirmed |
| 6 | 10 | 9 | 21 | 10 | 400 | caster (name not confirmed) |
| 7 | 13 | 18 | 7 | 12 | 448 | not confirmed (fastest) |
| 8 | 18 | 18 | 18 | 18 | 448 | secret character |

Walk speed is copied into the save at character creation, so changing this table only affects new
characters. Monster speed uses the same unit (Goblin 160, bats 352-384).

Starting gear: 12-byte records (item type, item id, ...) from `0x4DC428`, one block per class.

Character record (pointer at `0x03003600`; in a fresh game it points to `0x02003C10`), confirmed by
reading memory in mGBA: `+0x14` class, `+0x1C` STR, `+0x1E` DEX, `+0x20` INT, `+0x22` VIT,
`+0x24` walk speed, `+0x28` EXP, `+0x2C` level (0 = level 1), `+0x15C` 25 item slots of 16 bytes
(type, id, ...; types 1 consumable, 2 weapon, 10 gold with the amount at `+4`). The last slot is the
gold, so money lives at `0x02003EF0`, and the first equipped weapon follows at `0x02003EF4`.

## Status menu, respec and the Force orb

- Status / skill menu task: USA `0x0807A4C0`. Its state is at `[0x03006590] + 4` (0 stats tab,
  1 skills tab, 2 and 3 editing). Newly pressed keys are read from `0x03001444`, held keys from
  `0x03001428`. It redraws and recomputes attack and defence from the character record every frame.
- Character record: `+0x26` free stat points, `+0x3C` free skill points, `+0x40 + 4i` skill rank and
  `+0x42 + 4i` skill progress for the eight skills. Raising a skill from rank n costs n + 1 points.
  Level-up adds 4 stat points and 1 skill point.
- Live player struct: `0x03003E00 + player x 0x158`; `+0x1A` is the active weapon kind (10 = Force).
- Force orb task: USA `0x08078AA8`. The orb forms at the average position of all players holding the
  Force (sums at `sp+0x84` / `sp+0x88`, count at `sp+0xA0`, divided at `0x08078CC0`).
- Our added code lives in the empty European-language name slots of unused glove records 80 to 84
  (file `0x419DC4` respec, `0x419F5C` orb, `0x41A0F4` attack stat, `0x41A28C` Evade, `0x41A424`
  Break Armor), within `bl` range of all game code. Records 85 to 97 are still free.

## Combat code (USA addresses, each read in the disassembly)

- Stat rebuild: attack += STR at `0x0801BFCE` (`r8` = STR / DEX / INT block, `r6` = attack, equipped
  weapon record at `[sp, #0x20]`, armor record at `[sp, #0x28]`; weapon kind = record `+0x174`).
- Player hit on enemy: `ApplyPlayerAttackToEnemy` `0x0801F0A4` calls the damage routine `0x0801E2B0`
  at `0x0801F120`. Warrior Counter is in the damage routine at `0x0801E568`: class 0, Counter rank
  at record `+0x58`, enemy state `[enemy + 0xC] == 2` (attacking), then damage x (2 x rank + 110) / 100.
- Enemy hit on player: hit roll at `0x080208D6` (`r5` = player, `r7` = enemy; player evade stat at
  `+0x46` is DEX), miss path `0x08020B6C`, block roll starts at `0x08020924`.
- Enemy actors: pool pointer at `0x03005844`, `0x454` bytes each, 5 of them. Defence at `+0x1CE`
  (rebuilt every frame by the status function at `0x0801C52C`), boss flag `+0x39A == 3`, eight
  status slots of `0x28` bytes at `+0x8C` (s16 timer with -1 = empty, owner, kind, rank). Kind 4 is
  Break Armor, written by the slot writer at `0x0801D754`. `tools/enemy_slots.py` prints them live.
- Class select cursor from the Warrior: left = Dark Wizard, left twice = Archer, right twice =
  Brawler, down = Priestess, down twice = Dragonute (`tools/newgame.sh` uses these).

## Function names (from the Europe decompilation)

A full matching decompilation of the **Europe** ROM exists: https://github.com/MatyMeatBoy/SS2Decomp
(2,035 named functions; names are a "first pass" and partly machine-written, so treat each as a
hint until checked). It has no USA map and no licence file, so we keep its files in `build/ref/`
(git-ignored) and use them as reference only.

`tools/port_symbols.py` carries those names to the USA ROM by aligning the two function layouts:
1,373 of 2,035 placed (`build/ref/usa_symbols.sym`, loads in mGBA and no$gba). USA code sits
anywhere from 0x88 later to 0x7C0 earlier than Europe, changing about 70 times, so the 662
unplaced names sit near those change points.

Checked by hand so far:

| USA address | Name | What we confirmed |
|---|---|---|
| `0x08000618` | `AgbMain` | Entry `main` |
| `0x08006A5C` | `ResolveResourceByEncodedId` | The table lookup above |
| `0x0801E164` | `ComputeEnemyDefeatExperience` | EXP per kill: with L = level + 1, cap = max(3L, level + 13). If the monster's EXP value is over the cap you get 9L, otherwise 3 x the value; x10 when a monster flag byte is 3 |
| `0x0801E1B0` | Signboard EXP lookup | EXP still needed = table at `0x4DC7F8`[level] - current EXP |

RAM facts confirmed in that code: `0x03003600` holds the pointer to the current character record;
EXP is at record `+0x28`, level at `+0x2C`. Unconfirmed addresses from cheat-code sites are listed in
`docs/research/existing-hacking-resources.md`.

Bonus type codes (from the accessory table, matching item descriptions): 1 STR, 2 DEX, 3 INT, 4 VIT,
7 walk speed (Speed Ring 30, Ring of Haste 50), 14 attack, 15 defence, 26 extra weapon slots (Case),
27 extra item slots (Knapsack). Others not named yet.

## Tools

| Script | Does |
|---|---|
| `tools/rom_survey.py` | Header, free space, entropy map, ASCII strings |
| `tools/relsearch.py` | Finds a word when the text encoding is unknown |
| `tools/ss2text.py` | Dumps the script with the character table above |
| `tools/ss2data.py` | Dumps every table above to CSV (`build/data/`) |
| `tools/show_stats.py` | Prints stat blocks beside names, for working out fields |
| `tools/gbadis.py` | Thumb/ARM disassembly with literal-pool values resolved |
| `tools/findptr.py` | Finds pointers into an address range |
| `tools/port_symbols.py` | Ports Europe function names to USA addresses |
| `tools/dump_drops.py` | Lists every monster drop with its real odds |
| `tools/build.py` | Builds the hack: original ROM + `hack/patches.py` -> `build/ss2-hack.gba` and a `.bps` patch |
| `tools/emu.py` | Presses buttons in a running mGBA window and saves screenshots, without taking focus |
| `tools/gdb.py` | Reads and writes the running game's memory (mGBA started with `-g`) |

The [published table exports](../references/usa-tables/) cover the original USA game and the Solo build. Use the tools above with your own dump to extract the script and inspect other ROM data. Local output goes in the ignored `build/` directory.
