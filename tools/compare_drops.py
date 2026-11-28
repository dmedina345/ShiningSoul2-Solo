"""Compare monster drop odds between the original ROM and a built hack.

Usage: python tools/compare_drops.py <original.gba> <hack.gba> [item name ...]
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from dump_drops import monster_drops  # noqa: E402


def summary(rows):
    c = collections.Counter((r["mode"], r["one_in"]) for r in rows)
    return ", ".join(f"{m} 1/{n}: {k}" for (m, n), k in sorted(c.items()))


def where(rows, item, mode):
    hits = [f"{r['monster']} 1/{r['one_in']}" for r in rows if r["item"] == item and r["mode"] == mode]
    return ", ".join(hits[:3]) + (" ..." if len(hits) > 3 else "") if hits else "-"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(sys.argv[1], "rb") as f:
        old = list(monster_drops(f.read()))
    with open(sys.argv[2], "rb") as f:
        new = list(monster_drops(f.read()))
    print("before:", summary(old))
    print("after: ", summary(new))
    for item in sys.argv[3:]:
        print(f"{item}:")
        for label, rows in (("before", old), ("after ", new)):
            print(f"  {label}  normal: {where(rows, item, 'normal')}   advance: {where(rows, item, 'advance')}")
    sets = {r["item"] for r in old if r["one_in"] == 4096}
    adv = {r["item"] for r in new if r["mode"] == "advance"}
    print(f"set pieces: {len(sets)} total, {len(sets & adv)} now drop in Advance, missing: {sorted(sets - adv)}")
    worst = max(new, key=lambda r: r["one_in"])
    print(f"rarest drop after: {worst['item']} from {worst['monster']} ({worst['mode']}), 1 in {worst['one_in']}")


if __name__ == "__main__":
    main()
