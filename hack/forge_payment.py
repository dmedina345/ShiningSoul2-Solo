"""Offer bag and bank gold from the smith's three ingredient trays."""
from hack.equipment_rewards import cave, hook, message
from hack.patches import ROM_BASE, _bl, _place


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
        movs r0, #6
        str r0, [r2, #0x14]    @ six editable digits, like the native picker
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

    _place(rom, cave(11), """
        ldr r0, =0x134
        adds r4, r2, r0
        ldrh r0, [r4]
        cmp r0, #0
        bne accept
        bl 0x0805cf5c
        cmp r0, #0
        bge funds
        @ A full bag can receive the result if payment empties a gold stack.
        ldr r0, =0x03003600
        ldr r1, [r0]
        ldr r0, =0x15c
        adds r1, r1, r0
        ldr r2, [r4, #4]
        movs r3, #25
    bag_slot:
        ldrh r0, [r1]
        cmp r0, #10
        bne next_slot
        ldr r0, [r1, #4]
        cmp r0, r2
        bls funds
    next_slot:
        adds r1, #16
        subs r3, #1
        bne bag_slot
        b reject
    funds:
        bl 0x0805b04c
        ldr r1, [r4, #4]
        cmp r0, r1
        blo reject
        adds r0, r1, #0
        bl 0x0807bdbc
        ldr r2, [r6]
    accept:
        ldr r0, [r2, #0x28]
        movs r1, #5
        ldr r3, =0x0807f6d9
        bx r3
    reject:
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
        beq done
        ldr r1, =0x0805aa51
        bx r1                  @ return gold previously placed by hand
    done:
        bx lr
        .ltorg
    """, "refund only a physical gold stack")
    for site in (0x7f6b8, 0x7f712):
        hook(rom, site, cave(11) + 160, _bl(site, 0x5aa50).hex(), "cancel a smith offer")

    message(rom, cave(12) + 128, ["Down to offer gold"])
    _place(rom, cave(12), f"""
        ldr r2, [r7]
        ldr r1, [r2, #0x18]
        cmp r1, #16
        bne original
        ldr r1, [r2, #0x1c]
        cmp r1, #22
        bne original
        adds r2, #0xf4
        ldrh r1, [r2]
        cmp r1, #0
        bne original
        ldr r0, ={ROM_BASE + cave(12) + 128:#x}
        bx lr
    original:
        ldr r1, =0x08006e35
        bx r1
        .ltorg
    """, "show the payment shortcut on a ready recipe")
    hook(rom, 0x82ce4, cave(12), _bl(0x82ce4, 0x6e34).hex(), "show how to pay the smith")


PATCHES = {"bank_forge_offers": (bank_forge_offers, False)}
