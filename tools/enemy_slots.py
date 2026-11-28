"""Show the status slots and defence of the live enemies (needs tools/gdb.py serve running).

Enemy actors: pool pointer at 0x03005844, 0x454 bytes each, 5 slots.  Status slots: actor + 0x8C,
eight of 0x28 bytes: s16 timer (-1 empty), u16 owner, u16 kind (4 = Break Armor), u16 rank.

Usage: python tools/enemy_slots.py
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gdb  # noqa: E402


def main() -> None:
    pool = struct.unpack("<I", gdb.read(0x03005844, 4))[0]
    for i in range(5):
        base = pool + i * 0x454
        head = gdb.read(base, 0x10)
        uid = struct.unpack_from("<H", head, 2)[0]
        defence, = struct.unpack("<h", gdb.read(base + 0x1CE, 2))
        hp, = struct.unpack("<h", gdb.read(base + 0x1C4, 2))
        slots = gdb.read(base + 0x8C, 8 * 0x28)
        used = []
        for k in range(8):
            timer, owner, kind, rank = struct.unpack_from("<hHHH", slots, k * 0x28)
            if timer != -1:
                used.append(f"slot{k}: timer {timer} owner {owner} kind {kind} rank {rank}")
        print(f"enemy {i} @ {base:#x} id {uid} DEF {defence} [+0x1C4] {hp}: " + ("; ".join(used) or "no statuses"))


if __name__ == "__main__":
    main()
