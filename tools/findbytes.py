"""Find values in the ROM.

Usage:
  python tools/findbytes.py <rom> u16 30,50,70,90        sequence of 16-bit values
  python tools/findbytes.py <rom> u32 27000 [lo hi]      one 32-bit literal (4-byte aligned), optional offset range
  python tools/findbytes.py <rom> hex "10 30 07 e0"      raw bytes
"""
import struct
import sys


def main() -> None:
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    kind = sys.argv[2]
    if kind == "u16":
        pat = b"".join(struct.pack("<H", int(x, 0) & 0xFFFF) for x in sys.argv[3].split(","))
        step = 2
    elif kind == "u32":
        pat = struct.pack("<I", int(sys.argv[3], 0))
        step = 4
    else:
        pat = bytes.fromhex(sys.argv[3])
        step = 1
    lo = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0
    hi = int(sys.argv[5], 0) if len(sys.argv) > 5 else len(rom)
    pos, n = lo, 0
    while True:
        pos = rom.find(pat, pos, hi)
        if pos < 0:
            break
        if pos % step == 0:
            print(f"{pos:#09x}")
            n += 1
        pos += 1
    print(f"{n} hits")


if __name__ == "__main__":
    main()
