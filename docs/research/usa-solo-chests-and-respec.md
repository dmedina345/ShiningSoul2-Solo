# USA ROM: solo Yellow Chests (Shine Force) and respec, static analysis

Historical research. For current playtest behavior see the [release checks](../checks/).

Shining Soul II (USA), `build/run/base.gba` (SHA-1 541469b3..., same as the original). File offset =
bus address - 0x08000000. Every item says **VERIFIED** (read from USA bytes or disassembly in this session)
or **UNVERIFIED**. "EU C" = the Europe decompilation, used for logic only. Scratch scripts:
`build/ref/scratch-respec/`. Nothing was run in an emulator.

Status: Part A complete (patch bytes in A5, assembled and disassembled from a scratch copy, not run).
Part B stops at field map, hook candidates and free space.

---

## Part A. Link-only Yellow Chests for a solo player

### A1. How the Force (weapon class 10) works

1. **Charging.** In `TaskPlayerGameplayState` (EU C `code_0800CF58.c:1812, 1934`): while the attack button is
   held more than 0x14 frames, the weapon kind is 10 and SP (player+0xC2 EU) > 0, the player sets a
   "Force ready" flag (EU player+0x134, USA +0x140). That flag goes out every frame in the player's link
   packet: word 1 bit 10 = packet byte 5 bit 2 (EU C line 3484). The packet also carries x (bits 4-15),
   y (bits 16-27) and **facing** (bits 28-31 = byte 3 high nibble, = player f1C = direction - 1:
   0 down, 1 down-left, 2 left, 3 up-left, 4 up, 5 up-right, 6 right, 7 down-right; EU C lines 1823-1845,
   1915). Facing meaning: VERIFIED in EU C only; USA packing of x/y VERIFIED (orb task reads the same bits).
2. **The "between players" check** (USA 0x08011080-0x08011108, VERIFIED): for every connected player in the
   same team (player+0x74 USA), count teammates (ip) and teammates whose packet state is 0 or 1 (idle/walk)
   with byte 5 bit 2 set (r6). If `r6 == ip` (all teammates holding Force) and this player has the lowest
   index, call `EnqueueLinkEligiblePlayerCentroidAreaAttack` (USA 0x08067F30, `bl` at 0x08011108), which
   queues link message tag 0xA5 (`movs r0,#0xa5` at 0x08067F5A). **There is no player-count gate: solo,
   ip = r6 = 1 and the orb starts.** (Guides confirm a solo Force Ring works on the Koldazhek Egg.)
3. **The orb** = `TaskEligiblePlayerCentroidAreaAttack`, USA **0x08078AA8** (VERIFIED by disassembly; EU
   0x08078BCC), started by 0x080792A0. Each frame it:
   - sums the x/y of all team members still holding Force (loop 0x08078C0A-0x08078CA0; members array at
     sp+8, sum at sp+0x84/0x88, member count n at sp+0xA0, power sum at sp+0xB0), ends if any member let go
     (0x08078CA2-0x08078CA8);
   - divides the sum by n (two calls to `__udivsi3` 0x080B8FDC at **0x08078CC4 and 0x08078CCE**) = the
     **centroid of the players**; the orb (pos at sp+0x60/0x64) accelerates toward it;
   - drains SP of the local team member every 60 ticks;
   - hits **scene objects** with `DamageFirstOverlappingSceneObject` (USA **0x0801F868**, call at
     0x0807908E) using the orb box at sp+0x68 = literal **0x00100010 (16x16 px) at file 0x078C78** (loaded
     once, at 0x08078B2E), damage `(n*10 + power)/5` (0x08079074-0x08079084);
   - hits enemies (and versus-mode players) with the same 16x16 box (tests at 0x080790F4 / 0x08078FD6).
4. **So the link-only lock is geometric, not a count check.** The orb sits on the players' centroid. With
   two or more players standing on both sides of (or above and below) an object that nobody can walk onto,
   the centroid lands on it. Solo, the centroid is the player himself, so the orb can never leave him and
   never reaches the tombstone, pyramid or floating ball.

### A2. The objects (destructible scene objects) and the hit tests

- Destructibles and chests are one system: `RunRecordDefinedDestructibleSprites` (USA about 0x08027AD8,
  literals VERIFIED: 0x084ED71C object table, 0x08506690 config table, 0x58C/0x1E4C/0x1E50 scene offsets).
  Placed objects live at scene (`[0x03005E44]`) +0x58C, 0x24 bytes each, count at +0x48; object HP at +0x10,
  state at +0x14 (10..12 = hit/opening), breaker's class at +0x12, definition pointer at +0x20.
- **Object definition table, file 0x4ED71C**, 0x194-byte records (six name slots, stats at +0x174):
  +0 HP/3, +6 flags, +7 break sound, +8 sprite config, +0xC width, +0xE height, +0x10 loot tier.
  65 records (ids 0-64). VERIFIED (`objtable.py`). Notable groups:
  - ids 6, 7, 9 (HP 90) and 20, 23-29 (HP 150): the breakable cubes/balls/blocks (flags 0 except 26 = 1;
    150 HP = exactly "2 Bombs": a bomb does 50-69 or 100-139).
  - ids 30-60 (flags 0x80 = chest, opening animation): chests in three configs per area tier:
    config 0 tiers 2,10,14,16,22,27,31,35,39,44; config 1 tiers 3,11,17,23,28,32,36,40,45,49;
    **config 3 (gold) tiers 5,13,18,24,29,33,37,41,46,50**.
  - ids 62-64 (config 4, fixed loot): tier 25 = Yogurt Ring, tier 42 = Oblivion III, tier 19 = Arbiter II
    (the Yogurt chest, the Tower-Key chest, one more fixed chest).
- **Who can hit what** (flag byte +6):
  - weapons `AttackFirstOverlappingSceneObject` and the Force orb `DamageFirstOverlappingSceneObject`
    skip objects with `flags & 3` (USA 0x0801F8A0-0x0801F8AE: `ldrb [def,#0x17A]; and #3; bne skip`, VERIFIED);
  - bombs (`DamageAllOverlappingSceneObjects`, EU C) skip only `flags & 1`.
  - So the link-only objects are ordinary flag-0 objects. Weapons and the orb could break them; they are
    simply out of reach (only a flail reaches the Derelict cube; nothing solo reaches the other three).
- When HP reaches 0 the object breaks; if its placement has the "spawn" field set it sets scene flag 8 and
  the room's script reveals the chest; if its definition has a loot tier it rolls
  `GenerateTieredRandomItem` (USA 0x0805C4B0) for the breaker's class (EU C `code_08021DC4.c:5120-5160`).
- **Placement (area/room) of the four link-only objects: UNVERIFIED.** Room object lists are not plain
  pointer-addressed records (a raw scan finds hundreds of false matches); find them at runtime instead
  (watch scene+0x58C in the room).

### A3. What the Yellow Chests hold

- Loot table `GenerateTieredRandomItem` USA 0x0805C4B0 reads tier rows at **file 0x53BC08** (36 bytes:
  u16 enchant chance, 8 per-class item lists; class 8 uses list 6). Decoder `tiers.py`, VERIFIED against
  the known fixed chests above.
- The Yellow Chests are, by every sign, the **gold chests (config 3)**: enchant chance 100 (every item is
  enchanted, matching the community note "gold chests: no gold, 100% enchant"), one random item from the
  opener's class list for that area tier: class weapons and spell books of the area, area armour/helmets/
  gloves, area rings, and small chances of Mithril 2.3%, Dark Matter 1.2%, Orihalcon 1.2%, letters S/E/G/A,
  sacrifice animals, Tower Key (higher tiers). Example tier 41: Warrior gets Broadsword/Saber/Estoc...,
  Ring Mail/Sir Coat/Bronze Armor..., Gold Ring/Gold Medal/Tempest Ring.
- Which tier each of the four uses depends on its dungeon (cfg-3 ids 32..60 = tiers 5..50). UNVERIFIED per
  chest (needs the placement). Advance mode adds 50 to the tier.

### A4. Candidate fixes (details and bytes in A5)

1. **Recommended: solo orb leads ahead of the player.** When the team has one member (n == 1), add a fixed
   offset in the player's facing direction to the orb's target, so the orb flies 48 px ahead. Needs new
   code (~0x70 bytes plus a 16-byte table): more than 40 bytes, so it is a small hook plus a routine in
   free space.
2. **Data-only: bigger orb.** Change the orb box literal at file 0x078C78 from 16x16 to, for example,
   96x96. Four bytes, no code. Affects every orb (solo and multiplayer) and its enemy hits.
3. Rejected: "treat player count as 2" (there is no such check); "let bombs open them" (bombs already can;
   they cannot be thrown there).

### A5. The patches

**Patch 1 (recommended): the solo orb leads 48 px ahead of the player.** 20-byte hook + 0x74-byte routine.
Assembled by `build/ref/scratch-respec/asm_orb.py` into a scratch copy (`orb_test.gba`) and checked with
`tools/gbadis.py`; base bytes VERIFIED; behaviour UNVERIFIED (not run).

| File offset | Expect | New | Why |
|---|---|---|---|
| 0x078CC0 (20 bytes) | `21 98 28 99 40 f0 8a f9 21 90 22 98 28 99 40 f0 85 f9 22 90` | `21 a8 02 a9 00 4a 10 47 91 30 fe 08 c0 46 c0 46 c0 46 c0 46` | replaces the two `sum / n` divides with `add r0,sp,#0x84; add r1,sp,#8; ldr r2,=0x08FE3091; bx r2` (+ literal, 4 nops) |
| 0xFE3090 (0x74 bytes) | all `00` | `70b4041c0d1ce6692068311c00f021f820606068311c00f01cf86060012e15d128680d494058c178090907290ed849000ca252180023d056000223681b1823600123d056000263681b18636070bc034b1847034b1847c04654010000d58c0708dd8f0b080030de22d000dede00d022de30002222` | the routine below |

Routine (bus 0x08FE3090): does both divides exactly as before (`__udivsi3` 0x080B8FDC through a local
`ldr r3,=..; bx r3` veneer), then **only if n == 1** reads the member's packet (`[player+0x154]`), takes the
facing nibble (byte 3 >> 4, ignored if > 7) and adds `table[facing]` (s8 pixels, x256) to the target, then
jumps back to 0x08078CD4. Table at 0x08FE30F4 (file 0xFE30F4), 16 bytes, `dx,dy` per facing 0..7
(down, down-left, left, up-left, up, up-right, right, down-right):
`00 30 | de 22 | d0 00 | de de | 00 d0 | 22 de | 30 00 | 22 22` = (0,48) (-34,34) (-48,0) (-34,-34) (0,-48)
(34,-34) (48,0) (34,34). Tune the reach by editing these bytes; keep it under 127 px (the orb's angle code
truncates the distance to s16 in 1/256 px).

```
push {r4-r6}; mov r4,r0 (&sum); mov r5,r1 (&members[0]); ldr r6,[r4,#0x1c] (n)
sum.x = udiv(sum.x, n); sum.y = udiv(sum.y, n)
if n != 1 goto done
pkt = [[r5] + 0x154]; f = pkt[3] >> 4; if f > 7 goto done
sum.x += (s8)table[2f] << 8; sum.y += (s8)table[2f+1] << 8
done: pop {r4-r6}; ldr r3,=0x08078CD5; bx r3
```

What it affects:
- Solo: the orb launches from the player and settles 48 px ahead in the facing direction and follows him
  (facing is updated while walking, so turn to steer). It now damages enemies there instead of on top of the
  player (the same small damage). Stand at the edge facing the tombstone / pyramid / ball and hold B.
- Multiplayer co-op: unchanged (n >= 2 skips the offset; the divides are identical). Link-safe: every machine
  computes the offset from the same received packet, so the orb stays in sync.
- Versus mode with one-player teams: that player's orb also leads (harmless).
- Cost: as before, SP drains every 60 ticks while the orb is out.
- Needs the free space at 0xFE3090 (see the table at the end). If the reach is wrong for one of the four
  objects, change the table only.

**Patch 2 (data only, fallback): bigger orb.**

| File offset | Expect | New | Why |
|---|---|---|---|
| 0x078C78 | `10 00 10 00` | `60 00 60 00` | orb hit box 16x16 -> 96x96 px: reaches objects up to about 48 px + half their width from the player |

Affects every orb, solo and multiplayer: it also hits enemies and versus players in that wider box (a buff
to the co-op Shine Force). Only literal loaded at 0x08078B2E; the other 0x00100010 at file 0x07926C (the
target's box) is separate and stays. Whether 48 px is enough for each object is UNVERIFIED (placements
unknown); Patch 1 can be tuned per direction, Patch 2 only grows a square.

Test plan: Koldazhek Egg first (known solo-Force object) to see the orb lead; then Cemetery
tombstone, Driazhek Pyramid, Demon's Tower Floating Ball I, Unknown Derelict cube; then a two-player link
(or two mGBA instances) to confirm co-op orb is unchanged.

---

## Part B. Respec notes (field map and hook candidates only)

### B1. Character record (pointer at 0x03003600)

| Offset | Field | Evidence |
|---|---|---|
| +0x14 | class | known |
| +0x1C/+0x1E/+0x20/+0x22 | STR/DEX/INT/VIT **base** values | VERIFIED: item use writes them (below); EU `RecomputeEquippedActorStats` copies the saved block then adds gear, so saved = base, gear never stored |
| +0x24 | walk speed | known |
| +0x26 | unspent stat points (+4 per level) | VERIFIED: level-up 0x0801E20C-0x0801E210 `ldrh [r4,#0x26]; adds #4; strh` |
| +0x28 / +0x2C | EXP / level (0-based, cap index 0xC6) | VERIFIED 0x0801E1F0-0x0801E20A |
| +0x3C | unspent skill points (+1 per level) | VERIFIED 0x0801E212-0x0801E216 |
| +0x3E | header halfword kept by the skill menu copies | EU audit; meaning unknown |
| +0x40+4i / +0x42+4i (i=0..7) | skill i level / partial progress | USA skill menu uses the same layout (refund block 0x0807ACD2-0x0807AD1A edits +4/+6 of a 36-byte copy of record+0x3C); level n to n+1 costs n+1 points, so invested = n(n+1)/2 + progress (community audit, runtime-tested on EU) |
| +0x7C | equipped weapons (coordinator note) | not re-checked |

- **Stat boosters are folded into the base stat** (no counters). USA `ApplyLocalConsumableAction`
  **0x0805BCC8** (VERIFIED): effect kind at item def +0x178, amount +0x17A; kind 6 STR (+0x1C) +1 if <= 499
  (0x0805BE02-0x0805BE1A), kind 7 DEX (+0x1E), kind 8 INT (+0x20), kind 9 VIT (+0x22) +1 if <= 332
  (0x0805BE5C-0x0805BE6C: cap 0x14C). So caps are 500/500/500/333.
- **Name-entry bonuses** (+5 STR/DEX/VIT/INT, +30 resists, items) are added into the base stats / resists at
  creation (EU C `code_0801AAF8.c:318-367`). Not stored separately.
- **Respec arithmetic that needs no history:** for each of the four stats, `pool += max(0, base - class
  template)`, `base = template` (template = file 0x4DC2EC + class*32); for each skill, `skillpool +=
  n(n+1)/2 + progress`, `level = progress = 0`. This refunds level points, boosters and name bonuses as free
  points (nothing is lost; the allocation caps still apply when re-spending). Resists, walk speed untouched.
- **Gear after a respec:** armour, helmets and gloves need STR (effective, with gear) >= def byte +0xA0/+0xA1
  and the class bit; if not, the item stays equipped but its active byte (+9) is 0 and it gives nothing
  (EU C `code_0805D094.c`, `CanEquip*`). Weapons: only "valid and not broken" are checked; skill rank only
  scales weapon damage and caps charge tiers. No weapon becomes unusable. UNVERIFIED in USA bytes.
- Max HP = 3*VIT + bonus, max SP = 20*INT + bonus are recomputed by the stat rebuild; call it after a respec
  (EU 0x0801BA74 / caller 0x0801E024; USA about 0x0801B644 by shift -0x430, UNVERIFIED).

### B2. Hook candidates

- **Consumable effect kind** (cheapest): USA dispatcher 0x0805BCC8 sends unknown kinds (5, 0xC, 0xD, 0xE)
  to the fail beep at **0x0805C168** (`movs r0,#0x61; bl 0x08058588; b 0x0805C0A8`). The last test is
  **0x0805C0CA `mov r0,sb` / 0x0805C0CC `cmp r0,#0x12` / 0x0805C0CE `bne 0x0805C168`** (bytes `48 46 12 28
  4b d1`): replace with a long jump to new code that handles kind 0x12 (jump back to 0x0805C0D0), the new
  kind (do the respec, jump to the success tail **0x0805C170**, which plays sound 0x20 and returns 1), else
  jump to 0x0805C168. The item is not removed by this function (the caller removes it).
- **Status menu** (USA): menu object pointer **0x03006590** (EU 0x03006440), view state at menu+4 with a
  5-entry jump table at **0x0807AD3C** (states 0 attribute view, 1 skill view, 2 attribute allocation,
  3 skill allocation, 4 ?), menu function starts **0x0807A4C0** (`push; sub sp,#0x15c`), input words
  0x03001370 area (EU 0x03001308/0x03001324). Skill refund block 0x0807ACD2.
- **Community patches:** Ddhuet `respec` (CN 0x0807B662/66E/68A, EU 0x0807AE5E/6A/86) is only a
  **skill-point refund** on the skill screen (Left refunds one point, using the existing undo code); it
  does not touch stats. `per_character_attribute_caps` turns the status menu's 500/500/500/333 cap compares
  into a per-class table. RandomNelly has USA IPS "attribute respec" and "skill respec" (contents not read).
  Pitfall the EU audit found: after retargeting the refund to the live table, the old second decrement had
  to be removed or each refund took two points of progress.

---

## Free space (VERIFIED zero, and no game code points into it)

There is no usable gap within Thumb `bl` range (4 MB) of the code: every zero run below 0x478000 is inside a
name table (empty language slots / unused records), the font (0x0BA50B) or a sound sample's silent tail
(0x33B29B is inside the sample at 0x331C00, size 0x9CE4). So new code is reached with `ldr rX,=addr|1; bx rX`.

| File range | Size | Evidence |
|---|---|---|
| **0xFE3090-0xFE3FFF** | 0xF70 | all zero; no word in code (0-0xB9174) points into 0x08F80000-0x08FFFFFF or 0x09F00000-0x09FFFFFF; the only words pointing here are the jump tables of a self-contained module at 0xFE0000-0xFE308F that is linked for 0x09FE0000 and whose code there is missing (zeros), and that module is referenced only by an unreferenced table at 0xF84EDC. Dead module, so its padding is free. Inferred safe. |
| 0xFE265C-0xFE2FFF | 0x9A4 | same module, zero padding before its header at 0xFE3000. Same evidence. |
| 32 MB expansion (file 0x1000000+) | 16 MB | precedent: the community USA mod (AlanRMA) and the CN baseline are 32 MiB. Expanding would break mirroring for 0x09FExxxx, which only the dead module uses. |

Not safe (looked free, are not): the 0xE80/0x11B8 gaps in 0x4341B0-0x44C258 and 0x47AB62 (weapon table slots),
0x483529-0x484F34 (17 empty suffix records, the table really has 88 slots), 0x5xxxxx graphics zero runs (blank
tiles inside loaded blocks), 0xBA50B (font), 0x33B29B (sound sample).
