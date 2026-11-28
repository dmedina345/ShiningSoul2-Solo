"""List every monster's special drops with their real odds.

Monster stat block, from +0x2C: three 8-byte entries (item type u16, item id u16, threshold u32).
Entry 0 is always the monster's card (type 8).  The drop code (USA ~0x0805C5CC) rolls one 16-bit
random number per kill and walks the entries: an entry wins when the roll is above the previous
entry's threshold and at or below its own.  So the chance of entry k is
(threshold[k] - threshold[k-1]) / 65536, with threshold[-1] = -1.

If no entry wins, a separate roll gives a generic area item:
chance = (item-appearance stat + 16 solo / 21 two players / 26 three / 32 four) / 256.

Usage: python tools/dump_drops.py <rom> [out.csv]
"""
import csv
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ss2data import records  # noqa: E402

TYPE_TABLE = {1: "consumables", 2: "weapons", 3: "armor", 4: "helmets", 5: "gloves",
              6: "accessories", 7: "souls", 8: "monster_cards", 9: "materials"}
DROP_OFF, DROP_SIZE, DROP_COUNT = 0x2C, 8, 3


def monster_drops(rom: bytes):
    names = {t: {i: n for i, _, n, _ in records(rom, tbl)} for t, tbl in TYPE_TABLE.items()}
    for i, _, name, st in records(rom, "monsters"):
        if not name:
            continue
        prev = -1
        for k in range(DROP_COUNT):
            t, item, thr = struct.unpack_from("<HHI", st, DROP_OFF + k * DROP_SIZE)
            if t == 0:
                continue
            span = thr - prev
            prev = thr
            iname = names.get(t, {}).get(item, f"?type{t}")
            if t == 8:
                iname = f"{iname} card"
            yield {"monster_id": i, "mode": "advance" if i >= 197 else "normal", "monster": name,
                   "slot": k, "item_type": t, "item_id": item, "item": iname, "threshold": thr,
                   "chance_pct": round(100 * span / 65536, 4),
                   "one_in": round(65536 / span) if span > 0 else 0}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    rows = list(monster_drops(rom))
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"wrote {len(rows)} drop entries to {sys.argv[2]}")
    else:
        for r in rows:
            print(*r.values(), sep="\t")


if __name__ == "__main__":
    main()
