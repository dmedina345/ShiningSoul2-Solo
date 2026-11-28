"""Relative search: find a word in a ROM whose text encoding is unknown.

Looks for byte sequences whose successive differences match the word's letter
differences (all lowercase or all uppercase part), at 8-bit and 16-bit widths.

Usage: python -I tools/relsearch.py <rom> <word> [<word> ...]
Words should be single-case runs (e.g. "arrior" for Warrior) for best results.
"""
import sys


def search(rom: bytes, word: str, width: int, limit: int = 12):
    diffs = [ord(word[i + 1]) - ord(word[i]) for i in range(len(word) - 1)]
    hits = []
    n = len(rom)
    span = len(word) * width
    for i in range(0, n - span):
        if width == 1:
            ok = True
            b = rom[i]
            for k, d in enumerate(diffs):
                nb = rom[i + k + 1]
                if nb - b != d:
                    ok = False
                    break
                b = nb
        else:
            ok = True
            b = rom[i] | (rom[i + 1] << 8)
            for k, d in enumerate(diffs):
                o = i + (k + 1) * 2
                nb = rom[o] | (rom[o + 1] << 8)
                if nb - b != d:
                    ok = False
                    break
                b = nb
        if ok:
            first = rom[i] if width == 1 else rom[i] | (rom[i + 1] << 8)
            hits.append((i, first - ord(word[0])))
            if len(hits) >= limit:
                break
    return hits


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    for word in sys.argv[2:]:
        for width in (1, 2):
            hits = search(rom, word, width)
            print(f"{word!r} width={width}: {len(hits)} hits")
            for off, delta in hits:
                ctx = rom[max(0, off - 8):off + len(word) * width + 24]
                print(f"   {off:#09x} delta={delta:+d}  {ctx.hex(' ')}")


if __name__ == "__main__":
    main()
