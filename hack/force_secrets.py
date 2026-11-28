"""Solo Force target progression in the four USA puzzle layouts."""
import struct

from hack.equipment_rewards import hook, smith_cave
from hack.patches import ROM_BASE, _place

# Scene record, broken object index, next object index, original parking
# coordinate, and the next object's original scripted destination (pixels).
STEPS = (
    (0x08548b10, 1, 2, 800, 408, 344),
    (0x085534b0, 0, 1, 1600, 136, 200),
    (0x08559988, 0, 1, 1600, 264, 344),
    (0x0856b884, 0, 1, 1600, 256, 216),
    (0x0856b884, 1, 2, 1600, 384, 216),
    (0x0856b884, 2, 3, 1600, 512, 216),
    (0x0856b884, 3, 4, 1600, 608, 216),
    (0x0856b884, 4, 5, 1600, 672, 296),
)


def reveal_force_rewards(rom):
    routine, table = smith_cave(66), smith_cave(68)
    rows = b"".join(struct.pack("<IBBHHH", *s) for s in STEPS) + bytes(4)
    rom.write(table, rows, "original solo Force puzzle destinations", expect=bytes(len(rows)))
    _place(rom, routine, """
        push {r1-r7, lr}
        movs r0, #12
        strh r0, [r7, #0x14]
        ldr r0, =0x030028f0
        ldrh r0, [r0]
        movs r1, #2
        tst r0, r1
        bne done
        ldr r0, =0x03003e1a
        ldrh r0, [r0]
        cmp r0, #10
        bne done
        ldr r4, =0x03005e44
        ldr r4, [r4]
        cmp r4, #0
        beq done
        ldr r0, =0x71c
        ldr r5, [r4, r0]
        ldr r0, =0x58c
        adds r6, r4, r0
        adds r4, #0x48
        ldrh r4, [r4]
        ldr r3, =ROWS
    scan:
        ldr r0, [r3]
        cmp r0, #0
        beq done
        cmp r0, r5
        bne next
        ldrb r0, [r3, #4]
        movs r1, #36
        muls r0, r1
        adds r0, r6, r0
        cmp r0, r7
        bne next
        ldrb r0, [r3, #5]
        cmp r0, r4
        bhs done
        muls r1, r0
        adds r1, r6, r1
        ldrh r2, [r3, #6]
        lsls r2, r2, #8
        ldr r4, [r1]
        cmp r4, r2
        bne done
        ldr r4, [r1, #4]
        cmp r4, r2
        bne done
        ldrh r4, [r1, #0x10]
        cmp r4, #0
        beq done
        ldrh r4, [r1, #0x14]
        cmp r4, #0
        bne done
        adds r0, #6
        ldrh r1, [r3, #8]
        ldrh r2, [r3, #10]
        movs r3, #0
        bl 0x08028968
        b done
    next:
        adds r3, #12
        b scan
    done:
        movs r0, #12
        pop {r1-r7, pc}
        .ltorg
    """, "reveal the next native Force target after a solo break", ROWS=ROM_BASE + table)
    hook(rom, 0x27eaa, routine, "0c20b882", "complete a solo Force puzzle step")
    cemetery_hint(rom)
    return puzzle_aim(rom, table)


def puzzle_aim(rom, table):
    # Trace the existing facing direction another 60 pixels only for an
    # exposed puzzle object. The player can cast from solid ground across
    # the Cemetery wall. Ordinary room objects and enemies keep the old reach.
    routine = smith_cave(69)
    _place(rom, routine, """
        push {r4-r7, lr}
        sub sp, #12
        str r0, [sp]
        movs r2, #0
        ldrsb r2, [r1, r2]
        lsls r2, r2, #6
        str r2, [sp, #4]
        movs r2, #1
        ldrsb r2, [r1, r2]
        lsls r2, r2, #6
        str r2, [sp, #8]
        ldr r0, =0x030028f0
        ldrh r0, [r0]
        movs r1, #2
        tst r0, r1
        bne done
        ldr r0, =0x03005e44
        ldr r0, [r0]
        cmp r0, #0
        beq done
        ldr r1, =0x71c
        ldr r5, [r0, r1]
        ldr r1, =0x58c
        adds r6, r0, r1
        ldr r7, =ROWS
    row:
        ldr r1, [r7]
        cmp r1, #0
        beq done
        cmp r1, r5
        bne next
        ldrb r0, [r7, #4]
        movs r1, #36
        muls r0, r1
        adds r4, r6, r0
        ldrh r0, [r4, #0x10]
        cmp r0, #0
        beq next
        ldr r0, [r4]
        ldrh r1, [r7, #6]
        lsls r1, r1, #8
        cmp r0, r1
        beq next
        ldr r0, [sp]
        ldr r1, [r0, #4]
        ldr r0, [r0]
        movs r3, #5
    ray:
        ldr r2, [sp, #4]
        adds r0, r0, r2
        ldr r2, [sp, #8]
        adds r1, r1, r2
        ldr r2, [r4]
        subs r2, r0, r2
        asrs r2, #8
        adds r2, #10
        cmp r2, #20
        bhi farther
        ldr r2, [r4, #4]
        subs r2, r1, r2
        asrs r2, #8
        adds r2, #10
        cmp r2, #20
        bhi farther
        ldr r0, [sp]
        ldr r1, [r4]
        str r1, [r0]
        ldr r1, [r4, #4]
        str r1, [r0, #4]
        b done
    farther:
        subs r3, #1
        bne ray
    next:
        adds r7, #12
        b row
    done:
        add sp, #12
        pop {r4-r7, pc}
        .ltorg
    """, "reach an aligned puzzle target from the walkable path", ROWS=ROM_BASE + table)
    return routine


def cemetery_hint(rom):
    from hack.bossbar import EMIT, HELMET_SLOTS, HELMET_STRIDE, HELMET_TABLE, HIDE_MASK, _record
    from hack.experience_display import label

    record = HELMET_TABLE + 128 * HELMET_STRIDE
    assert not any(rom.data[record:record + HELMET_STRIDE])
    routine = record + HELMET_SLOTS
    sprite, step, back = smith_cave(70), smith_cave(70) + 64, smith_cave(71)
    for offset, data in ((sprite, _record(0x4000, 0x4000)),
                         (step, label("STEP", 32)), (back, label("BACK", 32))):
        rom.write(offset, data, "Cemetery positioning clue", expect=bytes(len(data)))
    # This HUD call visits an unresolved tomb only when the solo character
    # holds the Force within 108 pixels on either axis. Reuse the HUD palette.
    _place(rom, routine, """
        push {r4, lr}
        ldr r4, =0x08001349
        bl invoke
        push {r0-r3}
        ldr r0, =0x03003598
        ldr r1, [r0]
        ldr r0, =MASK
        tst r0, r1
        bne done
        ldr r0, =0x030028f0
        ldrh r0, [r0]
        movs r1, #2
        tst r0, r1
        bne done
        ldr r0, =0x03003e1a
        ldrh r0, [r0]
        cmp r0, #10
        bne done
        ldr r0, =0x03005e44
        ldr r0, [r0]
        cmp r0, #0
        beq done
        ldr r1, =0x71c
        ldr r1, [r0, r1]
        ldr r2, =ROOM
        cmp r1, r2
        bne done
        ldr r1, =0x5b0
        adds r0, r0, r1
        ldrh r1, [r0, #0x10]
        cmp r1, #0
        beq done
        ldr r2, =0x03003e98
        ldr r1, [r2]
        ldr r3, [r0]
        subs r1, r1, r3
        asrs r1, #8
        adds r1, #108
        cmp r1, #216
        bhi done
        ldr r1, [r2, #4]
        ldr r3, [r0, #4]
        subs r1, r1, r3
        asrs r1, #8
        adds r1, #108
        cmp r1, #216
        bhi done
        sub sp, #16
        movs r0, #0
        str r0, [sp]
        ldr r2, =SPRITE
        str r2, [sp, #8]
        adds r2, #48
        str r2, [sp, #4]
        ldr r0, =STEP
        str r0, [sp, #12]
        movs r0, #98
        movs r1, #144
        movs r2, #0
        movs r3, #0
        ldr r4, =EMITTER
        bl invoke
        ldr r0, =BACK
        str r0, [sp, #12]
        movs r0, #122
        movs r1, #144
        movs r2, #0
        movs r3, #0
        bl invoke
        add sp, #16
    done:
        pop {r0-r3}
        pop {r4, pc}
    invoke:
        bx r4
        .ltorg
    """, "show a positioning clue beside the Cemetery tomb", MASK=HIDE_MASK,
        ROOM=STEPS[0][0], SPRITE=ROM_BASE + sprite, STEP=ROM_BASE + step,
        BACK=ROM_BASE + back, EMITTER=EMIT)
    hook(rom, 0x14234, routine, "edf788f8", "draw the Cemetery Force clue")
