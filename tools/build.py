"""Build the hack: original ROM + our edits -> build/ss2-hack.gba and build/ss2-hack.bps.

The original ROM is only ever read.  Edits live in hack/patches.py as small functions; choose
which ones run with --only / --skip, or leave both off to apply every patch marked default.

Usage: python tools/build.py [--rom <path>] [--out build/ss2-hack.gba] [--only a,b] [--skip c] [--list]
"""
import argparse
import hashlib
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from ss2data import NAMES_LEN, TABLES  # noqa: E402

BASE_SHA1 = "541469b319a72ef4bc262483745526ac3eddd925"
DEFAULT_ROM = os.path.join(ROOT, "Shining Soul II (USA)", "Shining Soul II (USA).gba")


class Rom:
    """A mutable copy of the ROM that remembers every change it is asked to make."""

    def __init__(self, data: bytes):
        self.orig = data
        self.data = bytearray(data)
        self.log = []          # (patch name, offset, old bytes, new bytes, note)
        self.report = []       # one-line notes a patch wants shown after the build
        self.current = "?"

    # -- raw access -----------------------------------------------------------------------
    def u8(self, off): return self.data[off]
    def u16(self, off): return struct.unpack_from("<H", self.data, off)[0]
    def u32(self, off): return struct.unpack_from("<I", self.data, off)[0]

    def write(self, off: int, new: bytes, note: str = "", expect: bytes | None = None):
        old = bytes(self.data[off:off + len(new)])
        if expect is not None and old != expect:
            raise ValueError(f"{self.current}: at {off:#x} expected {expect.hex()} but found {old.hex()}")
        if old != new:
            self.data[off:off + len(new)] = new
            self.log.append((self.current, off, old, bytes(new), note))

    def w8(self, off, v, note="", expect=None):
        self.write(off, struct.pack("<B", v & 0xFF), note, None if expect is None else struct.pack("<B", expect))

    def w16(self, off, v, note="", expect=None):
        self.write(off, struct.pack("<H", v & 0xFFFF), note, None if expect is None else struct.pack("<H", expect & 0xFFFF))

    def w32(self, off, v, note="", expect=None):
        self.write(off, struct.pack("<I", v & 0xFFFFFFFF), note, None if expect is None else struct.pack("<I", expect))

    # -- table records --------------------------------------------------------------------
    def stat_off(self, table: str, rec_id: int, field_off: int = 0) -> int:
        base, stride, count = TABLES[table]
        if not 0 <= rec_id < count:
            raise IndexError(f"{table}[{rec_id}] out of range (0..{count - 1})")
        return base + rec_id * stride + NAMES_LEN + field_off


def bps_number(n: int) -> bytes:
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def make_bps(src: bytes, dst: bytes) -> bytes:
    """Minimal BPS: copy unchanged runs from the source, store changed runs literally."""
    out = bytearray(b"BPS1")
    out += bps_number(len(src)) + bps_number(len(dst)) + bps_number(0)
    i, n = 0, len(dst)
    while i < n:
        same = i < len(src) and src[i] == dst[i]
        j = i + 1
        while j < n and ((j < len(src) and src[j] == dst[j]) == same):
            j += 1
        length = j - i
        if same:
            out += bps_number(((length - 1) << 2) | 0)            # SourceRead
        else:
            out += bps_number(((length - 1) << 2) | 1) + dst[i:j]  # TargetRead
        i = j
    out += struct.pack("<II", zlib.crc32(src), zlib.crc32(dst))
    out += struct.pack("<I", zlib.crc32(bytes(out)))
    return bytes(out)


def fix_header_checksum(rom: Rom):
    chk = (-(sum(rom.data[0xA0:0xBD]) + 0x19)) & 0xFF
    rom.current = "header"
    rom.w8(0xBD, chk, "header checksum")


def main() -> None:
    import importlib
    import types

    import hack.patches as base_patches

    # Extra patch modules written by helpers.  Their own flags stay False; a patch from them is built by
    # default only when its name is listed in hack.patches.ENABLED_EXTRA (after the lead has tested it).
    all_patches = dict(base_patches.PATCHES)
    for mod_name in ("hack.qol", "hack.stackables", "hack.warehouse", "hack.bossbar", "hack.affixes",
                     "hack.newweapons", "hack.sets", "hack.equipment_rewards", "hack.spellbinding",
                     "hack.experience_display", "hack.adventure", "hack.forge_payment"):
        try:
            mod = importlib.import_module(mod_name)
        except ModuleNotFoundError as e:
            if e.name != mod_name:
                raise
            continue
        for name, (fn, _default) in mod.PATCHES.items():
            assert name not in all_patches, f"duplicate patch name {name}"
            all_patches[name] = (fn, name in base_patches.ENABLED_EXTRA)
    patches = types.SimpleNamespace(PATCHES=all_patches)

    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=DEFAULT_ROM)
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "ss2-hack.gba"))
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    ap.add_argument("--with", dest="extra", default="", help="also build these patches (on top of the defaults)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    if args.list:
        for name, (fn, default) in patches.PATCHES.items():
            print(f"{'on ' if default else 'off'} {name:24s} {(fn.__doc__ or '').strip().splitlines()[0]}")
        return

    with open(args.rom, "rb") as f:
        data = f.read()
    sha = hashlib.sha1(data).hexdigest()
    if sha != BASE_SHA1:
        raise SystemExit(f"wrong base ROM: SHA-1 {sha}, expected {BASE_SHA1}")

    only = {x for x in args.only.split(",") if x}
    skip = {x for x in args.skip.split(",") if x}
    extra = {x for x in args.extra.split(",") if x}
    unknown = (only | skip | extra) - set(patches.PATCHES)
    if unknown:
        raise SystemExit(f"unknown patch name(s): {', '.join(sorted(unknown))}")

    rom = Rom(data)
    applied = []
    for name, (fn, default) in patches.PATCHES.items():
        if (only and name not in only) or (not only and not default and name not in extra) or name in skip:
            continue
        rom.current = name
        fn(rom)
        applied.append(name)
    fix_header_checksum(rom)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "wb") as f:
        f.write(rom.data)
    bps_path = os.path.splitext(args.out)[0] + ".bps"
    with open(bps_path, "wb") as f:
        f.write(make_bps(data, bytes(rom.data)))

    print(f"applied: {', '.join(applied) or '(nothing)'}")
    if args.verbose or len(rom.log) <= 40:
        for name, off, old, new, note in rom.log:
            o = old.hex() if len(old) <= 8 else f"{len(old)} bytes"
            n = new.hex() if len(new) <= 8 else f"{len(new)} bytes"
            print(f"  {name:22s} {off:#09x}  {o} -> {n}  {note}")
    else:
        per = {}
        for name, *_ in rom.log:
            per[name] = per.get(name, 0) + 1
        for name, n in per.items():
            print(f"  {name:32s} {n} edits (use --verbose to list)")
    for line in rom.report:
        print(f"  note: {line}")
    changed = sum(len(new) for _, _, _, new, _ in rom.log)
    print(f"{len(rom.log)} edits, {changed} bytes changed")
    print(f"wrote {args.out}")
    print(f"wrote {bps_path} ({os.path.getsize(bps_path)} bytes)")


if __name__ == "__main__":
    main()
