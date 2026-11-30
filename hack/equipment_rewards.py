"""Campaign boss crafting and kill EXP equipment for the USA ROM."""
import struct

from hack.boss_recipes import BOSSES, CHARGE, FIRE, MATERIALS
from hack.newweapons import _encode
from hack.patches import ROM_BASE, _bl, _place
from ss2data import NAMES_LEN, TABLES
from ss2text import CHARS

PART = 73
EXTRA_PART = 100
CINDER_ROD = 196
QUICK_CINDER, WARD_CINDER = 415, 416


def smith_cave(index):
    base, stride, _ = TABLES["gloves"]
    return base + index * stride + 0x7c


def cave(index):
    """Unused language slots of empty body armour records, within Thumb call range."""
    base, stride, _ = TABLES["armor"]
    return base + index * stride + 0x7c


def piece(rom, index, asm, note):
    off = cave(index)
    base = off - 0x7c
    if any(rom.orig[base:base + TABLES["armor"][1]]):
        raise ValueError(f"armour record {index} is occupied")
    return _place(rom, off, asm, note)


def hook(rom, site, to, original, note):
    if abs(to - site - 4) >= 0x400000:
        raise ValueError(f"{note}: Thumb call out of range")
    rom.write(site, _bl(site, to), note, expect=bytes.fromhex(original))


def copy_item(rom, table, source, target, name, bonuses=None, bonus_offset=None):
    base, stride, _ = TABLES[table]
    src, dst = base + source * stride, base + target * stride
    if any(rom.data[dst:dst + stride]):
        raise ValueError(f"{table}[{target}] already used")
    stats = bytearray(rom.data[src + NAMES_LEN:src + stride])
    if bonuses is not None:
        struct.pack_into("<6h", stats, bonus_offset, *bonuses)
        set_id_offset = len(stats) - (4 if table == "gloves" else 2)
        struct.pack_into("<H", stats, set_id_offset, 0)
    rom.write(dst + 0x3e, _encode(name), name)
    rom.write(dst + NAMES_LEN, stats, name + " attributes")


def message(rom, offset, lines, *, dialogue=False):
    chars = {char: code for code, char in CHARS.items()}
    chars.update({str(n): 0x41 + n for n in range(10)})
    chars["/"] = 0x4b
    chars["?"] = 0x3c
    # Private placeholders expanded before the native font sees trophy text.
    chars.update({chr(0xe000 + i): 0x6000 + i for i in range(16)})
    units = [0, 1]
    for line in lines:
        units.extend(chars[ch] for ch in line)
        units.append(0xffff)
    if dialogue:
        # Native speech boxes always contain two lines and exactly one break.
        if len(lines) == 2:
            units.pop()
        elif len(lines) != 1:
            raise ValueError("scene dialogue needs one or two lines")
    units.append(0xfffd)
    data = struct.pack(f"<{len(units)}H", *units)
    if offset == len(rom.data):
        data += bytes(-len(data) % 4)
        rom.write(offset, data, "extended English item text", expect=b"")
    else:
        rom.write(offset, data, "English smith or item text", expect=bytes(len(data)))


def item_description(rom, index, offset, lines):
    # Extended description IDs used only by the new/edited records. The
    # entries are independent when building with --only or --skip.
    if rom.data[0x6c46:0x6c4a] != _bl(0x6c46, cave(135)):
        piece(rom, 135, f"""
            lsls r0, r4, #16
            lsrs r0, r0, #16
            ldr r2, =0x7000
            cmp r0, r2
            blo done
            subs r2, r0, r2
            cmp r2, #{len(BOSSES)}
            bhi done
            adds r0, r2, #0
            ldr r1, ={ROM_BASE + cave(135) + 64:#x}
        done:
            bx lr
            .ltorg
        """, "resolve custom item descriptions")
        hook(rom, 0x6c46, cave(135), "04482040", "look up custom item text")
    message(rom, offset, lines)
    rom.w32(cave(135) + 64 + index * 4, ROM_BASE + offset, "description pointer", expect=0)
    return 0x7000 + index


# Both optional smith features use the same entry and payment checks.
FORGING, BINDING = 1, 2


def smith_inputs(rom, feature):
    flags = cave(137) + 244
    enabled = rom.u8(flags)
    rom.w8(flags, enabled | feature, "enabled smith services", expect=enabled)
    if enabled:
        return
    piece(rom, 137, f"""
        push {{r1-r3, lr}}
        ldr r2, ={ROM_BASE + flags:#x}
        ldrb r2, [r2]
        ldrh r0, [r1]
        cmp r0, #9
        beq accepted
        cmp r0, #2
        beq weapon
        cmp r0, #1
        bne reject
        movs r3, #1
        tst r2, r3
        beq reject
        ldrh r0, [r1, #2]
        cmp r0, #{PART}
        beq accepted
        subs r0, #{EXTRA_PART}
        cmp r0, #{len(BOSSES) - 2}
        bls accepted
        b reject
    weapon:
        ldrh r0, [r1, #2]
        cmp r0, #{CINDER_ROD}
        bne binding_only
        movs r3, #1
        tst r2, r3
        bne accepted
    binding_only:
        movs r3, #2
        tst r2, r3
        beq reject
        ldrh r0, [r1, #2]
        ldr r3, =746
        cmp r0, r3
        bhi reject
        ldr r3, =412
        muls r0, r3
        ldr r3, =0x084317b4
        ldrh r0, [r0, r3]
        cmp r0, #5
        beq accepted
        cmp r0, #9
        beq accepted
    reject:
        movs r0, #0
        b done
    accepted:
        movs r0, #9
    done:
        cmp r0, #9
        pop {{r1-r3, pc}}
        .ltorg
    """, "items accepted on the smith bench")
    hook(rom, 0x7c24a, cave(137), "08880928", "carry smith materials to bench")
    # Returns zero for an invalid offering, one for native ore recipes,
    # or the packed output record header for one of the boss recipes.
    piece(rom, 138, f"""
        push {{r4-r7, lr}}
        ldr r1, [r0]
        ldr r2, ={CINDER_ROD << 16 | 2}
        cmp r1, r2
        bne generic
        ldr r2, ={ROM_BASE + flags:#x}
        ldrb r2, [r2]
        movs r3, #1
        tst r2, r3
        beq invalid
        bl {ROM_BASE + smith_cave(64):#x}
        b done
    generic:
        movs r1, #3
        movs r4, #0             @ sum of per-ore keys (base four)
        movs r5, #0             @ boss index plus one
    scan:
        ldrh r2, [r0]
        ldrh r3, [r0, #2]
        cmp r2, #9
        bne part
        cmp r3, #4
        bhi invalid
        lsls r3, r3, #1
        movs r2, #1
        lsls r2, r3
        adds r4, r4, r2
        b next
    part:
        cmp r2, #1
        bne invalid
        cmp r5, #0
        bne invalid
        movs r5, #1
        cmp r3, #{PART}
        beq next
        subs r3, #{EXTRA_PART}
        cmp r3, #{len(BOSSES)-2}
        bhi invalid
        adds r5, r3, #2
    next:
        adds r0, #16
        subs r1, #1
        bne scan
        movs r0, #1
        cmp r5, #0
        beq done                @ ordinary three-ore recipe
        ldr r2, ={ROM_BASE + flags:#x}
        ldrb r2, [r2]
        tst r0, r2
        beq invalid
        subs r5, #1
        movs r2, #12
        muls r2, r5
        ldr r3, ={ROM_BASE + cave(147):#x}
        adds r3, r3, r2
        movs r2, #3
    match:
        ldrh r1, [r3]
        cmp r1, r4
        beq found
        adds r3, #4
        subs r2, #1
        bne match
        b invalid
    found:
        ldrh r0, [r3, #2]       @ high nibble type, low twelve bits item ID
        lsrs r1, r0, #12
        lsls r0, r0, #20
        lsrs r0, r0, #4
        orrs r0, r1
        b done
    invalid:
        movs r0, #0
    done:
        pop {{r4-r7, pc}}
        .ltorg
    """, "classify smith ingredients")
    _place(rom, cave(137) + 128, f"""
        push {{r3, lr}}
        ldr r0, =0x104
        adds r0, r3, r0
        bl {ROM_BASE + cave(138):#x}
        movs r2, #0
        cmp r0, #0
        beq done
        movs r2, #3
    done:
        pop {{r3, pc}}
        .ltorg
    """, "enable forge payment only for valid ingredients")
    hook(rom, 0x7f8f4, cave(137) + 128, "00220025", "validate smith payment")
    rom.w16(0x7f8f8, 0xe009, "use validated ingredient count", expect=0x2682)


def experience_gear(rom):
    """Wisdom Ring grants 10% kill EXP and the complete Leather Vest Set grants 20%, strongest wins."""
    desc = item_description(rom, 0, cave(136), ["Raises INT.", "Adds 10 percent kill EXP."])
    rom.w16(rom.stat_off("accessories", 4, 0x12), desc, "Wisdom Ring description", expect=0x3c8)
    # All six requirements for this particular set, in the original table order.
    req = rom.stat_off("sets", 29)
    if struct.unpack_from("<6H", rom.data, req) != (65535, 7, 8, 5, 65535, 65535):
        raise ValueError("unexpected Leather Vest Set requirements")
    piece(rom, 56, """
        @ At the original epilogue r4 is the beneficiary and r1 includes the boss multiplier.
        push {r5, r6}
        adds r6, r1, #0
        ldr r0, =0x10c
        adds r2, r4, r0
        ldr r3, =pieces
        movs r5, #3
    check_piece:
        ldr r0, [r2]
        ldr r1, [r3]
        cmp r0, r1
        bne ring
        ldrh r0, [r2, #8]
        ldr r1, =0x100
        cmp r0, r1
        bne ring
        adds r3, #4
        adds r2, #16
        subs r5, #1
        bne check_piece
        movs r1, #5
        b award
    ring:
        ldr r0, =0x14c
        adds r2, r4, r0
        ldr r0, [r2]
        ldr r1, =0x00040006
        cmp r0, r1
        bne done
        ldrh r0, [r2, #8]
        ldr r1, =0x100
        cmp r0, r1
        bne done
        movs r1, #10
    award:
        adds r0, r6, #0
        bl 0x080b8fdc
        adds r6, r6, r0
    done:
        adds r0, r6, #0
        pop {r5, r6}
        pop {r4, r5}
        pop {r1}
        bx r1
        .align 2
    pieces:
        .word 0x00070004, 0x00080003, 0x00050005
        .ltorg
    """, "kill EXP gear")
    hook(rom, 0x1e1a6, cave(56), "081c30bc", "apply best equipped EXP bonus")


def trophy_details(rom):
    # Ordinary consumables have a two-line description. Draw the three bounded
    # recipe lines using the native font and return to the common detail panel.
    off = smith_cave(67)
    count = smith_cave(63)
    _place(rom, count, """
        push {r1-r5, lr}
        lsls r2, r0, #29
        lsrs r2, r2, #29       @ ore ID
        lsrs r3, r0, #3
        movs r4, #1
        ands r3, r4
        adds r3, #1            @ required pieces, 1 or 2
        ldr r1, =0x03003600
        ldr r1, [r1]
        ldr r4, =0x15c
        adds r1, r1, r4
        movs r4, #25
        movs r0, #0
    scan:
        ldrh r5, [r1]
        cmp r5, #9
        bne next
        ldrh r5, [r1, #2]
        cmp r5, r2
        bne next
        adds r0, #1
        cmp r0, r3
        beq done
    next:
        adds r1, #16
        subs r4, #1
        bne scan
    done:
        adds r0, #0x41
        adds r3, #0x41
        cmp r0, r3
        pop {r1-r5, pc}
        .ltorg
    """, "count carried forge materials up to the required quantity")
    _place(rom, off, f"""
        ldr r1, =0x147001
        cmp r0, r1
        blo ordinary
        ldr r1, ={0x147000 + len(BOSSES):#x}
        cmp r0, r1
        bhi ordinary
        push {{r4-r7, lr}}
        sub sp, #68
        ldr r3, =0x08006e35
        bl resolve
        adds r4, r0, #4
        movs r5, #5
        ldr r6, =0xffff
        ldr r7, =0xfffd
    line:
        movs r0, #1
        str r0, [sp, #64]
        mov r1, sp
    title:
        ldrh r0, [r4]
        adds r4, #2
        cmp r0, r6
        beq show_title
        strh r0, [r1]
        adds r1, #2
        b title
    show_title:
        strh r7, [r1]
        mov r0, sp
        movs r1, #2
        adds r2, r5, #0
        bl 0x08019f44
        mov r1, sp
    copy:
        ldrh r0, [r4]
        adds r4, #2
        cmp r0, r6
        beq draw
        lsrs r2, r0, #12
        cmp r2, #6
        bne literal
        bl {ROM_BASE + count:#x}
        bhs literal
        movs r2, #0
        str r2, [sp, #64]
    literal:
        strh r0, [r1]
        adds r1, #2
        b copy
    draw:
        strh r7, [r1]
        mov r0, sp
        movs r1, #3
        adds r2, r5, #2
        bl 0x08019f44
        ldr r2, [sp, #64]
        cmp r2, #0
        beq next_line
        adr r0, ready
        movs r1, #23
        adds r2, r5, #0
        bl 0x08019f44
    next_line:
        adds r5, #4
        cmp r5, #13
        bls line
        add sp, #68
        pop {{r4-r7}}
        pop {{r0}}
        ldr r0, =0x080818cf
        bx r0
    ordinary:
        ldr r1, =0x08006e35
        bx r1
    resolve:
        bx r3
        .ltorg
        .align 2
    ready:
        .hword 18, 37, 33, 36, 57, 0xfffd    @ Ready
    """, "draw all three forge recipes on inspected trophies")
    hook(rom, 0x81534, off, _bl(0x81534, 0x6e34).hex(), "trophy recipe descriptions")


def boss_forging(rom):
    """Eleven campaign boss trophies, each with three guaranteed smith recipes."""
    smith_inputs(rom, FORGING)
    # The result is a complete native rod with the same requirements as its
    # source. Preserve all item-instance bytes when specializing a bound rod.
    for target, name, fire, charge in ((QUICK_CINDER, "Quick Cinder Rod", 15, 9),
                                       (WARD_CINDER, "Ward Cinder Rod", 35, 3)):
        copy_item(rom, "weapons", 171, target, name, (FIRE, fire, CHARGE, charge, 0, 0), 0x14)
    _place(rom, smith_cave(64), f"""
        push {{r4, lr}}
        ldrb r1, [r0, #8]
        cmp r1, #0
        bne invalid
        ldr r1, [r0, #16]
        ldr r2, ={PART << 16 | 1}
        cmp r1, r2
        bne invalid
        ldr r1, [r0, #32]
        ldr r2, =9              @ Mithril
        ldr r4, ={QUICK_CINDER << 16 | 2}
        cmp r1, r2
        beq check_unlock
        ldr r2, ={4 << 16 | 9}  @ Scale
        ldr r4, ={WARD_CINDER << 16 | 2}
        cmp r1, r2
        bne invalid
    check_unlock:
        ldr r3, =0x0800c815
        bl call_r3
        cmp r0, #0
        beq invalid
        movs r0, #1            @ Goblin Fort, current difficulty
        bl 0x08057ac0
        cmp r0, #0
        beq invalid
        adds r0, r4, #0
        pop {{r4, pc}}
    invalid:
        movs r0, #0
        pop {{r4, pc}}
    call_r3:
        bx r3
        .ltorg
    """, "identify an unlocked Advance Cinder specialization")
    _place(rom, smith_cave(65), f"""
        @ r0 = new header, r1 = output, r2 = trays. Used by preview and payment.
        str r0, [r1]
        ldr r3, ={CINDER_ROD << 16 | 2}
        ldr r0, [r2]
        cmp r0, r3
        bne fresh
        ldr r0, [r2, #4]
        str r0, [r1, #4]
        ldr r0, [r2, #8]
        str r0, [r1, #8]
        ldr r0, [r2, #12]
        str r0, [r1, #12]
        bx lr
    fresh:
        movs r0, #0
        str r0, [r1, #4]
        str r0, [r1, #8]
        str r0, [r1, #12]
        bx lr
        .ltorg
    """, "preserve customized rod and book attributes")
    base, stride, count = TABLES["consumables"]
    assert count == EXTRA_PART
    end = len(rom.data)
    extra_records = (end + 3) & ~3
    assert [boss.part_id for boss in BOSSES] == [PART, *range(count, count + len(BOSSES) - 1)]

    # Original item IDs retain their original records. All new IDs use complete
    # native records above the original image and travel through the same item APIs.
    extension = bytes(extra_records - end + (len(BOSSES) - 1) * stride)
    if end + len(extension) > 0x2000000:
        raise ValueError("boss trophy records exceed GBA cartridge space")
    rom.write(end, extension, "reserve boss trophy records", expect=b"")
    piece(rom, 140, f"""
        ldr r2, ={count * stride:#x}
        cmp r1, r2
        blo original
        ldr r2, ={(count + len(BOSSES) - 1) * stride:#x}
        cmp r1, r2
        bhs original
        ldr r0, ={ROM_BASE + extra_records - count * stride:#x}
        b resolve
    original:
        ldr r0, ={ROM_BASE + base:#x}
    resolve:
        adds r2, r1, r0
        bx lr
        .ltorg
    """, "resolve original or extended consumable record")
    hook(rom, 0x6b86, cave(140), "02480a18", "extended trophy resources")
    trophy_details(rom)
    packed = bytearray()
    for index, boss in enumerate(BOSSES):
        if boss.part_id == PART:
            copy_item(rom, "consumables", 81, PART, boss.part)
            rec = base + PART * stride
        else:
            rec = extra_records + (boss.part_id - count) * stride
            rom.write(rec + 0x3e, _encode(boss.part), boss.part)
            template = base + 81 * stride + NAMES_LEN
            rom.write(rec + NAMES_LEN, rom.data[template:template + stride - NAMES_LEN], boss.part)
        assert len(boss.recipes) == 3 and len({r.ore_key for r in boss.recipes}) == 3
        hints = []
        for recipe in boss.recipes:
            table, offset = ("gloves", 0x10) if recipe.kind == 5 else ("weapons", 0x14)
            bonuses = (*recipe.effects, 0, 0)
            copy_item(rom, table, recipe.template, recipe.item_id, recipe.name, bonuses, offset)
            packed.extend(struct.pack("<HH", recipe.ore_key, recipe.kind << 12 | recipe.item_id))
            fields = []
            for ore in dict.fromkeys(recipe.ores):
                needed = recipe.ores.count(ore)
                owned = chr(0xe000 + ore + 8 * (needed - 1))
                fields.append(f"{MATERIALS[ore]} {owned}/{needed}")
            ingredients = "  ".join(fields)
            # Leave two tiles free at the right edge, including the frame.
            if len(ingredients) > 25:
                ingredients = ingredients.replace("Dark Matter", "Dark M.").replace("Orihalcon", "Ori.")
            assert len(recipe.name) <= 20 and len(ingredients) <= 25
            hints.extend((recipe.name, ingredients))
        size = 2 * (sum(map(len, hints)) + len(hints) + 3)
        offset = rec + 0x7c if size <= NAMES_LEN - 0x7c else len(rom.data)
        desc = item_description(rom, index + 1, offset, hints)
        rom.w16(rec + NAMES_LEN + 0xe, desc, boss.part + " recipes", expect=0x3ad)
    assert len(packed) <= 144  # set detail UI begins at +144
    rom.write(cave(147), packed, "boss recipe table", expect=bytes(len(packed)))

    # These are each encounter's final completion call, after all phases.
    # Finish through the native routine so exits and story flags still advance.
    from hack.adventure import boss_reward_choice
    choose_spoils = boss_reward_choice(rom)
    piece(rom, 57, f"""
        push {{r4, lr}}
        sub sp, #16
        lsls r4, r0, #16
        adds r4, #1
        mov r0, sp
        str r4, [r0]
        movs r1, #0
        str r1, [r0, #4]
        str r1, [r0, #8]
        str r1, [r0, #12]
        bl 0x0805aa50
        cmp r0, #0
        bne done
        @ Ending cutscenes can take control before a floor trophy is reachable.
        lsrs r0, r4, #16
        cmp r0, #108
        blo drop
        mov r0, sp
        bl {ROM_BASE + cave(58) + 96:#x}
        cmp r0, #0
        bne done
    drop:
        ldr r2, =0x03003e98
        ldm r2!, {{r0, r1}}
        mov r2, sp
        bl 0x0806628c
        cmp r0, #0
        bne done
        bl 0x080003f0
        b drop
    done:
        add sp, #16
        lsrs r0, r4, #16
        bl {choose_spoils:#x}
        pop {{r4, pc}}
        .ltorg
    """, "award boss part and finish encounter")
    _place(rom, cave(58) + 96, """
        push {r4, lr}
        adds r4, r0, #0
        ldr r3, =0x03003600
        ldr r3, [r3]
        movs r1, #0x76
        ldrh r1, [r3, r1]
        cmp r1, #5
        bls shelves
        movs r1, #5
    shelves:
        lsls r2, r1, #4
        subs r2, r2, r1
        ldr r1, =0x2ec
        adds r3, r3, r1
        movs r0, #0
    next:
        cmp r0, r2
        bhs full
        ldrh r1, [r3]
        cmp r1, #0
        beq store
        adds r0, #1
        adds r3, #16
        b next
    store:
        adds r1, r4, #0
        bl 0x0805cfe4
        movs r0, #1
        pop {r4, pc}
    full:
        movs r0, #0
        pop {r4, pc}
        .ltorg
    """, "deliver ending trophies to open warehouse slots")
    for index, boss in enumerate(BOSSES):
        entry = cave(57) + 128 + 4 * index
        _place(rom, entry, f"movs r0, #{boss.part_id}\nb {ROM_BASE + cave(57):#x}", boss.name)
        hook(rom, boss.finish_site, entry, _bl(boss.finish_site, 0x56d4c).hex(), boss.part + " reward")
    # SELECT normally inspects the highlighted tray item. When the three
    # ingredients match, inspect a temporary result with the native detail UI.
    # No charge, ingredient removal, inventory write or RNG call occurs here.
    _place(rom, cave(140) + 64, f"""
        push {{r4, r5, lr}}
        sub sp, #16
        adds r4, r0, #0
        ldr r0, [r2]
        cmp r0, #6
        bne inspect
        ldr r0, [r2, #0x18]
        cmp r0, #16
        bne inspect
        ldr r0, =0x104
        adds r0, r0, r2
        adds r5, r0, #0
        bl {ROM_BASE + cave(138):#x}
        cmp r0, #1
        bls inspect
        mov r4, sp
        adds r1, r4, #0
        adds r2, r5, #0
        bl {ROM_BASE + smith_cave(65):#x}
    inspect:
        adds r0, r4, #0
        bl 0x08081498
        add sp, #16
        pop {{r4, r5, pc}}
        .ltorg
    """, "inspect boss forge result before spending")
    hook(rom, 0x82bf8, cave(140) + 64, "fef74efc", "smith recipe preview")

    piece(rom, 58, f"""
        push {{r4, r5, lr}}
        adds r4, r0, #0
        adds r5, r1, #0
        bl {ROM_BASE + cave(138):#x}
        cmp r0, #1
        bls ordinary
        adds r1, r5, #0
        adds r2, r4, #0
        bl {ROM_BASE + smith_cave(65):#x}
        pop {{r4, r5, pc}}
    ordinary:
        adds r0, r4, #0
        adds r1, r5, #0
        bl 0x08083c08
        pop {{r4, r5, pc}}
        .ltorg
    """, "boss forge results")
    hook(rom, 0x7f74a, cave(58), "04f05dfa", "resolve boss recipe before the ordinary forge")


PATCHES = {"experience_gear": (experience_gear, False), "boss_forging": (boss_forging, False)}
