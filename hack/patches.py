"""The edits that make up the hack.  Each patch is one function taking the Rom from tools/build.py.

Every write passes `expect=` (the original value) so a patch fails loudly instead of corrupting
the ROM if an offset is ever wrong.  Add a patch to PATCHES with True to build it by default.
"""

# Class starting-stat table: 32 bytes per class, 16-bit STR, DEX, INT, VIT, walk speed.
CLASS_TABLE = 0x4DC2EC
CLASS_STRIDE = 32
CLASS_SPEED_OFF = 8
BASE_WALK_SPEED = [416, 400, 432, 384, 400, 432, 400, 448, 448]   # class ids 0-8, read from the ROM

# Starting gear: 12-byte records of (item type, item id, ...), one block per class.
WARRIOR_START_WEAPON_1 = 0x4DC428   # (2 = weapon, 0 = Short Sword)


def proof_walk_speed(rom):
    """PIPELINE TEST, not a design choice: new characters walk 25% faster."""
    for cls, speed in enumerate(BASE_WALK_SPEED):
        off = CLASS_TABLE + cls * CLASS_STRIDE + CLASS_SPEED_OFF
        rom.w16(off, speed * 5 // 4, f"class {cls} walk speed {speed} -> {speed * 5 // 4}", expect=speed)


def proof_starting_sword(rom):
    """PIPELINE TEST, not a design choice: the first class's starting Short Sword becomes a Kusanagi."""
    rom.w16(WARRIOR_START_WEAPON_1 + 2, 26, "starting weapon id 0 (Short Sword) -> 26 (Kusanagi)", expect=0)


# ---------------------------------------------------------------------------------------------
# Loot (round one).  Odds are "1 in N kills".  Tune here; nothing else needs to change.
# ---------------------------------------------------------------------------------------------
import struct
from ss2data import NAMES_LEN, TABLES   # tools/ is on sys.path when build.py runs

NORMAL_MONSTERS = 197          # ids 0-196 normal, 197-393 the same monsters in Advance mode
DROP_OFF = 0x2C                # three entries of (type u16, id u16, threshold u32) in the stat block
T_CARD, T_ACCESSORY, T_SOUL, T_MATERIAL, T_CONSUMABLE = 8, 6, 7, 9, 1

LOOT = {
    "card": 64,            # was 1 in 128
    "set_piece": 128,      # was 1 in 4,096 (the 100 class-set pieces)
    "accessory": 128,      # was 1 in 512 (family rings and charms, Chaos Ring)
    "soul": 256,           # was 1 in 1,024
    "rare_gear": 64,       # was 1 in 256 (Goblin Axe, Master Sword, family armor...)
    "labyrinth_map": 64,   # was 1 in 256
    "material": 64,        # was 1 in 128 (Bone, Scale)
    "solo_generic_bonus": 32,   # was 16; four linked players get 32 in the original
}
LABYRINTH_MAP_ID = 49
TOWER_KEY_ID = 33


def _read_drops(rom, mid):
    out, prev = [], -1
    for k in range(3):
        t, item, thr = struct.unpack_from("<HHI", rom.data, rom.stat_off("monsters", mid, DROP_OFF + 8 * k))
        if t:
            out.append([t, item, thr - prev])     # span out of 65,536
            prev = thr
    return out


def _write_drops(rom, mid, drops, note):
    assert len(drops) <= 3
    acc = -1
    for k in range(3):
        off = rom.stat_off("monsters", mid, DROP_OFF + 8 * k)
        if k < len(drops):
            t, item, span = drops[k]
            acc += span
            rom.write(off, struct.pack("<HHI", t, item, acc), note)
        else:
            rom.write(off, bytes(8), note)
    assert acc < 65536


def _new_span(t, item, span):
    def one_in(n):
        return 65536 // n
    if t == T_CARD:
        return one_in(LOOT["card"])
    if span == 16:                                   # 1 in 4,096: the class-set pieces
        return one_in(LOOT["set_piece"])
    if t == T_ACCESSORY and span == 128:
        return one_in(LOOT["accessory"])
    if t == T_SOUL and span == 64:
        return one_in(LOOT["soul"])
    if t == T_MATERIAL and span == 512:
        return one_in(LOOT["material"])
    if t == T_CONSUMABLE:
        return one_in(LOOT["labyrinth_map"]) if item == LABYRINTH_MAP_ID else span
    if span == 256:                                  # 1 in 256 weapons and armor
        return one_in(LOOT["rare_gear"])
    return span


def _is_tower_key(d):
    return d[0] == T_CONSUMABLE and d[1] == TOWER_KEY_ID


def loot_advance_gets_normal_drops(rom):
    """Advance-mode monsters also drop the set pieces and Tower Keys that only Normal mode had."""
    placed, missing = set(), set()
    for mid in range(NORMAL_MONSTERS):
        normal = _read_drops(rom, mid)
        adv = _read_drops(rom, mid + NORMAL_MONSTERS)
        if not normal or not adv:
            continue
        have = {(t, i) for t, i, _ in adv}
        wanted = [d for d in normal if (d[0], d[1]) not in have and d[0] != T_CARD
                  and (d[2] == 16 or _is_tower_key(d))]
        # Tower Key first.  With two set pieces and one free slot, alternate by monster id so
        # that every piece is carried by some member of the family.
        free = 3 - len(adv)
        if len(wanted) > free and all(d[2] == 16 for d in wanted):
            shift = mid % len(wanted)
            wanted = wanted[shift:] + wanted[:shift]
        wanted.sort(key=lambda d: 0 if _is_tower_key(d) else 1)
        for d in wanted:
            if free > 0:
                adv.append(list(d))
                placed.add((d[0], d[1]))
                free -= 1
            else:
                missing.add((d[0], d[1]))
        _write_drops(rom, mid + NORMAL_MONSTERS, adv, f"advance monster {mid + NORMAL_MONSTERS} gains normal-only drops")
    rom.report.append(f"advance drops: {len(placed)} normal-only items now drop in Advance; "
                      f"still Normal-only: {len(missing - placed)}")


def loot_fair_odds(rom):
    """Rare drops at fair odds (set pieces 1 in 128 instead of 1 in 4,096, and so on; see LOOT)."""
    for mid in range(NORMAL_MONSTERS * 2):
        drops = _read_drops(rom, mid)
        if not drops:
            continue
        new = [[t, i, _new_span(t, i, span)] for t, i, span in drops]
        _write_drops(rom, mid, new, f"monster {mid} drop odds")


def loot_solo_drop_rate(rom):
    """A solo player gets the generic item drop rate of a four-player party."""
    # In the drop function: `adds r0, #0x10` on the one-player path.
    rom.write(0x5C6C8, bytes([LOOT["solo_generic_bonus"], 0x30]), "solo generic drop bonus",
              expect=bytes([0x10, 0x30]))


# ---------------------------------------------------------------------------------------------
# Archer and Dark Wizard summon scaling.
# ---------------------------------------------------------------------------------------------
# Ability table: 24 bytes per spell kind: s16 power, u16 element, u16 flag, then 7 x s16 SP cost
# per rank (the game shows SP / 10).  Kinds follow the spell-book order.
ABILITY_TABLE = 0x540D4C
K_SUMMON, K_DARKNESS, K_MORPH, K_DAGGER, K_DRAIN = 7, 15, 16, 17, 18

# kind: (old power, new power, old SP costs, new SP costs)
SUMMONER = {
    K_SUMMON:   (16, 36, [30, 50, 70, 90, 110, 130, 150],    [10, 15, 20, 25, 30, 35, 40]),
    K_DAGGER:   (32, 44, [30, 50, 70, 90, 110, 130, 150],    [20, 30, 40, 50, 60, 70, 80]),
    K_DRAIN:    (28, 36, [30, 50, 70, 90, 110, 130, 150],    [20, 30, 40, 50, 60, 70, 80]),
    K_DARKNESS: (50, 50, [100, 150, 200, 250, 300, 350, 400], [60, 90, 120, 150, 180, 210, 240]),
    K_MORPH:    (0, 0,   [60, 90, 120, 155, 180, 210, 240],  [40, 60, 80, 100, 120, 140, 160]),
}
SUMMON_STRIKES_BONUS = (4, 12)    # strikes = spell rank + this   (was 5-11, now 13-19)
DAGGER_STRIKES_BONUS = (2, 6)     # strikes = spell rank + this   (was 3-9,  now 7-13)


def summoner_spells(rom):
    """Archer Summon and Dark Wizard Dagger Dance / Drain hit harder; the summoner spells cost less SP."""
    for kind, (old_power, new_power, old_sp, new_sp) in SUMMONER.items():
        off = ABILITY_TABLE + kind * 24
        rom.w16(off, new_power, f"spell kind {kind} power {old_power} -> {new_power}", expect=old_power)
        rom.write(off + 6, struct.pack("<7h", *new_sp), f"spell kind {kind} SP costs",
                  expect=struct.pack("<7h", *old_sp))


def summoner_strikes(rom):
    """Summoned animals and the dancing dagger stay for more strikes before they vanish."""
    old, new = SUMMON_STRIKES_BONUS
    # Separate player-target and enemy-target searches initialize the same counter.
    for site in (0x7107C, 0x710D4):
        rom.write(site, bytes([new, 0x37]), "Summon strike count", expect=bytes([old, 0x37]))
    old, new = DAGGER_STRIKES_BONUS
    rom.write(0x6FF78, bytes([new, 0x30]), "Dagger Dance: adds r0, #strikes", expect=bytes([old, 0x30]))


# ---------------------------------------------------------------------------------------------
# Ore drop weights and smith success calculations.
# ---------------------------------------------------------------------------------------------
TIER_TABLE = 0x53BC08                 # 100 rows x 36 bytes: u16 enchant, u16 pad, 8 list pointers
MONSTER_TIER_ROWS = [1, 9, 15, 21, 26, 30, 34, 38, 43, 47]     # generic monster drops; +50 = Advance
ORE_WEIGHT_FACTOR = 4                 # ore share of a generic drop: 0.78% -> 3.1%
T_GOLD = 10


def ore_boost(rom):
    """Mithril, Orihalcon and Dark Matter are four times as likely in generic monster drops."""
    groups = 0
    for base_row in MONSTER_TIER_ROWS:
        for row in (base_row, base_row + 50):
            ptr = rom.u32(TIER_TABLE + (row - 1) * 36 + 4)       # list for category 0
            group = ptr - 0x08000000
            n, total = rom.u16(group), rom.u16(group + 2)
            assert total == 0xFFFF, f"tier row {row}: unexpected group total {total:#x}"
            ent = [(rom.u16(group + 8 + 8 * k), rom.u16(group + 10 + 8 * k), rom.u16(group + 12 + 8 * k))
                   for k in range(n)]
            ores = [k for k, e in enumerate(ent) if e[0] == T_MATERIAL and e[1] in (0, 1, 2)]
            assert len(ores) == 3 and ores == list(range(ores[0], ores[0] + 3)), f"tier row {row}: ores not adjacent"
            assert ent[-1][0] == T_GOLD and ent[-1][2] == 0xFFFF, f"tier row {row}: last entry is not gold"
            shift = 0
            for k in range(ores[0], n - 1):
                prev_upper = ent[k - 1][2] if k else -1
                width = ent[k][2] - prev_upper
                if k in ores:
                    shift += width * (ORE_WEIGHT_FACTOR - 1)
                new_upper = ent[k][2] + shift
                assert new_upper < 0xFFFF - 4096, f"tier row {row}: not enough gold weight to pay for the boost"
                rom.w16(group + 12 + 8 * k, new_upper, f"tier row {row} entry {k}", expect=ent[k][2])
            groups += 1
    rom.report.append(f"ore boost: {groups} monster drop lists, ore weight x{ORE_WEIGHT_FACTOR} "
                      f"(with the solo drop rate: about 1 ore per 256 kills, was 1 per 2,048)")


def forge_always_succeeds(rom):
    """A valid forge recipe always works (the original hides a 30% success roll behind 'goodwill')."""
    # `bls success` after comparing a random number with the goodwill word -> unconditional branch.
    rom.write(0x83CD0, bytes.fromhex("00e0"), "forge success roll always passes", expect=bytes.fromhex("00d9"))


def forge_low_grade_ok(rom):
    """Three low-grade ores forge the basic version of a recipe instead of failing outright."""
    # In the "grade total under 100" branch, send non-Bone/Scale recipes to tier 0 instead of failure.
    rom.write(0x83FD8, bytes.fromhex("89e6"), "forge: total under 100 uses tier 0", expect=bytes.fromhex("16e0"))


def forge_gold_bonus_fix(rom):
    """Paying the smith 300,000 gold or more keeps the top +N bonus instead of dropping to none."""
    rom.w32(0x5419C4, 0xFFFFFFFF, "forge gold bonus: no dead zone above the top bracket", expect=300000)


# ---------------------------------------------------------------------------------------------
# SELECT on the Status screen (either tab, while viewing) refunds allocated points:
#   stats  -> the class's starting values; every point above them (spent points, stat-boosting
#             food, name-entry bonuses) goes back to the free stat pool, so nothing is lost
#   skills -> rank 0; refund rank*(rank+1)/2 + progress per skill (a rank costs rank+1 points)
# The menu redraws and recomputes attack / defence itself every frame, so no other call is needed.
# ---------------------------------------------------------------------------------------------
# Free space: unused glove-table records (ids 80, 81 have no name and no stats).  We use only the
# four empty European-language name slots of each (record + 0x7C .. + 0x174, 248 bytes), so the
# Japanese and English name slots stay empty and the records still read as "no item".
GLOVE_TABLE, GLOVE_STRIDE, UNUSED_LANG_SLOTS = 0x411DC8, 0x198, 0x7C
RESPEC_CODE = GLOVE_TABLE + 80 * GLOVE_STRIDE + UNUSED_LANG_SLOTS     # 0x419DC4
ORB_CODE = GLOVE_TABLE + 81 * GLOVE_STRIDE + UNUSED_LANG_SLOTS        # 0x419F5C
RESPEC_HOOK_STATS_TAB = 0x7A7A0    # status menu, stats tab:  movs r2,#2 ; adds r0,r2,#0
RESPEC_HOOK_SKILLS_TAB = 0x7A838   # status menu, skills tab: movs r0,#2 ; ands r0,r1
ROM_BASE = 0x08000000

RESPEC_ASM = """
hook_stats_tab:                 @ r1 = newly pressed keys; must leave r0 = r2 = 2
    push {r1, r3, lr}
    bl   respec_if_select
    movs r2, #2
    movs r0, #2
    pop  {r1, r3, pc}

hook_skills_tab:                @ r1 = newly pressed keys; must leave r0 = r1 & 2, r2 untouched
    push {r1, r2, r3, lr}
    bl   respec_if_select
    pop  {r1, r2, r3}
    movs r0, #2
    ands r0, r1
    pop  {pc}

respec_if_select:
    push {r4, r5, r6, r7, lr}
    movs r0, #4                 @ SELECT
    tst  r1, r0
    beq  done
    ldr  r4, =0x03003600
    ldr  r4, [r4]               @ character record
    ldrh r0, [r4, #0x14]        @ class
    cmp  r0, #8
    bhi  done
    lsls r0, r0, #5
    ldr  r5, =0x084DC2EC        @ class starting stats, 32 bytes each
    adds r5, r5, r0
    movs r6, #0                 @ points to refund
    movs r7, #0
stat_loop:
    adds r2, r4, r7
    ldrh r0, [r2, #0x1C]        @ current STR / DEX / INT / VIT
    ldrh r1, [r5, r7]           @ starting value
    subs r3, r0, r1
    ble  stat_next
    adds r6, r6, r3
    strh r1, [r2, #0x1C]
stat_next:
    adds r7, #2
    cmp  r7, #8
    bne  stat_loop
    ldrh r0, [r4, #0x26]        @ free stat points
    adds r0, r0, r6
    strh r0, [r4, #0x26]

    movs r6, #0
    movs r7, #0
    adds r2, r4, #0
    adds r2, #0x40              @ eight skills: u16 rank, u16 progress
skill_loop:
    ldrh r0, [r2]
    adds r1, r0, #1
    muls r1, r0
    lsrs r1, r1, #1             @ rank*(rank+1)/2
    ldrh r3, [r2, #2]
    adds r1, r1, r3
    adds r6, r6, r1
    movs r0, #0
    strh r0, [r2]
    strh r0, [r2, #2]
    adds r2, #4
    adds r7, #1
    cmp  r7, #8
    bne  skill_loop
    ldrh r0, [r4, #0x3C]        @ free skill points
    adds r0, r0, r6
    strh r0, [r4, #0x3C]

    movs r0, #0xF               @ the menu's own confirm sound
    bl   0x08058588
done:
    pop  {r4, r5, r6, r7, pc}
    .ltorg
"""


def _assemble(asm, address):
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_THUMB)
    code, _ = ks.asm(asm, address)
    return bytes(code)


def respec_on_select(rom):
    """SELECT on the Status screen refunds every stat and skill point (a free respec, any time)."""
    base = ROM_BASE + RESPEC_CODE
    code = _assemble(RESPEC_ASM, base)
    assert len(code) <= 248 and RESPEC_CODE % 4 == 0
    rom.write(RESPEC_CODE, code, f"respec routine ({len(code)} bytes)", expect=bytes(len(code)))
    # Both hooks are the first labels: hook_stats_tab at +0, hook_skills_tab right after it.
    stats_len = len(_assemble("push {r1, r3, lr}\nbl 0x08000000\nmovs r2, #2\nmovs r0, #2\npop {r1, r3, pc}", base))
    hook0 = _assemble(f"bl {base:#x}", ROM_BASE + RESPEC_HOOK_STATS_TAB)
    hook1 = _assemble(f"bl {base + stats_len:#x}", ROM_BASE + RESPEC_HOOK_SKILLS_TAB)
    rom.write(RESPEC_HOOK_STATS_TAB, hook0, "status menu stats tab -> respec hook", expect=bytes.fromhex("0222101c"))
    rom.write(RESPEC_HOOK_SKILLS_TAB, hook1, "status menu skills tab -> respec hook", expect=bytes.fromhex("02200840"))


# ---------------------------------------------------------------------------------------------
# Link-only secret chests, solo.  The co-op "Shine Force" orb forms at the average position of
# every player holding the Force, so with friends standing around a tombstone or floating ball it
# lands on the object; alone it sits on your own feet and can never reach.  Here a one-player
# team's orb forms ORB_REACH pixels ahead of the way the player faces.  Two or more players: no
# change.  Analysis: docs/research/usa-solo-chests-and-respec.md, Part A.
# ---------------------------------------------------------------------------------------------
ORB_HOOK = 0x78CC0            # in the orb task: the two divisions that average the positions
ORB_HOOK_RETURN = 0x08078CD5  # Thumb address just after them
UDIV = 0x080B8FDD             # the game's unsigned divide (Thumb)
ORB_REACH = 48                # pixels straight ahead; diagonals use about 0.7 of it

ORB_ASM = """
orb_solo:                       @ r0 = &sum_x (sum_y at +4, member count at +0x1C), r1 = &members[0]
    push {r4, r5, r6}
    adds r4, r0, #0
    adds r5, r1, #0
    ldr  r6, [r4, #0x1C]        @ number of players holding the Force
    ldr  r0, [r4]
    adds r1, r6, #0
    bl   udiv
    str  r0, [r4]               @ average x (8.8 fixed point)
    ldr  r0, [r4, #4]
    adds r1, r6, #0
    bl   udiv
    str  r0, [r4, #4]           @ average y
    cmp  r6, #1
    bne  done
    ldr  r0, [r5]               @ the single member's player struct
    ldr  r1, =0x154
    ldr  r0, [r0, r1]           @ its state packet
    ldrb r1, [r0, #3]
    lsrs r1, r1, #4             @ facing 0-7: down, down-left, left, up-left, up, up-right, right, down-right
    cmp  r1, #7
    bhi  done
    lsls r1, r1, #1
    adr  r2, reach
    adds r2, r2, r1
    movs r3, #0
    ldrsb r0, [r2, r3]
    lsls r0, r0, #8
    ldr  r3, [r4]
    adds r3, r3, r0
    str  r3, [r4]
    movs r3, #1
    ldrsb r0, [r2, r3]
    lsls r0, r0, #8
    ldr  r3, [r4, #4]
    adds r3, r3, r0
    str  r3, [r4, #4]
    adds r0, r4, #0
    adds r1, r2, #0
    bl   PUZZLE_AIM
done:
    pop  {r4, r5, r6}
    ldr  r3, =RETURN_ADDR
    bx   r3
udiv:
    ldr  r3, =UDIV_ADDR
    bx   r3
    .ltorg
    .align 2
reach:
REACH_TABLE
"""


def solo_force_orb(rom):
    """Alone, the Force's light orb forms ahead of you, so the link-only secret chests can be opened solo."""
    d, g = ORB_REACH, round(ORB_REACH * 0.71)
    table = [(0, d), (-g, g), (-d, 0), (-g, -g), (0, -d), (g, -g), (d, 0), (g, g)]
    from hack.force_secrets import reveal_force_rewards
    aim = reveal_force_rewards(rom)
    asm = (ORB_ASM.replace("RETURN_ADDR", f"{ORB_HOOK_RETURN:#x}").replace("UDIV_ADDR", f"{UDIV:#x}")
           .replace("PUZZLE_AIM", f"{ROM_BASE + aim:#x}")
           .replace("REACH_TABLE", "\n".join(f"    .byte {dx & 0xFF}, {dy & 0xFF}" for dx, dy in table)))
    base = ROM_BASE + ORB_CODE
    code = _assemble(asm, base)
    assert len(code) <= 248 and ORB_CODE % 4 == 0
    rom.write(ORB_CODE, code, f"solo orb routine ({len(code)} bytes)", expect=bytes(len(code)))
    hook = _assemble("add r0, sp, #0x84\nadd r1, sp, #8\nldr r2, =%#x\nbx r2\n.ltorg" % (base | 1),
                     ROM_BASE + ORB_HOOK)
    assert len(hook) == 12, len(hook)
    hook += bytes.fromhex("c046") * 4          # nops up to the return address
    rom.write(ORB_HOOK, hook, "orb task: average positions via the solo-aware routine",
              expect=bytes.fromhex("2198289940f08af92190229828 9940f085f92290".replace(" ", "")))


# ---------------------------------------------------------------------------------------------
# Class engine fixes (round four).  Each bug was read in the USA code before patching; the sites
# were first described by other modders (build/ref/ddhuet notes), whose own fixes were untested.
# New code goes into the empty language slots of unused glove records 82-84.
# ---------------------------------------------------------------------------------------------
STAT_CODE = GLOVE_TABLE + 82 * GLOVE_STRIDE + UNUSED_LANG_SLOTS       # 0x41A0F4
EVADE_CODE = GLOVE_TABLE + 83 * GLOVE_STRIDE + UNUSED_LANG_SLOTS      # 0x41A28C
ARMOR_CODE = GLOVE_TABLE + 84 * GLOVE_STRIDE + UNUSED_LANG_SLOTS      # 0x41A424
RAND, UMOD = 0x080008C9, 0x080B9055          # the game's random number and unsigned-modulo routines


def _place(rom, offset, asm, note, **symbols):
    for name, value in symbols.items():
        asm = asm.replace(name, f"{value:#x}" if isinstance(value, int) else str(value))
    code = _assemble(asm, ROM_BASE + offset)
    assert len(code) <= 248 and offset % 4 == 0, (note, len(code))
    rom.write(offset, code, f"{note} ({len(code)} bytes)", expect=bytes(len(code)))
    return code


def _bl(src_offset, dst_offset):
    return _assemble(f"bl {ROM_BASE + dst_offset:#x}", ROM_BASE + src_offset)


ATK_STAT_ASM = """
atk_stat:                       @ r8 = stat block (STR, DEX, INT), r6 = &ATK, weapon record on the stack
    push {r2, r3}
    mov  r4, r8
    ldrh r2, [r4]               @ STR, as in the original
    ldr  r0, [sp, #0x28]        @ equipped weapon record ([sp, #0x20] before our push), or 0
    cmp  r0, #0
    beq  as_add
    movs r1, #0xBA
    lsls r1, r1, #1
    ldrh r1, [r0, r1]           @ weapon kind
    cmp  r1, #5                 @ rod
    bne  as_bow
    ldrh r3, [r4, #4]           @ INT
    b    as_max
as_bow:
    cmp  r1, #7                 @ bow
    bne  as_add
    ldrh r3, [r4, #2]           @ DEX
as_max:
    cmp  r3, r2
    bls  as_add
    adds r2, r3, #0             @ use the main stat only when it is higher than STR
as_add:
    ldrh r1, [r6]
    adds r0, r2, r1
    strh r0, [r6]
    pop  {r2, r3}
    bx   lr
"""


def rods_int_bows_dex(rom):
    """Rods add INT to attack and bows add DEX, whenever that is higher than STR (the original adds STR to everything)."""
    _place(rom, STAT_CODE, ATK_STAT_ASM, "attack stat routine")
    # Stat rebuild: mov r4,r8 ; ldrh r0,[r4] ; ldrh r1,[r6] ; adds r0,r0,r1 ; strh r0,[r6]
    rom.write(0x1BFCE, _bl(0x1BFCE, STAT_CODE) + bytes.fromhex("c046") * 3,
              "stat rebuild: ATK += STR -> attack stat routine", expect=bytes.fromhex("44462088318840183080"))


EVADE_PERCENT_PER_RANK = 4      # rank 7 = 28% of enemy hits dodged, on top of the normal DEX roll

EVADE_ASM = """
evade_hook:                     @ replaces `bl rand` at the start of the block roll; r5 = the player being hit
    push {r4, lr}
    ldrh r0, [r5, #0x16]        @ that player's class
    cmp  r0, #5                 @ Brawler
    bne  ev_normal
    ldr  r4, =0x03003600
    ldr  r4, [r4]
    ldrh r0, [r4, #0x14]
    cmp  r0, #5
    bne  ev_normal
    adds r4, #0x48
    ldrh r4, [r4]               @ Evade rank, 0-7
    cmp  r4, #0
    beq  ev_normal
    movs r0, #PERCENT
    muls r4, r0
    ldr  r3, =RAND
    bl   ev_call
    lsls r0, r0, #16
    lsrs r0, r0, #16
    movs r1, #100
    ldr  r3, =UMOD
    bl   ev_call
    cmp  r0, r4
    bhs  ev_normal
    pop  {r4}
    pop  {r0}                   @ drop our return address
    ldr  r0, =0x08020B6D        @ the hit check's own miss path (miss sound, no damage)
    bx   r0
ev_normal:
    ldr  r3, =RAND
    bl   ev_call                @ the roll we replaced
    pop  {r4}
    pop  {r1}
    bx   r1
ev_call:
    bx   r3
    .ltorg
"""


def brawler_evade_works(rom):
    """Brawler Evade dodges 4% of enemy hits per rank (the original never reads the skill at all)."""
    _place(rom, EVADE_CODE, EVADE_ASM, "Brawler Evade routine", PERCENT=EVADE_PERCENT_PER_RANK, RAND=RAND, UMOD=UMOD)
    rom.write(0x20924, _bl(0x20924, EVADE_CODE), "enemy hit landed: Evade roll before the block roll",
              expect=bytes.fromhex("dff7d0ff"))


def warrior_counter_works(rom):
    """Warrior Counter's bonus damage against an attacking enemy can trigger (the original cleared the enemy's
    'attacking' state just before checking it)."""
    # Original: movs r0,#0xA ; strh r0,[r5,#0xC] ; mov r0,r8 ; adds r1,r5,#0 ; mov r2,sb ; movs r3,#0 ; bl damage
    # New: the same call first, then the state write (through r3, which the call leaves free).
    new = (bytes.fromhex("4046291c4a460023") + _assemble("bl 0x0801E2B0", ROM_BASE + 0x1F11C)
           + bytes.fromhex("0a23ab81"))
    rom.write(0x1F114, new, "apply hit: compute damage before marking the enemy as hit",
              expect=bytes.fromhex("0a20a8814046291c4a460023fff7c6f8"))


BREAK_ARMOR_FRAMES = 240        # 4 seconds (was 120), refreshed by every hit

ARMOR_ASM = """
ba_refresh:                     @ r0 = enemy, r7 = the Dragonute's player id, r8 = Break Armor rank
    adds r4, r0, #0             @ the three set-up instructions we replaced
    adds r4, #0x8C
    movs r5, #0
    movs r3, #1
    rsbs r3, r3, #0
    adds r1, r4, #0
    movs r2, #0
ba_scan:
    movs r0, #0
    ldrsh r0, [r1, r0]
    cmp  r0, #0
    blt  ba_next                @ empty slot
    ldrh r0, [r1, #4]
    cmp  r0, #4                 @ Break Armor
    bne  ba_next
    ldrh r0, [r1, #2]
    cmp  r0, r7                 @ ours
    bne  ba_next
    movs r0, #FRAMES
    strh r0, [r1]               @ refresh the timer and the rank instead of adding another stack
    mov  r0, r8
    strh r0, [r1, #6]
    movs r0, #1
    bx   lr
ba_next:
    adds r1, #0x28
    adds r2, #1
    cmp  r2, #8
    bne  ba_scan
    movs r0, #0
    bx   lr

boss_statuses:                  @ r6 = enemy.  Returns 1 = not a boss, run the normal status loop.
    ldr  r0, =0x39A
    ldrb r0, [r6, r0]
    cmp  r0, #3
    beq  bs_boss
    movs r0, #1
    bx   lr
bs_boss:                        @ bosses stay immune to everything else; Break Armor works at half strength
    push {r5, r7}
    adds r5, r6, #0
    adds r5, #0x8C
    movs r7, #0
bs_loop:
    movs r3, #0
    ldrsh r1, [r5, r3]
    cmp  r1, #0
    blt  bs_next                @ empty
    ldrh r0, [r5, #4]
    cmp  r0, #4
    bne  bs_tick
    ldrh r0, [r5, #2]
    cmp  r0, #3
    bhi  bs_tick
    movs r2, #0xAC
    lsls r2, r2, #1
    muls r2, r0
    ldr  r3, =0x03003E00
    adds r2, r2, r3
    ldrh r0, [r2, #0x1A]        @ the owner's weapon kind
    ldrh r1, [r5, #6]           @ rank
    cmp  r0, #4
    beq  bs_flail
    cmp  r0, #2
    bne  bs_tick
    lsls r1, r1, #2             @ axe: 8 per rank, halved
    b    bs_apply
bs_flail:
    lsls r2, r1, #1
    adds r1, r1, r2
    lsls r1, r1, #1             @ flail: 12 per rank, halved
bs_apply:
    movs r2, #0xE7
    lsls r2, r2, #1
    adds r2, r6, r2             @ &DEF
    ldrh r0, [r2]
    subs r0, r0, r1
    lsls r0, r0, #16
    asrs r0, r0, #16
    cmp  r0, #0
    bge  bs_store
    movs r0, #0
bs_store:
    strh r0, [r2]
bs_tick:
    ldrh r0, [r5]
    subs r0, #1
    strh r0, [r5]               @ count down; 0 becomes -1, which is "empty"
bs_next:
    adds r7, #1
    adds r5, #0x28
    cmp  r7, #8
    bne  bs_loop
    pop  {r5, r7}
    movs r0, #0
    bx   lr
    .ltorg
"""


def dragonute_break_armor(rom):
    """Dragonute Break Armor: one stack per enemy that refreshes (it used to fill every status slot), lasts 4
    seconds, and now works on bosses at half strength."""
    code = _place(rom, ARMOR_CODE, ARMOR_ASM, "Break Armor routines", FRAMES=BREAK_ARMOR_FRAMES)
    boss_offset = ARMOR_CODE + len(_assemble(ARMOR_ASM.replace("FRAMES", "240").split("boss_statuses:")[0],
                                             ROM_BASE + ARMOR_CODE))
    assert boss_offset % 2 == 0 and boss_offset < ARMOR_CODE + len(code)
    # Slot writer set-up: adds r4,r0,#0 ; adds r4,#0x8C ; movs r5,#0 ; movs r3,#1 ; rsbs r3,r3,#0
    rom.write(0x1D754, _bl(0x1D754, ARMOR_CODE) + bytes.fromhex("0028" "00d0" "8de0"),
              "Break Armor writer: refresh an existing stack, else fall through", expect=bytes.fromhex("041c8c34002501235b42"))
    rom.write(0x1D766, bytes.fromhex("10d1"), "writer: slot not empty -> moved loop step", expect=bytes.fromhex("0fd1"))
    rom.write(0x1D77A, bytes([BREAK_ARMOR_FRAMES, 0x20]), "Break Armor lasts 240 frames", expect=bytes.fromhex("7820"))
    rom.write(0x1D788, bytes.fromhex("77e0" "0135" "2834" "072d" "e6d9" "72e0"),
              "writer: stop after writing one slot", expect=bytes.fromhex("01352834072de7d973e00000"))
    # Status loop boss test: ldr r2,=0x39A ; adds r0,r6,r2 ; ldrb r0,[r0] ; cmp r0,#3 ; bne loop ; b end
    rom.write(0x1C598, _bl(0x1C598, boss_offset) + bytes.fromhex("0028" "01d1" "5de1" "c046"),
              "status loop: bosses run the Break Armor-only loop", expect=bytes.fromhex("144ab0180078032800d15ce1"))


# ---------------------------------------------------------------------------------------------
# Charge attacks and heavy weapons (round five).  The charged-hit power is
# (ATK + INT/4) x a factor picked per class and weapon in the damage routine (USA 0x0801E364-...):
#   default            (tier + 5) / 4      1.5x at tier 1 ... 3.0x at tier 7   <- the Brawler's knife
#   "mode 1"           (tier + 18) / 20    0.95x ... 1.25x                     <- the Archer's bow
#   Dragonute flail    ATK / 4 for the spinning hits, default for the final blow
# Weapon kinds: 1 sword, 2 axe, 3 spear, 4 flail, 5 rod, 6 claw, 7 bow, 8 knife, 9 spell book.
# ---------------------------------------------------------------------------------------------
def archer_bow_charge(rom):
    """The Archer's charged volley uses the full charge bonus (1.5x to 3.0x per arrow, as the knife gets)
    instead of almost none (0.95x to 1.25x)."""
    # class 2: ldrh r0,[r7,#0x1a] ; cmp r0,#7 ; bne default ; b mode1   ->   ... ; b default
    rom.write(0x1E37C, _assemble("b 0x0801E3BA", ROM_BASE + 0x1E37C), "bow charge: default factor",
              expect=bytes.fromhex("f5e7"))


def dragonute_flail_spin(rom):
    """The Dragonute's flail charge: the spinning hits do half damage instead of a quarter."""
    rom.write(0x1E436, bytes.fromhex("4014"), "flail spin: ATK / 2 (asrs r0, r0, #17)", expect=bytes.fromhex("8014"))


# weapon kind: (old delay, new delay, old knockback, new knockback)
HEAVY_WEAPON_TIMING = {2: (12, 10, 15, 10),     # axes
                       4: (18, 14, 20, 12)}     # flails


def heavy_weapons_faster(rom):
    """Axes and flails swing sooner and knock enemies back less, so the next swing still reaches them."""
    base, stride, count = TABLES["weapons"]
    changed = 0
    for i in range(count):
        stat = base + i * stride + NAMES_LEN
        kind = rom.u16(stat)
        if kind not in HEAVY_WEAPON_TIMING or not any(rom.data[base + i * stride + 0x3E:base + i * stride + 0x7C]):
            continue
        old_delay, new_delay, old_kb, new_kb = HEAVY_WEAPON_TIMING[kind]
        if rom.u8(stat + 8) == old_delay and rom.u8(stat + 0xD) == old_kb:
            rom.w8(stat + 8, new_delay, f"weapon {i} delay", expect=old_delay)
            rom.w8(stat + 0xD, new_kb, f"weapon {i} knockback", expect=old_kb)
            changed += 1
    rom.report.append(f"heavy weapons: {changed} axes and flails retimed")


WALK_SPEED_PERCENT = 115


def walk_speed_all(rom):
    """Every class walks 15% faster (the stat rebuild reads this table live, so existing saves get it too)."""
    for cls, speed in enumerate(BASE_WALK_SPEED):
        new = speed * WALK_SPEED_PERCENT // 100
        rom.w16(CLASS_TABLE + cls * CLASS_STRIDE + CLASS_SPEED_OFF, new,
                f"class {cls} walk speed {speed} -> {new}", expect=speed)


ARCHER_THIRD_START_WEAPON = 0x4DC620   # empty 12-byte record the new-character code already reads
SUMMON_LV1_BOOK = 308                  # weapon-table id of "Summon Lv1"


def archer_starts_with_summon(rom):
    """A new Archer starts with the Summon Lv1 book (the Dark Wizard already starts with Dagger Dance)."""
    rom.write(ARCHER_THIRD_START_WEAPON, struct.pack("<HH", 2, SUMMON_LV1_BOOK) + bytes(8),
              "Archer third starting weapon: Summon Lv1", expect=bytes(12))


SP_REGEN_NUMERATOR = (48000, 30000)    # frames-per-tick numerator; smaller = faster (30000 is +60%)


def sp_regen_faster(rom):
    """Everyone regenerates SP 60% faster (player-only code, so enemy casters are unchanged)."""
    old, new = SP_REGEN_NUMERATOR
    rom.w32(0xD9F0, new, f"SP regen numerator {old} -> {new}", expect=old)


# Patches from the helper modules (hack/qol.py, hack/stackables.py, hack/warehouse.py) that are built by
# default.  A name goes in here only after the lead has run it in the emulator or read it line by line.
ENABLED_EXTRA = {
    "opening_skip", "traveling_merchant", "bank_forge_offers",
    "experience_display",
    "experience_gear", "boss_forging", "spellbinding",
    "text_fast",            # run in mGBA: a two-line box types in about half a second, A still advances
    "waitcnt_speed_fix",    # run in mGBA: WAITCNT reads 0x4017 after boot
    "town_return_heal",     # run in mGBA: Angel Wing out of Goblin Fort, HP 331 -> 450 on arrival in town
    "menus_pause_damage",   # run in mGBA: two goblins did no damage for 8 s with the item menu open
    "stackables",           # run in mGBA on copies of saves: 9 of 14 test steps pass, none lost an item
    "shared_warehouse",     # tested in mGBA on copies of saves
    "utility_suffixes",     # run in mGBA: all ten new suffixes change the stat they name; names draw
    "new_weapons",          # run in mGBA: one weapon of each line applies its effects; names, icons, a swing
    "set_effects",          # run in mGBA: Leather Vest Set worn through the menu gives DEX +2 and walk +30
    "boss_hp_bar",          # run in mGBA on a faked boss only; a fresh reader named it as the boss's health
}

def readable_misses(rom):
    """Keep the native MISS cue visible for 36 frames after a failed accuracy roll."""
    # Only the MISS effect task reads these immediates. Its original label rose
    # 10 pixels in 20 frames. Slowing its rise keeps it beside the target.
    rom.w16(0x2243a, 0x3d40, "raise MISS by a quarter pixel per frame", expect=0x3d80)
    rom.w16(0x2244c, 0x2823, "show MISS for 36 frames", expect=0x2813)


# name: (function, built by default?)   Order matters: add the Advance drops before changing odds.
PATCHES = {
    "loot_advance_gets_normal_drops": (loot_advance_gets_normal_drops, True),
    "loot_fair_odds": (loot_fair_odds, True),
    "loot_solo_drop_rate": (loot_solo_drop_rate, True),
    "summoner_spells": (summoner_spells, True),
    "summoner_strikes": (summoner_strikes, True),
    "archer_starts_with_summon": (archer_starts_with_summon, True),
    "sp_regen_faster": (sp_regen_faster, True),
    "ore_boost": (ore_boost, True),
    "forge_always_succeeds": (forge_always_succeeds, True),
    "forge_low_grade_ok": (forge_low_grade_ok, True),
    "forge_gold_bonus_fix": (forge_gold_bonus_fix, True),
    "respec_on_select": (respec_on_select, True),
    "solo_force_orb": (solo_force_orb, True),
    "readable_misses": (readable_misses, True),
    "rods_int_bows_dex": (rods_int_bows_dex, True),
    "brawler_evade_works": (brawler_evade_works, True),
    "warrior_counter_works": (warrior_counter_works, True),
    "dragonute_break_armor": (dragonute_break_armor, True),
    "archer_bow_charge": (archer_bow_charge, True),
    "dragonute_flail_spin": (dragonute_flail_spin, True),
    "heavy_weapons_faster": (heavy_weapons_faster, True),
    "walk_speed_all": (walk_speed_all, True),
    "proof_walk_speed": (proof_walk_speed, False),
    "proof_starting_sword": (proof_starting_sword, False),
}
