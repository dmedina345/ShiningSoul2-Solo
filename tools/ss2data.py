"""Shining Soul II (USA) data tables: locations, record layout, and a CSV dumper.

Every record is 6 language name slots (62 bytes each: JP, EN, then 4 empty EU slots)
followed by a table-specific stat block.  Found via the lookup function at 0x08006Axx.

Usage: python tools/ss2data.py <rom> <outdir>
"""
import csv
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ss2text import CHARS  # noqa: E402

NAME_SLOT = 0x3E          # bytes per language slot (31 x u16)
NAMES_LEN = NAME_SLOT * 6  # 0x174
EN_SLOT = 1

# name: (file offset, stride, count)
TABLES = {
    "materials":   (0x3DC47C, 0x180, 5),
    "monster_cards": (0x3DCBFC, 0x17C, 145),
    "accessories": (0x3EA338, 0x18C, 96),
    "armor":       (0x3F37B8, 0x194, 158),
    "helmets":     (0x403110, 0x194, 150),
    "gloves":      (0x411DC8, 0x198, 183),   # gloves, shields, orbs
    "consumables": (0x424170, 0x184, 100),
    "souls":       (0x42D900, 0x188, 40),
    "weapons":     (0x431640, 0x19C, 747),
    "suffixes":    (0x47C874, 0x188, 71),
    "monsters":    (0x487BC0, 0x24C, 394),   # ids 0-196 normal, 197-393 Advance mode
    "sets":        (0x4DCB14, 0x18C, 168),
}

EXTRA = {0x121: "", 0x122: "", 0x12E: "of", 0x123: "Lv", 0x20: "'", 0x3B: "!", 0x3C: "?", 0x53: '"', 0x56: "(", 0x57: ")", 0x4D: "-", 0x4F: ".", 0x50: ",", 0x51: " "}
for _i in range(10):
    EXTRA[0x41 + _i] = str(_i)   # provisional: digits 0-9


def decode_name(rom: bytes, off: int) -> str:
    out = []
    for i in range(NAME_SLOT // 2):
        u = struct.unpack_from("<H", rom, off + i * 2)[0]
        if u == 0:
            break
        out.append(CHARS[u] if u in CHARS else EXTRA[u] if u in EXTRA else f"[{u:X}]")
    return "".join(out)


def records(rom: bytes, table: str):
    base, stride, count = TABLES[table]
    for i in range(count):
        off = base + i * stride
        name = decode_name(rom, off + EN_SLOT * NAME_SLOT)
        stats = rom[off + NAMES_LEN:off + stride]
        yield i, off, name, stats


def main() -> None:
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    for table in TABLES:
        base, stride, count = TABLES[table]
        nstat = stride - NAMES_LEN
        path = os.path.join(outdir, f"{table}.csv")
        named = 0
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "offset", "name"] + [f"b{j:02x}" for j in range(nstat)])
            for i, off, name, stats in records(rom, table):
                if name:
                    named += 1
                w.writerow([i, f"{off:#x}", name] + list(stats))
        print(f"{table:12s} base {base:#08x} stride {stride:#x} stat bytes {nstat:3d} slots {count:4d} named {named:4d} -> {path}")


if __name__ == "__main__":
    main()
