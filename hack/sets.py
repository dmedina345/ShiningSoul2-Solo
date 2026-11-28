"""New set effects: utility bonuses on the equipment sets.

Wearing a matching armour, helmet and glove (or shield) gives a set bonus of up to three effects.  The
168 set records usually give stats, defence and resistances. Use their free effect places first,
then apply an additional triple when the native matcher finds a completed set. The set detail
panel shows those extra effects while R is held. Earlier additions include:

    cloth (INT) sets      max SP, later SP regeneration and cheaper spells
    vest (DEX) sets       walk speed
    leather-to-chain sets max HP
    metal (DEF) sets      max HP
    archer sets           faster charge-up and walk speed
    ninja sets            walk speed
    elemental sets        one fitting effect each (fire: charge-up, ice: max SP, lightning: walk speed,
                          light: max HP, poison: life leech)

One existing number changes: the Kitty Set's item find goes from +1 (not noticeable) to +6.

A set record is six language name slots, then six piece ids (weapon, helmet, armour, glove, accessory,
one more; 0xFFFF = not needed) and three (effect type, amount) pairs.  Sets with the same name are the
glove / shield / class variants of one set and get the same additions.
"""
import struct

from hack.equipment_rewards import cave, hook, message
from hack.patches import _bl, _place

SETS, S_STRIDE, S_COUNT = 0x4DCB14, 0x18C, 168
NAME_SLOT_EN, STATS_OFF = 0x3E, 0x174
BONUS_OFF = STATS_OFF + 12          # after the six piece ids

MAX_HP, MAX_SP, WALK, SP_COST, LEECH, SP_REGEN, CHARGE, FIND = 5, 6, 7, 23, 24, 29, 30, 35

# set name -> effects to add in its empty places
ADD = {
    # cloth, INT only
    "Cotton Set": [(MAX_SP, 5)],
    "Silk Set":   [(MAX_SP, 10)],
    "Mage Set":   [(MAX_SP, 15), (SP_REGEN, 1)],
    "Mystic Set": [(MAX_SP, 20), (SP_REGEN, 1)],
    "Magic Set":  [(MAX_SP, 25), (SP_COST, -1)],
    "Saint Set":  [(MAX_SP, 20), (SP_REGEN, 2)],
    "Priest Set": [(SP_REGEN, 1)],
    "Dark Set":   [(CHARGE, 3)],
    "Necro Set":  [(CHARGE, 5)],
    # vests, DEX only
    "Leather Vest Set": [(WALK, 30)],
    "Studded Vest Set": [(WALK, 40)],
    "Middle Vest Set":  [(WALK, 50)],
    "Chain Vest Set":   [(WALK, 60)],
    # light armour, DEF + DEX
    "Leather Set": [(MAX_HP, 10)],
    "Studded Set": [(MAX_HP, 15)],
    "Half Set":    [(MAX_HP, 20)],
    "Ring Set":    [(MAX_HP, 25)],
    "Splint Set":  [(MAX_HP, 30)],
    "Banded Set":  [(MAX_HP, 35)],
    "Chain Set":   [(MAX_HP, 40)],
    # metal, DEF only
    "Bronze Set": [(MAX_HP, 20)],
    "Brass Set":  [(MAX_HP, 30)],
    "Steel Set":  [(MAX_HP, 40)],
    "Plate Set":  [(MAX_HP, 50)],
    "Heavy Set":  [(MAX_HP, 70)],
    # archer and ninja
    "Elven Set":    [(CHARGE, 4), (WALK, 20)],
    "Sniper Set":   [(CHARGE, 6), (WALK, 30)],
    "Hunter's Set": [(CHARGE, 8), (WALK, 40)],
    "Ninja Set":    [(WALK, 40)],
    "Shinobi Set":  [(WALK, 60)],
    # monster-part and elemental sets
    "Scale Set":     [(MAX_HP, 10)],
    "Lizard Set":    [(MAX_HP, 20)],
    "Crocodile Set": [(MAX_HP, 30)],
    "Dragon Set":    [(MAX_HP, 40)],
    "Flame Set":     [(CHARGE, 2)],
    "Burning Set":   [(CHARGE, 4)],
    "Phoenix Set":   [(CHARGE, 6)],
    "Ice Set":       [(MAX_SP, 10)],
    "Frost Set":     [(MAX_SP, 20)],
    "Blizzard Set":  [(MAX_SP, 30)],
    "Thunder Set":   [(WALK, 20)],
    "Plasma Set":    [(WALK, 30)],
    "Spark Set":     [(WALK, 40)],
    "Celestial Set": [(MAX_HP, 15)],
    "Lunar Set":     [(MAX_HP, 25)],
    "Solar Set":     [(MAX_HP, 35)],
    "Poison Set":    [(LEECH, 2)],
    "Nox Set":       [(LEECH, 3)],
    "Deadly Set":    [(LEECH, 4)],
    # one-offs
    "Force Set":    [(MAX_HP, 30)],
    "Mithril Set":  [(WALK, 40)],
    "Glorious Set": [(MAX_SP, 30), (FIND, 6)],
    "Demon Set":    [(MAX_HP, 40)],
}
# set name -> (effect type, old amount, new amount)
CHANGE = {"Kitty Set": (FIND, 1, 6)}


# Native set records have exactly three displayed modifiers. The USA game
# leaves the European-language name slots empty. Store extra modifier triples
# at +0x100 and apply them only when the native equipment matcher succeeds.
EXTRA_OFF = 0x100
SP_HIT = 25
EXTRA = {
    "Knight Set": [(MAX_HP, 60), (CHARGE, 5)],
    "Witch's Set": [(SP_COST, -2), (MAX_SP, 40)],
    "Robin's Set": [(CHARGE, 9), (FIND, 8)],
    "Ryujin's Set": [(MAX_HP, 65), (CHARGE, 7)],
    "Holy Set": [(SP_REGEN, 3), (MAX_SP, 35)],
    "Mercenary Set": [(WALK, 35), (FIND, 10)],
    "Darkness Set": [(SP_HIT, 2), (CHARGE, 7)],
    "Fuuma's Set": [(WALK, 45), (FIND, 8)],
    "Bone Set": [(MAX_HP, 10)],
    "Skeletal Set": [(MAX_HP, 15)],
    "Ivory Set": [(MAX_HP, 25), (CHARGE, 2)],
    "Fiend Set": [(MAX_HP, 35), (CHARGE, 4)],
    "Fighter's Set": [(MAX_HP, 12)],
    "Masked Man Set": [(MAX_HP, 20), (WALK, 12)],
    "Boxing Set": [(MAX_HP, 30), (CHARGE, 4)],
    "Ancient Set": [(FIND, 10), (MAX_HP, 35)],
    "Magma Set": [(CHARGE, 5), (MAX_HP, 25)],
    "Soul Set": [(SP_HIT, 2), (MAX_SP, 25)],
    "Burial Set": [(SP_REGEN, 1)],
    "Ritual Set": [(SP_REGEN, 2)],
    "Apostate Set": [(SP_REGEN, 2), (MAX_SP, 30)],
    "Shadow Set": [(WALK, 16)],
    "WeiB Set": [(WALK, 24), (CHARGE, 3)],
    "Hatred Set": [(WALK, 32), (CHARGE, 5)],
    "Evil Set": [(LEECH, 4)],
    # Existing utility sets also get a distinct top-rank reward.
    "Necro Set": [(SP_REGEN, 2)],
    "Heavy Set": [(CHARGE, 5)],
    "Deadly Set": [(FIND, 6)],
    "Phoenix Set": [(MAX_HP, 35)],
    "Blizzard Set": [(SP_COST, -1)],
    "Dragon Set": [(CHARGE, 6)],
    "Solar Set": [(SP_HIT, 2)],
}


def _name(rom, rec):
    out = []
    for k in range(31):
        u = rom.u16(rec + NAME_SLOT_EN + 2 * k)
        if u == 0:
            break
        out.append(" " if u == 0x51 else "'" if u == 0x20 else chr(u - 0x01 + ord("A")) if 0x01 <= u <= 0x1A
                   else chr(u - 0x21 + ord("a")) if 0x21 <= u <= 0x3A else "?")
    return "".join(out)


def set_effects(rom):
    """The equipment sets gain utility effects (max HP, max SP, walk speed, charge speed, SP regen, life leech, item
    find), including additional modifiers on completed high-level class sets."""
    seen, touched = set(), set()
    extended = 0
    for sid in range(S_COUNT):
        rec = SETS + sid * S_STRIDE
        name = _name(rom, rec)
        if name in ADD:
            seen.add(name)
            pairs = [struct.unpack_from("<hh", rom.data, rec + BONUS_OFF + 4 * k) for k in range(3)]
            free = [k for k, (t, a) in enumerate(pairs) if t == 0]
            have = {t for t, a in pairs}
            assert len(free) >= len(ADD[name]), f"set {sid} {name}: no room"
            for k, (btype, amount) in zip(free, ADD[name]):
                assert btype not in have, f"set {sid} {name}: already has effect {btype}"
                rom.write(rec + BONUS_OFF + 4 * k, struct.pack("<hh", btype, amount),
                          f"set {sid} {name}: + effect {btype} {amount:+d}", expect=bytes(4))
            touched.add(sid)
        if name in CHANGE:
            seen.add(name)
            btype, old, new = CHANGE[name]
            slots = [k for k in range(3) if struct.unpack_from("<hh", rom.data, rec + BONUS_OFF + 4 * k) == (btype, old)]
            assert len(slots) == 1, f"set {sid} {name}"
            rom.write(rec + BONUS_OFF + 4 * slots[0], struct.pack("<hh", btype, new),
                      f"set {sid} {name}: effect {btype} {old} -> {new}", expect=struct.pack("<hh", btype, old))
            touched.add(sid)
        if name in EXTRA:
            seen.add(name)
            effects = EXTRA[name]
            assert len(effects) <= 3
            existing = {rom.u16(rec + BONUS_OFF + 4 * i) for i in range(3)}
            assert not existing.intersection(t for t, amount in effects), f"duplicate effect on {name}"
            mods = b"".join(struct.pack("<hh", t, v) for t, v in effects).ljust(12, b"\0")
            rom.write(rec + EXTRA_OFF, mods, f"extra effects on {name}", expect=bytes(12))
            touched.add(sid)
            extended += 1
        elif any(rom.data[rec + EXTRA_OFF:rec + EXTRA_OFF + 12]):
            raise ValueError(f"set {sid} has data in the extended modifier slots")

    # r0 points to the matched set's original three entries, r1 and r2 to
    # its two stat accumulators. Reuse the game's signed modifier arithmetic.
    target = 0x1ae34
    off = cave(135) + 128
    _place(rom, off, f"""
        push {{r4-r6, lr}}
        adds r4, r0, #0
        adds r5, r1, #0
        adds r6, r2, #0
        bl {0x08000000 + target:#x}
        subs r4, #{BONUS_OFF - EXTRA_OFF}
        ldrh r0, [r4]
        cmp r0, #0
        beq done
        adds r0, r4, #0
        adds r1, r5, #0
        adds r2, r6, #0
        bl {0x08000000 + target:#x}
    done:
        pop {{r4-r6, pc}}
    """, "apply extra modifiers of the completed set")
    hook(rom, 0x1bf76, off, _bl(0x1bf76, target).hex(), "extended set bonuses")
    # The set detail panel has space for three lines. Holding R there shows
    # the additional modifiers using the same signed amounts and native labels.
    title = SETS + 4 * S_STRIDE + 0x7c
    message(rom, title, ["Set effects - hold R"])
    title_code = cave(147) + 144
    _place(rom, title_code, f"""
        movs r1, #128
        lsls r1, r1, #1
        ldrh r1, [r7, r1]
        cmp r1, #0
        beq native
        ldr r0, ={0x08000000 + title:#x}
        bx lr
    native:
        ldr r1, =0x08006e35
        bx r1
        .ltorg
    """, "identify extra set bonus page")
    hook(rom, 0x82222, title_code, _bl(0x82222, 0x6e34).hex(), "set detail title")
    page_code = cave(147) + 184
    _place(rom, page_code, """
        movs r0, #128
        lsls r0, r0, #1
        ldrh r1, [r7, r0]
        cmp r1, #0
        beq normal
        ldr r1, =0x04000130
        ldrh r1, [r1]
        tst r0, r1
        beq done                @ R is held (hardware keys are active low)
    normal:
        adds r0, #128
    done:
        bx lr
        .ltorg
    """, "show extra set modifiers while R is held")
    hook(rom, 0x8236e, page_code, "c0204000", "select set detail page")
    missing = (set(ADD) | set(CHANGE) | set(EXTRA)) - seen
    assert not missing, f"set names not found: {sorted(missing)}"
    named = sum(1 for sid in range(S_COUNT) if _name(rom, SETS + sid * S_STRIDE))
    rom.report.append(f"set effects: {len(touched)} of {named} set records ({len(seen)} set names) gained a utility effect; {extended} use extended effects")


# name: (function, built by default?)
PATCHES = {
    "set_effects": (set_effects, False),
}
