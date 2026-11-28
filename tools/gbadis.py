"""Disassemble a range of the ROM (Thumb by default), annotating literal-pool loads and BL targets.

Usage: python tools/gbadis.py <rom> <offset> <length> [--arm]
Offsets are file offsets (bus address = 0x08000000 + offset).
"""
import struct
import sys

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, Cs

BASE = 0x08000000


def disasm(rom: bytes, off: int, length: int, arm: bool = False):
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM if arm else CS_MODE_THUMB)
    md.skipdata = True
    lines = []
    for ins in md.disasm(rom[off:off + length], BASE + off):
        note = ""
        if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
            try:
                imm = int(ins.op_str.split("#")[1].rstrip("]"), 0)
                pc = (ins.address + (8 if arm else 4)) & ~3
                lit = pc + imm - BASE
                val = struct.unpack_from("<I", rom, lit)[0]
                note = f"  ; ={val:#010x}"
            except (IndexError, ValueError, struct.error):
                pass
        lines.append(f"{ins.address:08x}: {ins.bytes.hex():<8s} {ins.mnemonic:<7s} {ins.op_str}{note}")
    return lines


def main() -> None:
    with open(sys.argv[1], "rb") as f:
        rom = f.read()
    off = int(sys.argv[2], 0)
    if off >= BASE:
        off -= BASE
    length = int(sys.argv[3], 0)
    for line in disasm(rom, off & ~1, length, "--arm" in sys.argv):
        print(line)


if __name__ == "__main__":
    main()
