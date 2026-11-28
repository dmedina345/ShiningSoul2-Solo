"""Shared warehouse: one item storage for all eight characters on the cartridge.

Analysis and test plan: docs/research/usa-warehouse.md.  Nothing here has been run in an emulator.

How the original saves (USA, read from the code):
  Flash 64 KB = 16 sectors of 4 KB.  Character slot s writes sector s (the 0xCB0-byte character record
  from [0x03003600], then ~bytesum at +0xCB0) and sector s + 8 (0x51C bytes from [0x03004360], ~bytesum
  at +0x51C), both from 4 KB heap buffers: the rest of each sector is whatever the heap held.
  The storage is inside the character record: 75 slots of 16 bytes at +0x2EC, shelf count (u16, 1-5,
  15 slots per shelf) at +0x76.  Gold kept in storage is ordinary type-10 items in those slots.

Design ("newest copy wins", copy-on-load, no new flash area):
  * Every save made by this hack also writes a 16-byte tag in the unused tail of sector s, at +0xCC0:
    magic "SSW1", generation (one more than the newest tag on the cartridge), a hash of the 0x4B0
    storage bytes, and a check word.  The unmodified game never reads past +0xCB0, so the tag is
    invisible to it and every record stays a normal record.
  * When a character is loaded (or created), the hack finds the slot with the highest valid tag
    (record checksum good, tag good, hash matches that slot's storage) and gives the character that
    storage: a tagged character takes it as is; an untagged one (a save from the original game)
    merges its own items into the free slots, and is then saved once at once with a tag, so its
    items are never merged twice.  If they do not fit, nothing changes: that character keeps its own
    storage and its saves stay untagged until it has room.
  * Each save still writes only its own slot, as in the original.

All patch flags stay False: the lead turns them on after testing in mGBA with a COPY of a save.
"""
import os
import struct
import sys

_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
if _TOOLS not in sys.path:          # hack.patches imports tools/ss2data (build.py puts tools/ on the path)
    sys.path.insert(0, _TOOLS)

from hack.patches import _assemble, ROM_BASE, GLOVE_TABLE, GLOVE_STRIDE, UNUSED_LANG_SLOTS

# ---------------------------------------------------------------------------------------------
# Save format constants (all read from the USA code; see the report).
# ---------------------------------------------------------------------------------------------
RECORD_LEN = 0xCB0            # bytes of the character record that are saved and checksummed
BLOCK2_LEN = 0x51C            # bytes of the second block (sector s + 8)
STASH_OFF, STASH_LEN = 0x2EC, 0x4B0     # 75 slots x 16 bytes
SHELVES_OFF = 0x76            # u16, 1-5
SLOT_OFF = 0x18               # u16, the slot (= sector) this record saves to
TAG_OFF = 0xCC0               # our 16-byte tag in the unused tail of sector s
MAGIC = 0x31575353            # "SSW1"
SECTOR = 0x1000

# Game functions (USA, Thumb addresses).
READ_FLASH_BYTES = 0x08001B04     # (sector, offset, dest, size) -> ReadFlash
SAVE_CURRENT = 0x0807A00C         # SaveCurrentCharacterSlot, returns 0 on success
NEW_CHAR_INIT = 0x0801A888        # InitializeNewCharacterStatsAndItems

# Hook sites (file offsets) and the original bytes they replace.
SAVE_HOOK = 0x7A032               # in SaveCurrentCharacterSlot: ldr r0,=0x03004360 ; ldr r1,[r0]
SAVE_HOOK_ORIG = bytes.fromhex("29480168")
LOADED_HOOK = 0x7A3F4             # in the slot-select loader, loaded path: movs r0,#0x74 ; muls r0,r6
LOADED_HOOK_ORIG = bytes.fromhex("74207043")
NEW_HOOK = 0x7A3EA                # same function, new-character path: bl InitializeNewCharacterStatsAndItems
NEW_HOOK_ORIG = bytes.fromhex("a0f74dfa")

# Free space: glove records 91-97, slots 2-5 only (record + 0x7C .. + 0x174, 248 bytes each).
def _rec(rid):
    return GLOVE_TABLE + rid * GLOVE_STRIDE + UNUSED_LANG_SLOTS

UTIL_CODE = _rec(91)      # veneers: +0 rf, +2 hash_bytes, +4 hash_flash
SLOT_CODE = _rec(92)      # veneers: +0 validate_slot, +2 scan_newest
SAVEH_CODE = _rec(93)     # hook_save
LOADH_CODE = _rec(94)     # veneers: +0 hook_loaded, +2 hook_new
MERGE_CODE = _rec(95)     # merge
UNMERGE_CODE = _rec(96)   # unmerge
# _rec(97) stays free (reserved for a world-map warehouse patch once its USA site is found).


def _a(off):
    return ROM_BASE + off


SYMBOLS = {
    "RF": _a(UTIL_CODE), "HASH_BYTES": _a(UTIL_CODE) + 2, "HASH_FLASH": _a(UTIL_CODE) + 4,
    "VALIDATE": _a(SLOT_CODE), "SCAN": _a(SLOT_CODE) + 2,
    "MERGE": _a(MERGE_CODE), "UNMERGE": _a(UNMERGE_CODE),
    "SAVE_CURRENT": SAVE_CURRENT, "READ_FLASH_BYTES": READ_FLASH_BYTES | 1, "NEW_CHAR_INIT": NEW_CHAR_INIT | 1,
    "STASH_OFF": STASH_OFF, "STASH_END": STASH_OFF + STASH_LEN, "STASH_LEN": STASH_LEN,
    "RECORD_LEN": RECORD_LEN, "BLOCK2_LEN": BLOCK2_LEN, "TAG_OFF": TAG_OFF, "MAGIC": MAGIC,
}

# ---------------------------------------------------------------------------------------------
# Thumb-1 code.  Calling convention as the game's: r0-r3 arguments / scratch, r4-r7 preserved.
# ---------------------------------------------------------------------------------------------
UTIL_ASM = """
    b    rf
    b    hash_bytes
    b    hash_flash

rf:                             @ ReadFlashBytes(r0 sector, r1 offset, r2 dest, r3 size), far call
    push {r4, lr}
    ldr  r4, =READ_FLASH_BYTES
    bl   rf_via
    pop  {r4, pc}
rf_via:
    bx   r4

sum_bytes:                      @ r0 ptr, r1 len, r2 acc -> r0 = acc + byte sum
    cmp  r1, #0
    beq  sb_done
sb_loop:
    ldrb r3, [r0]
    adds r2, r2, r3
    adds r0, #1
    subs r1, #1
    bne  sb_loop
sb_done:
    adds r0, r2, #0
    bx   lr

hash_bytes:                     @ r0 ptr, r1 len, r2 h -> r0 = h, with h = h * 33 + byte
    push {r4}
hb_loop:
    cmp  r1, #0
    beq  hb_done
    ldrb r3, [r0]
    lsls r4, r2, #5
    adds r2, r2, r4
    adds r2, r2, r3
    adds r0, #1
    subs r1, #1
    b    hb_loop
hb_done:
    adds r0, r2, #0
    pop  {r4}
    bx   lr

sum_flash:                      @ r0 sector, r1 length, r2 chunk (divides length, <= 16) -> r0 = byte sum
    push {r4, r5, r6, r7, lr}
    sub  sp, #20
    str  r2, [sp, #16]
    adds r4, r0, #0
    adds r7, r1, #0
    movs r5, #0
    movs r6, #0
sf_loop:
    cmp  r5, r7
    bhs  sf_done
    adds r0, r4, #0
    adds r1, r5, #0
    mov  r2, sp
    ldr  r3, [sp, #16]
    bl   rf
    ldr  r1, [sp, #16]
    adds r5, r5, r1
    mov  r0, sp
    adds r2, r6, #0
    bl   sum_bytes
    adds r6, r0, #0
    b    sf_loop
sf_done:
    adds r0, r6, #0
    add  sp, #20
    pop  {r4, r5, r6, r7, pc}

hash_flash:                     @ r0 sector -> r0 = hash of its 0x4B0 storage bytes
    push {r4, r5, r6, lr}
    sub  sp, #16
    adds r4, r0, #0
    ldr  r5, =STASH_OFF
    movs r6, #0
hf_loop:
    adds r0, r4, #0
    adds r1, r5, #0
    mov  r2, sp
    movs r3, #16
    bl   rf
    mov  r0, sp
    movs r1, #16
    adds r2, r6, #0
    bl   hash_bytes
    adds r6, r0, #0
    adds r5, #16
    ldr  r0, =STASH_END
    cmp  r5, r0
    blo  hf_loop
    adds r0, r6, #0
    add  sp, #16
    pop  {r4, r5, r6, pc}
    .ltorg
"""

SLOT_ASM = """
    b    validate_slot
    b    scan_newest

validate_slot:                  @ r0 slot 0-7, r1 = 1 to check sector s + 8 too
                                @ -> r0 = 0 invalid, 1 valid without our tag, 2 valid and tagged; r1 = generation
    push {r4, r5, r6, r7, lr}
    sub  sp, #16
    adds r4, r0, #0
    adds r7, r1, #0
    adds r0, r4, #0
    ldr  r1, =RECORD_LEN
    movs r2, #16
    bl   SUM_FLASH
    mvns r5, r0
    lsls r5, r5, #24
    lsrs r5, r5, #24
    adds r0, r4, #0
    ldr  r1, =RECORD_LEN
    mov  r2, sp
    movs r3, #1
    bl   RF
    mov  r0, sp
    ldrb r0, [r0]
    cmp  r0, r5
    bne  vs_bad
    cmp  r7, #0
    beq  vs_tag
    adds r0, r4, #0
    adds r0, #8
    ldr  r1, =BLOCK2_LEN
    movs r2, #4
    bl   SUM_FLASH
    mvns r5, r0
    lsls r5, r5, #24
    lsrs r5, r5, #24
    adds r0, r4, #0
    adds r0, #8
    ldr  r1, =BLOCK2_LEN
    mov  r2, sp
    movs r3, #1
    bl   RF
    mov  r0, sp
    ldrb r0, [r0]
    cmp  r0, r5
    bne  vs_bad
vs_tag:
    adds r0, r4, #0
    ldr  r1, =TAG_OFF
    mov  r2, sp
    movs r3, #16
    bl   RF
    ldr  r0, [sp]
    ldr  r1, =MAGIC
    cmp  r0, r1
    bne  vs_plain
    ldr  r1, [sp, #4]
    eors r0, r1
    ldr  r1, [sp, #8]
    eors r0, r1
    mvns r0, r0
    ldr  r1, [sp, #12]
    cmp  r0, r1
    bne  vs_plain
    adds r0, r4, #0
    bl   HASH_FLASH
    ldr  r1, [sp, #8]
    cmp  r0, r1
    bne  vs_plain
    movs r0, #2
    ldr  r1, [sp, #4]
    b    vs_out
vs_plain:
    movs r0, #1
    movs r1, #0
    b    vs_out
vs_bad:
    movs r0, #0
    movs r1, #0
vs_out:
    add  sp, #16
    pop  {r4, r5, r6, r7, pc}

scan_newest:                    @ -> r0 = slot with the highest valid tag (-1 if none), r1 = its generation (0 if none)
    push {r4, r5, r6, lr}
    movs r4, #0
    movs r5, #0
    movs r6, #1
    rsbs r6, r6, #0
sn_loop:
    adds r0, r4, #0
    movs r1, #0
    bl   validate_slot
    cmp  r0, #2
    bne  sn_next
    cmp  r6, #0
    blt  sn_take
    cmp  r1, r5
    bls  sn_next
sn_take:
    adds r5, r1, #0
    adds r6, r4, #0
sn_next:
    adds r4, #1
    cmp  r4, #8
    blo  sn_loop
    adds r0, r6, #0
    adds r1, r5, #0
    pop  {r4, r5, r6, pc}
    .ltorg
"""

# Inside SaveCurrentCharacterSlot, after the record was copied into the 4 KB buffer r5 and before the
# checksums are computed (r4 = 0xCB0, r5 = record buffer, r6 = second buffer: all must survive).
SAVEH_ASM = """
hook_save:
    push {r4, r5, r6, r7, lr}
    ldr  r0, [sp, #36]          @ the save function's own return address (its frame sits above ours)
    ldr  r1, =MIGRATE_RET
    cmp  r0, r1
    beq  hs_tag                 @ the one-time save right after a merge: always tag
    ldrh r0, [r5, #0x18]        @ this character's slot
    movs r1, #1
    bl   VALIDATE               @ its slot as it is on the cartridge now, both sectors
    cmp  r0, #1
    bne  hs_tag                 @ 2 = it already shares; 0 = new character (it took the shared storage)
    bl   SCAN
    cmp  r0, #0
    bge  hs_untag               @ an old save that could not join: leave the shared storage alone
    b    hs_gen                 @ nobody shares yet: this character's storage becomes the shared one
hs_tag:
    bl   SCAN
hs_gen:
    adds r7, r1, #1             @ generation = newest + 1
    ldr  r0, =STASH_OFF
    adds r0, r5, r0
    ldr  r1, =STASH_LEN
    movs r2, #0
    bl   HASH_BYTES
    adds r6, r0, #0
    ldr  r4, =TAG_OFF
    adds r4, r5, r4
    ldr  r0, =MAGIC
    str  r0, [r4]
    str  r7, [r4, #4]
    str  r6, [r4, #8]
    eors r0, r7
    eors r0, r6
    mvns r0, r0
    str  r0, [r4, #12]
    b    hs_out
hs_untag:
    ldr  r4, =TAG_OFF
    adds r4, r5, r4
    movs r0, #0
    str  r0, [r4]
    str  r0, [r4, #4]
    str  r0, [r4, #8]
    str  r0, [r4, #12]
hs_out:
    pop  {r4, r5, r6, r7}
    pop  {r3}
    ldr  r0, =0x03004360        @ the two instructions the hook replaced
    ldr  r1, [r0]
    bx   r3
    .ltorg
"""

LOADH_ASM = """
    b    hook_loaded
    b    hook_new

hook_loaded:                    @ slot-select loader, a saved character was loaded; r6 = slot
    push {r4, r5, r6, r7, lr}
    movs r0, #0
    bl   adopt
    pop  {r4, r5, r6, r7}
    movs r0, #0x74              @ the two instructions the hook replaced
    muls r0, r6, r0
    pop  {pc}

hook_new:                       @ same loader, empty slot: a new character is being created
    push {r4, lr}
    ldr  r4, =NEW_CHAR_INIT
    bl   hn_via                 @ the call the hook replaced
    movs r0, #1
    bl   adopt
    pop  {r4, pc}
hn_via:
    bx   r4

adopt:                          @ r0 = 1 new character, 0 loaded from the cartridge
    push {r4, r5, r6, r7, lr}
    sub  sp, #24                @ [0..11] slots filled by merge, [12] old shelves, [16] new shelves, [20] scratch
    adds r6, r0, #0
    ldr  r5, =0x03003600
    ldr  r5, [r5]               @ character record
    bl   SCAN
    adds r4, r0, #0
    blt  ad_done                @ nobody shares yet
    cmp  r6, #0
    bne  ad_merge               @ new character: its storage is empty, merge = take the shared one
    ldrh r0, [r5, #0x18]
    movs r1, #0
    bl   VALIDATE
    cmp  r0, #2
    bne  ad_merge               @ an old save: merge its own items in
    ldrh r0, [r5, #0x18]
    cmp  r0, r4
    beq  ad_done                @ this character made the newest copy itself
    adds r0, r4, #0             @ replace the storage with the newest copy, straight from the cartridge
    ldr  r1, =STASH_OFF
    adds r2, r5, r1
    ldr  r3, =STASH_LEN
    bl   RF
    adds r0, r4, #0
    movs r1, #0x76
    add  r2, sp, #20
    movs r3, #2
    bl   RF
    add  r0, sp, #20
    ldrh r0, [r0]
    adds r1, r5, #0
    adds r1, #0x76
    ldrh r2, [r1]
    cmp  r0, r2
    bhs  ad_s1
    adds r0, r2, #0
ad_s1:
    cmp  r0, #5
    bls  ad_s2
    movs r0, #5
ad_s2:
    strh r0, [r1]               @ shelves = the larger of the two
    b    ad_done
ad_merge:
    adds r0, r4, #0
    adds r1, r5, #0
    mov  r2, sp
    bl   MERGE
    cmp  r0, #0
    beq  ad_done                @ does not fit: keep this character's own storage, unshared
    cmp  r6, #0
    bne  ad_done                @ new character: its first save is tagged by the save hook
    bl   SAVE_CURRENT           @ one save now, tagged, so these items are never merged twice
    cmp  r0, #0
    beq  ad_done
    ldrh r0, [r5, #0x18]        @ the save failed: if the old slot is still there untagged, undo the merge
    movs r1, #1
    bl   VALIDATE
    cmp  r0, #1
    bne  ad_done
    adds r0, r5, #0
    mov  r1, sp
    bl   UNMERGE
ad_done:
    add  sp, #24
    pop  {r4, r5, r6, r7, pc}
    .ltorg
"""

MERGE_ASM = """
merge:                          @ r0 = slot of the newest copy, r1 = record, r2 = adopt's frame -> r0 = 1 merged, 0 no room
    push {r4, r5, r6, r7, lr}
    sub  sp, #24                @ [0..15] one item read from the cartridge, [16] capacity, [20] next free slot
    adds r4, r0, #0
    adds r5, r1, #0
    adds r7, r2, #0
    movs r0, #0
    str  r0, [r7]
    str  r0, [r7, #4]
    str  r0, [r7, #8]
    str  r0, [sp, #20]
    adds r6, r5, #0
    adds r6, #0x76
    ldrh r6, [r6]
    str  r6, [r7, #12]          @ own shelves
    adds r0, r4, #0
    movs r1, #0x76
    mov  r2, sp
    movs r3, #2
    bl   RF
    mov  r0, sp
    ldrh r0, [r0]               @ shared shelves
    cmp  r0, r6
    bhs  mg_a
    adds r0, r6, #0
mg_a:
    cmp  r0, #5
    bls  mg_b
    movs r0, #5
mg_b:
    str  r0, [r7, #16]
    lsls r1, r0, #4
    subs r1, r1, r0
    str  r1, [sp, #16]          @ capacity = 15 x shelves
    movs r6, #0                 @ item index in the shared copy
mg_item:
    adds r0, r4, #0
    lsls r1, r6, #4
    ldr  r2, =STASH_OFF
    adds r1, r1, r2
    mov  r2, sp
    movs r3, #16
    bl   RF
    mov  r0, sp
    ldrh r0, [r0]
    cmp  r0, #0
    beq  mg_next                @ empty in the shared copy
    ldr  r1, [sp, #20]
mg_find:
    ldr  r2, [sp, #16]
    cmp  r1, r2
    bhs  mg_full
    lsls r2, r1, #4
    adds r2, r2, r5
    ldr  r3, =STASH_OFF
    adds r2, r2, r3
    ldrh r0, [r2]
    cmp  r0, #0
    beq  mg_put
    adds r1, #1
    b    mg_find
mg_put:
    adds r0, r1, #1
    str  r0, [sp, #20]
    lsrs r0, r1, #5
    lsls r0, r0, #2
    adds r0, r7, r0
    movs r3, #31
    ands r3, r1
    movs r1, #1
    lsls r1, r3
    ldr  r3, [r0]
    orrs r3, r1
    str  r3, [r0]               @ remember the slot, to undo
    ldr  r0, [sp]
    str  r0, [r2]
    ldr  r0, [sp, #4]
    str  r0, [r2, #4]
    ldr  r0, [sp, #8]
    str  r0, [r2, #8]
    ldr  r0, [sp, #12]
    str  r0, [r2, #12]
mg_next:
    adds r6, #1
    cmp  r6, #75
    blo  mg_item
    ldr  r0, [r7, #16]
    adds r1, r5, #0
    adds r1, #0x76
    strh r0, [r1]
    movs r0, #1
    b    mg_out
mg_full:
    adds r0, r5, #0
    adds r1, r7, #0
    bl   UNMERGE
    movs r0, #0
mg_out:
    add  sp, #24
    pop  {r4, r5, r6, r7, pc}
    .ltorg
"""

UNMERGE_ASM = """
unmerge:                        @ r0 = record, r1 = adopt's frame: clear the slots merge filled, restore shelves
    push {r4, lr}
    movs r2, #0
um_loop:
    lsrs r3, r2, #5
    lsls r3, r3, #2
    ldr  r3, [r1, r3]
    movs r4, #31
    ands r4, r2
    lsrs r3, r4
    movs r4, #1
    tst  r3, r4
    beq  um_next
    lsls r3, r2, #4
    adds r3, r3, r0
    ldr  r4, =STASH_OFF
    adds r3, r3, r4
    movs r4, #0
    str  r4, [r3]
    str  r4, [r3, #4]
    str  r4, [r3, #8]
    str  r4, [r3, #12]
um_next:
    adds r2, #1
    cmp  r2, #75
    blo  um_loop
    ldr  r2, [r1, #12]
    adds r0, #0x76
    strh r2, [r0]
    pop  {r4, pc}
    .ltorg
"""


def _sub(asm, symbols):
    for name in sorted(symbols, key=len, reverse=True):      # longest first: SUM_FLASH before RF etc.
        value = symbols[name]
        asm = asm.replace(name, f"{value:#x}" if isinstance(value, int) else str(value))
    return asm


def _find_bl(code, base, target):
    """Offset of the first `bl target` in code assembled at base."""
    for k in range(0, len(code) - 3, 2):
        if code[k:k + 4] == _assemble(f"bl {target:#x}", base + k):
            return k
    raise ValueError("bl not found")


def _label_offset(asm, label, base):
    """Byte offset of a label: assemble the code with an extra `bl` to the label in front and read its target."""
    probe = _assemble(f"bl {label}\n" + asm, base)
    hi, lo = struct.unpack_from("<HH", probe, 0)
    imm = ((hi & 0x7FF) << 12) | ((lo & 0x7FF) << 1)
    if imm & 0x400000:
        imm -= 0x800000
    return base + 4 + imm - 4 - base       # minus the 4 probe bytes


def build_code():
    """Assemble every piece.  Returns {offset: (bytes, note)} and the extra symbols."""
    sym = dict(SYMBOLS)
    sym["SUM_FLASH"] = _a(UTIL_CODE) + _label_offset(_sub(UTIL_ASM, sym), "sum_flash", _a(UTIL_CODE))
    pieces = {}
    pieces[UTIL_CODE] = (_assemble(_sub(UTIL_ASM, sym), _a(UTIL_CODE)), "warehouse: flash read and hash helpers")
    pieces[SLOT_CODE] = (_assemble(_sub(SLOT_ASM, sym), _a(SLOT_CODE)), "warehouse: validate slot, find newest copy")
    load = _assemble(_sub(LOADH_ASM, sym), _a(LOADH_CODE))
    sym["MIGRATE_RET"] = (_a(LOADH_CODE) + _find_bl(load, _a(LOADH_CODE), SAVE_CURRENT) + 4) | 1
    pieces[LOADH_CODE] = (load, "warehouse: load hooks and adopt")
    pieces[SAVEH_CODE] = (_assemble(_sub(SAVEH_ASM, sym), _a(SAVEH_CODE)), "warehouse: save hook (tag)")
    pieces[MERGE_CODE] = (_assemble(_sub(MERGE_ASM, sym), _a(MERGE_CODE)), "warehouse: merge an old storage in")
    pieces[UNMERGE_CODE] = (_assemble(_sub(UNMERGE_ASM, sym), _a(UNMERGE_CODE)), "warehouse: undo a merge")
    for off, (code, note) in pieces.items():
        assert len(code) <= 248 and off % 4 == 0, (note, len(code))
    return pieces, sym


def shared_warehouse(rom):
    """All eight characters share one storage: the newest tagged copy on the cartridge wins (see the report)."""
    pieces, sym = build_code()
    for off, (code, note) in pieces.items():
        rom.write(off, code, f"{note} ({len(code)} bytes)", expect=bytes(len(code)))
    rom.write(SAVE_HOOK, _assemble(f"bl {_a(SAVEH_CODE):#x}", _a(SAVE_HOOK)),
              "SaveCurrentCharacterSlot: write the shared-storage tag", expect=SAVE_HOOK_ORIG)
    rom.write(LOADED_HOOK, _assemble(f"bl {_a(LOADH_CODE):#x}", _a(LOADED_HOOK)),
              "slot loader, saved character: take the shared storage", expect=LOADED_HOOK_ORIG)
    rom.write(NEW_HOOK, _assemble(f"bl {_a(LOADH_CODE) + 2:#x}", _a(NEW_HOOK)),
              "slot loader, new character: take the shared storage", expect=NEW_HOOK_ORIG)


PATCHES = {
    "shared_warehouse": (shared_warehouse, False),
}


# ---------------------------------------------------------------------------------------------
# Save-file inspector and a Python model of the in-game rules (for the test plan; reads a COPY of
# a 64 KB mGBA .sav).   python -m hack.warehouse show <file.sav>
# ---------------------------------------------------------------------------------------------
def _sum8_ok(block, length):
    return block[length] == (~sum(block[:length])) & 0xFF


def _hash(data):
    h = 0
    for b in data:
        h = (h * 33 + b) & 0xFFFFFFFF
    return h


def slot_info(sav, s, full=True):
    rec = sav[s * SECTOR:(s + 1) * SECTOR]
    b2 = sav[(s + 8) * SECTOR:(s + 9) * SECTOR]
    ok1 = _sum8_ok(rec, RECORD_LEN)
    ok2 = _sum8_ok(b2, BLOCK2_LEN)
    magic, gen, h, check = struct.unpack_from("<4I", rec, TAG_OFF)
    stash = rec[STASH_OFF:STASH_OFF + STASH_LEN]
    tagged = (magic == MAGIC and check == (~(magic ^ gen ^ h)) & 0xFFFFFFFF and h == _hash(stash))
    valid = ok1 and (ok2 or not full)
    status = 0 if not valid else (2 if tagged else 1)
    items = [struct.unpack_from("<HH", stash, 16 * i) for i in range(75)]
    return {
        "slot": s, "record_ok": ok1, "block2_ok": ok2, "status": status, "gen": gen if status == 2 else 0,
        "class": struct.unpack_from("<H", rec, 0x14)[0], "slot_field": struct.unpack_from("<H", rec, SLOT_OFF)[0],
        "level": struct.unpack_from("<I", rec, 0x2C)[0] + 1, "shelves": struct.unpack_from("<H", rec, SHELVES_OFF)[0],
        "items": [(i, t, n) for i, (t, n) in enumerate(items) if t],
        "stash_hash": _hash(stash),
    }


def newest(sav):
    best, gen = -1, 0
    for s in range(8):
        info = slot_info(sav, s, full=False)
        if info["status"] == 2 and (best < 0 or info["gen"] > gen):
            best, gen = s, info["gen"]
    return best, gen


def show(path):
    sav = open(path, "rb").read()
    assert len(sav) == 0x10000, f"expected a 64 KB flash save, got {len(sav)} bytes"
    best, gen = newest(sav)
    print(f"newest shared copy: slot {best} (generation {gen})" if best >= 0 else "no shared copy yet (original saves)")
    for s in range(8):
        i = slot_info(sav, s)
        state = {0: "EMPTY/INVALID", 1: "valid, untagged", 2: f"valid, tagged gen {i['gen']}"}[i["status"]]
        print(f"slot {s}: {state:22s} record {'ok' if i['record_ok'] else 'BAD'} block2 {'ok' if i['block2_ok'] else 'BAD'}"
              f"  class {i['class']} lvl {i['level']} shelves {i['shelves']} storage items {len(i['items'])}"
              f"  hash {i['stash_hash']:08x}")
        if i["status"]:
            print("        " + " ".join(f"[{k}]{t}:{n}" for k, t, n in i["items"]))


def fill(src, dst, slot, count):
    """Test fixture: write a COPY of a save where slot's storage holds `count` Herbs (type 1, id 0) and 5 shelves,
    with a correct checksum and no tag (= looks like an original-game save).  Never run it on the only copy."""
    assert os_path_differs(src, dst), "write the fixture to a different file"
    sav = bytearray(open(src, "rb").read())
    base = slot * SECTOR
    for k in range(75):
        item = struct.pack("<HHI8x", 1, 0, 1) if k < count else bytes(16)
        sav[base + STASH_OFF + 16 * k:base + STASH_OFF + 16 * k + 16] = item
    struct.pack_into("<H", sav, base + SHELVES_OFF, 5)
    sav[base + TAG_OFF:base + TAG_OFF + 16] = bytes(16)
    sav[base + RECORD_LEN] = (~sum(sav[base:base + RECORD_LEN])) & 0xFF
    open(dst, "wb").write(bytes(sav))
    print(f"wrote {dst}: slot {slot} storage = {count} Herbs, 5 shelves, untagged")


def os_path_differs(a, b):
    return os.path.abspath(a).lower() != os.path.abspath(b).lower()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "show":
        show(sys.argv[2])
    elif len(sys.argv) == 6 and sys.argv[1] == "fill":
        fill(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    else:
        print("usage: python -m hack.warehouse show <file.sav>\n"
              "       python -m hack.warehouse fill <in.sav> <out.sav> <slot> <count>   (test fixture, writes a copy)")
