"""Smith spellbinding. Selected rods keep their ordinary tap and use the game's own book charge paths."""
import struct

from ss2text import CHARS
from hack.bossbar import EMIT, _record, _tile
from hack.patches import ROM_BASE, _bl, _place
from hack.equipment_rewards import BINDING, cave, smith_cave, piece, hook, message, smith_inputs

# The USA rod record has six spare bytes after the equipped flag. A tagged
# book ID occupies +10 and preserves the book's four affix/upgrade bytes at +12.
TAG = 0xB400
FEE = 10


def bound_rod_detail(rom):
    # Both views inspect the stored instance, including rods belonging to a
    # different class. Return its book ID in r3 while preserving x/y and r2.
    identify = ROM_BASE + cave(18)
    _place(rom, cave(18), f"""
        push {{r4}}
        ldrh r3, [r2]
        cmp r3, #2
        bne none
        ldrh r3, [r2, #10]
        ldr r4, ={TAG + 266}
        subs r3, r3, r4
        cmp r3, #125
        bhi none
        ldrh r3, [r2, #2]
        ldr r4, =746
        cmp r3, r4
        bhi none
        ldr r4, =412
        muls r3, r4
        ldr r4, =0x084317b4
        ldrh r3, [r4, r3]
        cmp r3, #5
        bne none
        ldrh r3, [r2, #10]
        ldr r4, ={TAG}
        subs r3, r3, r4
        b done
    none:
        movs r3, #0
    done:
        pop {{r4}}
        bx lr
        .ltorg
    """, "read a tagged spellbook from a rod for display")
    display = smith_cave(41)
    _place(rom, display, f"""
        push {{r4-r7, lr}}
        adds r7, r3, #0
        bl {identify:#x}
        adds r4, r3, #0
        adds r3, r7, #0
        cmp r4, #0
        beq ordinary
        sub sp, #96
        movs r0, #22
        bl 0x0805fc58
        mov r2, sp
        movs r0, #0
        str r0, [r2, #4]
        str r0, [r2, #8]
        str r0, [r2, #12]
        movs r0, #2
        strh r0, [r2]
        strh r4, [r2, #2]
        movs r0, #40
        movs r1, #32
        movs r3, #8
        bl 0x0805fc58
        ldr r5, =412
        muls r4, r5
        ldr r6, =0x0843167e     @ English name slot
        adds r4, r4, r6
        add r0, sp, #16
        movs r6, #31
    name:
        ldrh r1, [r4]
        cmp r1, #0
        beq end_name
        strh r1, [r0]
        adds r4, #2
        adds r0, #2
        subs r6, #1
        bne name
    end_name:
        ldr r1, =0xfffd
        strh r1, [r0]
        add r0, sp, #16
        movs r1, #7
        movs r2, #3
        bl 0x08019f44
        add sp, #96
        pop {{r4-r7, pc}}
    ordinary:
        bl 0x0805fc58
        pop {{r4-r7, pc}}
        .ltorg
    """, "show the bound book icon, spell and level on this rod")
    hook(rom, 0x814be, display, _bl(0x814be, 0x5fc58).hex(), "identify a bound rod on inspection")
    # A seven-pixel open book sits in the empty lower corner of a rod's tile.
    art = cave(19) + 152
    sprite = _record()
    book = ("00000000", "ff00ff00", "f1ff11f0", "f31f31f0",
            "f11f11f0", "fffffff0", "000f0000", "00000000")
    tile = _tile([[int(pixel, 16) for pixel in row] for row in book])
    rom.write(art, sprite + tile, "bound rod book icon", expect=bytes(len(sprite) + len(tile)))
    _place(rom, cave(19), f"""
        push {{r0, r1, lr}}
        adds r2, r6, #0
        bl {identify:#x}
        cmp r3, #0
        beq done
        sub sp, #16
        movs r2, #0
        str r2, [sp]
        ldr r3, ={ROM_BASE + art:#x}
        str r3, [sp, #8]
        adds r3, #48
        str r3, [sp, #4]
        adds r3, #{len(sprite) - 48}
        str r3, [sp, #12]
        movs r3, #0
        bl {EMIT & ~1:#x}
        add sp, #16
    done:
        adds r2, r6, #0
        adds r3, r7, #0
        pop {{r0, r1, pc}}
        .ltorg
    """, "mark a bound rod before drawing its normal icon")
    for site in (0x808c0, 0x808f2, 0x80994, 0x809b4, 0x80df2, 0x80e22, 0x80eac, 0x80ece):
        hook(rom, site, cave(19), "321c3b1c", "mark bound rods in bags, weapon slots, storage and trays")


def spellbinding(rom):
    """Bind or recover a compatible spellbook for 10 gold with SELECT at the smith's bench."""
    smith_inputs(rom, BINDING)
    bound_rod_detail(rom)

    message(rom, cave(141), ["Set a rod and book on trays.", f"Press Select to bind. {FEE}G."], dialogue=True)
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

    # One classifier drives the bench prompt and transaction. It returns a
    # message index in r0, the rod in r1 and the book or recovery slot in r2.
    classify = smith_cave(72)
    _place(rom, classify, f"""
        push {{r4-r7, lr}}
        ldr r1, [r0]
        cmp r1, #6
        bne ordinary
        ldr r1, [r0, #0x18]
        cmp r1, #16
        bne ordinary
        ldr r1, [r0, #0x1c]
        cmp r1, #22
        bne ordinary
        ldr r1, [r0, #0x28]
        movs r2, #3
        tst r1, r2
        bne ordinary
        ldr r1, =0x104
        adds r3, r0, r1
        movs r4, #0             @ rod
        movs r5, #0             @ book
        movs r6, #0             @ first empty tray
        movs r7, #3
    scan:
        ldrh r0, [r3]
        cmp r0, #0
        bne occupied
        cmp r6, #0
        bne next
        adds r6, r3, #0
        b next
    occupied:
        cmp r0, #2
        bne ordinary
        ldrh r0, [r3, #2]
        ldr r1, =746
        cmp r0, r1
        bhi ordinary
        ldr r1, =412
        muls r0, r1
        ldr r1, =0x084317b4
        ldrh r0, [r0, r1]
        cmp r0, #5
        bne book
        cmp r4, #0
        bne ordinary
        adds r4, r3, #0
        b next
    book:
        cmp r0, #9
        bne ordinary
        cmp r5, #0
        bne ordinary
        adds r5, r3, #0
    next:
        adds r3, #16
        subs r7, #1
        bne scan
        cmp r4, #0
        beq ordinary
        ldrb r0, [r4, #8]
        cmp r0, #0
        bne unidentified
        ldrh r0, [r4, #10]
        ldr r1, ={TAG+266}
        subs r0, r0, r1
        cmp r0, #125
        bhi no_tag
        movs r7, #1
    no_tag:
        cmp r5, #0
        bne check_book
        cmp r7, #0
        beq add_book
        adds r5, r6, #0
        movs r7, #3
        b funds
    check_book:
        ldrb r0, [r5, #8]
        cmp r0, #0
        bne unidentified
        ldrh r0, [r5, #2]
        bl {addr(59):#x}
        cmp r0, #0
        beq incompatible
        adds r7, #1
    funds:
        bl 0x0805b04c
        cmp r0, #{FEE}
        blo poor
        adds r0, r7, #0
        b done
    ordinary:
        movs r0, #0
        b done
    add_book:
        movs r0, #4
        b done
    unidentified:
        movs r0, #5
        b done
    incompatible:
        movs r0, #6
        b done
    poor:
        movs r0, #7
    done:
        adds r1, r4, #0
        adds r2, r5, #0
        pop {{r4-r7, pc}}
        .ltorg
    """, "classify rods and books across all three trays")

    piece(rom, 129, f"""
        push {{r0-r7, lr}}
        ldr r4, =0x03001444
        ldrh r1, [r4]
        cmp r1, #0
        beq finish
        ldr r2, [r3]
        cmp r2, #6
        bne finish
        ldr r2, =0x626
        movs r5, #0
        strh r5, [r3, r2]       @ dismiss the last receipt on the next input
        movs r2, #4
        tst r1, r2
        beq finish
        adds r0, r3, #0
        bl {ROM_BASE+classify:#x}
        cmp r0, #1
        blo finish
        cmp r0, #3
        bhi finish              @ allow ordinary Select inspection
        ldrh r3, [r4]
        movs r5, #4
        bics r3, r5
        strh r3, [r4]
        adds r6, r0, #0         @ transaction: bind, swap or recover
        adds r4, r1, #0
        adds r5, r2, #0
        movs r0, #{FEE}
        bl 0x0807bdbc
        ldrh r7, [r4, #10]
        ldr r0, ={TAG}
        subs r7, r7, r0
        ldr r2, [r4, #12]
        movs r1, #0
        cmp r6, #3
        beq install
        ldrh r1, [r5, #2]
        adds r1, r1, r0
        ldr r0, [r5, #4]
        b store
    install:
        movs r0, #0
    store:
        strh r1, [r4, #10]
        str r0, [r4, #12]
        movs r0, #0
        str r0, [r5]
        str r0, [r5, #4]
        str r0, [r5, #8]
        str r0, [r5, #12]
        cmp r6, #1
        beq success
        movs r0, #2
        strh r0, [r5]
        strh r7, [r5, #2]
        str r2, [r5, #4]
    success:
        ldr r1, =0x03006590
        ldr r1, [r1]
        ldr r2, =0x624
        adds r1, r1, r2
        adds r6, #7
        strh r6, [r1]
        movs r0, #90
        strh r0, [r1, #2]
        movs r0, #0x63
        bl 0x08058588
    finish:
        pop {{r0-r7}}
        pop {{r2}}
        ldr r1, [r3]
        ldr r4, =0x03001444
        bx r2
        .ltorg
    """, "confirm a binding from the tray under the cursor")
    hook(rom, 0x7f8ec, cave(129), "19680e4c", "smith SELECT service")

    # Add two halfwords to the NPC menu allocation for transient feedback.
    rom.w32(0x84804, 0x628, "space for smith confirmation", expect=0x624)
    _place(rom, cave(131)+64, """
        movs r0, #0
        str r0, [r1]
        ldr r2, =0x624
        str r0, [r1, r2]
        bx lr
        .ltorg
    """, "initialize smith confirmation")
    hook(rom, 0x847fc, cave(131)+64, "00200860", "clear smith message on entry")

    prompts = [
        f"Select to bind  {FEE}G", f"Select to swap  {FEE}G", f"Select to unbind  {FEE}G",
        "Add a spellbook to a tray", "Identify the gear first", "Cannot use this spellbook",
        f"Need {FEE}G in bag or bank", "Spell bound to rod", "Spell swapped", "Spellbook recovered",
    ]
    glyph = {ch: n for n, ch in CHARS.items()}
    glyph.update({str(n): 0x41 + n for n in range(10)})
    blob = bytearray(4 * len(prompts))
    offset = (len(rom.data) + 3) & ~3
    for i, prompt in enumerate(prompts):
        assert len(prompt) <= 28
        struct.pack_into("<I", blob, i * 4, ROM_BASE + offset + len(blob))
        units = [glyph[ch] for ch in prompt] + [0xfffd]
        blob.extend(struct.pack(f"<{len(units)}H", *units))
    blob.extend(bytes(-len(blob) % 4))
    rom.write(len(rom.data), bytes(offset-len(rom.data))+blob, "smith action labels", expect=b"")
    display = smith_cave(97)
    _place(rom, display, f"""
        push {{r0-r6, lr}}
        ldr r0, =0x03006590
        ldr r0, [r0]
        ldr r1, [r0]
        cmp r1, #6
        bne native
        ldr r1, [r0, #0x18]
        cmp r1, #16
        bne native
        ldr r1, =0x624
        adds r4, r0, r1
        ldrh r2, [r4, #2]
        cmp r2, #0
        beq classify
        subs r2, #1
        strh r2, [r4, #2]
        ldrh r0, [r4]
        b draw
    classify:
        bl {ROM_BASE+classify:#x}
        cmp r0, #0
        beq native
    draw:
        subs r0, #1
        lsls r0, r0, #2
        ldr r1, ={ROM_BASE+offset:#x}
        ldr r4, [r1, r0]
        adds r0, r4, #0
        ldr r3, =0x0801a1c9
        bl via
        lsrs r0, r0, #1
        movs r1, #15
        subs r1, r1, r0
        adds r0, r4, #0
        movs r2, #18
        ldr r3, =0x08019f45
        bl via
        add sp, #16
        pop {{r4-r6, pc}}
    native:
        pop {{r0-r3}}
        bl 0x0805ffc0
        pop {{r4-r6, pc}}
    via:
        bx r3
        .ltorg
    """, "show the binding action or result at the bench")
    hook(rom, 0x82ab2, display, _bl(0x82ab2, 0x5ffc0).hex(), "smith contextual footer")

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
