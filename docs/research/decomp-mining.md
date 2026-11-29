# SS2Decomp mining report (Shining Soul II, EU decomp -> USA ROM hack)

Historical research. For current playtest behavior see the [release checks](../checks/).

The [pinned European decompilation](../../references/SS2Decomp) supplies the C source, headers and function catalog.

## How to read this

- Paths are relative to `SS2Decomp/`. `src/X.c:a-b` = line range at the pinned tip. Addresses are EU ROM (0x08xxxxxx). Table "fingerprints" are
  given so you can search the USA ROM; EU->USA addresses will shift, tables keep their contents.
- **VERIFIED-IN-CODE** = I read the C body (the arithmetic/branches are the evidence). **DATA-VERIFIED** = I decoded the table from `data/rodata_libgcc_end.s`
  (`.2byte/.byte` lists). **NAME/COMMENT-ONLY** = the function name or its `/* [Name] ... */` comment is the only evidence (these are machine-written
  first-pass guesses; many comments are accurate about arithmetic but invent meaning).
- **Big limitation:** most ROM data is still `.incbin "baserom.gba"` in the repo (the ROM is not in the repo). Tables I could NOT read are flagged
  "INCBIN". For those you must read the same offset in your USA ROM (EU file offset = address - 0x08000000).
- The decomp assigns **no class names**. Class ids are only numeric (0..8). I describe them by which weapon kinds and skill slots they use.
- Struct offsets: player runtime record = `gUnk_03003CE0[i]`, stride 0x14C. Save/character record = pointer in `gUnk_030034E0` (EU). Enemy actor =
  `gUnk_030056F4[i]`, stride 0x2E0, 5 slots. Enemy definition table = `gUnk_0847AD3C`, stride 0xD8, copied to actor+0x204.

---------------------------------------------------------------------------------------------------

# TOPIC 1: CLASS BALANCE

## 1.1 Class ids and per-class tables

- Normalised class index = `GetNormalizedCharacterClassIndex` EU 0x0801DE60, `src/code_0801AAF8.c:2198-2217`: reads save halfword +0xA, **maps 8 -> 6**,
  else returns it. VERIFIED-IN-CODE. So the 9th character (class 8) uses class 6's skill logic everywhere (skill readers do the same remap:
  `code_0801AAF8.c:1610, 1734, 1862`). Only the starting-item switch (`InitializeNewCharacterStatsAndItems`) and the stat template treat 8 separately.
- Class starting stats: `CopyClassStatTemplates` EU 0x0801DFE8 (`code_0801AAF8.c:2303-2316`) copies 32 B from `gUnk_0848FA48 + idx*32` (table size 0x120 = 9 classes;
  INCBIN, EU file 0x48FA48) and 48 B from `gUnk_0849E580 + idx*48`. VERIFIED. The 48-byte table is decoded (`rodata_libgcc_end.s:30418`): first halfword per class =
  `20,0,17,33,20,0,17,33,17` (looks like sprite/palette/appearance id), second halfword always 3, rest zero. It carries no balance data.
  The 32-byte template is copied to save+0x10. Layout seen through code: +0x10 STR, +0x12 DEX, +0x14 INT, +0x16 VIT, +0x18 walk speed (BA74 reads
  `gBA74Cls[class].f8` = template+8), +0x1A free stat points (+4 per level-up), +0x1C EXP u32, +0x20 level u32, +0x24..+0x2E six element resistances (name bonus
  codes add +30 to these), +0x30 skill points (+1 per level-up). Level-up code: `AddExperienceAndAdvanceOneLevel` EU 0x0801E4CC `code_0801E244.c:198-225`.
- **No per-level growth table exists.** Level-up only does `+4` to save+0x1A and `+1` to save+0x30 (VERIFIED, lines 220-222). Stats come from the template + spent
  points + equipment. (No class-dependent growth found.)
- EXP thresholds: `gUnk_0848FF54` (DATA-VERIFIED, `rodata_libgcc_end.s:30398`), **115 u32 entries**, first values 9, 0x118, 0x2A8, 0x550, 0x960, 0xF28 ...
  last 0x517D68. The level code allows levels up to 199 (rejects when level > 0xC6, `code_0801E244.c:212`) but the table has only 115 entries, so above ~115 it reads the
  following set table. Fingerprint: u32 sequence `09 00 00 00 18 01 00 00 A8 02 00 00 50 05 00 00`.
- Starting equipment per class (DATA-VERIFIED, `rodata_libgcc_end.s:30140-30330`, used by `InitializeNewCharacterStatsAndItems` EU 0x0801ACB8, `code_0801AAF8.c:182-374`).
  12-byte item records `{u16 type, u16 id, ...}` (type 2 = weapon). Weapon ids (3 slots): class0 {0,69,36}; class1 {169,266,273}; class2 {103,69}; class3 {36,136};
  class4 {169,136,315}; class5 {235,202}; class6 {169,350,378}; class7 {0,202}; class8 {169,169,169}. All classes get body armour record {3,0}. Every character also gets
  gold record at `gUnk_0848FB7C` = bytes `0A 00 00 00 90 01 00 00` -> **type 10 (gold), amount 0x190 = 400** into bag slot 0x18.
  Weapon id 169 is the common first weapon of classes 1,4,6,8, which (below) are the spell-casting classes.
- Name-entry bonus (see 2.1) is applied right after: `code_0801AAF8.c:318-367`.

### Weapon kinds per class, and which skill slot each class uses (VERIFIED-IN-CODE)

`ReadLocalPlayerActionSkillLevel` EU 0x0801CCC8 (`code_0801AAF8.c:1597-1721`), `ReadCharacterActionSkillLevelBySelector` 0x0801D028 (1724-1845),
`GetClassActionCappedValue` 0x0801D34C (1850-1974). Weapon kind = weapon record byte +0x9B (copied to Player+0x10). Skill level halfwords are at save+0x34+4*i
(i = 0..6 -> +0x34,+0x38,+0x3C,+0x40,+0x44,+0x48,+0x4C; i=7 -> +0x50). `ReadEffectiveIndexedSkillLevel` 0x0801E0AC (2339-2350) = halfword at table+4+4*i
where table = save+0x30, **and a stored 7 is read as 8** (so max rank 7 behaves as 8).

| class | non-magic weapon kinds -> skill idx | magic weapon (kind 9) spell id (weapon byte +0xA7) -> skill idx |
|---|---|---|
| 0 | kind1->0, kind2->1, kind3->2 | none |
| 1 | kind5->0 | spells 1..6 -> idx 1..6 |
| 2 | kind7->0, kind3->1 | spell 7 -> idx 5 (save+0x48) |
| 3 | kind2->0, kind4->1 | none |
| 4 | kind5->0, kind4->1 | spells 8..12 -> idx 2..6 |
| 5 | kind6->0, kind8->1 | none |
| 6 (and 8) | kind5->0 | spells 13..18 -> idx 1..6 |
| 7 | kind1->0, kind8->1 | spells 19,21,20 -> idx 3,4,5 |

The "spell id" values 1..21 coincide with the ability-kind ids 1..21 dispatched by `sub_0807386C` (see 1.3). So class 1 casts kinds 1-6, class 2 kind 7, class 4 kinds 8-12
(heal/buffs), class 6/8 kinds 13-18, class 7 kinds 19-21. (The id equality is an inference; the jump tables are verified.)
Charge-tier cap: `GetClassActionCappedValue` returns the same skill halfword, min'ed with weapon byte +0xAC for kind-9 weapons.

## 1.2 Stats, HP/SP, attack delay, walk speed (VERIFIED-IN-CODE)

`RecomputeEquippedActorStats` EU 0x0801BA74 (`code_0801AAF8.c:845-1309`), called as `(player, 0, player+0x38, player+0x58, save+0x30)` by 0x0801E024.
Player record offsets written: +0x38 STR, +0x3A DEX, +0x3C INT, +0x3E VIT, +0x40 walk speed, +0x58 ATK, +0x5A DEF, +0x5C crit chance, +0x5E attack delay (frames),
+0x60 max SP, +0x62 max HP, +0x64 class/appearance, +0x68.. misc bonus bytes (see 1.7), +0x7C six resistances (clamped 0..200), +0xC2 SP, +0xC4 HP.

- **Max HP = 3*VIT + (bonus type 5)** (`arg3->fA += arg2->f6*3`, line 1230; type 5 adds to extra+0xA). Enemies use the same: HP = `record.VIT*3` after player-count scaling
  (`code_08017F7C.c:221`).
- **Max SP = 20*INT + 10*(bonus type 6)** (lines 1231-1235: `((INT<<3)+(INT<<1))<<1`; type 6 value *10). Enemies: `((INT<<1)*4+(INT<<1))*2` = 20*INT (`code_08017F7C.c:222`).
  VIT is forced >= 1 (line 1226), INT >= 0.
- **ATK (+0x58)** = `ScaleItemSkillValue(weapon, skills, weaponATK(+0x9C), class)` + weapon "+N" slot byte + STR + bonus type 14 (lines 1172-1179, 1263+). Class 0 additionally
  `+= 2*L7*(L7+20)/20` (L7 = effective skill idx 7, lines 1236-1240). `ScaleItemSkillValue` EU 0x0801B58C (`code_0801AAF8.c:525-604`): for (class, weapon-kind) pairs it returns
  `L + value*(L+10)/10` with L = the matching skill rank (pairs listed in the table above; class4+kind4 uses `L + value*(8L+100)/100`). So weapon skill rank is a +10%/rank multiplier on
  the weapon's base ATK plus flat +L. Other classes/kinds get no scaling.
- **DEF (+0x5A)** = armour base values + armour "+N" slot bytes + bonus type 15; no VIT term. Only class 0 (skill idx 4) and class 3 (idx 3) scale armour:
  `(v + 2L)*(L+10)/10` (`BA74_def`, lines 819-830; type-5 armour with byte +0xA0 != 0 uses idx 3/2). Other classes use raw armour values.
- **Crit chance (+0x5C)**: only bonus type 19, plus class passives: class 2 `+2*L6`, class 5 `+2*L3`, class 7 `+2*L2` (lines 1241-1252). Class 3: all six resists `+8*L7`.
- **Attack delay (+0x5E)** = weapon byte +0xA4 + bonus type 16 - DEX/20, floored at (weapon +0xA4)/2 (lines 968, 1254-1258). Used as the cooldown: a tick counter increments each frame
  and a swing starts only when `counter >= +0x5E` (`code_0800CF58.c:1138-1145, 1783-1796, 1902-1905`; counter reset to 0 on swing).
- **Walk speed (+0x40)** = class template halfword (+8) + bonus type 7. Movement eases toward it (`code_0800CF58.c:1916-1940, 2455-2475`). Status effects change it via the effect loop
  (e.g. type 3 slows/halves: `halve & 1` halves DEF and walk speed; `halve & 2` halves the stat; lines 1136-1165, 1259-1264).
- **Knockback/"recoil" values**: weapon byte +0xA9 is the knockback impulse (`code_0801E244.c:1040-1043`: `impulse = wpn[0xA9] + player[0x72] - target[0x210]`, negative -> 0, target 0xFF = immune).
  Hit boxes: reach `+0xA5`, size `+0xA6`, optional second box reach `+0xA7`/size `+0xA8` (not for kind 9) (`TestItemAttackBoxesAgainstTarget` 0x0801F024, 839-876).
  Weapon byte +0xBC = element (0 = take element from the equipped slot byte +7, `code_0801E244.c:1550-1551`).

## 1.3 Damage code paths with formulas (VERIFIED-IN-CODE)

All in `src/code_0801E244.c` unless stated. `rand()` = `sub_080008C8`.

**Core kernel** (inline `inl_08021C74`, lines 295-306, also 641-652):
`dmg = max(1, floor( ((100 + rand%50) * (P*P*10 / (P + D))) / div ) / 10)` with P = attack power, D = defence, `div` = 200 normal, 100 crit, 1000 for a "graze".
Net effect: `dmg ~ P^2/(P+D) * (1.00..1.49) / 2` normally, `/1` on crit. (the *10 and /10 cancel). Fingerprint: `mul 0x32`-style mod (`% 50`), `+0x640000` (=100<<16), `0xA` multiply, divisors `0xC8`, `0x64`, `0x3E8`.

**Player hit on enemy (`ResolvePlayerAttackContacts` 0x0801FDD0, 1519-1730; `ApplyPlayerAttackToEnemy` 0x0801F374, 1019-1097; `ComputePlayerAttackEnemyDamage` 0x0801E5B0, 348-488)**
1. Hit roll (lines 1653-1654): `acc = (s16)player+0x3A (DEX)`; for charged state 5, `acc = 3*DEX` (line 1564). `chance = ((acc+10)*125)/(acc + enemyDEX(+0x206) + 20)`; hit if `chance >= rand%100`.
   Hits always when `acc >= 4*enemyDEX + 30`. Fingerprint immediates `0x7D` (125) and `+10`, `+20`.
2. On roll failure: 50% (`rand&1`) "graze" (call with flag 1 -> `noCrit`, divisor 1000, result OR 0x8000, no knockback) else full miss (sound 0x55).
3. Crit (lines 372-381): `(rand & 0x7F) <= player+0x5C + 1` -> divisor 100 (x2 vs normal), else 200. Crit chance = (crit+2)/128, i.e. ~1.6% with no bonus.
4. Power P: normal swing `P = player+0x58 (ATK)`. Charged (`type==5`): `P = (ATK + INT/4) * (tier+5)/4` by default (mode 0); table of exceptions by (normalised class, weapon kind), lines 384-448:
   - mode 1 `(ATK+INT/4)*(tier+18)/20` (~no charge scaling): class0&kind3, class2&kind7, class7&kind1.
   - mode 2 `(ATK+INT/4)*(tier+8)/(extra+5)`: class1&kind5 (extra 3), class5&kind6 (extra 3), class4&kind4 (extra 2) and class4&kind6, class7&kind8 (extra 5).
   - mode 3 `ATK/4`: class3&kind4 while animation frame <= 4 (the early frames).
   `tier` = player+0x26 (charge tier 1..7). Default charge multiplier runs 1.5x (tier1) to 3.0x (tier7).
   There is also a "timed" branch when player flag 0x200000 is set (set in `ResolvePlayerAttackContacts` line 1555 if `player+0x122 <= 15`): `P = (ATK+INT/4)*(player+0x28+10)*8/(player+0x122+0x48)`.
   I could not determine what resets +0x122 or sets +0x28 (NAME/UNKNOWN meaning).
5. Defence D = enemy actor +0x1CE, which `UpdateActorTimedStatusSlots` 0x0801C8F0 (`code_0801AAF8.c:1375-1382`) sets from the definition halfword +0x0A (plus slot-effect changes: poison etc. and status 3/4 effects on actor +0x1CC/+0x1CE).
6. Element: if the equipped weapon slot is valid, element e = weapon +0xBC (or slot byte +7). `r = target.resist[e-1]` (elements 6 and 7 share index 5). `dmg = dmg*5000/(r*r + 2500)` (`inl_08021D00`,
   lines 310-347). **r=0 doubles damage, r=50 neutral, r=100 x0.4, r=200 x0.12**; negative-sign results become 1. Constants `0x1388` (5000) and `0x9C4` (2500) are the fingerprint.
7. Class passives on top (lines 465-486): class 0, when save skill word +0x4C is nonzero and the target actor's state (+0x0C) is 2: `dmg * (2*L6 + 10 + 100)/100` (`inl_08021CE4(x,b) = (b+100)*x/100`);
   class 3 with save word +0x44 nonzero: queues a status packet (kind 4, magnitude L4) on the target; class 7 with save word +0x50 nonzero and facing difference <= 1 (back/side hit): `dmg*(3*L7+10)/10`.
8. After damage (`ApplyPlayerAttackToEnemy`): kind-8 charged attack `x((record word bits 17-19) + 5)/10` (line 1047); race multipliers `x wpn[0x76]/10` for race 1, `x [0x75]/10` for race 2 (bonus types 18/17)
   (lines 1049-1052); class-2 normal hit: `x(4*L4+10)/10` vs race 1 and a crit-style proc `100*L3/(enemy+0x208/5 + 50)` %; HP leech `dmg * (s8)player[0x6A] / 100` (type 24) and **SP gain
   `dmg*(s8)player[0x6B]/100*10`** (type 25), both clamped to max (1062-1065). Class 5 normal hit: `rand&0x3F < L6` -> status kind 6.
9. Enemy defeat EXP: `ComputeEnemyDefeatExperience` 0x0801E46C (158-189): your analysis already confirmed.

**Enemy hit on player (`ProcessEnemyAttackContacts` 0x08020680, 1757-1922; `ComputeEnemyAttackPlayerDamage` 0x0801ED8C, 653-755)**
- Hit roll: same formula with `acc = enemy DEX (+0x206)`, evade = player DEX (+0x3A) (line 1851).
- **Block/counter**: after a hit lands, `rand%100 < player[0x6E]` (bonus type 33) = BLOCK: player takes only `dmg>>2` (min 1) added to pending damage, sound 0x164;
  then `rand%100 <= player[0x6F]` (type 32) = COUNTER: enemy takes `dmg - dmg>>2` (75% of dmg) (lines 1853-1917). Non-blocked hits add full dmg to the pending damage (+0x88).
- Damage: P = enemy +0x1CC (= enemy weapon ATK byte +0x9C + STR(def+0x00) + weapon bonus type 14), D = player DEF (+0x5A). Enemy crit: `rand&0x7F <= enemy+0x1D0 + 1`
  (only from the enemy weapon's bonus type 19). Divisor 100/200. Element: weapon element (+0xBC) vs player resist (+0x7C), same `5000/(r^2+2500)`. Returns `dmg|0x8000` on crit.
- Status from hit: `RollTargetStatusEffectKind` 0x08069388 (`code_08068670.c:790-826`): kinds 2,3,5,6,7 get `(100-resist)*(10*mag+5)/{100,50,25,50,50}`, scaled by the target's
  player byte +0x73 (type 34, default 100) and compared with rand%100.
- Resistance growth: `TryIncreaseEffectResistanceStat` 0x08069224 (`code_08068670.c:750-786`): after being hit the player's save resist can rise by 1 with chance
  `max(0, (mag*6 - stat + 50)/(stat+1) - 2)%`, cap 100.

**Ability / spell damage** (`CalculateRandomizedAbilityDamage` EU 0x08068F9C, `code_08068670.c:661-694`):
`dmg = (power + 20) * ( tbl[kind].power * (level+1) ) * Sqrt(INT + 15) * (100 + rand%20) / 27000` (u32 wrap).
INT = player+0x3C (enemies: actor+0x208). `power` = 3-bit value from the casting record (0..7, `sub_0807386C` arg e, so factor 20..27), `level` = skill rank (arg d).
Then `ApplyAbilityDamageAndStatusToTarget` 0x080694AC (844-): optional element step `sub_08021D00` (the same 5000/(r^2+2500) kernel, applied only when target resist pointer given),
then **result divided by 8 when the target is a player (stride-0x14C slot) and by 1 for enemies** (line 905: `var_r4 = 8` vs `1`). Ability kind 19 uses table `gUnk_084EC15C`
(`100,85,75,65,40,35,25,1`, DATA-VERIFIED `rodata_libgcc_end.s:42563`) as per-level multiplier and a proc table `gUnk_084EC16C` (`50,40,30,0,0,100,0,0`).
Damage scales with `Sqrt(INT+15)`: INT 20 -> 5.9, INT 50 -> 8.1, INT 100 -> 10.7, INT 200 -> 14.7. So spell damage grows with sqrt of INT and linearly with rank (and (power+20)).
Fingerprint: divisor `27000` (0x6978), `% 20` + 100, `Sqrt(x+15)` call, constant 24-byte stride table.

**Ability table `gUnk_084EBF1C`** (EU file 0x4EBF1C), 24-byte records indexed by ability kind (0..21): `+0 s16 power`, `+2 u16 element/effect`, `+4 u16 (flag/aim?)`,
`+6 .. +0x13` nine s16 SP costs per skill rank 1..7 (ranks 8,9 = 0). First 0x60 bytes (kinds 0-3) are INCBIN in the repo. Kinds 4..21 DATA-VERIFIED (`rodata_libgcc_end.s:42538-42562`):

| kind | power | element | SP cost ranks 1..7 | notes |
|---|---|---|---|---|
| 4 | ? (incbin) | 0 | 30,40,50,60,70,80,90 | multi-hit homing projectile, hit budget 1,2,3,4,5,6,6,6 by rank (RunMultiHitHomingAbilityProjectile 0x0806BE24) |
| 5 | 48 | 1 | 100,150,200,250,300,350,400 | rectangular staggered area (0x0806C568) |
| 6 | 0 | 0 | 80,120,160,200,240,280,320 | self buff, duration (rank*10+40)*60 frames (dispatcher `code_08068670.c:6382-6423`) |
| 7 | 16 | 0 | 30,50,70,90,110,130,150 | orbiting strike sprite, finite hit count by rank (0x080710DC) |
| 8 | 0 | 0 | 80..320 | area heal (0x0806CDF0), unk=1 |
| 9,10,11 | 0 | 0 | 60,90,120,155,180,210,240 | ally buffs (0x0806DB1C combat bonus, 0x0806D4A4 resist, 0x0806D7EC four-attribute) |
| 12 | 16 | 4 | 80..320 | player-centred persistent hit (0x0806A88C) |
| 13 | 39 | 5 | 20,30,40,50,60,70,80 | straight projectile with impact (0x0806ABC0) |
| 14 | 32 | 6 | 40,60,80,100,120,140,160 | forward cone (0x0806DE94) |
| 15 | 50 | 5 | 100..400 | staggered area + secondary impacts (0x0806E7D4) |
| 16 | 0 | 0 | 60,90,120,155,180,210,240 | timed transformation, duration (rank*5+15)*60 (0x0806FE1C), form table `gUnk_084EC1C0` = `0,1,32,54,67,94,64,112` |
| 17 | 32 | 0 | 30,50,...,150 | returning homing attack, hits = rank+2 (0x0806FF1C) |
| 18 | 28 | 5 | 30,50,...,150 | returning drain projectile (0x0806F0CC) |
| 19 | 0 | 0 | 80..320 | falling-target volley (0x08072390) |
| 20 | 0 | 0 | 80..320 | timed buff on local owner / nearby ally (0x0807356C) |
| 21 | 0 | 0 | 60,90,120,150,180,210,240 | probabilistic area status (0x08072D5C) |

SP cost actually charged = `table[kind][rank] + 10*(s8)player[0x6C]` (bonus type 23 = SP-cost modifier), floored at 0: `GetAffordableActionEnergyCostPlusOne` 0x0806898C (`code_08068670.c:204-239`). Projectile radii by rank
`gUnk_084EC17C` = `4,10,11,12,14,16,18,20,20` (hit-square half size; kind 12 uses 32, kind 13 uses 22) (`ProcessAbilityHitsInSquareAtPosition` 0x08068A00, 241-651).
Each player has **16 simultaneous ability slots** (bitmask `gUnk_030063E0[who]`, 0x18-byte descriptors); casting returns immediately if all 16 are busy (dispatcher lines 6349-6355). Each ability task pays SP
when its task starts (not when queued), and deducts at most what you have (clamps to 0). Several tasks (kinds 3/7/17/18) wait for a "busy" owner byte, so the same owner cannot run two of those at once.

## 1.4 Charge attacks, SP tiers, regen (VERIFIED-IN-CODE)

- Charge accumulation (`TaskPlayerGameplayState` 0x0800D368, `code_0800CF58.c:1955-2010, 2095-2200`): while attack is held, `acc += rate` per frame; when `acc > 255` it adds to a counter, and when the counter
  exceeds 16 the **tier +1** and the rate grows by 0x20 (so charging accelerates), up to tier 7, with a sound per tier (0x90,0x96..0x9B). The tier cannot exceed
  `min(skill rank cap from GetClassActionCappedValue, highest SP-affordable tier)`.
- **Charged swings cost SP**: tier cost = `gUnk_0847ACE8[tier]` (8 halfwords, INCBIN at EU file 0x47ACE8) `+ 10*(s8)player[0x6C]`, floored 0 (`DeductPlayerEnergyTierCost` 0x08015E3C and
  `FindHighestAffordablePlayerEnergyTier` 0x08015E84, `code_080153A4.c:541-592`; D368 inline helpers `code_0800CF58.c:240-282`). The charged swing deducts that cost on release
  (`code_0800CF58.c:1976-1990`). The tier you reach is gated by SP, so low-INT classes charge at low tier. Read those 16 bytes in the USA ROM: they are the single most important
  charge-balance table.
- Charge start handlers by class: 0 `StartClassZeroChargedAttack` 0x08014D60, 3 `StartClassThreeChargedAttack` 0x080151E0, 5 0x08015B20, 7 0x08015820, 2/others share
  `StartLocalChargedAttackTask` 0x0801551C, aimed volley 0x0801500C, moving charged 0x080153A4 (names only; class-number meaning NAME-ONLY).
- **SP regeneration** (the "Meditate"-like passive; `code_0800CF58.c:1545-1557`, VERIFIED): every frame a counter ticks; when `counter > T` it resets and **SP += 10** (clamped to max SP) with
  `T = 48000 / (INT + 100*(L + (s8)player[0x70]) + 200)` frames. `L` = effective skill idx 7 **only for normalised classes 1, 4, 6** (class 8 -> 6), else 0; `player[0x70]` = bonus type 29.
  Examples: INT 20, no skill: T=218 frames -> 2.75 SP/s. INT 100, L=8: T=43 frames -> 13.8 SP/s. Non-casters (0,2,3,5,7) only improve it via INT or bonus type 29.
  Fingerprint: immediate `48000` (0xBB80) divided by (INT + ...), `+0xA` to energy.
- SP also comes from hits (type 25) and consumables (kind 2: `amount*(level*40+100)/100*10`), and `RestoreLocalPlayerVitals` / `RestoreLocalPlayerVitalState` (0x0801DF08: sets SP to max only for class 1).
- HP: no passive regen found. Heals: consumables, ally "regen" effect (class source 2/5 type 7: +1 HP every `effectThresholdTable[level]` frames, `code_0800CF58.c:1564-1583`), area heal ability kind 8.

## 1.5 Summons / pets (mostly NOT identified)

- No function is named summon/pet/familiar. What exists: `StartPlayerCloneActor` 0x080AF350 / `AllocatePlayerCloneTaskPool` (clone of the player as an *enemy-side* boss pattern, `RunPlayerDerivedCombatActor` 0x080AE420, NAME-ONLY),
  orbiting-sprite abilities (kind 7 `RunOrbitingTargetStrikeSprite`, kind 17 `RunReturningHomingAttack`, kind 18 returning drain) which are sprite tasks with a hit count of `rank+2`/level-derived, **not** independent actors with
  HP/stats. The only enemy-like actors are the 5-slot pool `gUnk_030056F4`, spawned from map records, never by player abilities that I found. Conclusion (high confidence by absence): summons
  in this game are projectile-like ability tasks scaled by `tbl.power*(rank+1)*Sqrt(INT+15)`; they have no HP, no AI, no independent stat source, and are killed only by their hit budget / timeout /
  terrain / scene state (see loop-exit conditions in those functions). I did not find a lifetime table beyond: kind 4 lifetimes 30,180,180,240,240,300,300,300 frames (code_08068670.c:2131-2136),
  projectile timeout `rank*8+20` frames (1224-1231), buff durations `(rank*10+40)*60`.

## 1.6 What structurally disadvantages magic / ranged / heavy (VERIFIED-IN-CODE unless noted)

1. **Spell damage ~ Sqrt(INT+15)** (not linear) and divided by 8 vs players. Meanwhile melee ATK uses STR linearly *and* is P^2/(P+D) (a stat doubling gives more than double damage when D matters).
   Consequence: pumping INT from 50 to 200 only raises spell damage x1.8, while max SP (20*INT) and regen rise x4.
2. **No DEF/resist scaling for most classes**: armour only gets skill scaling for classes 0 and 3; only class 3 gets resist bonuses (+8*L7 to all six).
3. **SP economy**: casts 20..400 SP at rank 1..7 (kind 5/15 cost 400 at rank 7) against max SP = 20*INT; and charge tiers also cost SP. SP regen is 10 SP per `48000/(INT+200+100*L)` frames, with the L term only for classes 1,4,6.
   A 500-SP bar with INT 25 refills in ~3 min of real regen at base (see formula).
4. **Hit cap of 16 ability slots / one busy task for the orbiting abilities**, projectile hit budgets (kind 4: 1..6 hits), per-hit repeat protection via serial numbers (`target+0x54`, `+0xE4` arrays), which stop a
   persistent area from re-hitting the same enemy until the serial changes (`code_0801E244.c:1648, 1819`).
5. **Charge multipliers by class are very uneven**: tier-scaled x1.5..3.0 by default, but class0+kind3, class2+kind7, class7+kind1 get only (tier+18)/20 (~1.0-1.4x); class4/kind4,6 and class1/kind5,
   class5/kind6, class7/kind8 get (tier+8)/(7|8|10) (1.3-2.1x); class3+kind4 early frames get ATK/4.
6. **Hit chance** uses DEX only (`(a+10)*125/(a+b+20)`), no weapon accuracy; the graze/miss split (50/50) makes missing cheap for enemies.
7. **Attack cooldown** = weapon delay - DEX/20 (floor half): heavy weapons with large +0xA4 are throttled and only DEX (small effect: DEX/20) speeds them.
8. **Crit** only from bonus type 19 and three classes' passives, so most classes crit ~1.6%; the crit multiplier is x2 on the kernel (`div 100` vs `200`).
9. Damage is `P^2/(P+D)`: when D approaches P (late enemies with high DEF) damage collapses toward P/2 and the `*(100..149)/200` factor -> expect big falloff for weak-P builds; the scale-free nature is a main
   reason low-ATK builds (spells with fixed power tables) feel bad. (Analysis, not a stored constant.)
10. Charge tier cap uses skill rank (max 7), meaning classes that put points elsewhere never reach tier 7.

## 1.7 Equipment / status extras written to player+0x58 block (see section 3.8 for the complete type list)

(Packed under Topic 3 because they are item bonus codes.)

---------------------------------------------------------------------------------------------------

# TOPIC 2: SECRETS, UNFINISHED, UNREACHABLE

## 2.1 Name-entry bonus codes (VERIFIED-IN-CODE for logic; names themselves INCBIN)

`FindCharacterNameStartingBonusIndex` EU 0x0802A9B0 (`src/code_08028AAC.c:1545-1588`): loops resource ids `0x140533` .. `0x14053F` (13 resources, group 0x14), resource word layout: halfwords from
resource+2, each a character code of the name, terminated by halfword `0x00FF`; compared against the character name at save+0 (byte codes) and requires the stored name to have terminator byte `0xFD` at exactly
that length. Returns first match 0..12 or -1. No hashing. The names are stored in the (INCBIN) resource table; look up resource ids 0x140533..0x14053F in the USA ROM resource table.
Rewards, applied in `InitializeNewCharacterStatsAndItems` (`code_0801AAF8.c:318-367`) after the class template (save offsets are in the template copy):

| index | reward |
|---|---|
| 0 | DEX (+0x12) +5 |
| 1 | resist idx0 (+0x24) +30 |
| 2 | bag item {type 6 id 0x5E} (accessory table 0xF0000) |
| 3 | bag item {type 5 id 0x21} |
| 4 | STR (+0x10) +5 |
| 5 | resist idx1 (+0x26) +30 |
| 6 | VIT (+0x16) +5 |
| 7 | resist idx5 (+0x2E) +30 |
| 8 | bag item {type 4 id 0x95} |
| 9 | resist idx3 (+0x2A) +30 |
| 10 | resist idx4 (+0x2C) +30 |
| 11 | bag item {type 6 id 0x5F} |
| 12 | INT (+0x14) +5 and resist idx2 (+0x28) +30 |

(`sub_0805AB20` = TryAddItemToBag. Item category numbers: see 3.1.)

## 2.2 Link-cable / multiplayer gating (VERIFIED-IN-CODE; I found no "needs 2+ players" chest)

- `IsMultiplayerWorldScene` EU 0x0800CB9C (`src/code_08009088.c:2700-2708`) = bit 1 of scene flags `gUnk_03003478`, set by the world-scene task start argument. Callers (~30) mostly **choose between solo/multi code paths**, e.g.
  title music (`StartTrackedSongUnlessMultiplayer` 0x08058C8C), solo-only `gUnk_03005CF8 = N; sub_08006CB4(N)` calls (a story/event index request, only when not multiplayer and `gUnk_030027D0 & 0x20` clear)
  in `InitializePairedSceneContinuations`, `OrchestrateItem23ActorTasks` (`code_080443EC.c:3542`), `InitializeFlaggedObjectNineteen` (4527), `OrchestrateFieldItemDemonstration` (5344),
  `RunSceneMessage100` (`code_0804D330.c:1947`), `InitializeDialogue104ActorScene` (2277), `InitializeActor6ProgressionSequence` (3190): these start the event BGM id 1..8,0xA5 in single player and `sub_080586B4(0)` in multiplayer.
  `PopulateThreeItemPools` is regenerated from scratch only when this flag is set; otherwise the pools are copied from the save payload (`code_08021DC4.c:670-686`).
- `LinkCountConnectedPlayers` EU 0x08002164 (`code_08002118.c:38-60`): counts bits 0x100<<i of `gUnk_03002730` for i<4 when link flag `gUnk_030027D0 & 2`, otherwise 1.
  Callers that change gameplay by player count:
  - enemy stat scaling `ScaleActorStatPairForPlayerCount` 0x08019F60 (`code_08017F7C.c:1082-1092`; applied in the enemy init at 215-217): table `gUnk_0848FA0C` (EU 0x48FA0C, 0x3C bytes, INCBIN) 3 words per count; **HP(VIT) *= rateA/100 always**, and **if count>1: STR = (STR+2)*rateB/100**.
  - drop chance `+0x10/+0x15/+0x1A/+0x20` per 1/2/3/4 players (`GenerateActorDropRecord`, 3.2).
  - `HasConnectedPlayerAppearance6Or8`/`HasPlayerAppearance6Or8` (checks player+0x64 class == 6 or 8): selects dialogue variants in `PanConditionalDialogs147`, `PanDialogue150Or156` (`code_0804D330.c:3689-3762`) (so only a class-6/8 player triggers those lines).
  - NPC events with "1 player vs multiple" branches: `RunOswaldAreaEntryEvent`, `RunVaitaliAreaEntryEvent` (`code_0804D330.c:2037, 2647`), `RunBokenAreaEntryEvent` (`code_0803B69C.c:1231`), `SpendHundredCurrencyDialogue484` (280), `RunWanbyDialogue` (`code_0802FEA0.c:1134`), `InitializeObjectThirtyThreeGroup` (`code_08028AAC.c:6368`).
    All test `count == 1` to pick a solo path; I did not find a branch that *requires* >= 2 for a reward. Group-exit logic (`RunLevelExitTransition` 0x080245CC, `RunBossRetryPortal` 0x080263B4, `RunChaosDomainPortal` 0x08026858) requires **all connected players** to be inside the exit area (`cnt == LinkCountConnectedPlayers`).
  - `RunPlayerCountActorEncounter` 0x080AE1B4 (NAME-ONLY): a boss-side actor keyed to player count.
- Link-field item spawn: `EnqueueLinkFieldItemSpawnRequest` 0x08066490 (`code_080659B0.c:656`). Coordinated attacks (`TaskResolveCoordinatedAttack` 0x0806441C) need several players, NAME-ONLY.
- Conclusion: the evidence supports **solo-vs-link path switches**, not hard 2+ player locks. Anything gated by `gUnk_03003478` bit 1 or count==1 would have to be checked scene by scene in the USA ROM.

## 2.3 Sound test and the hidden title input (VERIFIED-IN-CODE + DATA-VERIFIED)

- Title menu `TaskTitleModeSelection` EU 0x08002694 (`src/code_08002118.c:405-560`): Up/Down choose mode; Start enters "started" state; pressing **A while Start is held and `IsStartupButtonSequenceComplete()` is true** sets mode 3 and jumps to
  `StartSongAndSoundTestMenuTask` 0x080920E4 -> `TaskRunSongAndSoundTestMenu` 0x080904A4 (`code_0808FB5C.c:555-1912`). Modes 0/1 start loopback/cable, 2 story intro (0x08088914).
- The unlock is `UpdateStartupButtonSequenceProgress` 0x080920A0 (`code_0808FB5C.c:1878-1893`) comparing each newly pressed key with the 13-byte ROM table `gUnk_0851844E` (`rodata_libgcc_end.s:44827`):
  bytes `40 80 40 80 20 10 20 10 40 10 80 20 02` = KEYINPUT bits **Up, Down, Up, Down, Left, Right, Left, Right, Up, Right, Down, Left, B**. A wrong nonzero key resets progress to 0; on the 13th match it plays audio 0x33.
  Fingerprint (USA): `40 80 40 80 20 10 20 10 40 10 80 20 02 00`. (The same function sub_080920A0 is called from the startup/title loop at `code_08002118.c:257-268`.)
- The "Appraisal / Power up / Message 1" debug label table you saw is NOT in this repo (no ASCII debug strings found in the data files; they are in an INCBIN region). No debug menu entry point found; the only hidden menu found is the sound test.

## 2.4 Stubs / unused code (NAME-ONLY mostly, but trivially verifiable)

`UnusedNoOpStub1..11` (0x08067AEC, 0x08067AF4, 0x08067AF8, 0x0801A500, 0x0801A628, 0x08001634, 0x08006E54, 0x08067B4C, 0x080688F4 ...), `UnusedReturnOneStub1..16` (0x08067AC0-0x08067AF0, 0x08068868-0x0806888C),
`UnusedDummyFunc` 0x080B7130, `NoOpWorldSceneAllocateHook` 0x08021C6C / `FreeHook` 0x08021C70, `NoOpSceneTaskFinalizer` 0x0808D118, `NoopSceneCleanupHook` 0x08092344, `NoOpEffectTaskFinalizer` 0x0807A120 (empty). These are library-style
callback slots; none gate content. Dead data worth checking in the USA ROM: ability table records 0-3 and kinds with power 0 are legitimate (buffs).
Other "unused-looking" content: `ConfigureShakingAttackPresentation`, `ScanlineWarp...` presentations, `TaskSoundTestTraverseVariant2..8` are sound-test visual variants (reachable only through the sound test).
Items with explicit quest hooks (all NAME-ONLY, function names carry the item numbers): items 23, 24, 42, 46, 48 (`BuyProgressiveItem24` 0x0803C698, `ExchangeItemFortyTwo` 0x08047474, `ExchangeItemFortyEight` 0x0803BC3C, `ProcessItemFortySixCollection` 0x08039F00,
`SetItem46CollectionCountTen` 0x08059340, `AttemptItem42Replacement` 0x08038D18), monster-card catalogue (`IsMonsterCardCollectionComplete` 0x08058844, `RunMonsterCardCatalogEvent` 0x080592FC, `RunZaviCardTradeDialogue` 0x08035B18).

## 2.5 Progression gates (partly VERIFIED, partly NAME-ONLY)

- **Advance mode**: `IsAdvancedModeActive` 0x0800CE30 = bit 9 of `gUnk_03003478` (set by `MarkAdvancedModeActive` 0x0800CE08, chosen on the file menu). Effects found: enemy definition index `+0xC5` (197) in
  `TryCreateEnemyFromSpawnState` (`code_080153A4.c:991-994`), world-map availability mask at scene+0x80 instead of +0x78 (`GetWorldMapAvailabilityMask` 0x08057CEC, `code_08057CAC.c:19-31`), item-pool block at scene+0x9D0/0xA90/0xB50
  vs 0x790/0x850/0x910 and pool "count" +10 (`PopulateThreeItemPools`), drop tier +50 (3.2), "+N" table with 15 steps (3.1), material level +100, `CountAdvancedLevelRangeClears` 0x08057038 counts bits 10..19 of save word +0xC (`code_080542C4.c:1419`).
- **World-map destinations**: `AskSequentialDestinationUnlocks` 0x0803D454 (`code_0803B69C.c:851`) asks dialogues 0x1404FB..0x140503 in order; each "yes" sets bits 1..9 of the mode's availability mask (stops at the first "no"). `ConfirmProgressStageAdvance` 0x0803CC50
  (540-) ORs the next progress bit (up to bit 256) per confirmation. `InitializeInventoryGateTriggers0And1` / `RunInventoryGateTrigger` 0x080567D4 / `ArbitrateInventoryGateActivation` 0x08056CB4 are bag-content gates (Dungeon Map / Labyrinth Map style, NAME-ONLY).
  Item pools (shop stock) depend on popcount of bits 1..9 of that mask.
- **Challenge / Colosseum**: `HandleChallengeStageEntryAndSelectionGate` 0x0808F700 (`code_0808D4A8.c:2092`), `StartStageSelectionOrBattleTeamSetupTask` (NAME-ONLY). Rank thresholds not found.
- **Secret 9th character (class 8)**: handled as a normal class slot: 9th character icon draw in `TaskCharacterSetupAndNameEntry` 0x08003984 (`code_08002118.c:2440-2480`, loop of 8 icons + the "ninth" drawn separately); starting items case 8 in 0x0801ACB8; class remap 8->6 everywhere. The unlock condition (save flag) was NOT found.
- **e-Reader / region-specific**: nothing found (no e-Reader code identified). Not in this repo's names.

---------------------------------------------------------------------------------------------------

# TOPIC 3: LOOT AND CRAFTING

## 3.1 Item record formats

Resource groups (`sub_08007290(group<<16 | id)`; `code_0805A630.c:641-713`): 0x10 consumable (type 1; kind at +0xA0, amount +0xA2, price +0x9C), 0x0B weapon (type 2; ATK +0x9C, price +0xA0, delay +0xA4, kind +0x9B, element +0xBC,
3 bonus entries +0xB0..), 0x0C (type 3, bonus entries +0xA4), 0x0D (type 4), 0x0E (type 5; +0xA0 flag changes DEF scaling), 0x0F (type 6 ring-type, no breakage), 0x11 (type 7), 0x12 (type 8), 0x15 (type 9 materials, ids 0..4),
type 10 = gold stack (u32 count at +4), 0x13 = affix (prefix/suffix) records: price multiplier halfword +0x9C (tenths), three bonus entries at +0xA0, 0x14 = text/name resources. Equipment set data: `gUnk_08490120`, 0x150-byte records, 0xE460/0x150 = 174 sets; set id at
item +0xC2 (weapon), +0xB4 (types 3,4,5), +0xB0 (type 6), +0xAC (type 7); each set requires six slot ids and grants a 3-entry bonus at record+0x144 (`code_0801AAF8.c:637-747`).

**Item instance (16 bytes, VERIFIED)**: `+0 u16 type, +2 u16 id, +4 u16 affix id+1 (0 = none), +6 u8 "+N" enhancement (added to ATK/DEF, price index 0..20), +7 u8 element (0..6), +8 u8 unidentified flag, +9 u8 valid, +8/+9 differ in the
bag-slot view: BA74Slot.f7/broken(+8)/valid(+9)`. Evidence: `RandomizeItemAttributeFields` writes `+4/+6/+7/+8` (`code_0805A630.c:1649-1877`); `RecomputeEquippedActorStats` adds slot byte +6 to ATK/DEF; `ResolvePlayerAttackContacts` reads slot byte +7 as
element; `CalculateItemValue` indexes `gUnk_084B24B0[item[6]]` and `gUnk_084B2504[item[7]]`. (Field names in the decomp, "bonus/element/level", are swapped relative to meaning.)

## 3.2 Drop logic (VERIFIED-IN-CODE)

`GenerateActorDropRecord` EU 0x0805C620 (`src/code_0805A630.c:1937-2025`):
1. Enemy definition (`gUnk_0847AD3C`, 0xD8 bytes, copied to actor+0x204) layout seen through code: +0x00 STR, +0x02 DEX, +0x04 INT, +0x06 VIT, +0x08 speed(?), +0x0A DEF, +0x10 EXP u32, +0x14..+0x1F six resists,
   +0x22 race byte (1,2 get class bonuses; 3 = boss: EXP x10, no knockback state), +0x23 bit0 = "may drop gold (type 10)", +0x28 u16 enemy weapon id (weapon table 0xB), +0x2A/+0x2B hitbox w/h,
   **+0x2C..+0x43: three drop entries of 8 bytes `{u16 type, u16 id/value, u32 cumulative_upper_threshold}`**, +0x47 byte nonzero -> "alternate definition" (`def + 0xD8` when spawn flag 0x80).
2. Roll `r = rand() & 0xFFFF`; entries tried in order with running low bound: entry i drops `{type,value}` when `low <= r <= upper` (`low = previous upper + 1`). If a fixed entry hits -> done (type 9 gets payload = enemy EXP word at +0x214; type 10 only if flag +0x23 bit0).
   So fixed drops are probabilities out of 65536 (e.g. thresholds 0x1000 = 6.25%).
3. Else fallback roll: `r = rand()%256`; `base = killer_player[0x74]` (**bonus type 35 = item find**), killer = `entity+0x58` (last hitter) clamped 0..3; `base += {0x10,0x15,0x1A,0x20}` for 1,2,3,4 connected players; drop if `base > r`.
   Solo with 0 item find: 16/256 = **6.25%**; 4 players: 32/256 = 12.5%. Each +1 item find = +0.39%.
4. Loot tier = actor+0x78 (copied from the map spawn record field, `src->fC`; `TryCreateEnemyFromSpawnState` line 1040), so the **tier comes from the placed spawn, not the monster definition**. Advance mode: tier = value + 50, and 0 means no drop (lines 1996-2003).
5. `GenerateTieredRandomItem` 0x0805C4FC (1880-1934): clears 16 bytes, `tier-1` indexes `gUnk_084E6DD8` (EU 0x4E6DD8, size 0xE10 = **100 tiers x 36 bytes**: `u16 specialChance, u16 pad, u16* groups[8]`; INCBIN) ; `special = (rand16 % 100) <= specialChance`;
   category 8 -> 6; group = `groups[category]` : `{u16 n, u16 total, ?, ?}` then n entries `{u16 type, u16 id, u16 cumulativeUpper, u16 ?}`; pick with `rand % (total+1)` inclusive ranges. Type 10 (gold) amount: `rand % (v*15/10)`, minimum `v/2` (v = the entry's id field).
   Type 9 (material): quantity/level = `rand%10 + currentArea*10` (+100 in Advance mode). If `special`, `RandomizeItemAttributeFields(out, 0)` is applied (prefix/+N/element rolls, below). The kill drop path calls it with category 0.
6. **There is no gold-find stat**: bonus 5/6 are max HP and SP/10. The only luck stat is type 35 (item find). Gold amounts are not scaled by anything in this path.

**Prefix / "+N" / element rolls** (`RandomizeItemAttributeFields` 0x0805C208, 1649-1877; caller flag bit 0 = "shop/known": bit0 clear -> item left unidentified):
- Which of {affix, element, +N} get rolled: Weapons (non-magic): `r=rand&15`: 0-2 (3/16) all three; 3-7 (5/16): second roll `rand&15`: <=4 affix+element, <=10 element+"+N", else "+N"+affix; 8-15 (8/16): third roll: <=4 element only, <=9 affix only, else "+N" only.
  Magic weapons (kind 9): `rand&15 <= 7` -> affix+element else affix only. Armour/others (types 3,4,5): `rand&15 <= 7` -> (`rand&15<=7` ? affix only : "+N" only) else (affix + "+N"); never element.
- Weight tables (header `{u16 count,u16 total}` then `{u16 value, u16 cumulativeUpper}`):
  affix tables: weapons `gUnk_08477F3C` (65 entries, total 0x3F98), magic weapons `gUnk_08478044` (68, 0x4024), armour `gUnk_08478158` (49, 0x35C0), type-5-with-flag `gUnk_08478220` (52, 0x38C0), all DATA-VERIFIED (`rodata_libgcc_end.s`, search the labels). The affix id selects an affix resource (group 0x13), whose contents are INCBIN.
  element table `gUnk_084782F4`: values 1..6 with weights 72,24,40,24,40,56 out of 256 (28.1%,9.4%,15.6%,9.4%,15.6%,21.9%).
  "+N" tables: normal `gUnk_08478310` (values 1..9, cumulative 24515,37418,44209,47783,49664,50654,51175,51449,51593 out of 51593 -> 47.5%, 25.0%, 13.2%, 6.9%, 3.6%, 1.9%, 1.0%, 0.5%, 0.3%);
  Advance `gUnk_08478338` (values 1..15, ends 51750; extra 10..15 tail ~0.15% total); shop/known (caller flag bit0) `gUnk_08478378` (1..4, ends 47783 -> 51%,27%,14%,7%).
- If the base item already has any of its fixed bonus entries (weapon +0xB0.., armour +0xA4..) nonzero, all rolled fields are cleared (uniques are never randomised).
- Price effect: `CalculateItemValue` 0x0805AE94 (`641-713`): `value = base * affixMult/10 * gUnk_084B24B0[+N]/10 * gUnk_084B2504[element]/10`; `gUnk_084B24B0` = `10,15,22,29,36,43,50,57,...,148` (21 entries, +7 per step after +1 -> +N 20 = x14.8);
  `gUnk_084B2504` = `10,18,23,22,25,24,20` (element multipliers x1.0..x2.5). Unidentified items (item+8 != 0, non-gold) are worth 1.

## 3.3 Chest / shop-stock / pool tables

- `PopulateThreeItemPools` 0x0805C7B8 (`2035-2193`) builds three 12-slot item arrays in the scene block: A `gUnk_084E7BE8` and B `gUnk_084E99E8` are `[8 classes][20 counts][12] {s16 type, u16 id}` (0x1E00 bytes each, INCBIN), C `gUnk_084EB7E8` `[2 modes][12]` (0xF0 B, INCBIN). `count` = popcount of availability-mask bits 1..9 (+10 in Advance, cap 9/19); `area` = **normalised class index**
  (so **stock differs by class**). Entry `-1` slots are blanked and up to N (random 0..empty) of the filled entries are duplicated into slots 9+ with `RandomizeItemAttributeFields(.,1)` (flag bit0 -> identified-style +N table). Pool C entries `0xFFFF` become empty (50%) or a generated tier-20 item (`GenerateTieredRandomItem(...,20,mode)`).
  Called on scene start (`code_08021DC4.c:684-721, 3410`). This is the best candidate for shop/vendor stock (NAME says only "three item pools").
- `BuildTwelveItemRecords` 0x0805CB04 uses the same table C (row stride 0x30). Boss/chest tables beyond the tiered tables: **not decoded**; destructible objects (`TaskDestructibleActorWithThreeSubtypeDrops` 0x0808F1E4) drop up to three subtypes (NAME-ONLY).
- Sell price: `SellHeldInventoryItem` 0x0807C114 (`code_0807A5D4.c:~1095-1103`, comment): proceeds = `CalculateItemValue`; gold keeps its value; other kinds `/10` min 1; unbroken equipment `/10` (no minimum), **broken equipment forced to 1**.
  `CalculateEquipmentRepairCost` 0x0805B068 (`714-760`): half base, or `base*min(key,5)/10` with key = highest set flag in 10..1 (NAME for the flags).
- Buy price formula: not found as a separate function; vendors appear to use the same item value (the NPC trade tables `docs/agents/data_work/trade_configuration_table_eu.json`, `ExecuteTableDrivenItemTrade` 0x080445E8 hold dialogue ids, not prices).

## 3.4 Forging / fusing (Temple of Light) (VERIFIED-IN-CODE, tables DATA-VERIFIED)

`ClassifyThreeItemSubtypePattern` 0x08084200 (`code_0807A5D4.c:6582-6664`) and `SynthesizeRandomItemFromThreeInputs` 0x0808441C (6665-~7000). Inputs: three **type-9 (material) items** (subtypes 0..4). Pattern code 1..24 from the *ordered* triple
(subtype triples): 000=>1, 222=>2, 111=>3, all-distinct of {0,1,2}=>4, 020=>5, 101=>6, 010=>7, 121=>8, 212=>9, 202=>10, 002=>11, 110=>12, 001=>13, 112=>14, 221=>15, 220=>16, 200=>17, 011=>18, 100=>19, 211=>20, 122=>21, 022=>22, 333=>23, 444=>24; otherwise 0 (fail).
- Success roll: pattern != 0 **and `(rand & 0xFFFF) <= word at save+0x6C`** (a 16-bit success chance stored in the character record; what raises it is not identified).
- Tier from `sum of the three items' value halfwords (+4)`: `<100` -> fallback path; 100..299 -> tier 0; 300..499 -> tier 1; `>=500` -> tier 2.
- Result: table row `[pattern][tier]`: patterns 1-4: 14 entries per tier (stride 56 B) `gUnk_084EC1E0, 084EC288, 084EC330, 084EC3D8`; patterns 5-10: 8 per tier (32 B) `084EC480..084EC660`; patterns 11-22: 3 per tier `084EC6C0..084EC84C`; 23/24: 4 per tier `084EC870, 084EC8B0`.
  Each entry `{u16 id, u16 item type}` (e.g. `0x01A8,2` = weapon id 424; `0x005B,3` = armour id 91; `0x0062,5`). Pattern 1 tier 0 yields weapons 0x1A8,0x1C6,0x1E4,0x202,0x220,0x23E,0x25C,0x27A then armour/accessories; later patterns step through ids (+1 per pattern).
  Rare fixed recipe tables follow at `gUnk_084EC8F0..084ECB84` (item-type id lists, DATA-VERIFIED).
- Fallback (no recipe/failure): takes the randomly chosen first input's equipment, or random non-empty stock entries when all inputs are materials; "inherits" property fields from the other two inputs (affix/+N/element). (Comment only for details.)
- Material sources: type-9 drops (kill tables) and gold stack ids; `CalculateItemValue` case 9: material value = `count * {100,250,200,10,20}[id]`. `ResolveFourAreaItemRecipe` 0x0805CDF8 and `ProcessFieldItemRecipe` are NAME-ONLY (field-item recipes).
- Appraisal: unidentified flag item+8; `CalculateItemValue` returns 1 for flagged items; the appraisal action itself (the clearing of item+8) was not located.

## 3.5 Consumable effect codes (VERIFIED-IN-CODE)

`sub_0805BD5C` (`code_0805A630.c:~1465-1640`; name NAME-ONLY: "use item"). Item resource group 0x10 kind byte at +0xA0, amount halfword +0xA2, `level` argument = caster power factor:
1 and 0x13 and 0x12: heal HP `amount*(level*40+100)/100` (fail if full); 2: heal SP `amount*(level*40+100)/100*10`; 3: cure status effects types 6/7; 4: teleport/return-to-town state 0xC (blocked in several areas: levels 11, 14, and specific sub-areas);
5, 0xC, 0xD, 0xE: unusable (beep 0x61); 6, 7, 8, 9: permanent stat items incrementing per-character counters (caps 500, 500, 500, 333 in the world state record); 10, 11: apply timed effect types 6/7 (blocked by `IsLocalPlayerDamageSuppressed`);
0x10: calls 0x080665B0 with +0xA2 (menu/link action); 0x11: full HP+SP restore. Return value does not remove the item.

## 3.6 Complete equipment bonus type list (`ApplyThreeTypedStatModifiers` 0x0801B264, `code_0801AAF8.c:377-520`; also used by set bonuses, affixes, items, enemy weapons)

Each entry is `{u16 type, u16 value}`, three per item. Stat block A = player+0x38 (halfwords), block B = player+0x58 (the "extra" struct). VERIFIED-IN-CODE for storage; meanings by consumer.

| type | stores | meaning |
|---|---|---|
| 1 | A[0] STR += v | strength (also flags composite bit) |
| 2 | A[1] DEX += v | dexterity (hit chance, evasion, delay) |
| 3 | A[2] INT += v | intelligence |
| 4 | A[3] VIT += v | vitality |
| 5 | B+0xA += v | max HP flat |
| 6 | B+0x8 += v*10 | max SP (v*10) |
| 7 | A[4] += v | walk speed |
| 8..13 | A[10..15] += v | six element resistances (element 1..6) |
| 14 | B+0x0 += v | ATK |
| 15 | B+0x2 += v | DEF |
| 16 | B+0x6 += v | attack delay modifier (positive slows) |
| 17 | B+0x1D (+0x75) += v | damage multiplier vs race 2, x v/10 |
| 18 | B+0x1E (+0x76) += v | damage multiplier vs race 1, x v/10 |
| 19 | B+0x4 += v | crit chance |
| 20 | B+0x15 += v | (+0x6D) feeds a type-5-armour calc `f16 += BA74_atk(...)` (uncertain) |
| 21 | B+0x11 += v | (+0x69) misc counter (uncertain) |
| 22 | B+0x11 \|= 0x80 | flag (uncertain) |
| 23 | B+0x14 += v | (+0x6C) SP cost modifier (+10 SP per point; used for abilities and charge tiers) |
| 24 | B+0x12 += v | (+0x6A) HP leech % of damage dealt |
| 25 | B+0x13 += v | (+0x6B) SP gain % of damage dealt (x10) |
| 26 | B+0x1F += 3*v | (+0x77) number of weapon slots (base 3) |
| 27 | B+0x20 += 3*v | (+0x78) number of item slots (base 3) |
| 28 | B+0xF = 1 | flag (+0x67, uncertain) |
| 29 | B+0x18 += v | (+0x70) SP regeneration rate |
| 30 | B+0x19 += v | (+0x71) (uncertain) |
| 31 | B+0x1A += v | (+0x72) knockback power |
| 32 | B+0x17 += v | (+0x6F) counter-attack chance after a block |
| 33 | B+0x16 += v | (+0x6E) block chance |
| 34 | B+0x1B += v | (+0x73) status-effect chance modifier (base 100%) |
| 35 | B+0x1C += v | (+0x74) item find (drop base /256) |
| 36 | B+0xC = 9 | transformation: appearance/class = 9 |
| 37 | B+0xE = 10 | appearance variant 10 |
| 38 | B+0xE = 11 | appearance variant 11 |
| 40 | B+0x21 = v | (+0x79) signed threshold modifier on a gauge compared with weapon +0xA0 (uncertain) |
| 41 | B+0x10 = v | (+0x68) group/team override byte |

(39 and >41 are ignored. Type 20 sits in the same function that adds to the type-5 equipment attack-like value, so it is likely an armour/shield attribute; uncertain.) The bonus entries on weapons live at +0xB0, on other equipment at +0xA4, on affixes at +0xA0 (`code_0801AAF8.c:968-1017`).

## 3.7 Gold / money

Gold is item type 10 with a u32 amount at +4 in bag slots; stacks tracked by `SumBagAndStashCurrency` 0x0805B0F0 etc. Start gold 400. Kill drops give gold from tier tables (`v*15/10` random, min `v/2`) only if definition flag +0x23 bit0.

---------------------------------------------------------------------------------------------------

# Things I could not find / could not read

- Per-class growth: none exists (level-up adds fixed +4 stat points, +1 skill point). Class names: the decomp gives none.
- INCBIN tables (read from your USA ROM at the same offsets, EU file offsets = address-0x08000000): class template `0x48FA48` (9x32), charge SP tiers `0x47ACE8` (8 halfwords), ability records 0-3 `0x4EBF1C`,
  player-count rates `0x48FA0C`, loot tier table `0x4E6DD8` (100x36), item pool tables `0x4E7BE8/0x4E99E8/0x4EB7E8`, set table `0x490120`, enemy definition table `0x47AD3C` (0xD8 stride), weapon/armour/affix resource groups, name-bonus names resources 0x140533-0x14053F.
- Offsets inside the enemy definition beyond +0x2C..0x47 (AI action tables used by `UpdateTableDrivenEnemyActions` 0x08016F28) were not mapped.
- What sets player+0x28 / resets +0x122 (the 0x200000 "timed" damage branch), what raises the fusion success word at save+0x6C, appraisal clear, buy price, the unlock for the 9th character, colosseum ranks, e-Reader, debug label table.
- No summon actors with AI exist in the decomp (see 1.5); if the USA game has real summons they are projectile-style ability tasks.
