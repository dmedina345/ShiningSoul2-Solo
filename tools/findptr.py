"""Find 32-bit little-endian words in the ROM that fall in an address range (literal pools, pointer tables).

Usage: python -I tools/findptr.py <rom> <lo> <hi> [max]
Addresses are GBA bus addresses (0x08xxxxxx for ROM).
"""
import struct
import sys


def main() -> None:
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    lo, hi = int(sys.argv[2], 0), int(sys.argv[3], 0)
    mx = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    n = 0
    for off in range(0, len(rom) - 3, 4):
        v = struct.unpack_from("<I", rom, off)[0]
        if lo <= v <= hi:
            print(f"{off:#09x}: {v:#010x}")
            n += 1
            if n >= mx:
                print("...")
                break
    print(f"{n} hits")


if __name__ == "__main__":
    main()
