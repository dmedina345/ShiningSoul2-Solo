"""Reproduce the four original USA forge and generic-loot research CSVs."""
import argparse
import csv
import hashlib
import struct
from pathlib import Path

from dump_drops import TYPE_TABLE
from ss2data import records

ROM_BASE = 0x08000000
TIER_TABLE = 0x53BC08
USA_SHA1 = "541469b319a72ef4bc262483745526ac3eddd925"
MATERIALS = ("Mithril", "Orihalcon", "Dark Matter", "Bone", "Scale")
MIXES = (
    "000", "222", "111", "all-distinct(0,1,2)", "020", "101", "010", "121",
    "212", "202", "002", "110", "001", "112", "221", "220", "200", "011",
    "100", "211", "122", "022", "333", "444",
)
FIXED = {6: "fixed:prison_key?", 7: "fixed", 8: "fixed", 14: "fixed", 19: "fixed",
         20: "fixed:shop-like", 25: "fixed", 42: "fixed"}


def forge_rows(rom):
    names = {kind: {i: name for i, _, name, _ in records(rom, table)}
             for kind, table in TYPE_TABLE.items()}
    offset = 0x541010
    for pattern, mix in enumerate(MIXES, 1):
        if pattern <= 4:
            slots, rows = 14, 3
        elif pattern <= 10:
            slots, rows = 8, 3
        elif pattern <= 22:
            slots, rows = 3, 3
        else:
            slots, rows = 4, 4
        materials = ("any order of Mithril+Orihalcon+Dark Matter (first-slot-distinct)"
                     if pattern == 4 else "+".join(MATERIALS[int(i)] for i in mix))
        table = offset
        for row in range(rows):
            tier = f"tier {row}"
            if pattern >= 23:
                tier = f"tier {row - 1} (row {row})" if row else "sum<100 (row0, no offset)"
            for slot in range(slots):
                kind, item = struct.unpack_from("<HH", rom, offset)
                yield {
                    "pattern": pattern, "ordered_subtypes": mix, "materials": materials,
                    "table_usa_addr": f"0x{ROM_BASE + table:08X}",
                    "tier_(sum 100-299=0, 300-499=1, >=500=2)": tier, "slot": slot,
                    "entry_usa_addr": f"0x{ROM_BASE + offset:08X}", "entry_file_offset": hex(offset),
                    "item_type": kind, "item_id": item, "item_name": names.get(kind, {}).get(item, ""),
                }
                offset += 4


def loot_groups(rom):
    tiers, groups = [], {}
    for i in range(100):
        offset = TIER_TABLE + 36 * i
        chance, *pointers = struct.unpack_from("<H2x8I", rom, offset)
        tiers.append((chance, pointers))
        for ptr in pointers:
            if ptr in groups:
                continue
            start = ptr - ROM_BASE
            count, last_roll = struct.unpack_from("<HH", rom, start)
            previous = -1
            entries = []
            for j in range(count):
                kind, item, upper = struct.unpack_from("<HHH", rom, start + 8 + 8 * j)
                entries.append((kind, item, upper, upper - previous))
                previous = upper
            groups[ptr] = (last_roll + 1, entries)
    return tiers, groups


def tier_rows(tiers, groups):
    for tier, (chance, pointers) in enumerate(tiers, 1):
        offset = TIER_TABLE + 36 * (tier - 1)
        total, entries = groups[pointers[0]]
        ores = [sum(w for k, item, _, w in entries if k == 9 and item == i) for i in range(3)]
        ore = sum(ores)
        across = [sum(w for k, _, _, w in groups[p][1] if k == 9) for p in pointers]
        gold = sum(w for k, _, _, w in entries if k == 10)
        empty = sum(w for k, _, _, w in entries if k == 0)
        distinct = len(set(pointers))
        family = FIXED.get((tier - 1) % 50 + 1, "fixed/other")
        if chance == 25 and distinct == 1 and ore:
            family = "monster(+crate-like shape)"
        elif chance == 25 and distinct == 1 and empty:
            family = "crate/barrel"
        else:
            family = {40: "wooden chest", 70: "iron chest", 100: "gold chest"}.get(chance, family)
        yield {
            "tier_row": tier, "mode": "advance(+50)" if tier > 50 else "normal",
            "row_file_offset": hex(offset), "row_bus_address": f"0x{ROM_BASE + offset:08X}",
            "enchant_pct_(chance+1)": chance + 1 if chance else 0, "family_guess": family,
            "distinct_class_lists": distinct, "group_ptr_class0": f"0x{pointers[0]:08X}",
            "n_entries_class0": len(entries), "total_roll_range": total, "mithril_w": ores[0],
            "orihalcon_w": ores[1], "dark_matter_w": ores[2], "ore_total_w": ore,
            "ore_pct_of_generic_drop": round(100 * ore / total, 4),
            "ore_w_min_over_classes": min(across), "ore_w_max_over_classes": max(across),
            "gold_pct": round(100 * gold / total, 3), "nothing_pct": round(100 * empty / total, 3),
            "ore_per_kill_pct_solo_itemfind0": round(100 * ore / total * 16 / 256, 5)
            if family.startswith("monster") else "",
        }


def ore_edits(tiers, groups, chest_multiplier):
    # Shared pools have one set of thresholds even when several tiers or classes use them.
    owners = {}
    for tier, (chance, pointers) in enumerate(tiers, 1):
        if chance == 25 and len(set(pointers)) == 1:
            family = "monster"
        elif chance in (40, 70):
            family = "wooden" if chance == 40 else "iron"
        else:
            continue
        for ptr in pointers:
            owners.setdefault(ptr, (family, tier))
    for ptr, (family, tier) in sorted(owners.items()):
        multiplier = 4 if family == "monster" else chest_multiplier
        if multiplier == 1:
            continue
        entries = groups[ptr][1]
        # Extra ore width comes out of the last entry, whose upper limit stays fixed.
        delta = 0
        for i, (kind, _, upper, width) in enumerate(entries[:-1]):
            if kind == 9:
                delta += width * (multiplier - 1)
            if delta:
                assert upper + delta < entries[-1][2]
                yield {"family": family, "first_row": tier,
                       "file_offset": hex(ptr - ROM_BASE + 12 + 8 * i),
                       "expect_hex": struct.pack("<H", upper).hex(),
                       "new_hex": struct.pack("<H", upper + delta).hex(), "entry_index": i}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("outdir", type=Path)
    args = parser.parse_args()
    rom = args.rom.read_bytes()
    if hashlib.sha1(rom).hexdigest() != USA_SHA1:
        parser.error("these research exports require the clean USA dump")
    args.outdir.mkdir(parents=True, exist_ok=True)
    tiers, groups = loot_groups(rom)
    for name, rows in (
        ("forge_recipes", forge_rows(rom)), ("loot_tiers", tier_rows(tiers, groups)),
        ("ore_boost_patch", ore_edits(tiers, groups, 1)),
        ("ore_boost_patch_monsters_x4_chests_x2", ore_edits(tiers, groups, 2)),
    ):
        first = next(rows)
        path = args.outdir / f"{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=first)
            writer.writeheader()
            writer.writerow(first)
            writer.writerows(rows)
        print(path)


if __name__ == "__main__":
    main()
