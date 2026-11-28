"""Utility suffixes on random gear.

The game rolls one of 71 suffixes ("of Power", "of Leech"...) on about half of the gear that drops
enchanted.  Almost all of the roll weight sits on plain stat and resistance suffixes; the interesting
ones (life leech, attack speed, cheaper charges) are each well under 1% of rolls, and several effects the
engine already supports never appear on a suffix at all (walk speed, max HP, max SP, item find, soul
gauge).  This module:

  1. adds ten new suffixes in the table's empty slots (ids 71-80), using only bonus types the game
     already implements, so no new code;
  2. rewrites the four roll tables in place (same number of entries, so nothing moves): the six "+10 to
     one resistance" suffixes and the two price-only ones (Gaiety, Glory) give their places to the new
     suffixes, and the existing rare utility suffixes get more weight.

Not possible without new code, so not here: potion recovery (the engine has no bonus type for it), new
status effects, new weapons.  See docs/research/item-effects.md.
"""
import struct

SUFFIX_TABLE, SUFFIX_STRIDE, SUFFIX_USED, SUFFIX_SLOTS = 0x47C874, 0x188, 71, 88
NAME_SLOT_EN, STATS_OFF = 0x3E, 0x174
OF, SPACE = 0x12E, 0x51                       # the "of" glyph and the space, as "of Power" starts

# bonus types (see docs/research/decomp-mining.md 3.6)
WALK, MAX_HP, MAX_SP, CHARGE, FIND, SOUL = 7, 5, 6, 30, 35, 40
M_ALL, M_WEAPONS = 15, 12                     # the mask word the original records carry

# id: (name, price multiplier in tenths, bonus type, amount, mask)
NEW_SUFFIXES = {
    71: ("Haste",   40, WALK, 20, M_ALL),      # walk speed +20 (the Speed Ring is +30)
    72: ("Gales",   80, WALK, 40, M_ALL),
    73: ("Vigor",   30, MAX_HP, 20, M_ALL),    # max HP +20
    74: ("Giants",  60, MAX_HP, 50, M_ALL),
    75: ("Mana",    30, MAX_SP, 10, M_ALL),    # max SP +10
    76: ("Tides",   60, MAX_SP, 25, M_ALL),
    77: ("Zeal",    80, CHARGE, 8, M_WEAPONS), # faster charge-up ("of Faith" is +5)
    78: ("Fortune", 60, FIND, 6, M_ALL),       # item find +6: +2.3 points of drop chance per piece
    79: ("Riches", 100, FIND, 12, M_ALL),
    80: ("Summons", 74, SOUL, -10, M_ALL),     # soul gauge fills faster (what the Soul Charm does)
}

# The four roll tables: header {u16 count, u16 sum of weights}, then {u16 suffix id + 1, u16 cumulative - 1}.
TABLES = {
    "weapons":       (0x484F34, 65),
    "magic_weapons": (0x48503C, 68),
    "armour":        (0x485150, 49),
    "shields":       (0x485218, 52),
}
REMOVED = [37, 39, 41, 43, 45, 47, 64, 65]    # +10 single resistances, Gaiety, Glory
# What takes their eight places, per table, with its roll weight.
ADDED = {
    "weapons":       [(71, 300), (72, 120), (73, 300), (74, 120), (77, 200), (78, 200), (79, 80), (80, 150)],
    "magic_weapons": [(71, 300), (72, 120), (75, 300), (76, 120), (77, 200), (78, 200), (79, 80), (80, 150)],
    "armour":        [(71, 300), (72, 120), (73, 300), (74, 120), (75, 300), (76, 120), (78, 200), (79, 80)],
    "shields":       [(71, 300), (72, 120), (73, 300), (74, 120), (75, 300), (76, 120), (78, 200), (79, 80)],
}
# Existing utility suffixes that were almost never rolled: id -> new weight.
REWEIGHT = {20: 200, 21: 80,      # Leech, Prey      (life leech 2% / 5%)      were 80, 30
            22: 200, 23: 80,      # Soul, Spirit     (SP on hit)               were 80, 30
            26: 150, 27: 80,      # Ruin, Storms     (attack delay -2 / -4)    were 50, 30
            53: 200, 54: 120, 55: 60,   # Elders, Old, Dawn (charge SP cost -1 / -2 / -3)  were 120, 50, 30
            56: 150, 57: 80,      # Magic, Evil      (SP regeneration)         were 50, 30
            58: 150,              # Faith            (faster charge-up)        was 50
            59: 60}               # Flux             (knockback +8)            was 30


def _encode(name):
    units = [OF, SPACE]
    for ch in name:
        units.append(ord(ch) - ord("A") + 0x01 if ch.isupper() else ord(ch) - ord("a") + 0x21)
    return struct.pack(f"<{len(units)}H", *units)


def _read_table(rom, offset, count):
    assert rom.u16(offset) == count, f"table at {offset:#x}: count {rom.u16(offset)} != {count}"
    rows, prev = [], -1
    for k in range(count):
        value, upper = rom.u16(offset + 4 + 4 * k), rom.u16(offset + 6 + 4 * k)
        rows.append([value - 1, upper - prev])
        prev = upper
    assert prev == rom.u16(offset + 2) - 1      # header holds the sum of weights; uppers are 0-based
    return rows


def utility_suffixes(rom):
    """Gear can roll ten new utility suffixes (walk speed, max HP, max SP, charge speed, item find, soul gauge),
    and the existing rare ones (leech, attack speed, cheaper charges, SP regen) turn up more often."""
    # 1. the new suffix records
    assert not any(rom.orig[SUFFIX_TABLE + SUFFIX_USED * SUFFIX_STRIDE:SUFFIX_TABLE + SUFFIX_SLOTS * SUFFIX_STRIDE])
    for sid, (name, price, btype, amount, mask) in NEW_SUFFIXES.items():
        assert SUFFIX_USED <= sid < SUFFIX_SLOTS and len(name) <= 28
        rec = SUFFIX_TABLE + sid * SUFFIX_STRIDE
        enc = _encode(name)
        rom.write(rec + NAME_SLOT_EN, enc, f"suffix {sid} name 'of {name}'", expect=bytes(len(enc)))
        stats = struct.pack("<HHhhhhhhHH", price, 0, btype, amount, 0, 0, 0, 0, mask, 0)
        rom.write(rec + STATS_OFF, stats, f"suffix {sid} 'of {name}' stats", expect=bytes(20))

    # 2. the roll tables, rewritten in place
    for label, (offset, count) in TABLES.items():
        rows = _read_table(rom, offset, count)
        old_total = sum(w for _, w in rows)
        slots = [k for k, (sid, _) in enumerate(rows) if sid in REMOVED]
        assert len(slots) == len(ADDED[label]) == 8, (label, len(slots))
        for k, (sid, weight) in zip(slots, ADDED[label]):
            rows[k] = [sid, weight]
        for row in rows:
            if row[0] in REWEIGHT:
                row[1] = REWEIGHT[row[0]]
        total = sum(w for _, w in rows)
        assert total <= 0x10000
        out, acc = struct.pack("<HH", count, total), -1
        for sid, weight in rows:
            acc += weight
            out += struct.pack("<HH", sid + 1, acc)
        rom.write(offset, out, f"{label} suffix roll table")
        utility = sum(w for sid, w in rows if sid in NEW_SUFFIXES or sid in REWEIGHT or sid in (60, 70))
        rom.report.append(f"suffix rolls, {label}: utility suffixes are {utility} of {total} "
                          f"({100 * utility / total:.0f}%), total weight was {old_total}")


# name: (function, built by default?)
PATCHES = {
    "utility_suffixes": (utility_suffixes, False),
}
