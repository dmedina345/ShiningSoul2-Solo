# USA ROM: forge-material drops and forging (static analysis)

Historical research. For current playtest behavior see the [release checks](../checks/).

Everything below was read from `build/run/base.gba` (USA, SHA-1 in `docs/rom-map.md`) with `tools/gbadis.py`,
`tools/findptr.py`, `tools/hexdump.py` and the scripts in `build/ref/scratch-loot/`. File offset = bus address - 0x08000000.
No emulator was run. Nothing under `tools/` or `hack/` was touched. The Europe C is only a guide; each address and byte
quoted here was re-read in the USA disassembly.

Data files written:
- `build/data/loot_tiers.csv` : all 100 tier rows, named columns (family, ore weights, ore %, gold %).
- `build/data/forge_recipes.csv` : all 452 recipe entries with item names.
- `build/data/ore_boost_patch.csv` : option A below (345 halfword edits: offset, expect, new).
- `build/data/ore_boost_patch_monsters_x4_chests_x2.csv` : option A plus the heavy chest option (5865 edits).

Data in the USA ROM is the Europe address + 0x54E30 for these tables (tier table, shop pools, recipe tables).

## 0. Summary

- Mithril, Orihalcon and Dark Matter are **ordinary weighted entries (item type 9, ids 0, 1, 2) inside the tier
  groups**. There is no separate roll, no material category weight, and no area gate. They appear in the monster
  fallback table and in the wooden, iron and gold chest tables. Crates, shops and every monster's own three drop slots
  never give them. Monsters' own slots only give Bone and Scale (50 entries in `build/data/drops.csv`).
- Real odds for a monster: a kill gives a generic drop 6.25% of the time (solo, item find 0). Of those drops 0.78%
  are ore. So one ore per **2,048 kills** (Mithril 1 in 4,096, Orihalcon and Dark Matter 1 in 8,192 each).
- Wooden and iron chests: 3.125% ore per break. Gold chests: 4.6875%. Chest ore turns into a Healing Drop in areas above 10.
- Forging grade is **not** the sell price. It is the sum of the three items' halfword at item+4 (100 / 300 / 500
  boundaries). A monster-dropped ore carries that monster's EXP stat in that field; a chest ore carries
  `rand%10 + area*10`. A triple whose sum is under 100 can only forge the Bone/Scale recipes, whatever the success roll.
- Success roll compares `rand16 <= *(*0x03003600 + 0x78)` (USA offset +0x78, not +0x6C). Start value 20000, so 30.5%.

## 1. Where the ores come from

### 1.1 USA GenerateTieredRandomItem = 0x0805C4B0 (file 0x5C4B0)

Signature `(u16* out16bytes, tier, category)`. Read in the disassembly:

1. Clears 16 bytes with CpuSet (`bl 0x80b7fe8`). `tier == 0` returns 0 (no drop).
2. `row = 0x0853BC08 + (tier-1)*36` (`ldr =0x0853bc08`, `lsls r0,r4,#3; adds r0,r0,r4; lsls r1,r0,#2`). The table is
   referenced from exactly one place in the ROM (findptr: `0x5C578`).
3. `special = (u16 at row+0) >= (rand16 % 100)` : the **enchant chance**, real chance `value+1` percent. It calls the
   enchant helper `0x0805C190` with flag 0. It does not change the item type, so it has no effect on ores.
4. `category == 8` becomes 6. `group = *(u32*)(row + 4 + category*4)`.
5. `roll = rand() % (group.total + 1)`; every group has `total = 0xFFFF`, so a roll is uniform over 65,536.
6. Entries start at `group + 8`, 8 bytes each: `{u16 type, u16 id, u16 cumulativeUpper, u16 pad}`. The first entry with
   `lo <= roll <= cumulativeUpper` wins (`lo` = previous upper + 1). Type 10 (gold) rolls an amount `rand % (id*15/10)`, minimum `id/2`.
7. For type 9 the item's halfword at +4 is set to `rand%10 + [0x03003290+0x8C]*10` (current area), plus 100 if
   `0x0800C814()` is nonzero (Advance mode). This was read at 0x5C59A-0x5C5C0.

### 1.2 Tier table layout (36 bytes per row, 100 rows, file 0x53BC08 to 0x53CA18)

| Offset | Meaning |
|---|---|
| +0 u16 | enchant chance value (real % = value + 1; 0 on fixed rows) |
| +2 u16 | padding |
| +4 u32 x 8 | pointers to the 8 weighted lists, indexed by "category" |

The category is the **player class of whoever broke a chest** (0 Warrior ... 7 Ninja; class 8 reuses 6). Monster drops
always pass category 0 (`movs r2,#0` at 0x5C70E). Group layout: `{u16 n, u16 total, u16 0, u16 0}` then n entries.

Rows come in repeating shapes (rows 1-50 normal mode, 51-100 Advance = row + 50; the drop code adds 0x32 at 0x5C6FE and in the chest code):

| Family | Rows (normal) | Enchant value | Class lists | Ore weight (of 65,536) |
|---|---|---|---|---|
| Monster generic | 1, 9, 15, 21, 26, 30, 34, 38, 43, 47 | 25 | 1 shared | 512 (Mithril 256, Dark Matter 128, Orihalcon 128) |
| Crate / barrel | 4, 12 | 25 | 1 shared | 0 (75% "nothing") |
| Wooden chest | 2, 10, 16, 22, 27, 31, 35, 39, 44, 48 | 40 | 8 | 2048 (1024 / 512 / 512) |
| Iron chest | 3, 11, 17, 23, 28, 32, 36, 40, 45, 49 | 70 | 8 | 2048 |
| Gold chest | 5, 13, 18, 24, 29, 33, 37, 41, 46, 50 | 100 | 8 | 3072 (1536 / 768 / 768) |
| Fixed rows (keys, souls, shop-like) | 6-8, 14, 19, 20, 25, 42, 56-58, 64, 69, 70, 75, 92 and others | 0 | 1 or 5 | 0 |

Advance mode has the same shapes at +50 (rows 51, 59, 65, 71, 76, 80, 84, 88, 93, 97 are the monster rows, etc.). The family
names for chests/crates come from the chance value and list shape and match the community's runtime-measured rows
(`docs/research/community-patches-and-ideas.md` 1.2). Which exact chest object definition points to which row, and which
map spawn uses which monster row, was **not** decoded in the USA ROM (UNVERIFIED; the chest code does read the row from
`def+0x184`, with +0x32 for Advance, class from `obj+0x12`, at 0x08027F10-0x08027F42).

The ore weight is identical for all 8 class lists of a chest row (checked per class). In every family the ore entries are
three adjacent entries (ids 0, 2, 1 in that order) followed by about 14 tiny consumable entries and then a **last entry that
absorbs the rest of the range** (gold for monsters, wooden and iron chests).

### 1.3 Real ore odds

Monster kill (`GenerateActorDropRecord`, USA 0x0805C5D4):
- Roll rand16 against the monster's 3 own slots first (actor+0x3A4..; these give cards, Bone, Scale, souls, etc.).
- If none hits: `rand & 0xFF`; `base = item-find byte (0x03003E00 + player*0x158 + 0x80)` plus 0x10 / 0x15 / 0x1A / 0x20 for 1/2/3/4 players
  (code at 0x5C6C8 / 6CE / 6D4 / 6DA); a drop happens when `base > roll`.
- Then GenerateTieredRandomItem(out, actor+0x78 [+0x32 in Advance], 0). Tier 0 = never drops.

| Monster generic row | Per generic drop | Per kill, solo, item find 0 (x 16/256) |
|---|---|---|
| ore total | 512/65,536 = 0.781% | 0.0488% = 1 in 2,048 |
| Mithril | 256/65,536 = 0.391% | 1 in 4,096 |
| Orihalcon | 128/65,536 = 0.195% | 1 in 8,192 |
| Dark Matter | 128/65,536 = 0.195% | 1 in 8,192 |

All 20 monster-shaped rows have the same ore weight, so ore odds do not grow with depth. Each +1 of item find adds 1/256 to the
drop chance, not to the ore share. With four players: (0+32)/256 = 12.5%, so 1 in 1,024.

Chest breaks (all conditional on the chest type, no "nothing" entry in wooden, iron or gold lists): wooden and iron 3.125%
(1 ore per 32 breaks), gold chest 4.6875% (1 per 21.3). Chest ore code at 0x08027F4C-0x08027F5E: `if area > 10 and type == 9 then type = 1, id = 1`.
So ore from chests exists only in areas 1-10. Monster ore has no such conversion.

Gold per generic monster drop is 16,640/65,536 = 25.39% (last entry); gear entries 0-127 are untouched by the options below.

### 1.4 The value stored at item+4 (what the forge calls "grade")

- Chest or generic path: `rand%10 + area*10` (+100 Advance), stored by GenerateTieredRandomItem.
- Monster kill: `GenerateActorDropRecord` overwrites it afterwards: at 0x5C71C-0x5C724 `ldr [actor+0x388]; strh -> out+4`.
  actor+0x204 is the monster record copy, so actor+0x388 is record+0x184 = stat +0x10 = the monster's **EXP stat** (u32, low 16 bits stored).
  Same for own-slot Bone/Scale (0x5C638-0x5C63C).
- Real monster EXP stats (tools/ss2data.py monsters, stat +0x10): normal ids 0-196: median 53, max 120, 182 of 197 under 100;
  Advance ids 197-393: median 140, max 210, 35 of 197 under 100 and none over 299.
- The sell price of a material (`CalculateItemValue` USA 0x0805ADD4, material case at 0x0805AF62) is the record's base price
  (stat +0: Mithril 1000, Orihalcon 2500, Dark Matter 2000, Bone 100, Scale 200 gold), not the +4 field. The fuse tier does **not** use it.
  The forge uses the price only for the goodwill update (section 2.3).

### 1.5 Three ways to boost ores

All edits are little-endian. Verified against the ROM; the first one is fully generated.

**Option A (recommended, "slight"): widen the ore entries in the 20 monster groups, paid by the gold entry.**
Rule per group: the three ore entries get width x4 and every entry from the first ore entry to the one before the last entry gets
its cumulative upper bound increased (an ore entry gets the running sum of its widening, the tail entries the full +1,536).
The last entry (gold, upper bound 0xFFFF) is not edited and shrinks. 345 edits, all listed in `build/data/ore_boost_patch.csv`
with `file_offset, expect_hex, new_hex`. Full set for monster row 1 (group at file 0x507350, ore entries are #128-#130):

| offset | expect | new | entry |
|---|---|---|---|
| 0x50775C | FF BC | FF BF | #128 Mithril upper 0xBCFF -> 0xBFFF (width 256 -> 1024) |
| 0x507764 | 7F BD | FF C1 | #129 Dark Matter 0xBD7F -> 0xC1FF (128 -> 512) |
| 0x50776C | FF BD | FF C3 | #130 Orihalcon 0xBDFF -> 0xC3FF (128 -> 512) |
| 0x507774 | 2F BE | 2F C4 | #131 consumable, +0x600 |
| 0x50777C ... 0x5077DC | 3F BE ... FF BE (step 8 bytes) | 3F C4 ... FF C4 | #132-#144, each +0x0600 |

(Each value is +0x0600; the exact list for all 20 rows is in the CSV, the group starts are 0x507350 (row 1), 0x508090 (9), 0x508EA0 (15),
0x509900 (21), 0x50A2F8 (26), 0x50ACD0 (30), 0x50B690 (34), 0x50C048 (38), 0x50CA58 (43), 0x50D4B0 (47), then rows 51, 59, 65, 71, 76, 80,
84, 88, 93, 97 at 0x50DF30, 0x50EF80, 0x50FF68, 0x5109E8, 0x511338, 0x511CA0, 0x512648, 0x513020, 0x513A88, 0x514580.)

Arithmetic (per generic monster drop, then per kill solo, item find 0):
- Before: ore 512/65,536 = 0.781%; per kill 0.0625 x 0.00781 = 0.0488% = 1 in 2,048. Gold 16,640 = 25.39%.
- After x4: ore 2,048/65,536 = 3.125%; per kill 0.0625 x 0.03125 = 0.195% = **1 in 512** (Mithril 1 in 1,024; Orihalcon, Dark Matter 1 in 2,048 each).
  Gold 15,104/65,536 = 23.05% per generic drop (per kill 1.587% -> 1.440%). Weapon, armour, helmet, glove and accessory entries unchanged.
- For a stronger boost the same generator takes another factor: `python build\ref\scratch-loot\oreboost.py 8 1 <out.csv>` gives x8
  (delta 3,584, gold 13,056 = 19.9%, ore 6.25% per drop, 1 in 256 kills, 20 groups, same shape).
Safe because the ore entries are adjacent, nothing follows the tail except the last (gold) entry, and the gold entry is wide enough.
The rule asserts this per group (the generator stops otherwise). Dedupe check: no group is shared between a monster row and any other family.

**Option B (one byte, doubles every generic drop including ore): raise the solo generic-drop base.**
- Offset 0x5C6C8, expect `10 30` (`adds r0,#0x10`), new `20 30` (`adds r0,#0x20`).
- Solo chance (0 + 16)/256 = 6.25% becomes 32/256 = 12.5%. Ore per kill 0.0488% -> 0.0977% (1 in 1,024). Gear and gold drops also double
  (nothing is reduced). Items-find bonus still adds 1/256 per point.
- The 2/3/4-player constants are at 0x5C6CE (`15 30`), 0x5C6D4 (`1A 30`), 0x5C6DA (`20 30`) if you want them to follow.
- A + B together: 12.5% x 3.125% = 0.39% per kill = 1 in 256.

**Option C (heavy, chests): double ore in wooden and iron chest lists.**
`build/data/ore_boost_patch_monsters_x4_chests_x2.csv` (5,865 edits = the 345 above + 5,520 for 320 chest groups; gold chests are skipped
because their last entry is only 80 wide). Wooden/iron ore 3.125% -> 6.25% per break; the chest gold entry shrinks from 8,960 to 6,912
of 65,536 (13.7% -> 10.5%). Only areas 1-10 matter, since chest ore becomes Healing Drops above that. Not recommended unless you want
chests to be the main supply; it is many edits for a small gain compared with option A.

I did not write a code-cave "extra ore roll"; it would avoid touching the tables but I could not verify free space or hook points,
so it is UNVERIFIED and not offered.

## 2. Forging

### 2.1 Functions (USA)

| Function | USA address | Europe address |
|---|---|---|
| ClassifyThreeItemSubtypePattern | 0x080839EC | 0x08084200 |
| SynthesizeRandomItemFromThreeInputs | 0x08083C08 | 0x0808441C |
| CalculateItemValue | 0x0805ADD4 | 0x0805AE94 |

Classify verified instruction by instruction: needs three type-9 items; ordered subtype triples 000=1, 222=2, 111=3, all-distinct{0,1,2}=4,
020=5, 101=6, 010=7, 121=8, 212=9, 202=10, 002=11, 110=12, 001=13, 112=14, 221=15, 220=16, 200=17, 011=18, 100=19, 211=20, 122=21, 022=22,
333=23 (Bone x3), 444=24 (Scale x3), else 0.

### 2.2 The success check and the "guaranteed forging" patches

Disassembly of the check (USA):

```
08083cc0: bl rand            ; 0x080008C8
08083cc4: ldr r1,=0xffff ; ands r1,r0          ; r1 = rand16
08083cc8: ldr r0,=0x03003600 ; ldr r0,[r0]     ; character record
08083ccc: ldr r0,[r0,#0x78]                    ; goodwill (u32)
08083cce: cmp r1,r0
08083cd0: bls  0x08083cd4                      ; rand16 <= goodwill : success, continue
08083cd2: b    0x08084008                      ; failure -> fallback path (same target as "pattern 0")
08083cd4: (success path: sum the three +4 halfwords, pick tier ...)
```

**Patch A (always pass the roll), 2 bytes.** The rand call stays, so RNG order is unchanged.

| offset | expect | new | why |
|---|---|---|---|
| 0x83CD0 | `00 D9` (bls +0, i.e. to 0x08083CD4) | `00 E0` (b +0, i.e. to 0x08083CD4) | the conditional branch becomes unconditional; the `b 0x08084008` at 0x83CD2 is never reached |

Confirmed by disassembling a patched in-memory copy: `08083cd0: 00e0 b #0x8083cd4` then `08083cd2: 99e1 b #0x8084008` (dead). Only the failure
branch is skipped. A pattern code of 0 (not three materials, or a mixed non-recipe triple) still fails at 0x8083CBE.
(Alternative: nop the failing `b` at 0x83CD2, `99 E1` -> `C0 46`. Same effect.)

**What Patch A does not cover: the total-value check.** After the roll, the code adds the three items' halfwords at +4
(`ldrh [r6,#4]`, `[r6,#0x14]`, `[r6,#0x24]` at 0x83CD6-0x83CDE) and compares with 0x63:
- sum 100-299 -> tier 0, 300-499 -> tier 1, 500+ -> tier 2 (0x83CE6-0x83D06, matches Europe).
- sum under 100 -> branch at 0x83CE4 to 0x083FD0 which accepts only patterns 23 and 24 (Bone/Scale triples), every other pattern goes to the
  fallback at 0x08084008.

Since a monster ore carries the monster's EXP stat and a chest ore carries `rand%10 + area*10`, an early triple of ores
(e.g. three goblin drops = about 12, or three area-1 chest ores = 30-57) is under 100 and cannot forge recipes at all, with or without Patch A.

**Patch B (low sums use tier 0 instead of failing), 2 bytes, optional but needed for early recipes.**

| offset | expect | new | why |
|---|---|---|---|
| 0x83FD8 | `16 E0` (b 0x08084008, the failure) | `89 E6` (b 0x08083CEE) | in the under-100 branch, patterns other than 23/24 now go to `movs r6,#0` (tier 0) at 0x83CEE and on to the normal recipe dispatch |

Disassembly of the patched copy: `08083fd8: 89e6 b #0x8083cee`, `08083cee: 0026 movs r6,#0`, `08083cf0: 0ae0 b #0x8083d08`. Bone and Scale triples still
take their 0x83FDA / 0x83FEC branches, so the Bone/Scale armour recipes (first row of tables 23/24) are unchanged. Balance note: patterns 1-22 with a
sum under 100 now give the tier-0 results (e.g. Mithril x3 -> Elemental Sword and the other class weapons) instead of failing.

### 2.3 Goodwill (save+0x6C in Europe = record+0x78 in USA)

- Where: `*(0x03003600) + 0x78`, a u32. (The Europe layout has it at +0x6C; the USA record is different.)
- Initialised for a new character: file 0x13560 `ldr r0,[pc]` (literal at 0x13624 = `20 4E 00 00` = 20000), 0x13564 `str r0,[r3,#0x78]`, in the new-character
  initialiser that starts at 0x080132B4 (no symbol). The literal has exactly one reference (checked with a literal-pool scan).
  Start chance: 20,001/65,536 = 30.5% per attempt. To start at 100% change `20 4E 00 00` at 0x13624 to `FF FF 00 00`
  (expect `20 4E 00 00`); only the first fuse then risks lowering it, see below. This is only an alternative to Patch A.
- What raises it: after every fuse (0x08084694-0x080846D0), `goodwill = goodwill + (price(in1)+price(in2)+price(in3)+goldPaid)/10 - price(output)/10`,
  where price is `CalculateItemValue` (0x0805ADD4, `bl` at 0x80846..), clamped to [0, 0xFFFF] (`cmp` with 0xFFFF at 0x80846CC). Paying gold feeds it;
  forging an expensive item drains it. I did not search the whole ROM for other writers (UNVERIFIED); the Europe source only has this one.
- It is also an input to the +N roll: `score = ((valueSum + factor) * goodwill >> 18) + 3`, capped at 20 (0x80844AC-0x80844D8), where `factor = goldPaid/10000 + 1`.
  Patch A does not change that, so a low goodwill still means a low +N.

### 2.4 Gold bonus to "+N" and the dead zone

Code at 0x08084526-0x08084566 (USA): `roll = goldPaid + rand % 200000` (0x30D40), then the bracket scan over 5 words at **file 0x5419B4**
(bus 0x085419B4, referenced only from 0x845AC):

| word | file offset | value |
|---|---|---|
| 0 | 0x5419B4 | 99,999 (0x1869F) |
| 1 | 0x5419B8 | 188,506 (0x2E05A) |
| 2 | 0x5419BC | 243,823 (0x3B86F) |
| 3 | 0x5419C0 | 278,396 (0x43F7C) |
| 4 | 0x5419C4 | 300,000 (0x493E0) |

A roll below word 0 adds +0; a roll in `[word k-1, word k)` adds +k; a roll at or above word 4 falls out of the scan with no addition
(0x808454E: `cmp r4,#4; bhi` exit). That is the dead zone: because the roll is `gold + 0..199,999`, brackets stop paying at 100,000 gold already
(average gold part: 1.95 at 100,000, 1.50 at 188,506, 0.43 at 278,396, 0.00 at 300,000 and above; computed by simulating the exact loop, `goldbonus.py`).

**Patch C (removes the dead zone, +4 at and above the top bracket), 4 bytes of data:**

| offset | expect | new | why |
|---|---|---|---|
| 0x5419C4 | `E0 93 04 00` | `FF FF FF FF` | top bracket upper bound 300,000 -> 0xFFFFFFFF; any roll from 278,396 upward now returns +4 |

Simulation of the unmodified loop with the patched table: gold 188,506 average 1.50 -> 3.27; 278,396 and above -> 4.00 exactly; 0 to 100,000 unchanged.
The table has one reader (findptr over the data range found a single reference, at 0x845AC).

### 2.5 Recipe tables (USA = Europe + 0x54E30)

Entry = `{u16 item type, u16 item id}` (type first; the Europe note had these reversed). Selection (USA code 0x08083D84-0x08084090):
- Patterns 1-4: 14 entries per tier, tier stride 56 bytes, tables at 0x08541010, 0x085410B8, 0x08541160, 0x08541208. Index = `rand % 14`.
- Patterns 5-10: 8 entries per tier, stride 32, tables at 0x085412B0, 0x08541310, 0x08541370, 0x085413D0, 0x08541430, 0x08541490. Index = `rand & 7`.
- Patterns 11-22: 3 entries per tier, stride 12, tables from 0x085414F0, step 0x24 (0x08541514 ... 0x0854167C). Index = `rand % 3`.
- Patterns 23 and 24: rows of 4 entries, 16 bytes per row at 0x085416A0 and 0x085416E0; row 0 is used when the sum is under 100, rows 1-3 for tiers 0-2.
- 0x08541720 and later (Europe 0x084EC8F0..0x084ECB84) are the fallback tables (rare fixed picks, u32 value tables, the +N weights at 0x08541960,
  the gold brackets at 0x085419B4), not recipes.
The 452 recipe entries with resolved names are in `build/data/forge_recipes.csv` (columns: pattern, ordered subtypes, materials, table address, tier, slot, entry address, file offset, type, id, name).

## 3. Unverified / open

- Which chest object definitions use which tier row, and which map spawns use which monster row (tier = actor+0x78 comes from spawn data): UNVERIFIED in USA.
  The row-family names rely on the enchant chance and list shape, consistent with the community's measurements.
- Whether any code other than the fuse function writes the goodwill word: UNVERIFIED (none seen in the Europe source).
- The 2/3/4-player constants and Option B were only read, not run. All patches were applied to a scratch copy and re-disassembled (the copy was deleted); nothing was run in an emulator.
- Patch B changes balance (low-value triples forge tier-0 gear); it was not playtested.
- Effects of the `special` flag on type 9 beyond "enchant helper does nothing for materials": the helper at 0x0805C190 was not decoded in this session.
- Advance-mode row numbers (+50) were checked against the table shapes, not against spawn data.

## 4. Scripts (build/ref/scratch-loot/)

`tiers.py` (group parser), `ores.py`, `rowdump.py`, `csvtiers.py` (writes loot_tiers.csv), `oreboost.py <K_monster> <K_chest> [out.csv]`, `recipes.py` (writes forge_recipes.csv),
`goldbonus.py` (bracket simulation), `exp.py` (monster EXP stats), `pools.py` (shop pools: no type-9 entries), `callers.py` (BL callers), `litrefs.py` (literal-pool refs), `applytest.py` (applies patches A, B, C and option B to a scratch copy for disassembly).
