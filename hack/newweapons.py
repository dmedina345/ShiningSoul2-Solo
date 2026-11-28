"""New weapons built around utility effects.

Every weapon family has a run of empty records after its last weapon.  This module fills three of them
per family with a line of uniques (rank 1, rank 3, rank 5).  Each line is built on one way of playing
rather than on a bigger attack number:

    sword  walk speed + faster swings          axe    max HP + defence
    spear  soul gauge + SP on hit              flail  life leech + max HP
    rod    SP regen + cheaper spells + max SP  bow    faster charge + walk speed
    knife  item find + walk speed              claw   faster charge + SP on hit

A weapon with fixed bonuses never rolls a random suffix, element or "+N" (the game's own rule for its
uniques), so these are always exactly what the table below says.  Attack, swing timing, class mask and
icon are copied from the plain weapon at the same place on the family's ladder (4th, 10th and 16th of
20), so a unique hits like the ordinary weapon of its rank and wins on its effects.

Where they come from, data only: in every iron and gold chest list (the gold lists are also what the
former link-only secret chests give), the weakest of the four plain weapons each family offers for that
area gives its place, at the same weight, to the family's unique of the right rank.  A class with one
family in its list (Sorceress, Dark Wizard) gives up the two weakest.  The replaced weapons still drop
from wooden chests and monsters.

The knife line is new knives only: nothing about the existing knives or the Brawler changes.
"""
import struct

WEAPONS, W_STRIDE, W_COUNT = 0x431640, 0x19C, 747
NAME_SLOT_EN, STATS_OFF, STATS_LEN = 0x3E, 0x174, 40
TIER_TABLE, TIER_ROWS, ROM_BASE = 0x53BC08, 100, 0x08000000
ITEM_WEAPON = 2

# bonus types (docs/research/decomp-mining.md 3.6)
MAX_HP, MAX_SP, WALK, DEF, DELAY, SP_COST, LEECH, SP_HIT, SP_REGEN, CHARGE, FIND, SOUL = \
    5, 6, 7, 15, 16, 23, 24, 25, 29, 30, 35, 40

LADDER_POS = (4, 10, 16)          # which plain weapon each rank copies (ranks 1, 3, 5)
PRICE_FACTOR = 3                  # uniques sell and repair like the game's own (2-4 x the plain weapon)

# kind: (family, first plain weapon id, first empty record id, the three weapons)
# each weapon: (name, [(bonus type, amount), ...])
LINES = {
    1: ("sword", 0, 27, [
        ("Scout Sword",    [(WALK, 20), (DELAY, -1)]),
        ("Courier Sword",  [(WALK, 35), (DELAY, -2)]),
        ("Zephyr Sword",   [(WALK, 50), (DELAY, -3)]),
    ]),
    2: ("axe", 36, 60, [
        ("Guard Axe",      [(MAX_HP, 25), (DEF, 3)]),
        ("Bastion Axe",    [(MAX_HP, 50), (DEF, 6)]),
        ("Titan Axe",      [(MAX_HP, 80), (DEF, 10)]),
    ]),
    3: ("spear", 69, 90, [
        ("Chant Spear",    [(SOUL, -6), (SP_HIT, 4)]),
        ("Hymn Spear",     [(SOUL, -10), (SP_HIT, 6)]),
        ("Requiem Spear",  [(SOUL, -14), (SP_HIT, 9)]),
    ]),
    4: ("flail", 136, 158, [
        ("Leech Whip",     [(LEECH, 2), (MAX_HP, 15)]),
        ("Drain Flail",    [(LEECH, 3), (MAX_HP, 30)]),
        ("Vampire Flail",  [(LEECH, 5), (MAX_HP, 50)]),
    ]),
    5: ("rod", 169, 193, [
        ("Sage Rod",       [(SP_REGEN, 1), (MAX_SP, 10)]),
        ("Sage Staff",     [(SP_REGEN, 1), (SP_COST, -1), (MAX_SP, 20)]),
        ("Archmage Staff", [(SP_REGEN, 2), (SP_COST, -2), (MAX_SP, 35)]),
    ]),
    6: ("claw", 235, 257, [
        ("Focus Claw",     [(CHARGE, 4), (SP_HIT, 4)]),
        ("Trance Claw",    [(CHARGE, 6), (SP_HIT, 6)]),
        ("Zen Claw",       [(CHARGE, 8), (SP_HIT, 9)]),
    ]),
    7: ("bow", 103, 126, [
        ("Quick Bow",      [(CHARGE, 5), (WALK, 15)]),
        ("Rapid Bow",      [(CHARGE, 7), (WALK, 25)]),
        ("Storm Bow",      [(CHARGE, 10), (WALK, 35)]),
    ]),
    8: ("knife", 202, 224, [
        ("Thief's Knife",  [(FIND, 6), (WALK, 15)]),
        ("Bandit Knife",   [(FIND, 10), (WALK, 25)]),
        ("Phantom Knife",  [(FIND, 14), (WALK, 35)]),
    ]),
}

# Chest rows of the loot tier table (1-based, as in docs/research/usa-loot-and-forge.md); +50 = Advance.
IRON_ROWS = [3, 11, 17, 23, 28, 32, 36, 40, 45, 49]
GOLD_ROWS = [5, 13, 18, 24, 29, 33, 37, 41, 46, 50]


def _encode(name):
    units = []
    for ch in name:
        if ch == " ":
            units.append(0x51)
        elif ch == "'":
            units.append(0x20)
        elif ch.isupper():
            units.append(ord(ch) - ord("A") + 0x01)
        else:
            assert ch.islower(), name
            units.append(ord(ch) - ord("a") + 0x21)
    return struct.pack(f"<{len(units)}H", *units)


def _rec(wid):
    assert 0 <= wid < W_COUNT
    return WEAPONS + wid * W_STRIDE


def _stats(rom, wid):
    off = _rec(wid) + STATS_OFF
    return bytes(rom.data[off:off + STATS_LEN])


def _rank_for(pos):
    """Which unique (0, 1, 2) a chest list gets, from the ladder place of its weakest plain weapon."""
    return 0 if pos <= 4 else 1 if pos <= 10 else 2


def new_weapons(rom):
    """Three new unique weapons per weapon family (24 in all), each built on a utility effect, found in iron and
    gold chests in place of the weakest plain weapon of the area."""
    unique_id = {}                                   # (kind, rank) -> weapon id
    ladder = {}                                      # plain weapon id -> (kind, ladder place)
    for kind, (family, base, free, weapons) in LINES.items():
        for pos in range(20):
            st = _stats(rom, base + pos)
            k, bonuses = struct.unpack_from("<H", st)[0], st[0x14:0x20]
            assert k == kind and not any(bonuses), (family, base + pos)
            ladder[base + pos] = (kind, pos)
        for rank, (name, bonuses) in enumerate(weapons):
            wid, model = free + rank, base + LADDER_POS[rank]
            rec = _rec(wid)
            assert not any(rom.orig[rec:rec + W_STRIDE]), f"weapon record {wid} is not empty"
            assert 1 <= len(bonuses) <= 3 and len(name) <= 15
            st = bytearray(_stats(rom, model))       # kind, attack, timing, rank needed, class mask, icon
            struct.pack_into("<I", st, 4, struct.unpack_from("<I", st, 4)[0] * PRICE_FACTOR)
            pairs = list(bonuses) + [(0, 0)] * (3 - len(bonuses))
            struct.pack_into("<6h", st, 0x14, *[v for pair in pairs for v in pair])
            enc = _encode(name)
            rom.write(rec + NAME_SLOT_EN, enc, f"weapon {wid} name '{name}'", expect=bytes(len(enc)))
            rom.write(rec + STATS_OFF, bytes(st), f"weapon {wid} '{name}' stats (model: weapon {model})",
                      expect=bytes(STATS_LEN))
            unique_id[(kind, rank)] = wid

    # Chest lists: {u16 n, u16 total, u32 0} then n x {u16 type, u16 id, u16 cumulative upper, u16 0}.
    done, shares = set(), {}
    rows = [r + adv for adv in (0, 50) for r in IRON_ROWS + GOLD_ROWS]
    for row in rows:
        row_off = TIER_TABLE + (row - 1) * 36
        for cls in range(8):
            lst = rom.u32(row_off + 4 + 4 * cls) - ROM_BASE
            if lst in done:
                continue
            done.add(lst)
            n, total = rom.u16(lst), rom.u16(lst + 2)
            by_kind, prev = {}, -1
            for e in range(n):
                ent = lst + 8 + 8 * e
                itype, iid, upper = rom.u16(ent), rom.u16(ent + 2), rom.u16(ent + 4)
                if itype == ITEM_WEAPON and iid in ladder:
                    kind, pos = ladder[iid]
                    by_kind.setdefault(kind, []).append((pos, ent, upper - prev))
                prev = upper
            assert by_kind, f"row {row} class {cls}: no plain weapons in the list"
            take = 2 if len(by_kind) == 1 else 1     # one-family classes give up their two weakest
            weight = 0
            for kind, entries in by_kind.items():
                entries.sort()
                assert len(entries) >= take + 2, (row, cls, kind)
                rank = _rank_for(entries[0][0])
                # the weakest becomes the unique; with take == 2 so does the second weakest (double the weight)
                for step in range(take):
                    pos, ent, w = entries[step]
                    wid = unique_id[(kind, rank)]
                    rom.w16(ent + 2, wid, f"row {row} class {cls}: plain weapon -> unique {wid}")
                    weight += w
            shares.setdefault(("gold" if (row - 1) % 50 + 1 in GOLD_ROWS else "iron"), []).append(
                100.0 * weight / (total + 1))
    for chest, vals in sorted(shares.items()):
        rom.report.append(f"new weapons, {chest} chests: a unique is {min(vals):.1f}% to {max(vals):.1f}% of one "
                          f"chest's roll, by class and area ({len(vals)} lists; conditional on the chest giving an item)")


# name: (function, built by default?)
PATCHES = {
    "new_weapons": (new_weapons, False),
}
