"""Comfort fixes for the USA ROM (round five): faster dialogue text, heal on return to town, the cartridge
wait-state fix, and menus that cannot be hurt while open.  Every patch defaults to False in PATCHES: the lead
turns each on after testing it in the emulator.  Analysis and test plans: docs/research/usa-qol.md.

New code goes into the empty European-language name slots of helmet-table records 50 to 59 (record
0x403110 + id * 0x194, slots at + 0x7C .. + 0x174, 248 bytes per record; every byte of those records is zero in
the original, checked by _free_record).  Records used here:
    50  dialogue burst hook        (text_fast)
    51  town-return heal stub      (town_return_heal)
    52  pause checks               (menus_pause_damage)
"""
from hack.patches import _assemble, _bl, ROM_BASE

HELMET_TABLE, HELMET_STRIDE, HELMET_SLOTS = 0x403110, 0x194, 0x7C
REC_TEXT, REC_HEAL, REC_PAUSE = 50, 51, 52


def _rec(n):
    assert 50 <= n <= 59, "only helmet records 50-59 are reserved for this module"
    return HELMET_TABLE + n * HELMET_STRIDE + HELMET_SLOTS


def _free_record(rom, n, note):
    """Check the whole helmet record n is zero in the ROM image we are patching (nothing else uses it)."""
    base = HELMET_TABLE + n * HELMET_STRIDE
    assert not any(rom.orig[base:base + HELMET_STRIDE]), f"{note}: helmet record {n} is not empty"
    return _rec(n)


def _put(rom, offset, asm, note, **symbols):
    for name, value in symbols.items():
        asm = asm.replace(name, f"{value:#x}" if isinstance(value, int) else str(value))
    code = _assemble(asm, ROM_BASE + offset)
    assert len(code) <= 248 and offset % 4 == 0, (note, len(code))
    rom.write(offset, code, f"{note} ({len(code)} bytes)", expect=bytes(len(code)))
    return code


# ---------------------------------------------------------------------------------------------
# 1. Dialogue text speed.  The dialogue box is the task at USA 0x0805E1DC (Europe name
#    TaskDialogueScriptWindow).  Its local variables on the stack:  [sp+0xF8] delay counter,
#    [sp+0xFC] speed, [sp+0xF4] count of characters shown (also paces the voice blip: every 4th).
#    One character is shown when --delay wraps to 0xFF, so a speed of 1 means one character per 2 frames
#    (30 per second).  The script can change the speed with control words 0xFFF8 (1), 0xFFFA (10), 0xFFF9 (20).
#    Pressing A or B while a non-timed box types ("timer" at task + 0x84 is negative) already prints the whole
#    line at once; timed boxes (timer >= 0) never take that path.
# ---------------------------------------------------------------------------------------------
TEXT_INIT_SPEED = 0x5E4B6        # movs r5,#1 ; str r5,[sp,#0xfc]           initial speed
TEXT_TAG_F8 = 0x5E5D8            # movs r7,#1                               control word 0xFFF8: normal speed
TEXT_TAG_FA = 0x5E598            # movs r0,#0xa                             control word 0xFFFA: slow (10)
TEXT_TAG_F9 = 0x5E5AE            # movs r2,#0x14                            control word 0xFFF9: very slow (20)
TEXT_DELAY_SET = 0x5EADC         # ldr r5,[sp,#0xfc] ; str r5,[sp,#0xf8]    delay = speed, after a character
TEXT_FAST_PATH_GATE = 0x5E908    # b 0x805eadc                              "no key pressed" branch
TEXT_LOOP_TOP = 0x0805E4BF       # Thumb address of the top of the task's state loop

TEXT_BURST_ASM = """
text_burst:                     @ bl from TEXT_DELAY_SET; sp is the dialogue task's own frame
    ldr  r5, [sp, #0xfc]        @ the two instructions we replaced: delay = speed
    str  r5, [sp, #0xf8]
    ldr  r0, [sp, #0xf4]        @ n = characters shown so far (this one included)
    ldr  r1, =43691
    muls r1, r0
    lsrs r1, r1, #17            @ n / 3
    lsls r2, r1, #1
    adds r1, r1, r2
    subs r0, r0, r1             @ n % 3
    cmp  r0, #1
    bne  tb_yield
    ldr  r0, =LOOP_TOP          @ every third character: no draw, no frame wait, show the next one now
    bx   r0
tb_yield:
    bx   lr
    .ltorg
"""


def _text_speed_common(rom, speed_slow, speed_very_slow, speed_normal):
    rom.write(TEXT_INIT_SPEED, bytes([speed_normal, 0x25]), "dialogue: starting speed (movs r5,#n)",
              expect=bytes([1, 0x25]))
    rom.write(TEXT_TAG_F8, bytes([speed_normal, 0x27]), "dialogue control word FFF8 'normal speed' (movs r7,#n)",
              expect=bytes([1, 0x27]))
    rom.write(TEXT_TAG_FA, bytes([speed_slow, 0x20]), "dialogue control word FFFA 'slow' (movs r0,#n)",
              expect=bytes([10, 0x20]))
    rom.write(TEXT_TAG_F9, bytes([speed_very_slow, 0x22]), "dialogue control word FFF9 'very slow' (movs r2,#n)",
              expect=bytes([20, 0x22]))


def text_fast(rom):
    """Dialogue text types about three times faster (1.5 characters per frame instead of 0.5); A/B still skips."""
    code_off = _free_record(rom, REC_TEXT, "text_fast")
    _text_speed_common(rom, speed_slow=3, speed_very_slow=7, speed_normal=0)
    _put(rom, code_off, TEXT_BURST_ASM, "dialogue burst hook", LOOP_TOP=TEXT_LOOP_TOP)
    rom.write(TEXT_DELAY_SET, _bl(TEXT_DELAY_SET, code_off), "dialogue: delay = speed -> burst hook",
              expect=bytes.fromhex("3f9d3e95"))


def text_instant(rom):
    """Dialogue lines appear instantly (the same code path that A/B already used); timed boxes type at 1 char per frame."""
    _text_speed_common(rom, speed_slow=0, speed_very_slow=0, speed_normal=0)
    # `bne fast ; b slow` after the key test: drop the `b slow`, so the fast path is always taken for untimed boxes.
    rom.write(TEXT_FAST_PATH_GATE, bytes.fromhex("c046"), "dialogue: always take the print-whole-line path",
              expect=bytes.fromhex("e8e0"))


# ---------------------------------------------------------------------------------------------
# 2. Heal on return to town.  The warp function at USA 0x08056EE0 (Europe name
#    SelectSceneMapAreaDestinationWithWindowHide) is called with (area, entry) by the Angel Wing beam-out, every
#    boss teleporter script and the arena exit; it forwards to the map loader 0x08026B14.  Area 0 is the town.
#    One more direct call to the loader with area 0 sits at 0x080279CE.  RestoreLocalPlayerVitals (USA
#    0x08029828) copies max HP (+0x6E) and max SP (+0x6C) to the live values (+0xD0, +0xCE) of the local player
#    struct 0x03003E00 + player * 0x158, and also clears the five status-ailment record kinds.
# ---------------------------------------------------------------------------------------------
HEAL_SITES = [(0x56EEC, bytes.fromhex("cff712fe")),     # warp(area, entry): bl map loader
              (0x279CE, bytes.fromhex("fff7a1f8"))]     # scene start: bl map loader with area 0, entry 2

TOWN_HEAL_ASM = """
town_heal:                      @ entered by bl in place of `bl 0x08026B14`; r0 = area, r1 = entry, r2 = mode
    cmp  r0, #0
    bne  th_go                  @ not the town: untouched
    push {r0, r1, r2, lr}
    ldr  r3, =0x080020F5        @ LinkGetLocalPlayerId
    bl   th_call
    movs r1, #0xAC
    lsls r1, r1, #1             @ 0x158 bytes per player
    muls r0, r1
    ldr  r1, =0x03003ED0        @ player 0's current HP
    ldrh r0, [r0, r1]
    cmp  r0, #0
    beq  th_skip                @ at 0 HP: leave things as the original game does
    ldr  r3, =0x08029829        @ RestoreLocalPlayerVitals
    bl   th_call
th_skip:
    pop  {r0, r1, r2, r3}
    mov  lr, r3
th_go:
    ldr  r3, =0x08026B15        @ the map loader, as a tail call (returns to our caller's caller)
    bx   r3
th_call:
    bx   r3
    .ltorg
"""


def town_return_heal(rom):
    """Returning to town (Angel Wing, boss teleporter, dungeon exit) restores HP and SP, as leaving the arena already does."""
    code_off = _free_record(rom, REC_HEAL, "town_return_heal")
    _put(rom, code_off, TOWN_HEAL_ASM, "town heal stub")
    for site, expect in HEAL_SITES:
        rom.write(site, _bl(site, code_off), "map loader call -> town heal stub", expect=expect)


# ---------------------------------------------------------------------------------------------
# 3. Cartridge wait states.  main (USA 0x08000618) writes WAITCNT = 0x4014 (ROM wait state 0 = 3/1 cycles,
#    prefetch buffer on) and then calls RegisterRamReset(0xE0) (BIOS call 1, bit 7 = reset I/O registers), which
#    sets WAITCNT back to 0 (4/2 cycles, no prefetch).  The flash-save library only ever does
#    WAITCNT = (WAITCNT & 0xFFFC) | 3 (SRAM/flash wait = 8 cycles), so the game ran at 0x0003 from then on.
#    The fix: do the register reset first and write 0x4014 after it.  The flash library then ORs its 3: 0x4017.
# ---------------------------------------------------------------------------------------------
WAITCNT_SITE = 0x61C
WAITCNT_OLD = bytes.fromhex("3d493e4a101c0880e020b7f0e7fc")


def waitcnt_speed_fix(rom):
    """Cartridge wait states 3/1 with prefetch (WAITCNT 0x4014, ends as 0x4017 with the flash library) instead of the slowest 0x0003."""
    # old: ldr r1,=WAITCNT ; ldr r2,=0x4014 ; adds r0,r2,#0 ; strh r0,[r1] ; movs r0,#0xE0 ; bl RegisterRamReset
    # new: movs r0,#0xE0 ; bl RegisterRamReset ; ldr r1,=WAITCNT ; ldr r2,=0x4014 ; strh r2,[r1] ; nop
    # (same literal pool words at 0x714 / 0x718, so only the two ldr offsets change)
    new = (bytes.fromhex("e020") + _bl(WAITCNT_SITE + 2, 0xB7FF8) + bytes.fromhex("3c49" "3c4a" "0a80" "c046"))
    assert len(new) == len(WAITCNT_OLD) == 14
    assert rom.u32(0x714) == 0x04000204 and rom.u32(0x718) == 0x4014
    rom.write(WAITCNT_SITE, new, "boot: RegisterRamReset first, then WAITCNT = 0x4014", expect=WAITCNT_OLD)


# ---------------------------------------------------------------------------------------------
# 4. Menus cannot be hurt.  While the item, status or other full-screen menu is open (scene flag word
#    0x03003598 bit 2, set by the player task around the menu), nothing in the world is stopped, so enemies
#    walked up and hit you.  The game already has two "do not hurt the player" gates:
#      * bit 8 (IsWorldTaskSuspendRequested, USA 0x0800C7DC), called first thing by the two player-damage
#        queues (0x08029938, 0x08029BA8) and by every projectile and contact hit,
#      * bit 11 (IsLocalPlayerEventLockActive, USA 0x0800CB00), called first thing by the enemy melee function
#        0x080204B4 (this is what makes dialogue safe).
#    We cannot set bit 8 while a menu is open (the item menu closes itself when it sees it), so the three call
#    sites in the damage paths are redirected to versions that also answer "yes" while a full-screen menu is
#    open and the link cable is off.  Everything else (including the menus' own checks) is untouched.
# ---------------------------------------------------------------------------------------------
PAUSE_SITES = [
    # (offset, original bytes, which check)
    (0x29958, bytes.fromhex("e2f740ff"), "suspend"),    # QueueRandomizedLocalPlayerDamage: bl IsWorldTaskSuspendRequested
    (0x29BCC, bytes.fromhex("e2f706fe"), "suspend"),    # QueueLocalPlayerDamageAndAttemptResistanceGrowth: same
    (0x204CC, bytes.fromhex("ecf718fb"), "lock"),       # enemy melee: bl IsLocalPlayerEventLockActive
]

PAUSE_ASM = """
pause_{name}:                   @ returns r0 = 1 when the original check says so or a menu is open (no link cable)
    push {r2, r3}               @ the originals only touched r0 and r1
    ldr  r1, =0x03003598        @ scene flag word
    ldr  r1, [r1]
    movs r3, #1
    lsrs r0, r1, #{bit}
    ands r0, r3                 @ the original answer
    lsrs r1, r1, #2
    ands r1, r3                 @ bit 2: a full-screen menu is open
    ldr  r2, =0x030028F0
    ldr  r2, [r2]
    lsrs r2, r2, #1
    ands r2, r3                 @ link cable in use
    bics r1, r2
    orrs r0, r1
    pop  {r2, r3}
    bx   lr
    .ltorg
"""


def menus_pause_damage(rom):
    """While the item or status menu is open, nothing can hurt you (single player); enemies still move."""
    base = _free_record(rom, REC_PAUSE, "menus_pause_damage")
    suspend = _assemble(PAUSE_ASM.replace("{name}", "suspend").replace("{bit}", "8"), ROM_BASE + base)
    suspend += bytes(-len(suspend) % 4)
    lock_off = base + len(suspend)
    lock = _assemble(PAUSE_ASM.replace("{name}", "lock").replace("{bit}", "11"), ROM_BASE + lock_off)
    code = suspend + lock
    assert len(code) <= 248, len(code)
    rom.write(base, code, f"menu damage gates ({len(code)} bytes)", expect=bytes(len(code)))
    for site, expect, kind in PAUSE_SITES:
        rom.write(site, _bl(site, base if kind == "suspend" else lock_off),
                  f"damage path: {kind} check also true while a menu is open", expect=expect)


# name: (function, built by default?)  Everything stays off until the lead has tested it.
PATCHES = {
    "text_fast": (text_fast, False),
    "text_instant": (text_instant, False),
    "town_return_heal": (town_return_heal, False),
    "waitcnt_speed_fix": (waitcnt_speed_fix, False),
    "menus_pause_damage": (menus_pause_damage, False),
}
