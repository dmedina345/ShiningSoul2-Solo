"""Shining Soul II (USA) text codec: 16-bit character codes, 0xFFFx control words.

Usage: python -I tools/ss2text.py dump <rom> <start> <end> <out.txt>
       python -I tools/ss2text.py freq <rom> <start> <end>
"""
import struct
import sys
from collections import Counter

CHARS = {}
for i in range(26):
    CHARS[0x01 + i] = chr(ord("A") + i)
    CHARS[0x21 + i] = chr(ord("a") + i)
# Provisional punctuation, refined by reading dumps
CHARS.update({
    0x51: " ",
    0x4F: ".",
    0x50: ",",
    0x4D: "-",
})

CTRL_END = 0xFFFE   # provisional
CTRL_NL = 0xFFFF    # provisional


def decode_units(units):
    out = []
    for u in units:
        if u in CHARS:
            out.append(CHARS[u])
        elif u == CTRL_NL:
            out.append("\\n")
        elif u >= 0xFF00:
            out.append(f"<{u:04X}>")
        else:
            out.append(f"[{u:02X}]")
    return "".join(out)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mode, path, start, end = sys.argv[1], sys.argv[2], int(sys.argv[3], 0), int(sys.argv[4], 0)
    with open(path, "rb") as f:
        rom = f.read()
    units = struct.unpack_from(f"<{(end - start) // 2}H", rom, start)
    if mode == "freq":
        c = Counter(units)
        for u, n in sorted(c.items()):
            print(f"{u:04X} {n:6d} {CHARS.get(u, '')!r}")
        return
    with open(sys.argv[5], "w", encoding="utf-8", newline="\n") as f:
        seg_start = start
        seg = []
        for i, u in enumerate(units):
            seg.append(u)
            if u == CTRL_END or u == 0xFFFD and False:
                f.write(f"{seg_start:08x}\t{decode_units(seg)}\n")
                seg = []
                seg_start = start + (i + 1) * 2
        if seg:
            f.write(f"{seg_start:08x}\t{decode_units(seg)}\n")


if __name__ == "__main__":
    main()
