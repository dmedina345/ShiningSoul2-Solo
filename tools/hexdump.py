"""Hex dump a ROM range. Usage: python -I tools/hexdump.py <rom> <offset> <length> [width]"""
import sys


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    off = int(sys.argv[2], 0)
    ln = int(sys.argv[3], 0)
    width = int(sys.argv[4], 0) if len(sys.argv) > 4 else 16
    for o in range(off, off + ln, width):
        row = rom[o:o + width]
        asc = "".join(chr(b) if 0x20 <= b < 0x7F else "." for b in row)
        print(f"{o:08x}  {row.hex(' '):<{width * 3}} {asc}")


if __name__ == "__main__":
    main()
