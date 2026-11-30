"""Offer bag and bank gold from the smith's three ingredient trays."""
from hack.equipment_rewards import cave, hook, message
from hack.newweapons import _encode
from hack.patches import ROM_BASE, _assemble, _bl, _place


def purchase_space(rom):
    """Return a Thumb routine that tests bag capacity after spending the price in r0."""
    offset = cave(13)
    code = _assemble("""
        ldr r1, =0x03003600
        ldr r1, [r1]
        ldr r2, =0x15c
        adds r1, r1, r2
        movs r3, #25
    slot:
        ldrh r2, [r1]
        cmp r2, #0
        beq fits
        cmp r2, #10
        bne next
        @ Native payment empties the smallest carried stack first.
        ldr r2, [r1, #4]
        cmp r2, r0
        bls fits
    next:
        adds r1, #16
        subs r3, #1
        bne slot
        movs r0, #0
        bx lr
    fits:
        movs r0, #1
        bx lr
        .ltorg
    """, ROM_BASE + offset)
    if rom.data[offset:offset + len(code)] != code:
        rom.write(offset, code, "check for a bag slot after paying", expect=bytes(len(code)))
    return ROM_BASE + offset


def bank_forge_offers(rom):
    """Press Down on a ready forge recipe to choose an offer from bag and bank gold."""
    # Native state 20 edits a gold amount. Source 16 (the ingredient trays)
    # distinguishes a new quote from picking up a bag or warehouse stack.
    _place(rom, cave(9), """
        adds r0, r2, #0
        adds r0, #0xf4
        ldrh r1, [r0]
        cmp r1, #0
        bne manual
        ldr r1, [r2, #0x1c]
        cmp r1, #22
        bne manual
        push {r2, lr}
        bl 0x0805b04c
        pop {r2, r3}
        cmp r0, #0
        beq reject
        movs r3, #1
        movs r4, #10
        movs r1, #10
    digits:
        cmp r0, r4
        blo sized
        adds r3, #1
        muls r4, r1
        cmp r3, #6
        blo digits
    sized:
        str r3, [r2, #0x14]
        movs r1, #100
        cmp r0, r1
        bhs start
        adds r1, r0, #0
    start:
        adds r0, r2, #0
        adds r0, #0xf8
        str r1, [r0]           @ draft amount, no money moved
        movs r0, #16
        str r0, [r2, #0x1c]
        ldr r0, [r2, #4]
        str r0, [r2, #0x20]
        movs r0, #20
        str r0, [r2, #0x18]
        movs r0, #0
        str r0, [r2, #0xc]
        str r0, [r2, #0x10]    @ start on units
        adds r2, #0xe8
        movs r0, #144          @ keep the amount window inside the 240px screen
        str r0, [r2]
        movs r0, #80
        str r0, [r2, #4]
        ldr r0, =0x0807f191
        bx r0
    reject:
        ldr r0, =0x0807f4d5
        bx r0
    manual:
        ldrh r0, [r0]
        ldr r1, =0x0807f129   @ native held-gold test
        bx r1
        .ltorg
    """, "open the smith amount selector from an empty hand")
    hook(rom, 0x7f122, cave(9), "101cf430", "select an offer on a ready recipe")

    _place(rom, cave(10), """
        ldr r5, =0x03006590
        ldr r3, [r5]
        ldr r0, [r3, #0x1c]
        cmp r0, #16
        bne native
        ldr r0, =0x03001428
        ldrh r1, [r0]
        movs r0, #0x30
        tst r0, r1
        bne native
        movs r0, #0x40
        tst r0, r1
        bne increase
        movs r0, #0x80
        tst r0, r1
        bne native
        ldr r0, =0x03001444
        ldrh r1, [r0]
        movs r0, #1
        tst r0, r1
        bne quote
        movs r0, #2
        tst r0, r1
        beq native
        bics r1, r0
        ldr r0, =0x03001444
        strh r1, [r0]          @ B stops here instead of also closing the bench
        ldr r0, [r3, #0x20]
        str r0, [r3, #4]
        movs r0, #100
        str r0, [r3, #8]       @ reposition the hand on return to the tray
        movs r0, #16
        str r0, [r3, #0x18]
        movs r0, #22
        str r0, [r3, #0x1c]
        movs r0, #0
        str r0, [r3, #0x20]
        adds r3, #0xf8
        str r0, [r3]
        ldr r0, =0x0807f8e3   @ cancel sound
        bx r0
    increase:
        ldr r1, [r3, #0x10]
        movs r0, #9
        subs r0, r0, r1
        lsls r0, r0, #2
        ldr r1, =0x08540b7c
        ldr r1, [r1, r0]
        adds r3, #0xf8
        ldr r0, [r3]
        adds r4, r0, r1
        bl 0x0805b04c
        cmp r4, r0
        bhi idle
        ldr r0, =999999
        cmp r4, r0
        bhi idle
        ldr r0, [r5]
        adds r0, #0xf8
        str r4, [r0]
        ldr r0, =0x0807f875
        bx r0
    quote:
        adds r0, r3, #0
        adds r0, #0xf8
        ldr r1, [r0]
        ldr r0, =0x134
        adds r0, r0, r3
        movs r2, #0
        str r2, [r0]           @ a quote is not a refundable gold item
        str r1, [r0, #4]
        ldr r1, [r3, #0x20]
        str r1, [r0, #8]       @ restore the same tray if the player backs out
        str r2, [r0, #12]      @ clear any previous confirmation error
        ldr r0, =0x0807f5b5   @ open the normal Yes/No forge confirmation
        bx r0
    idle:
        ldr r0, =0x0807f8e9
        bx r0
    native:
        ldr r0, =0x0807f785
        bx r0
        .ltorg
    """, "edit or cancel a combined-balance forge offer")
    # This table dispatches with mov pc in Thumb mode and stores even addresses.
    rom.w32(0x7c14c, ROM_BASE + cave(10), "gold amount input", expect=0x0807f784)

    _place(rom, cave(11), f"""
        ldr r0, =0x134
        adds r4, r2, r0
        ldrh r0, [r4]
        cmp r0, #0
        bne accept
        ldr r0, [r4, #4]
        bl {purchase_space(rom):#x}
        cmp r0, #0
        beq full
        bl 0x0805b04c
        ldr r1, [r4, #4]
        cmp r0, r1
        blo poor
        adds r0, r1, #0
        bl 0x0807bdbc
        ldr r2, [r6]
    accept:
        ldr r0, [r2, #0x28]
        movs r1, #5
        ldr r3, =0x0807f6d9
        bx r3
    full:
        movs r0, #1
        b reject
    poor:
        movs r0, #2
    reject:
        str r0, [r4, #12]
        ldr r0, =0x0807f4d5
        bx r0
        .ltorg
    """, "debit a confirmed quote before starting the forge")
    hook(rom, 0x7f6d4, cave(11), "906a0521", "settle the smith offer")
    # A larger combined offer can exceed one native 100,000G stack. Only the
    # scale animation needs the single-stack limit. The forge reads the full bid.
    _place(rom, cave(11) + 128, """
        cmp r0, #10
        bls weight
        movs r0, #10
    weight:
        str r0, [r4, #0x58]
        movs r1, #11
        bx lr
    """, "limit the payment scale animation")
    hook(rom, 0x7f5e8, cave(11) + 128, "a0650b21", "draw a large forge offer")
    _place(rom, cave(11) + 160, """
        ldrh r1, [r0]
        cmp r1, #0
        beq edit
        ldr r1, =0x0805aa51
        bx r1                  @ return gold previously placed by hand
    edit:
        ldr r3, =0x03006590
        ldr r3, [r3]
        ldr r1, [r0, #8]
        str r1, [r3, #0x20]
        movs r1, #16
        str r1, [r3, #0x1c]
        movs r1, #20
        str r1, [r3, #0x18]
        movs r1, #0
        str r1, [r3, #0xc]
        ldr r2, [r0, #4]
        str r1, [r0, #4]
        str r1, [r0, #8]
        str r1, [r0, #12]
        adds r3, #0xe8
        str r2, [r3, #16]      @ restore the offer, including the selected digit
        movs r1, #144
        str r1, [r3]
        movs r1, #80
        str r1, [r3, #4]
        ldr r0, =0x03001444
        ldrh r1, [r0]
        movs r2, #3
        bics r1, r2
        strh r1, [r0]
        ldr r0, =0x0807f8e3
        bx r0
        .ltorg
    """, "return to the same offer or refund a physical stack")
    for site in (0x7f6b8, 0x7f712):
        hook(rom, site, cave(11) + 160, _bl(site, 0x5aa50).hex(), "cancel a smith offer")

    # Only trophy recipes have a deterministic preview. Ordinary ores retain
    # the generic prompt, including in builds with boss forging disabled.
    preview = ""
    if rom.data[0x82bf8:0x82bfc] == _bl(0x82bf8, cave(140) + 64):
        preview = f"""
            ldr r0, =0x104
            adds r0, r0, r2
            bl {ROM_BASE + cave(138):#x}
            cmp r0, #1
            bls ordinary
            ldr r0, ={ROM_BASE + cave(15):#x}
            pop {{r2, pc}}
        """
    message(rom, cave(15), ["Select preview   Down pay"])
    message(rom, cave(15) + 64, ["Down to offer gold"])
    message(rom, cave(15) + 116, ["Need gold in bag or bank"])
    message(rom, cave(15) + 176, ["Left/Right digit  Up/Down G"])
    _place(rom, cave(12), f"""
        ldr r2, [r7]
        ldr r1, [r2, #0x18]
        cmp r1, #20
        bne tray
        ldr r1, [r2, #0x1c]
        cmp r1, #16
        bne original
        ldr r0, ={ROM_BASE + cave(15) + 176:#x}
        bx lr
    tray:
        cmp r1, #16
        bne original
        ldr r1, [r2, #0x1c]
        cmp r1, #22
        bne original
        movs r1, #0xf4
        ldrh r1, [r2, r1]
        cmp r1, #0
        bne original
        push {{r2, lr}}
        bl 0x0805b04c
        ldr r2, [sp]
        cmp r0, #0
        beq poor
        {preview}
    ordinary:
        ldr r0, ={ROM_BASE + cave(15) + 64:#x}
        pop {{r2, pc}}
    poor:
        ldr r0, ={ROM_BASE + cave(15) + 116:#x}
        pop {{r2, pc}}
    original:
        ldr r1, =0x08006e35
        bx r1
        .ltorg
    """, "show the payment shortcut on a ready recipe")
    hook(rom, 0x82ce4, cave(12), _bl(0x82ce4, 0x6e34).hex(), "show how to pay the smith")
    rom.w16(0x82cf2, 0x210f, "center the smith footer in the 30-column frame", expect=0x2110)
    forge_confirmation(rom)


def forge_confirmation(rom):
    """Use the actual draft or physical stack to print the final price."""
    prefix = _encode("Forge for ")
    rom.write(cave(16) + 176, prefix, "forge question prefix", expect=bytes(len(prefix)))
    message(rom, cave(17), ["Bag full. B to go back"])
    message(rom, cave(17) + 64, ["Need more gold. B to edit"])
    _place(rom, cave(16), f"""
        push {{r4-r6, lr}}
        sub sp, #48
        ldr r0, =0x03006590
        ldr r0, [r0]
        ldr r1, =0x134
        adds r1, r0, r1
        ldrh r0, [r1]
        cmp r0, #0
        bne price
        ldr r0, [r1, #12]
        cmp r0, #1
        beq full
        cmp r0, #2
        beq poor
    price:
        ldr r0, [r1, #4]
        add r4, sp, #40
        movs r1, #7            @ G
        strh r1, [r4]
        movs r1, #0x3c         @ question mark
        strh r1, [r4, #2]
        ldr r1, =0xfffd
        strh r1, [r4, #4]
    digit:
        adds r6, r0, #0
        movs r1, #10
        bl 0x080b8fdc
        movs r2, #10
        muls r2, r0
        subs r1, r6, r2
        adds r1, #0x41
        subs r4, #2
        strh r1, [r4]
        cmp r0, #0
        bne digit
        ldr r0, ={ROM_BASE + cave(16) + 176:#x}
        movs r2, #{len(prefix)}
    prefix:
        subs r2, #2
        ldrh r1, [r0, r2]
        subs r4, #2
        strh r1, [r4]
        cmp r2, #0
        bne prefix
        b draw
    full:
        ldr r4, ={ROM_BASE + cave(17) + 4:#x}
        b draw
    poor:
        ldr r4, ={ROM_BASE + cave(17) + 68:#x}
    draw:
        adds r0, r4, #0
        bl 0x0801a1c8
        adds r0, #1
        lsrs r0, r0, #1
        movs r1, #15
        subs r1, r1, r0
        adds r0, r4, #0
        movs r2, #18
        bl 0x08019f44
        add sp, #48
        pop {{r4-r6}}
        pop {{r0}}
        ldr r0, =0x0807ff59    @ skip the original generic Yes/No footer
        bx r0
        .ltorg
    """, "show the price or the reason a forge cannot finish")
    hook(rom, 0x7ff38, cave(16), _bl(0x7ff38, 0x6e34).hex(), "confirm the forge price")


PATCHES = {"bank_forge_offers": (bank_forge_offers, False)}
