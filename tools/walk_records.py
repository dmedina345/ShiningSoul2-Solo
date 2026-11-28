"""Walk fixed-stride records from an anchor and print a 16-bit name field plus leading raw bytes.

Usage: python -I tools/walk_records.py <rom> <anchor> <stride> <name_off> <k_from> <k_to> [raw_len]
"""
import struct
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from ss2text import CHARS  # noqa: E402


def name_at(rom: bytes, off: int, maxlen: int = 24) -> str:
    out = []
    for i in range(maxlen):
        u = struct.unpack_from("<H", rom, off + i * 2)[0]
        if u == 0:
            break
        out.append(CHARS.get(u, f"[{u:X}]"))
    return "".join(out)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    anchor, stride, name_off = (int(x, 0) for x in sys.argv[2:5])
    k0, k1 = int(sys.argv[5]), int(sys.argv[6])
    raw_len = int(sys.argv[7], 0) if len(sys.argv) > 7 else 0x30
    for k in range(k0, k1):
        base = anchor + k * stride
        if base < 0 or base + stride > len(rom):
            continue
        raw = rom[base:base + raw_len].hex(" ")
        print(f"{k:5d} {base:08x} {name_at(rom, base + name_off):<22s} {raw}")


if __name__ == "__main__":
    main()
