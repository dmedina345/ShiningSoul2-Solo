"""First-pass survey of a GBA ROM: header, entry point, used size, entropy map, ASCII strings.

Usage: python -I tools/rom_survey.py <rom.gba> [--strings out.txt]
"""
import math
import struct
import sys
from collections import Counter


def entropy(b: bytes) -> float:
    if not b:
        return 0.0
    c = Counter(b)
    n = len(b)
    return -sum(v / n * math.log2(v / n) for v in c.values())


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    path = sys.argv[1]
    with open(path, "rb") as f:
        rom = f.read()
    print(f"size        : {len(rom):#x} ({len(rom)} bytes)")
    entry = struct.unpack_from("<I", rom, 0)[0]
    # ARM branch: 0xEAxxxxxx, target = 8 + (imm24 << 2)
    if entry >> 24 == 0xEA:
        tgt = 0x08000000 + 8 + ((entry & 0xFFFFFF) << 2)
        print(f"entry branch: -> {tgt:#010x}")
    print(f"title       : {rom[0xA0:0xAC].decode('ascii', 'replace')!r}")
    print(f"game code   : {rom[0xAC:0xB0].decode('ascii', 'replace')!r}")
    print(f"maker       : {rom[0xB0:0xB2].decode('ascii', 'replace')!r}")
    print(f"version     : {rom[0xBC]}")
    chk = (-(sum(rom[0xA0:0xBD]) + 0x19)) & 0xFF
    print(f"header chk  : stored {rom[0xBD]:#04x}, computed {chk:#04x}")

    # Trailing padding
    end = len(rom)
    pad = rom[-1]
    while end > 0 and rom[end - 1] == pad:
        end -= 1
    print(f"last non-pad byte at {end:#x} (pad byte {pad:#04x}); free tail = {len(rom) - end:#x} bytes")

    # Large runs of 0x00 / 0xFF inside the ROM (free space candidates)
    print("\nlarge fill runs (>= 0x1000 bytes):")
    i = 0
    n = len(rom)
    while i < n:
        b = rom[i]
        if b in (0x00, 0xFF):
            j = i
            while j < n and rom[j] == b:
                j += 1
            if j - i >= 0x1000:
                print(f"  {i:#09x}-{j:#09x}  {j - i:#8x} bytes of {b:#04x}")
            i = j
        else:
            i += 1

    # Entropy map, 64 KiB blocks
    print("\nentropy per 0x10000 block (0-8; code ~5.5-6.5, text/tables lower, compressed/audio ~7.5+):")
    blk = 0x10000
    line = []
    for off in range(0, len(rom), blk):
        e = entropy(rom[off:off + blk])
        line.append(f"{e:4.1f}")
        if len(line) == 16:
            print(f"  {off - blk * 15:#09x}: " + " ".join(line))
            line = []
    if line:
        print("  tail: " + " ".join(line))

    # Save type / library signature strings
    print("\nlibrary signatures:")
    for sig in (b"EEPROM_V", b"SRAM_V", b"SRAM_F_V", b"FLASH_V", b"FLASH512_V", b"FLASH1M_V",
                b"SIIRTC_V", b"Sappy", b"SMASH", b"MultiBoot", b"AGB", b"Nintendo", b"NEXTECH",
                b"Nextech", b"GRASSHOPPER", b"Grasshopper", b"Smsh", b"Copyright", b"DEBUG", b"debug",
                b"MUS_", b"gcc", b"GCC", b"CodeWarrior", b"m4a"):
        pos = 0
        hits = []
        while True:
            pos = rom.find(sig, pos)
            if pos < 0 or len(hits) >= 6:
                break
            hits.append(pos)
            pos += 1
        if hits:
            ctx = rom[hits[0]:hits[0] + 40].split(b"\x00")[0].decode("ascii", "replace")
            print(f"  {sig.decode():12s} x{len(hits)}{'+' if len(hits) >= 6 else ''} first at {hits[0]:#09x}: {ctx!r}")

    if "--strings" in sys.argv:
        out = sys.argv[sys.argv.index("--strings") + 1]
        cnt = 0
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            i = 0
            while i < n:
                j = i
                while j < n and (0x20 <= rom[j] < 0x7F):
                    j += 1
                if j - i >= 5:
                    f.write(f"{i:08x}\t{rom[i:j].decode('ascii')}\n")
                    cnt += 1
                i = j + 1
        print(f"\nwrote {cnt} ASCII strings (len>=5) to {out}")


if __name__ == "__main__":
    main()
