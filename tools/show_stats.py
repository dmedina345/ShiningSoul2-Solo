"""Print a table's stat blocks as hex bytes next to names, for working out field layouts.

Usage: python tools/show_stats.py <rom> <table> [id_from] [id_to] [--u16]
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ss2data import records  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    table = sys.argv[2]
    args = [a for a in sys.argv[3:] if not a.startswith("--")]
    lo = int(args[0]) if args else 0
    hi = int(args[1]) if len(args) > 1 else 1 << 30
    for i, off, name, stats in records(rom, table):
        if not (lo <= i <= hi) or not name:
            continue
        if "--u16" in sys.argv:
            vals = struct.unpack_from(f"<{len(stats) // 2}h", stats)
            body = " ".join(f"{v:5d}" for v in vals)
        else:
            body = stats.hex(" ")
        print(f"{i:4d} {name:<20s} {body}")


if __name__ == "__main__":
    main()
