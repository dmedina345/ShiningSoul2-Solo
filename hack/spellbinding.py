"""Smith spellbinding. Selected rods keep their ordinary tap and use the game's own book charge paths."""
from hack.patches import ROM_BASE, _bl, _place
from hack.equipment_rewards import BINDING, cave, piece, hook, message, smith_inputs

# The USA rod record has six spare bytes after the equipped flag. A tagged
# book ID occupies +10 and preserves the book's four affix/upgrade bytes at +12.
TAG = 0xB400
FEE = 100


def spellbinding(rom):
    """Bind or recover a compatible spellbook for 100 gold with SELECT at the smith's bench."""
    smith_inputs(rom, BINDING)

    message(rom, cave(141), ["Rod left. Book in middle.", "Press Select to bind. 100G."])
    rom.w32(0x3d8d18 + 388 * 4, ROM_BASE + cave(141), "English smith greeting", expect=0x083b51da)

    def addr(index):
        return ROM_BASE + cave(index)

    # Accept only the 18 seven-book series; check compatibility again when a
    # shared rod changes hands. r0 = book ID, result = stat pointer or zero.
    piece(rom, 59, """
        ldr r1, =266
        cmp r0, r1
        blo reject
        ldr r1, =391
        cmp r0, r1
        bhi reject
        ldr r1, =412
        muls r0, r1
        ldr r1, =0x084317b4
        adds r0, r0, r1
        ldrh r1, [r0]
        cmp r1, #9
        bne reject
        ldr r1, =0x03003600
        ldr r1, [r1]
        ldrh r1, [r1, #0x14]
        cmp r1, #8
        bne class_ready
        movs r1, #6
    class_ready:
        cmp r1, #1
        beq mage
        cmp r1, #4
        beq mage
        cmp r1, #6
        bne reject
    mage:
        ldrh r2, [r0, #0x12]
        lsrs r2, r1
        movs r1, #1
        tst r1, r2
        beq reject
        bx lr
    reject:
        movs r0, #0
        bx lr
        .ltorg
    """, "compatible bound book")
    piece(rom, 60, f"""
        @ Returns r0 = book stat pointer, r1 = active item, r2 = book ID.
        push {{r4, r5, lr}}
        ldr r0, =0x03003e00
        ldrh r1, [r0, #0x16]
        adds r0, #0x70
        ldrh r0, [r0]
        cmp r0, r1
        bne no
        ldr r0, =0x03003600
        ldr r0, [r0]
        adds r1, r0, #0
        adds r1, #0x74
        ldrh r1, [r1]
        cmp r1, #8
        bhi no
        lsls r1, r1, #4
        adds r4, r0, r1
        adds r4, #0x7c
        ldrh r0, [r4]
        cmp r0, #2
        bne no
        ldrh r0, [r4, #8]
        ldr r1, =0x100
        cmp r0, r1
        bne no
        ldrh r0, [r4, #2]
        ldr r1, =746
        cmp r0, r1
        bhi no
        ldr r1, =412
        muls r0, r1
        ldr r1, =0x084317b4
        ldrh r0, [r0, r1]
        cmp r0, #5
        bne no
        ldrh r0, [r4, #10]
        ldr r1, ={TAG}
        subs r5, r0, r1
        adds r0, r5, #0
        bl {addr(59):#x}
        adds r1, r4, #0
        adds r2, r5, #0
        pop {{r4, r5, pc}}
    no:
        movs r0, #0
        pop {{r4, r5, pc}}
        .ltorg
    """, "read active rod binding")

    piece(rom, 129, f"""
        @ SELECT is a separate smith transaction using the native three trays.
        push {{r0-r7, lr}}
        ldr r4, =0x03001444
        ldrh r1, [r4]
        cmp r1, #4
        bne finish
        adds r1, r3, #0
        ldr r2, [r1]
        cmp r2, #6
        bne finish
        ldr r2, [r1, #0x1c]
        cmp r2, #22
        bne finish
        ldr r2, [r1, #0x18]
        cmp r2, #16
        bne finish
        ldr r2, [r1, #4]
        cmp r2, #0
        bne finish
        ldr r2, [r1, #0x28]
        lsls r2, r2, #31
        bne finish
        ldr r2, =0x104
        adds r4, r1, r2
        ldrh r0, [r4, #32]
        cmp r0, #0
        bne finish
        ldrh r0, [r4]
        cmp r0, #2
        bne finish
        ldrh r0, [r4, #2]
        ldr r1, =746
        cmp r0, r1
        bhi finish
        ldr r1, =412
        muls r0, r1
        ldr r1, =0x084317b4
        ldrh r0, [r0, r1]
        cmp r0, #5
        bne finish
        ldr r1, =0x03001444
        movs r2, #0
        strh r2, [r1]
        bl {addr(131)+64:#x}
    finish:
        pop {{r0-r7}}
        pop {{r2}}
        ldr r1, [r3]
        ldr r4, =0x03001444
        bx r2
        .ltorg
    """, "smith bind input on the left tray")
    _place(rom, cave(131) + 64, f"""
        push {{lr}}
        ldrb r0, [r4, #8]
        cmp r0, #0
        bne fail
        ldrh r5, [r4, #10]
        ldr r1, ={TAG}
        subs r5, r5, r1
        ldr r0, =266
        cmp r5, r0
        blo unbound
        ldr r0, =391
        cmp r5, r0
        bls old_ready
    unbound:
        movs r5, #0
    old_ready:
        ldr r6, [r4, #12]
        ldrh r0, [r4, #16]
        cmp r0, #0
        bne book
        cmp r5, #0
        beq fail
        movs r7, #0
        b funds
    book:
        cmp r0, #2
        bne fail
        ldrb r0, [r4, #24]
        cmp r0, #0
        bne fail
        ldrh r7, [r4, #18]
        adds r0, r7, #0
        bl {addr(59):#x}
        cmp r0, #0
        beq fail
        ldr r1, ={TAG}
        adds r7, r7, r1
    funds:
        bl 0x0805d39c
        cmp r0, #{FEE}
        blo fail
        movs r0, #{FEE}
        bl 0x0807bdbc
        ldr r0, [r4, #20]
        cmp r7, #0
        bne install
        movs r0, #0
    install:
        str r0, [r4, #12]
        strh r7, [r4, #10]
        movs r0, #0
        str r0, [r4, #16]
        str r0, [r4, #20]
        str r0, [r4, #24]
        str r0, [r4, #28]
        cmp r5, #0
        beq ok
        movs r0, #2
        strh r0, [r4, #16]
        strh r5, [r4, #18]
        str r6, [r4, #20]
    ok:
        movs r0, #0x63
        b sound
    fail:
        movs r0, #0x61
    sound:
        bl 0x08058588
        pop {{pc}}
        .ltorg
    """, "smith bind, rebind and unbind")
    hook(rom, 0x7f8ec, cave(129), "19680e4c", "smith SELECT service")

    # Only charge-related reads are virtualized. The melee/contact/stat
    # paths still see a rod. Preserve every live register across mid-block calls.
    for index, register, comparison, sites in (
        (130, "r0", 9, (0xdeb0, 0xe1b8, 0xe486, 0xe8aa, 0xe69c, 0xeaf8)),
        (131, "r4", 5, (0xe570, 0xe9ae)),
    ):
        saved = "r1-r4" if register == "r0" else "r0-r3"
        piece(rom, index, f"""
            push {{{saved}, lr}}
            ldrh {register}, [r7, #0x1a]
            cmp {register}, #5
            bne done
            bl {addr(60):#x}
            cmp r0, #0
            beq rod
            movs {register}, #9
            b done
        rod:
            movs {register}, #5
        done:
            cmp {register}, #{comparison}
            pop {{{saved}, pc}}
        """, "charge as spellbook")
        for site in sites:
            hook(rom, site, cave(index), "788b0928" if register == "r0" else "7c8b052c",
                 "resolve rod charge kind")

    # Delegate each getter to the original using a temporary book view during
    # this synchronous call. No scheduler yields or saves occur in these getters.
    piece(rom, 132, f"""
        push {{r4-r7, lr}}
        adds r6, r3, #0
        bl 0x080020f4
        ldr r4, =0x158
        muls r4, r0
        ldr r0, =0x03003e00
        adds r4, r4, r0
        ldrh r0, [r4, #0x1a]
        cmp r0, #5
        bne ordinary
        ldrh r0, [r4, #0x16]
        adds r1, r4, #0
        adds r1, #0x70
        ldrh r1, [r1]
        cmp r0, r1
        bne ordinary
        bl {addr(60):#x}
        cmp r0, #0
        beq ordinary
        adds r5, r1, #0
        ldrh r7, [r5, #2]
        strh r2, [r5, #2]
        movs r0, #9
        strh r0, [r4, #0x1a]
        bl via
        strh r7, [r5, #2]
        movs r1, #5
        strh r1, [r4, #0x1a]
        pop {{r4-r7, pc}}
    ordinary:
        bl via
        pop {{r4-r7, pc}}
    via:
        bx r6
        .ltorg
    """, "native spell rank and SP getters for rods")
    getters = (
        (0x1dba8, (0xdf10, 0xe218, 0xe596, 0xe5b0, 0xe718, 0xe9d4, 0xe9ee, 0xeb88,
                   0x10212, 0x10852, 0x108ae, 0x14306)),
        (0x1e238, (0xdf58, 0xe260, 0xe688, 0xead2)),
        (0x1cfe0, (0xe712, 0xeb82, 0x142fe)),
        (0x1c920, (0x10896,)),
    )
    for i, (target, sites) in enumerate(getters):
        off = cave(133) + 16 * i
        _place(rom, off, f"ldr r3, ={ROM_BASE + target + 1:#x}\nldr r2, ={addr(132) + 1:#x}\nbx r2\n.ltorg",
               "native spell getter adapter")
        for site in sites:
            hook(rom, site, off, _bl(site, target).hex(), "charge reads bound book")

    _place(rom, cave(130) + 64, f"""
        mov sb, r4
        push {{r1-r4, lr}}
        ldrh r0, [r6, #0x1a]
        cmp r0, #5
        bne done
        bl {addr(60):#x}
        cmp r0, #0
        beq rod
        movs r0, #9
        b done
    rod:
        movs r0, #5
    done:
        pop {{r1-r4, pc}}
    """, "bound spell charge display")
    hook(rom, 0x1427c, cave(130) + 64, "708ba146", "show spell charge for bound rods")

    # Charge speed is a resource field; use the bound book at the two starts.
    piece(rom, 134, f"""
        push {{r4, lr}}
        adds r4, r0, #0
        bl {addr(60):#x}
        cmp r0, #0
        beq ordinary
        ldr r1, =0x174
        subs r0, r0, r1
        pop {{r4, pc}}
    ordinary:
        adds r0, r4, #0
        bl 0x08006e34
        pop {{r4, pc}}
        .ltorg
    """, "charge speed from bound book")
    for site in (0xdf96, 0xe29e):
        hook(rom, site, cave(134), _bl(site, 0x6e34).hex(), "spell charge timing")


PATCHES = {"spellbinding": (spellbinding, False)}
