"""Live level progress in the field HUD and EXP remaining on the Status sheet (USA)."""
from hack.bossbar import EDGE, FILL, TRACK, EMIT, HIDE_MASK, SCENE_FLAGS, _free_record, _record, _tile
from hack.equipment_rewards import hook
from hack.patches import ROM_BASE, _place


GLYPHS = {
    "B": (14, 9, 14, 9, 14), "C": (7, 8, 8, 8, 7),
    "K": (9, 10, 12, 10, 9), "S": (7, 8, 6, 1, 14),
    "A": (6, 9, 15, 9, 9), "E": (15, 8, 14, 8, 15),
    "M": (9, 15, 15, 9, 9), "N": (9, 13, 11, 9, 9), "P": (14, 9, 14, 8, 8),
    "T": (15, 6, 6, 6, 6), "X": (9, 9, 6, 9, 9),
}


def tiles(rows):
    return b"".join(_tile([row[x:x + 8] for row in rows]) for x in range(0, len(rows[0]), 8))


def label(word, width):
    rows = [[0] * width for _ in range(8)]
    for y in range(7):
        for x in range(5 * len(word) + 1):
            rows[y][x] = EDGE
    for i, ch in enumerate(word):
        for y, bits in enumerate(GLYPHS[ch], 1):
            for x in range(4):
                if bits & (8 >> x):
                    rows[y][1 + 5 * i + x] = FILL
    return tiles(rows)


def meter(filled):
    row = [EDGE] + [FILL] * filled + [TRACK] * (30 - filled) + [EDGE]
    return tiles([[EDGE] * 32] + [row] * 5 + [[EDGE] * 32, [0] * 32])


def experience_display(rom):
    """Show current-level EXP on the HUD and exact EXP remaining on Status."""
    hud = _free_record(rom, 58, "EXP HUD")
    status = _free_record(rom, 59, "Status EXP")
    progress = status + 136
    draw = hud + 168
    art = bytearray()

    def asset(data):
        address = ROM_BASE + len(rom.data) + len(art)
        art.extend(data)
        return address

    small = asset(_record(0x4000, 0))       # horizontal 16 x 8
    wide = asset(_record(0x4000, 0x4000))  # horizontal 32 x 8
    exp = asset(label("EXP", 16))
    nxt = asset(label("NEXT", 32))
    maximum = asset(label("MAX", 16))
    bars = asset(b"".join(meter(n) for n in range(31)))
    rom.write(len(rom.data), art, "EXP meter and labels", expect=b"")

    # Return unsigned remaining EXP in r0, the current level's interval in r1.
    # A zero interval indicates level 200. Level 1 has an implied lower bound of 0.
    _place(rom, progress, """
        ldr r2, =0x03003600
        ldr r2, [r2]
        ldr r3, [r2, #0x2c]
        cmp r3, #199
        bhs capped
        ldr r2, [r2, #0x28]
        lsls r3, r3, #2
        ldr r1, =0x084dc7f8
        adds r3, r1, r3
        ldr r0, [r3]
        cmp r1, r3
        beq first
        subs r3, #4
        ldr r1, [r3]
        subs r1, r0, r1
        b remaining
    first:
        adds r1, r0, #0
    remaining:
        subs r0, r0, r2
        bhs done
        movs r0, #0
    done:
        bx lr
    capped:
        movs r1, #0
        movs r0, #0
        bx lr
        .ltorg
    """, "read the native level thresholds")

    # x, y, sprite record, and tile pointer arrive in r0 through r3.
    _place(rom, draw, """
        push {r4, lr}
        sub sp, #16
        str r2, [sp, #8]
        str r3, [sp, #12]
        adds r2, #48
        str r2, [sp, #4]
        movs r2, #0
        str r2, [sp]
        movs r3, #0
        ldr r4, =EMITTER
        bl invoke
        add sp, #16
        pop {r4, pc}
    invoke:
        bx r4
        .ltorg
    """, "draw an EXP sprite", EMITTER=EMIT)

    code = _place(rom, hud, """
        push {r4, lr}
        bl 0x0800c67c
        adds r4, r0, #0
        cmp r4, #0
        bne done
        ldr r0, =FLAGS
        ldr r0, [r0]
        ldr r1, =MASK
        tst r0, r1
        bne done
        ldr r0, =0x03003600
        ldr r0, [r0]
        cmp r0, #0
        beq done
        movs r0, #177
        movs r1, #0
        ldr r2, =SMALL
        ldr r3, =EXP_LABEL
        bl DRAW
        bl PROGRESS
        cmp r1, #0
        beq full
        subs r0, r1, r0
        bhs scale
        movs r0, #0
    scale:
        movs r2, #30
        muls r0, r2
        bl 0x080b8fdc
        b bar
    full:
        movs r0, #30
    bar:
        lsls r0, r0, #7
        ldr r3, =BARS
        adds r3, r3, r0
        movs r0, #194
        movs r1, #0
        ldr r2, =WIDE
        bl DRAW
    done:
        adds r0, r4, #0
        pop {r4, pc}
        .ltorg
    """, "draw current-level EXP beside SOUL", FLAGS=SCENE_FLAGS, MASK=HIDE_MASK & ~(1 << 3),
        EXP_LABEL=exp, SMALL=small, WIDE=wide, BARS=bars, DRAW=ROM_BASE + draw, PROGRESS=ROM_BASE + progress)
    assert len(code) <= draw - hud

    code = _place(rom, status, """
        push {r4, lr}
        sub sp, #8
        bl PROGRESS
        adds r4, r0, #0
        ldr r2, =0x0300593e   @ BG text map, row 2, columns 23..28
        movs r3, #0
        movs r0, #6
    clear:
        strh r3, [r2]
        adds r2, #2
        subs r0, #1
        bne clear
        cmp r1, #0
        beq capped
        movs r0, #6
        str r0, [sp]
        movs r0, #28
        movs r1, #2
        adds r2, r4, #0
        movs r3, #0
        bl 0x0806536c
        ldr r2, =WIDE
        ldr r3, =NEXT_LABEL
        b label
    capped:
        movs r0, #2
        movs r1, #1
        bl 0x0801a210
        ldr r2, =SMALL
        ldr r3, =MAX_LABEL
    label:
        movs r0, #145
        movs r1, #17
        bl DRAW
        add sp, #8
        ldr r3, =0x03006590
        mov sb, r3
        pop {r4, pc}
        .ltorg
    """, "draw the EXP remaining on Status", PROGRESS=ROM_BASE + progress, DRAW=ROM_BASE + draw,
        SMALL=small, WIDE=wide, NEXT_LABEL=nxt, MAX_LABEL=maximum)
    assert len(code) <= progress - status
    hook(rom, 0x14238, hud, "f8f720fa", "update the field EXP meter")
    hook(rom, 0x7b138, status, "394b9946", "show exact EXP to next level on Status")


PATCHES = {"experience_display": (experience_display, False)}
