"""Boss HP bar for the USA ROM: one bar at the bottom centre of the screen while a boss is alive.

Analysis, every site and the test results: docs/research/usa-bossbar.md.  The flag in PATCHES stays False:
the lead turns it on after testing.

What it draws: the word BOSS (light 4x5 letters on a black band, like the HUD's HP / SP / SOUL labels,
x 67..87) then, 2 px to its right, a bar 80 px wide and 7 px tall (1 px black outline, 5 px inside), light fill
(palette colour 0x6FFF, near white) on a mid-grey track (0x41EE), inside at x 91..170; both on rows
BAR_Y..BAR_Y+6, together 105 px centred on the screen.  The fill is the boss's current HP / max HP, rounded
up so a living boss always shows at least 1 px.  No number, no boss name.

Which enemy: an actor of the enemy pool (pointer 0x03005844, 0x454 bytes each, 5 actors, in-use mask
0x0300584C) whose kind byte +0x39A is 3 (the bosses' value; it is the monster record's stat byte +0x22, so it
is set for exactly the 31 boss records), hostile byte +0x1DC non-zero, state +0xC not 11 (dying), current HP
+0x5C > 0.  With several, the one with the largest max HP (+0x1D6).  Hidden while any of these scene flags
(0x03003598) is set: bit 2 full-screen menu, 3 town, 5 world-map selection, 8 world suspend (save / reset),
10 ring menu open (its label box sits over the bar), 11 event lock (NPC dialogue and scripted scenes),
17 player-HUD hold.

How: sprites through the game's own immediate sprite emitter EmitSpriteObjectsWithTiles (USA 0x08007894, the
routine the HUD's sprite digits use), one 8x8 object per call: it takes the next free OAM entries and the next
free object tiles of this frame and queues the tile copy for VBlank, so nothing in VRAM or OAM is reserved.
Colours come from object palette 12, the HUD glyph palette, which holds the same 16 colours in the forest, the
town and the menus.  15 objects per frame (10 cells + 2 end caps + 3 label tiles).

Hook: the end of RenderQueuedSpriteDrawRequests (USA 0x08008BB8, called once per frame by
ProcessSchedulerFrame at 0x08001208): `pop {r4} ; pop {r0}` at 0x08008BCE becomes `bl bossbar`; the routine
draws, then does those two pops itself and returns to the scheduler.  (0x08001208 itself is out of `bl` range
of the free records; 0x08008BCE is in range of records 53 to 57.)

Free space: the empty European-language name slots (+0x7C .. +0x174, 248 bytes) of helmet records 53 to 56
(0x403110 + id * 0x194): 53 routine, 54 and 55 tiles + sprite record, 56 draw helper, 57 label tiles + label
routine. The optional experience_display patch uses records 58 and 59.
Each record is checked all-zero before use.
"""
from hack.patches import _assemble, _bl, ROM_BASE

HELMET_TABLE, HELMET_STRIDE, HELMET_SLOTS = 0x403110, 0x194, 0x7C
REC_CODE, REC_TILES_A, REC_TILES_B, REC_DRAW, REC_LABEL = 53, 54, 55, 56, 57

HOOK_SITE = 0x8BCE                     # RenderQueuedSpriteDrawRequests: pop {r4} ; pop {r0} ; (bx r0 at 0x8BD2)
HOOK_EXPECT = bytes.fromhex("10bc01bc")
EMIT = 0x08007895                      # EmitSpriteObjectsWithTiles(x, y, anim, frame, [prio, palmap, record, tiles])
UDIV = 0x080B8FDD                      # the game's unsigned divide r0 / r1 -> r0
SCENE_FLAGS = 0x03003598
HIDE_MASK = (1 << 2) | (1 << 3) | (1 << 5) | (1 << 8) | (1 << 10) | (1 << 11) | (1 << 17)
POOL = 0x03005844                      # enemy pool pointer; in-use mask at POOL + 8
BOSS_KIND = 3

BAR_X, BAR_Y, CELLS = 91, 146, 10      # inside of the bar: 10 cells of 8 px = 80 px at x 91..170
LABEL_X = 67                           # BOSS label x 67..87, 2 px gap, bar outline 90..171: 105 px centred on 240
PAL_BANK = 12                          # object palette 12 (HUD glyphs): 1 = 0x6FFF, 3 = 0x41EE, 15 = 0x0000
FILL, TRACK, EDGE = 1, 3, 15


def _rec(n):
    assert 53 <= n <= 59, "only helmet records 53-59 are reserved for this module"
    return HELMET_TABLE + n * HELMET_STRIDE + HELMET_SLOTS


def _free_record(rom, n, note):
    base = HELMET_TABLE + n * HELMET_STRIDE
    assert not any(rom.orig[base:base + HELMET_STRIDE]), f"{note}: helmet record {n} is not empty"
    assert not any(rom.data[base:base + HELMET_STRIDE]), f"{note}: helmet record {n} already written by another patch"
    return _rec(n)


def _tile(rows):
    """8 rows of 8 palette indices -> 32 bytes of 4bpp tile data (low nibble = left pixel)."""
    out = bytearray()
    for r in rows:
        for x in range(0, 8, 2):
            out.append(r[x] | (r[x + 1] << 4))
    return bytes(out)


def _cell(k):
    """A middle cell with k of its 8 columns filled: outline rows 0 and 6, inside rows 1..5, row 7 empty."""
    rows = [[EDGE] * 8]
    rows += [[FILL if x < k else TRACK for x in range(8)] for _ in range(5)]
    rows += [[EDGE] * 8, [0] * 8]
    return _tile(rows)


def _cap(col):
    """An end cap: only one column has outline, rows 1..5 (the corners stay open, so the ends look rounded)."""
    rows = [[0] * 8] + [[EDGE if x == col else 0 for x in range(8)] for _ in range(5)] + [[0] * 8] * 2
    return _tile(rows)


LABEL_GLYPHS = {                       # 4 x 5 capitals, the size of the HUD's HP / SP / SOUL letters
    "B": ["###.", "#..#", "###.", "#..#", "###."],
    "O": [".##.", "#..#", "#..#", "#..#", ".##."],
    "S": [".###", "#...", ".##.", "...#", "###."],
}
LABEL_TEXT = "BOSS"


def _label_tiles():
    """BOSS as three 8x8 tiles, in the HUD labels' style: light letters on a black band (rows 0..6, the bar's
    own height), letters on rows 1..5, 1 px of band around and between them, corners left open.  21 px wide."""
    width = 1 + 5 * len(LABEL_TEXT)
    canvas = [[0] * 24 for _ in range(8)]
    for y in range(7):
        for x in range(width):
            if (y in (0, 6)) and x in (0, width - 1):
                continue                                  # open corners, like the bar's ends
            canvas[y][x] = EDGE
    for i, ch in enumerate(LABEL_TEXT):
        for y, row in enumerate(LABEL_GLYPHS[ch]):
            for x, c in enumerate(row):
                if c == "#":
                    canvas[1 + y][1 + 5 * i + x] = FILL
    return b"".join(_tile([r[8 * t:8 * t + 8] for r in canvas]) for t in range(3)), width


def _record(attr0=0, attr1=0):
    """A one-animation, one-frame, one-object sprite record in the format the emitter reads.
    +0  u16 0, u16 animCount-1 = 0, u32 frames offset (28), u32 anims offset (12)
    +12 anim: u16 0, u16 0, u16 frameCount 1, u16 0, u32 offset of its frame list from the anim (12)
    +24 frame list: u16 frame index 0, u16 duration 0
    +28 frame: u16 0, u16 object count 1, u32 0, u32 offset of its objects from the frame (12)
    +40 object: attr0 shape and attr1 size at (0, 0), attr2 tile 0 / palette slot 0, u16 0
    +48 palette map: slot 0 -> PAL_BANK"""
    import struct
    rec = struct.pack("<HHII", 0, 0, 28, 12)
    rec += struct.pack("<HHHHI", 0, 0, 1, 0, 12)
    rec += struct.pack("<HH", 0, 0)
    rec += struct.pack("<HHII", 0, 1, 0, 12)
    rec += struct.pack("<HHHH", attr0, attr1, 0, 0)
    assert len(rec) == 48
    return rec + bytes([PAL_BANK, 0, 0, 0])


BOSSBAR_ASM = """
bossbar:                        @ bl from 0x08008BCE; stack holds RenderQueued's saved r4 and return address
    push {r4, r5, r6, r7, lr}
    ldr  r0, =SCENE_FLAGS
    ldr  r0, [r0]
    ldr  r1, =HIDE_MASK
    tst  r0, r1
    bne  bb_done
    ldr  r0, =POOL
    ldr  r4, [r0]               @ actor 0
    cmp  r4, #0
    beq  bb_done
    ldr  r5, [r0, #8]           @ in-use mask
    movs r6, #0                 @ chosen actor
    movs r7, #0                 @ its max HP
    movs r3, #5
bb_scan:
    lsrs r5, r5, #1
    bcc  bb_next
    ldr  r1, =0x39A
    ldrb r0, [r4, r1]
    cmp  r0, #BOSS_KIND
    bne  bb_next
    ldr  r1, =0x1DC
    ldrb r0, [r4, r1]
    cmp  r0, #0
    beq  bb_next
    ldrh r0, [r4, #0xC]
    cmp  r0, #11                @ dying
    beq  bb_next
    movs r1, #0x5C
    ldrsh r0, [r4, r1]          @ current HP
    cmp  r0, #0
    ble  bb_next
    ldr  r1, =0x1D6
    ldrsh r0, [r4, r1]          @ max HP
    cmp  r0, r7
    ble  bb_next
    adds r7, r0, #0
    adds r6, r4, #0
bb_next:
    ldr  r1, =0x454
    adds r4, r4, r1
    subs r3, #1
    bne  bb_scan
    cmp  r6, #0
    beq  bb_done

    movs r1, #0x5C
    ldrsh r0, [r6, r1]
    movs r1, #80
    muls r0, r1                 @ HP x 80
    adds r0, r0, r7
    subs r0, #1                 @ rounded up
    adds r1, r7, #0
    ldr  r3, =UDIV
    bl   bb_call3
    cmp  r0, #80
    bls  bb_fill_ok
    movs r0, #80                @ more HP than max: full
bb_fill_ok:
    adds r4, r0, #0             @ r4 = filled pixels, 1..80
    movs r5, #0                 @ cell index
bb_cells:
    lsls r0, r5, #3
    subs r1, r4, r0             @ pixels in this cell
    bpl  bb_pos
    movs r1, #0
bb_pos:
    cmp  r1, #8
    ble  bb_k
    movs r1, #8
bb_k:
    lsls r1, r1, #2
    ldr  r2, =TILE_TABLE
    ldr  r1, [r2, r1]
    adds r0, #BAR_X
    bl   DRAW_ADDR
    adds r5, #1
    cmp  r5, #CELLS
    bne  bb_cells
    ldr  r2, =TILE_TABLE
    ldr  r1, [r2, #36]          @ left cap: its outline column 7 lands at BAR_X - 1
    movs r0, #BAR_X - 8
    bl   DRAW_ADDR
    ldr  r2, =TILE_TABLE
    ldr  r1, [r2, #40]          @ right cap: column 0 at BAR_X + 80
    movs r0, #BAR_X + 80
    bl   DRAW_ADDR
    bl   LABEL_ADDR             @ the word BOSS left of the bar, same conditions
bb_done:
    pop  {r4, r5, r6, r7}
    pop  {r3}                   @ our return address into RenderQueued (discarded)
    pop  {r4}                   @ the two instructions we replaced, then RenderQueued's own `bx r0`
    pop  {r0}
    bx   r0
bb_call3:
    bx   r3
    .ltorg
"""

DRAW_ASM = """
bb_draw_far:                    @ r0 = screen x, r1 = tile data; one 8x8 object at (x, BAR_Y). Keeps r4-r6.
    push {r7, lr}
    sub  sp, #16
    movs r2, #0
    str  r2, [sp]               @ priority 0 (in front of the backgrounds)
    ldr  r2, =PALMAP
    str  r2, [sp, #4]
    ldr  r2, =RECORD
    str  r2, [sp, #8]
    str  r1, [sp, #12]          @ tile data
    movs r1, #BAR_Y
    movs r2, #0                 @ animation 0
    movs r3, #0                 @ frame 0
    ldr  r7, =EMIT
    bl   bb_call7
    add  sp, #16
    pop  {r7}
    pop  {r3}
    bx   r3
bb_call7:
    bx   r7
    .ltorg
"""

LABEL_ASM = """
bb_label:                       @ three 8x8 objects: the BOSS label at x LABEL_X, LABEL_X + 8, LABEL_X + 16
    push {r4, r5, lr}
    ldr  r4, =LABEL_TILES
    movs r5, #LABEL_X
bl_loop:
    adds r0, r5, #0
    adds r1, r4, #0
    bl   DRAW_ADDR
    adds r4, #32
    adds r5, #8
    cmp  r5, #LABEL_X + 24
    bne  bl_loop
    pop  {r4, r5}
    pop  {r3}
    bx   r3
    .ltorg
"""


def _check_thumb1(code, base, note):
    """Every instruction must be 16-bit Thumb, except bl pairs (0xF000 prefix + 0xF800 suffix)."""
    import struct
    i = 0
    n = len(code) // 2
    while i < n:
        h = struct.unpack_from("<H", code, i * 2)[0]
        if (h & 0xF800) == 0xF000:
            nxt = struct.unpack_from("<H", code, i * 2 + 2)[0]
            assert (nxt & 0xF800) == 0xF800, f"{note}: 32-bit non-bl at {base + 2 * i:#x}"
            i += 2
            continue
        assert (h & 0xF800) not in (0xE800, 0xF800), f"{note}: Thumb-2 halfword {h:#06x} at {base + 2 * i:#x}"
        i += 1


def boss_hp_bar(rom):
    """While a boss is alive, one plain HP bar (light fill, dark outline) sits at the bottom centre of the screen."""
    code_off = _free_record(rom, REC_CODE, "boss_hp_bar")
    tiles_a = _free_record(rom, REC_TILES_A, "boss_hp_bar")
    tiles_b = _free_record(rom, REC_TILES_B, "boss_hp_bar")
    draw_off = _free_record(rom, REC_DRAW, "boss_hp_bar")
    label_off = _free_record(rom, REC_LABEL, "boss_hp_bar")

    cells = [_cell(k) for k in range(9)]
    caps = [_cap(7), _cap(0)]
    blob_a = b"".join(cells[:7])                            # k = 0..6
    blob_b = cells[7] + cells[8] + caps[0] + caps[1]         # k = 7, 8, left cap, right cap
    ptrs = [ROM_BASE + tiles_a + 32 * k for k in range(7)] + [ROM_BASE + tiles_b + 32 * k for k in range(4)]
    record_off = tiles_b + len(blob_b)
    record = _record()
    table_off = record_off + len(record)
    import struct
    table = b"".join(struct.pack("<I", p) for p in ptrs)
    data_b = blob_b + record + table
    assert len(blob_a) <= 248 and len(data_b) <= 248, (len(blob_a), len(data_b))
    assert record_off % 4 == 0 and table_off % 4 == 0
    rom.write(tiles_a, blob_a, f"boss bar tiles: cells with 0..6 px of fill ({len(blob_a)} bytes)",
              expect=bytes(len(blob_a)))
    rom.write(tiles_b, data_b, f"boss bar tiles 7, 8, caps + sprite record + tile table ({len(data_b)} bytes)",
              expect=bytes(len(data_b)))

    label_tiles, label_w = _label_tiles()
    assert LABEL_X + label_w + 2 == BAR_X - 1, "label, 2 px gap, then the bar's left outline"
    assert abs(LABEL_X - (239 - (BAR_X + 80))) <= 1, "label + bar centred on the 240 px screen"
    rom.write(label_off, label_tiles, f"boss bar label tiles BOSS ({len(label_tiles)} bytes)",
              expect=bytes(len(label_tiles)))
    label_code_off = label_off + len(label_tiles)

    symbols = (("SCENE_FLAGS", SCENE_FLAGS), ("HIDE_MASK", HIDE_MASK), ("POOL", POOL),
               ("BOSS_KIND", BOSS_KIND), ("UDIV", UDIV), ("EMIT", EMIT),
               ("TILE_TABLE", ROM_BASE + table_off), ("PALMAP", ROM_BASE + record_off + 48),
               ("RECORD", ROM_BASE + record_off), ("DRAW_ADDR", ROM_BASE + draw_off),
               ("LABEL_ADDR", ROM_BASE + label_code_off), ("LABEL_TILES", ROM_BASE + label_off),
               ("LABEL_X", LABEL_X), ("BAR_X", BAR_X), ("BAR_Y", BAR_Y), ("CELLS", CELLS))
    for off, asm, note in ((code_off, BOSSBAR_ASM, "boss bar routine"), (draw_off, DRAW_ASM, "boss bar draw helper"),
                           (label_code_off, LABEL_ASM, "boss bar label routine")):
        for name, value in symbols:
            asm = asm.replace(name, f"{value:#x}")
        code = _assemble(asm, ROM_BASE + off)
        assert len(code) <= 248 and off % 4 == 0, (note, len(code))
        assert off != label_code_off or len(label_tiles) + len(code) <= 248, (note, len(code))
        _check_thumb1(code, ROM_BASE + off, note)
        rom.write(off, code, f"{note} ({len(code)} bytes)", expect=bytes(len(code)))
    rom.write(HOOK_SITE, _bl(HOOK_SITE, code_off), "RenderQueuedSpriteDrawRequests tail -> boss bar",
              expect=HOOK_EXPECT)


# name: (function, built by default?)  Stays off until the lead has tested it.
PATCHES = {
    "boss_hp_bar": (boss_hp_bar, False),
}
