"""Optional opening and dungeon encounters for the USA game."""
import struct

from hack.equipment_rewards import cave, copy_item, hook, message
from hack.patches import ROM_BASE, _bl, _place


def address(slot):
    return ROM_BASE + cave(slot)


# Unused European language slots in the USA armor table. Keep the English and
# Japanese names and all stat data intact. _place and write check every byte.
TEXT_BASE = 0x7100
TEXT_SLOTS = 62


def scene_text(rom, index, lines):
    if not 0 <= index < TEXT_SLOTS:
        raise ValueError("scene text index outside reserved pointer table")
    if rom.data[0x6c4a:0x6c4e] != _bl(0x6c4a, cave(0)):
        _place(rom, cave(0), f"""
            ldr r2, ={TEXT_BASE}
            subs r2, r0, r2
            cmp r2, #{TEXT_SLOTS - 1}
            bhi original
            ldr r1, ={address(1):#x}
            adds r0, r2, #0
        original:
            lsls r0, r0, #2
            adds r0, r0, r1
            bx lr
            .ltorg
        """, "resolve added scene dialogue")
        hook(rom, 0x6c4a, cave(0), "80004018", "additional dialogue slots")
    offset = len(rom.data)
    message(rom, offset, lines, dialogue=True)
    rom.w32(cave(1) + 4 * index, ROM_BASE + offset, "scene dialogue pointer", expect=0)
    return TEXT_BASE + index


def opening_skip(rom):
    """Choose whether to play the tutorial, tournament and first royal audience."""
    prompt = scene_text(rom, 0, ["Play the full opening?", "No skips past the King."])
    _place(rom, cave(2), f"""
        push {{r4, lr}}
        ldr r0, =0x030028f0
        ldr r0, [r0]
        movs r1, #2
        tst r0, r1
        bne play
        ldr r0, ={prompt}
        bl 0x080577e4
        cmp r0, #0
        bne play
        @ Same completion byte and 9 EXP as the tutorial Paste and departure.
        bl 0x0803e4d4
        ldr r0, =0x03003600
        ldr r0, [r0]
        movs r1, #9
        bl 0x0801e1cc
        ldr r0, =0x03005e44
        ldr r0, [r0]
        ldr r1, =0x1c8
        ldrb r2, [r0, r1]
        movs r3, #1
        orrs r2, r3
        strb r2, [r0, r1]
        bl 0x0800caec
        movs r0, #0
        movs r1, #2
        bl 0x0802a0e4
        pop {{r4}}
        pop {{r0}}
        ldr r0, =0x0803e3df
        bx r0
    play:
        bl 0x08002164
        pop {{r4, pc}}
        .ltorg
    """, "offer the normal introduction or set up the playable throne room")
    hook(rom, 0x3de7c, cave(2), _bl(0x3de7c, 0x2164).hex(), "offer opening choice")


# One accessory, native stat food and a forge ore per campaign boss.
# The accessory is worn normally. Stat foods use the native permanent bonus.
SPOILS = (
    (17, "Ruby Charm", 8, "Power Wine", 0, "Mithril"),
    (22, "Emerald Charm", 10, "Energy Bread", 0, "Mithril"),
    (4, "Wisdom Ring", 11, "Bright Honey", 2, "Dark Matter"),
    (18, "Sapphire Charm", 11, "Bright Honey", 0, "Mithril"),
    (20, "Pearl Charm", 9, "Quick Chicken", 1, "Orihalcon"),
    (19, "Topaz Charm", 10, "Energy Bread", 1, "Orihalcon"),
    (16, "Diamond Charm", 8, "Power Wine", 2, "Dark Matter"),
    (21, "Onyx Charm", 9, "Quick Chicken", 2, "Dark Matter"),
    (40, "Burning Ring", 8, "Power Wine", 1, "Orihalcon"),
    (45, "Psychic Pendant", 11, "Bright Honey", 2, "Dark Matter"),
    (12, "Chaos Ring", 10, "Energy Bread", 2, "Dark Matter"),
)
FOOD_STATS = {8: "STR", 9: "DEX", 10: "VIT", 11: "INT"}


def boss_reward_choice(rom):
    from hack.boss_recipes import BOSSES
    if len(BOSSES) != len(SPOILS):
        raise ValueError("each campaign boss needs a spoils row")
    rows = bytearray()
    for i, (acc, gear, food, meal, ore, material) in enumerate(SPOILS):
        q = scene_text(rom, 12 + i * 2, [f"Take {gear}?", "No for food or forge ore."])
        scene_text(rom, 13 + i * 2, [f"{meal} for 1 {FOOD_STATS[food]}?", f"No takes {material}."])
        rows.extend(struct.pack("<HBBBxxx", q, acc, food, ore))
    rom.write(cave(4), rows, "campaign spoils", expect=bytes(len(rows)))
    bag = scene_text(rom, 34, ["Reward added to your bag."])
    shelf = scene_text(rom, 35, ["Reward sent to storage."])
    overflow = scene_text(rom, 36, ["Bag and storage full.", "Gain one free stat point."])
    _place(rom, cave(3), f"""
        push {{r4-r6, lr}}
        sub sp, #16
        ldr r1, =0x030028f0
        ldr r1, [r1]
        movs r2, #2
        tst r1, r2
        bne finish
        cmp r0, #73
        beq first
        subs r0, #99
        b row
    first:
        movs r0, #0
    row:
        lsls r0, r0, #3
        ldr r4, ={address(4):#x}
        adds r4, r4, r0
        ldrh r0, [r4]
        bl 0x080577e4
        cmp r0, #0
        beq second
        movs r5, #6
        ldrb r6, [r4, #2]
        b give
    second:
        ldrh r0, [r4]
        adds r0, #1
        bl 0x080577e4
        cmp r0, #0
        beq ore
        movs r5, #1
        ldrb r6, [r4, #3]
        b give
    ore:
        movs r5, #9
        ldrb r6, [r4, #4]
    give:
        lsls r6, r6, #16
        orrs r6, r5
        str r6, [sp]
        movs r0, #0
        str r0, [sp, #8]
        str r0, [sp, #12]
        cmp r5, #9
        bne attr
        movs r0, #100
    attr:
        str r0, [sp, #4]
        mov r0, sp
        bl 0x0805aa50
        cmp r0, #0
        bne in_bag
        mov r0, sp
        bl {address(58)+96:#x}
        cmp r0, #0
        bne stored
        ldr r0, =0x03003600
        ldr r0, [r0]
        ldrh r1, [r0, #0x26]
        ldr r2, =0xffff
        cmp r1, r2
        beq finish
        adds r1, #1
        strh r1, [r0, #0x26]
        ldr r0, ={overflow}
        b receipt
    stored:
        ldr r0, ={shelf}
        b receipt
    in_bag:
        ldr r0, ={bag}
    receipt:
        bl 0x080574e8
    finish:
        bl 0x08056d4c
        add sp, #16
        pop {{r4-r6, pc}}
        .ltorg
    """, "choose one bonus after delivering the campaign trophy")
    return address(3)


# Native room initializer call, dungeon, walkable meeting point, ore ID.
# Only the second room gets a roll. Several of these callbacks serve later rooms too.
MARKETS = (
    (0x8c8d8, 1, 104, 400, 0), (0x8cad8, 2, 448, 280, 0),
    (0x8d174, 4, 416, 216, 1), (0x8d94c, 6, 296, 320, 1),
    (0x8db68, 7, 64, 224, 2), (0x8e544, 10, 144, 450, 2),
)
# (Name, asking price, forge grade), ordered by native material ID.
# The town shop pays 100G, 500G and 800G for these grades respectively.
ORE_OFFERS = (("Mithril", 150, 10), ("Orihalcon", 600, 20), ("Dark Matter", 1000, 40))


def traveling_merchant(rom):
    """The tutorial guide sometimes sells rare ore and exclusive Trail Gloves in dungeons."""
    # SpendInventoryCurrency also serves the warehouse menu. In the field
    # there is no menu, so use the character's bank directly on its bank leg.
    _place(rom, cave(8), """
        cmp r1, #0
        beq field
        ldr r0, [r1]
        cmp r0, #4
        bx lr
    field:
        cmp r1, #4
        bx lr
    """, "choose the real bank when no inventory menu is open")
    hook(rom, 0x7be50, cave(8), "08680428", "check for an open warehouse menu")
    gloves, glove_price = 174, 240
    copy_item(rom, "gloves", 0, gloves, "Trail Gloves", (7, 15, 5, 10, 0, 0), 0x10)
    glove_prompt = scene_text(rom, 1, [f"Trail Gloves  {glove_price}G?", "Faster walk and 10 HP."])
    for i, (ore, price, grade) in enumerate(ORE_OFFERS):
        scene_text(rom, 2 + i, [f"Buy {ore}  {price}G?", "No to leave the shop."])
    bought = scene_text(rom, 5, ["Sold. Check your bag."])
    broke = scene_text(rom, 6, ["You need more gold."])
    full = scene_text(rom, 7, ["Make room in your bag."])
    table = bytearray(11 * 8)
    for site, area, x, y, ore in MARKETS:
        struct.pack_into("<HHHxx", table, area * 8, x, y, ore)
        hook(rom, site, cave(6), _bl(site, 0x26e90).hex(), "roll for the guide on room entry")
    offers = address(5) + len(table)
    for _, price, grade in ORE_OFFERS:
        table.extend(struct.pack("<HH", price, grade))
    rom.write(cave(5), bytes(table), "traveling merchant meeting places", expect=bytes(len(table)))
    _place(rom, cave(6), f"""
        push {{r4-r5, lr}}
        bl 0x08026e90
        adds r5, r0, #0
        ldr r0, =0x030028f0
        ldr r0, [r0]
        movs r1, #2
        tst r0, r1
        bne done
        ldr r4, =0x03005e44
        ldr r4, [r4]
        ldr r0, [r4, #0x40]
        cmp r0, #1
        bne done
        ldr r0, [r4, #0x54]
        ldr r1, =0x7fff
        ands r0, r1
        cmp r0, r1
        beq done
        bl 0x0800086c
        movs r1, #3
        tst r0, r1
        bne done
        ldrh r0, [r4]
        lsls r0, r0, #3
        ldr r1, ={address(5):#x}
        adds r4, r1, r0
        ldrh r1, [r4]
        ldrh r2, [r4, #2]
        movs r0, #15             @ the NPC on the tutorial road
        bl 0x0802887c
        adds r4, r0, #0
        movs r1, #0
        bl 0x08028fa0
        adds r0, r4, #0
        movs r1, #20             @ standing guide from the tutorial road
        bl 0x08029258
        adds r0, r4, #0
        movs r1, #8
        movs r2, #5
        bl 0x0805745c
        adds r0, r4, #0
        ldr r1, ={address(7)+1:#x}
        bl 0x080574a8
    done:
        adds r0, r5, #0
        pop {{r4-r5, pc}}
        .ltorg
    """, "place the guide on one run in four")
    _place(rom, cave(7), f"""
        push {{r4-r6, lr}}
        sub sp, #16
        bl 0x0800cb00
        cmp r0, #0
        bne done
        bl 0x0800cad8
        ldr r6, =0x03003e3c
        ldr r0, [r6]
        movs r1, #1
        orrs r0, r1
        str r0, [r6]
        ldr r0, ={glove_prompt}
        bl 0x080577e4
        cmp r0, #0
        beq offer_ore
        movs r4, #{glove_price}
        ldr r0, ={(gloves << 16) | 5:#x}
        movs r1, #0
        b order
    offer_ore:
        ldr r0, =0x03005e44
        ldr r0, [r0]
        ldrh r0, [r0]
        lsls r0, r0, #3
        ldr r1, ={address(5)+4:#x}
        ldrh r5, [r1, r0]
        ldr r0, ={TEXT_BASE+2}
        adds r0, r0, r5
        bl 0x080577e4
        cmp r0, #0
        beq unlock
        lsls r0, r5, #2
        ldr r1, ={offers:#x}
        adds r1, r1, r0
        ldrh r4, [r1]
        ldrh r1, [r1, #2]
        lsls r0, r5, #16
        adds r0, #9
    order:
        str r0, [sp]
        str r1, [sp, #4]
        movs r0, #0
        str r0, [sp, #8]
        str r0, [sp, #12]
        bl 0x0805b04c
        cmp r0, r4
        blo poor
        mov r0, sp
        bl 0x0805aa50
        cmp r0, #0
        beq no_room
        adds r0, r4, #0
        bl 0x0807bdbc
        ldr r0, ={bought}
        b tell
    poor:
        ldr r0, ={broke}
        b tell
    no_room:
        ldr r0, ={full}
    tell:
        bl 0x080574e8
    unlock:
        ldr r0, [r6]
        movs r1, #1
        bics r0, r1
        str r0, [r6]
        bl 0x0800caec
    done:
        add sp, #16
        pop {{r4-r6, pc}}
        .ltorg
    """, "sell exclusive gloves or regional forge ore using bag and bank gold")


PATCHES = {"opening_skip": (opening_skip, False), "traveling_merchant": (traveling_merchant, False)}
