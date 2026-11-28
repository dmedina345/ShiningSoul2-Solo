"""List native destructible placements and scene callbacks for a USA dungeon room."""
import argparse
import struct
from pathlib import Path

BASE = 0x08000000


def room_tables(rom):
    # The destination switch loads one room pointer table from a Thumb literal pool per dungeon.
    tables = {}
    for area in range(24):
        entry = struct.unpack_from("<I", rom, 0x26b58 + 4 * area)[0] - BASE
        for pc in range(entry, entry + 32, 2):
            op = struct.unpack_from("<H", rom, pc)[0]
            if op & 0xf800 != 0x4800:
                continue
            literal = ((pc + 4) & ~3) + (op & 255) * 4
            addr = struct.unpack_from("<I", rom, literal)[0] - BASE
            if 0x540000 <= addr < 0x570000:
                tables[area] = addr
                break
    return tables


def floors(rom, table):
    for floor in range(128):
        start = struct.unpack_from("<I", rom, table + floor * 4)[0] - BASE
        if not 0x540000 <= start < table:
            break
        yield floor, start


def inspect(rom, start):
    for offset in range(start, len(rom) - 0x124, 0x124):
        typ, count = struct.unpack_from("<HH", rom, offset)
        if typ == 0:
            break
        if typ in (1, 7):
            for group in range(count):
                addr = struct.unpack_from("<I", rom, offset + 4 + group * 36 + 32)[0]
                if BASE <= addr < BASE + 0xc0000:
                    yield f"callback {addr & ~1:#010x}"
        if typ in (8, 9):
            for group in range(count):
                for slot in range(4):
                    x, y, kind, trigger = struct.unpack_from("<4H", rom, offset + 4 + group * 36 + slot * 8)
                    if kind:
                        label = "group" if typ == 8 else "variant"
                        yield f"type {typ} {label} {group} object {kind} at {x * 8},{y * 8} trigger {trigger}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("area", type=int)
    parser.add_argument("floor", type=int, help="zero-based room index")
    args = parser.parse_args()
    rom = args.rom.read_bytes()
    if rom[0xac:0xb0] != b"AU2E":
        parser.error("expected a Shining Soul II USA image")
    table = room_tables(rom).get(args.area)
    start = dict(floors(rom, table)).get(args.floor) if table else None
    if start is None:
        parser.error("unknown area or floor")
    print(f"Scene records at {BASE + start:#010x}")
    print("\n".join(inspect(rom, start)))


if __name__ == "__main__":
    main()
