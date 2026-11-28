"""Port function names from the Europe-ROM decompilation to the USA ROM.

We do not have the Europe ROM, only its list of (address, size, name).  The USA code is the same
program with a few functions shorter or longer, so the *sequence of gaps between function starts*
is nearly identical.  We find USA function starts (BL targets + Thumb function pointers), then
align the two gap sequences.

Usage: python tools/port_symbols.py <usa_rom> <eu functions.json> <out.sym> [code_end]
"""
import difflib
import json
import struct
import sys

BASE = 0x08000000


def usa_function_starts(rom: bytes, code_end: int):
    starts = {}
    # BL targets
    for off in range(0xC0, code_end - 2, 2):
        hi = struct.unpack_from("<H", rom, off)[0]
        if hi & 0xF800 != 0xF000:
            continue
        lo = struct.unpack_from("<H", rom, off + 2)[0]
        if lo & 0xF800 != 0xF800:
            continue
        imm = ((hi & 0x7FF) << 12) | ((lo & 0x7FF) << 1)
        if imm & 0x400000:
            imm -= 0x800000
        tgt = off + 4 + imm
        if 0xC0 <= tgt < code_end and tgt % 2 == 0:
            starts[tgt] = starts.get(tgt, 0) + 1
    # Thumb function pointers anywhere in the ROM (odd address into the code area)
    for off in range(0, len(rom) - 3, 4):
        v = struct.unpack_from("<I", rom, off)[0]
        if BASE + 0xC1 <= v < BASE + code_end and v & 1:
            tgt = v - BASE - 1
            w = struct.unpack_from("<H", rom, tgt)[0]
            # must look like a function entry: push {...} / or simple leaf
            if w & 0xFE00 == 0xB400 or tgt in starts:
                starts[tgt] = starts.get(tgt, 0) + 1
    return starts


def main() -> None:
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    with open(sys.argv[2], encoding="utf-8") as f:
        eu = json.load(f)["functions"]
    out = sys.argv[3]
    code_end = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0xB9174

    eu = sorted(eu, key=lambda r: r["addr"])
    eu_addr = [r["addr"] - BASE for r in eu]
    eu_name = [r.get("display_name") or r["name"] for r in eu]

    starts = usa_function_starts(rom, code_end)
    usa = sorted(starts)
    print(f"EU functions: {len(eu_addr)}; USA candidate starts: {len(usa)}")

    eu_gaps = [eu_addr[i + 1] - eu_addr[i] for i in range(len(eu_addr) - 1)]
    usa_gaps = [usa[i + 1] - usa[i] for i in range(len(usa) - 1)]
    sm = difflib.SequenceMatcher(None, eu_gaps, usa_gaps, autojunk=False)

    mapping = {}   # eu index -> usa offset
    for a, b, n in sm.get_matching_blocks():
        if n < 3:          # ignore tiny accidental matches
            continue
        for k in range(n + 1):
            mapping[a + k] = usa[b + k]

    # Sanity: mapping must be monotonic and the shift must change slowly.
    items = sorted(mapping.items())
    clean = {}
    last_u = -1
    for i, u in items:
        d = eu_addr[i] - u
        if u > last_u and -0x200 <= d <= 0x800:
            clean[i] = u
            last_u = u
    print(f"matched {len(clean)} of {len(eu_addr)} functions "
          f"({100 * len(clean) / len(eu_addr):.1f}%)")

    # Fill single gaps where neighbours on both sides share the same shift.
    idx = sorted(clean)
    filled = 0
    for p, q in zip(idx, idx[1:]):
        dp, dq = eu_addr[p] - clean[p], eu_addr[q] - clean[q]
        if q - p > 1 and dp == dq:
            for i in range(p + 1, q):
                clean[i] = eu_addr[i] - dp
                filled += 1
    print(f"filled {filled} more between same-shift neighbours -> {len(clean)} total")

    # Between anchors with different shifts, accept a function if exactly one of the two
    # neighbouring shifts lands on a known USA function start (and order is kept).
    startset = set(usa)
    idx = sorted(clean)
    extra = 0
    for p, q in zip(idx, idx[1:]):
        if q - p <= 1:
            continue
        dp, dq = eu_addr[p] - clean[p], eu_addr[q] - clean[q]
        lo = clean[p]
        for i in range(p + 1, q):
            cands = [eu_addr[i] - d for d in (dp, dq) if lo < eu_addr[i] - d < clean[q] and eu_addr[i] - d in startset]
            if len(set(cands)) == 1:
                clean[i] = cands[0]
                lo = cands[0]
                extra += 1
    print(f"placed {extra} more next to a shift change -> {len(clean)} total")

    def looks_like_entry(off: int) -> bool:
        w = struct.unpack_from("<H", rom, off)[0]
        return off in startset or w & 0xFE00 == 0xB400
    good = sum(1 for i in clean if looks_like_entry(clean[i]))
    print(f"entry check: {good} of {len(clean)} mapped addresses are call targets or start with push")

    shifts = []
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for i in sorted(clean):
            f.write(f"{BASE + clean[i]:08X} {eu_name[i]}\n")
            d = eu_addr[i] - clean[i]
            if not shifts or shifts[-1][1] != d:
                shifts.append((clean[i], d, eu_name[i]))
    print(f"wrote {out}")
    print(f"shift (EU - USA) changes {len(shifts)} times; range {min(d for _, d, _ in shifts):#x}..{max(d for _, d, _ in shifts):#x}")
    missing = [eu_name[i] for i in range(len(eu_addr)) if i not in clean]
    print(f"unmatched: {len(missing)}; first few: {missing[:12]}")


if __name__ == "__main__":
    main()
