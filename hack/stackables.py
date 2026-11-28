"""Stackable consumables: identical consumables share one bag slot, up to 99.

Analysis, every hook site and the test plan: docs/research/usa-stackables.md.  Untested in play:
every flag in PATCHES is False until the lead has run the test plan in mGBA.

Count field (type-1 items only): slot byte +4 = count 1..99, slot byte +5 = MARKER.  Anything else
(old saves, junk tails, shop stock, quest rewards) reads as one item.  The game never reads +4/+5 of a
consumable (it uses +4 only for gold, type 10, and forge grades, type 9), and the save copies the
whole 0xCB0-byte character record verbatim, so the count survives save and load.

Only the consumables in STACKABLE stack; key items, the Valuing Scroll, Soul Return, the face balloons
and the trophies (dogs, beetles, letters...) keep one slot each, exactly as before.

The patches are meant to be built together (`stackables` turns on the whole set); the individual
functions exist so a failing part can be bisected.
"""
import struct

from hack.patches import _assemble, ROM_BASE, GLOVE_TABLE, GLOVE_STRIDE, UNUSED_LANG_SLOTS

MAX_STACK = 99
MARKER = 0xC5
# Consumable ids that stack (consumables table 0x424170): Herb .. Angel Wing, the four stat foods,
# Grenade / Bomb / Molotov, the mushrooms, the snacks and fruit, Rice Ball, Chige and the sushi.
STACKABLE = (list(range(0, 7)) + list(range(8, 12)) + list(range(13, 20)) + list(range(21, 30))
             + [36] + list(range(84, 89)))

# Free space: the empty European-language name slots of unused glove records 85-90 (248 bytes each).
def _chunk(rec):
    return GLOVE_TABLE + rec * GLOVE_STRIDE + UNUSED_LANG_SLOTS
CHUNKS = {85: _chunk(85), 86: _chunk(86), 87: _chunk(87), 88: _chunk(88), 89: _chunk(89), 90: _chunk(90)}
CHUNK_SIZE = 248

# Game addresses (USA, Thumb entry points) used by the new code.
CHAR_PTR = 0x03003600            # -> character record; bag = 25 slots of 16 bytes at +0x15C
MENU_PTR = 0x03006590            # -> item menu state
COPY_TO_BAG = 0x0805CFB4         # CopyItemToBagSlot(index, item)
REMOVE_LOC = 0x0807BB20          # RemoveItemFromInventoryLocation(kind, index)
DRAW_ICON = 0x0805FC58           # DrawItemIcon(x, y, item, palette)
DRAW_NUMBER = 0x0805FA98         # the HUD's sprite number (x, y, value, 0); digits extend left of x
BUILD_STOCK = 0x0805CAC0         # BuildTwelveItemRecords(row, out) = shop stock
HAS_GOLD_ROOM = 0x0805D310       # HasNonfullBagCurrencyStack()
SPAWN_FIELD_ITEM = 0x0806631C    # EnqueueLinkFieldItemSpawnWithSelector(x, y, sel, item)

# Callers of TryAddItemToBag whose item may already carry a count (return addresses, Thumb bit set):
# ground pickup, item menu closing (forge slots and the forge result), the forge result itself.
HONOUR_COUNT_CALLERS = [0x080671DB, 0x08082F4F, 0x08082F9D, 0x0807F6BD, 0x0807F717, 0x0807F775]

# Where the count is drawn relative to a bag icon: the same offset the game uses for the quick-item
# counts in the menu's quick panel (icon at y+0x10, number at y+0x18, same x).
COUNT_DX, COUNT_DY = 0, 8


def _bitmap():
    bits = bytearray(16)
    for i in STACKABLE:
        bits[i >> 3] |= 1 << (i & 7)
    return bits


# ---------------------------------------------------------------------------------------------
# The routines.  Each is assembled on its own and placed in a chunk; calls between routines are
# `bl <absolute address>` filled in by the placer, so a routine never assumes where another lives.
# Register contracts are in the comment on each routine.
# ---------------------------------------------------------------------------------------------
ROUTINES = {
    # elig3: r3 = item -> r0 = 1 when it is a stackable consumable.  Clobbers r1, r2.
    "elig3": """
    ldrh r0, [r3]
    cmp  r0, #1
    bne  e_no
    ldrh r1, [r3, #2]
    cmp  r1, #99
    bhi  e_no
    lsrs r2, r1, #3
    ldr  r0, =BITMAP
    ldrb r0, [r0, r2]
    movs r2, #7
    ands r1, r2
    lsrs r0, r1
    movs r1, #1
    ands r0, r1
    bx   lr
e_no:
    movs r0, #0
    bx   lr
    .ltorg
""",
    # sc_elig: r0 = item -> r0 = 1/0.  Preserves r1-r7.
    "sc_elig": """
    push {r1, r2, r3, lr}
    adds r3, r0, #0
    bl   elig3
    pop  {r1, r2, r3, pc}
""",
    # sc_count: r0 = item -> r0 = its count, 1..99 (1 for anything that is not a marked stack).
    # Preserves r1-r7.
    "sc_count": """
    push {r1, r2, r3, lr}
    adds r3, r0, #0
    bl   elig3
    cmp  r0, #0
    beq  c_one
    ldrb r1, [r3, #5]
    cmp  r1, #MARKER
    bne  c_one
    ldrb r0, [r3, #4]
    cmp  r0, #0
    beq  c_one
    cmp  r0, #MAXSTACK
    bls  c_ret
c_one:
    movs r0, #1
c_ret:
    pop  {r1, r2, r3, pc}
""",
    # sc_set: r0 = item, r1 = count.  Writes the count and the marker.  Preserves everything.
    "sc_set": """
    strb r1, [r0, #4]
    push {r1}
    movs r1, #MARKER
    strb r1, [r0, #5]
    pop  {r1}
    bx   lr
""",
    # sc_take: r0 = bag slot, r1 = how many to take -> r0 = how many are still wanted.  Takes up to
    # that many from the slot; an emptied slot has its type and id cleared (as the quest loops did).
    # Preserves r2-r7.
    "sc_take": """
    push {r2, r3, r4, lr}
    adds r4, r0, #0
    adds r3, r1, #0
    bl   sc_count
    cmp  r0, r3
    bhi  t_part
    subs r3, r3, r0
    movs r0, #0
    strh r0, [r4]
    strh r0, [r4, #2]
    adds r0, r3, #0
    pop  {r2, r3, r4, pc}
t_part:
    subs r1, r0, r3
    adds r0, r4, #0
    bl   sc_set
    movs r0, #0
    pop  {r2, r3, r4, pc}
""",
    # sc_find: r0 = item, r1 = count to add -> r0 = a bag slot holding the same consumable with room
    # for that many (count + r1 <= 99), or 0.  Preserves r1-r7.
    "sc_find": """
    push {r1, r2, r3, r4, r5, r6, r7, lr}
    adds r6, r0, #0
    adds r7, r1, #0
    ldr  r4, =CHAR_PTR
    ldr  r4, [r4]
    ldr  r0, =0x15C
    adds r4, r4, r0
    movs r5, #0
f_loop:
    ldrh r0, [r4]
    cmp  r0, #1
    bne  f_next
    ldrh r0, [r4, #2]
    ldrh r1, [r6, #2]
    cmp  r0, r1
    bne  f_next
    adds r0, r4, #0
    bl   sc_count
    adds r0, r0, r7
    cmp  r0, #MAXSTACK
    bhi  f_next
    adds r0, r4, #0
    pop  {r1, r2, r3, r4, r5, r6, r7, pc}
f_next:
    adds r4, #16
    adds r5, #1
    cmp  r5, #24
    bls  f_loop
    movs r0, #0
    pop  {r1, r2, r3, r4, r5, r6, r7, pc}
    .ltorg
""",
    # add_hook: replaces the head of TryAddItemToBag (entered by `bx`, so lr = the caller).  A stackable
    # consumable joins an existing stack when the whole count fits (atomic: nothing changes on failure),
    # else it takes the first empty slot with a normalised count.  Everything else runs the original.
    "add_hook": """
    push {r4, r5, r6, r7, lr}
    adds r7, r0, #0
    bl   sc_elig
    cmp  r0, #0
    beq  a_orig
    movs r6, #1
    ldr  r0, [sp, #16]
    ldr  r1, =HONOUR
    movs r2, #NHONOUR
a_hl:
    ldr  r3, [r1]
    cmp  r0, r3
    beq  a_hon
    adds r1, #4
    subs r2, #1
    bne  a_hl
    b    a_merge
a_hon:
    adds r0, r7, #0
    bl   sc_count
    adds r6, r0, #0
a_merge:
    adds r0, r7, #0
    adds r1, r6, #0
    bl   sc_find
    cmp  r0, #0
    beq  a_empty
    adds r4, r0, #0
    bl   sc_count
    adds r1, r0, r6
    adds r0, r4, #0
    bl   sc_set
    movs r0, #1
    pop  {r4, r5, r6, r7, pc}
a_empty:
    ldr  r4, =CHAR_PTR
    ldr  r4, [r4]
    ldr  r0, =0x15C
    adds r4, r4, r0
    movs r5, #0
a_el:
    ldrh r0, [r4]
    cmp  r0, #0
    beq  a_found
    adds r4, #16
    adds r5, #1
    cmp  r5, #24
    bls  a_el
    movs r0, #0
    pop  {r4, r5, r6, r7, pc}
a_found:
    adds r0, r5, #0
    adds r1, r7, #0
    bl   COPY_TO_BAG
    adds r0, r4, #0
    adds r1, r6, #0
    bl   sc_set
    movs r0, #1
    pop  {r4, r5, r6, r7, pc}
a_orig:
    adds r0, r7, #0
    pop  {r4, r5, r6, r7}
    pop  {r3}
    mov  lr, r3
    push {r4, r5, r6, r7, lr}
    adds r7, r0, #0
    ldrh r0, [r7]
    ldr  r1, =CHAR_PTR
    ldr  r3, =ADD_RESUME
    bx   r3
    .ltorg
""",
    # clear_hook: replaces ClearInventoryItemKindAtIndex (r0 = bag index; entered by `bx`).  Field use
    # and quick-slot throws take one from a stack; a last item (or anything else) is cleared as before
    # (type only: the throw code reads the id afterwards).
    "clear_hook": """
    push {r4, lr}
    cmp  r0, #24
    bhi  k_done
    ldr  r4, =CHAR_PTR
    ldr  r4, [r4]
    lsls r0, r0, #4
    adds r4, r4, r0
    ldr  r0, =0x15C
    adds r4, r4, r0
    adds r0, r4, #0
    bl   sc_count
    cmp  r0, #1
    bls  k_clear
    subs r1, r0, #1
    adds r0, r4, #0
    bl   sc_set
    b    k_done
k_clear:
    movs r0, #0
    strh r0, [r4]
k_done:
    pop  {r4, pc}
    .ltorg
""",
    # use_remove: replaces `bl RemoveItemFromInventoryLocation` after a successful use in the item menu
    # (r0 = location kind, r1 = index).  A bag stack loses one; everything else is removed as before.
    "use_remove": """
    push {r4, lr}
    cmp  r0, #0
    bne  u_orig
    cmp  r1, #24
    bhi  u_orig
    ldr  r4, =CHAR_PTR
    ldr  r4, [r4]
    lsls r2, r1, #4
    adds r4, r4, r2
    ldr  r2, =0x15C
    adds r4, r4, r2
    push {r0, r1}
    adds r0, r4, #0
    bl   sc_count
    cmp  r0, #1
    bls  u_pop
    subs r1, r0, #1
    adds r0, r4, #0
    bl   sc_set
    pop  {r0, r1}
    pop  {r4, pc}
u_pop:
    pop  {r0, r1}
u_orig:
    bl   REMOVE_LOC
    pop  {r4, pc}
    .ltorg
""",
    # throw_spawn: replaces `bl EnqueueLinkFieldItemSpawnWithSelector` where a thrown item lands
    # (r3 = the thrown item record, built on the stack with only type and id set).  Clears its count
    # field so the landed item is always one, whatever junk the stack held.
    "throw_spawn": """
    push {r0, r1}
    movs r0, #0
    strh r0, [r3, #4]
    ldr  r0, =SPAWN
    mov  ip, r0
    pop  {r0, r1}
    bx   ip
    .ltorg
""",
    # value_hook: replaces the head of CalculateItemValue (r0 = item; entered by `bx`).  The value of a
    # stack is the value of one times the count, so selling a stack pays for every item in it.
    "value_hook": """
    push {r4, lr}
    adds r4, r0, #0
    bl   value_orig
    push {r0}
    adds r0, r4, #0
    bl   sc_count
    adds r1, r0, #0
    pop  {r0}
    muls r0, r1
    pop  {r4, pc}
value_orig:
    push {r4, r5, r6, r7, lr}
    mov  r7, sb
    mov  r6, r8
    push {r6, r7}
    ldr  r3, =VALUE_RESUME
    bx   r3
    .ltorg
""",
    # stock_wrap: replaces the three `bl BuildTwelveItemRecords` that fill shop stock (r1 = the 12
    # records).  Afterwards a consumable in stock has its count field cleared, so stale bytes in the
    # menu buffer can never sell or price a stack.
    "stock_wrap": """
    push {r4, lr}
    adds r4, r1, #0
    bl   BUILD_STOCK
    movs r2, #12
s_loop:
    ldrh r0, [r4]
    cmp  r0, #1
    bne  s_next
    movs r0, #0
    strh r0, [r4, #4]
s_next:
    adds r4, #16
    subs r2, #1
    bne  s_loop
    pop  {r4, pc}
""",
    # hud_count: replaces `lsls r0,r7,#16 ; movs r3,#0x80` in the field quick-item HUD's counter
    # (r7 = matches so far, r4 = record + slot*16).  Leaves r0 = (r7 + count - 1) << 16 and r3 = 0x80,
    # so the original `lsls r3,#9 ; adds r0,r3 ; lsrs r7,r0,#16` adds the whole count.
    "hud_count": """
    push {lr}
    ldr  r0, =0x15C
    adds r0, r4, r0
    bl   sc_count
    subs r0, #1
    adds r0, r7, r0
    lsls r0, r0, #16
    movs r3, #0x80
    pop  {pc}
    .ltorg
""",
    # panel_count: replaces `ldrh r0,[r1] ; cmp r0,#1` in the item menu's quick-panel counter (r1 = slot,
    # r6 = the first matching slot, r2 = matches).  Adds count - 1 for a match; the original then adds 1.
    "panel_count": """
    push {lr}
    ldrh r0, [r1]
    cmp  r0, #1
    bne  p_out
    ldrh r0, [r1, #2]
    ldrh r4, [r6, #2]
    cmp  r0, r4
    bne  p_out
    adds r0, r1, #0
    bl   sc_count
    subs r0, #1
    adds r2, r2, r0
p_out:
    ldrh r0, [r1]
    cmp  r0, #1
    pop  {pc}
""",
    # icon_count: replaces the two `bl DrawItemIcon` of the bag grid (r0 = x, r1 = y, r2 = slot,
    # r3 = palette).  Draws the count of a stack of 2 or more first (so it sits on top), then the icon.
    "icon_count": """
    push {r4, r5, r6, r7, lr}
    adds r4, r0, #0
    adds r5, r1, #0
    adds r6, r2, #0
    adds r7, r3, #0
    adds r0, r6, #0
    bl   sc_count
    cmp  r0, #1
    bls  i_icon
    adds r2, r0, #0
    adds r0, r4, #0
    adds r0, #DX
    adds r1, r5, #0
    adds r1, #DY
    movs r3, #0
    bl   DRAW_NUMBER
i_icon:
    adds r0, r4, #0
    adds r1, r5, #0
    adds r2, r6, #0
    adds r3, r7, #0
    bl   DRAW_ICON
    pop  {r4, r5, r6, r7, pc}
""",
    # trade_count: replaces `ldrh r0,[r2] ; cmp r0,r1` in the table-driven trade's "how many do you
    # have" loop (r2 = slot, r1 = type, r7 = id, r5 = matches).  Counts the items, not the slots.
    "trade_count": """
    push {lr}
    ldrh r0, [r2]
    cmp  r0, r1
    bne  tc_out
    ldrh r0, [r2, #2]
    cmp  r0, r7
    bne  tc_out
    adds r0, r2, #0
    bl   sc_count
    subs r0, #1
    adds r5, r5, r0
tc_out:
    ldrh r0, [r2]
    cmp  r0, r1
    pop  {pc}
""",
    # trade_take: replaces `subs r2,#1 ; strh r7,[r4] ; strh r7,[r1]` in the trade's removal loop
    # (r4 = slot, r2 = still wanted).  Takes items, not whole slots.  The patch keeps `cmp r2,#0`.
    "trade_take": """
    push {r3, lr}
    adds r0, r4, #0
    adds r1, r2, #0
    bl   sc_take
    adds r2, r0, #0
    pop  {r3, pc}
""",
    # gate_count: replaces `ldrh r0,[r1] ; cmp r0,r5` in the inventory gate's count loop
    # (r1 = slot, r5 = type, r4 = id, r3 = matches).
    "gate_count": """
    push {lr}
    ldrh r0, [r1]
    cmp  r0, r5
    bne  gc_out
    ldrh r0, [r1, #2]
    cmp  r0, r4
    bne  gc_out
    adds r0, r1, #0
    bl   sc_count
    subs r0, #1
    adds r3, r3, r0
gc_out:
    ldrh r0, [r1]
    cmp  r0, r5
    pop  {pc}
""",
    # gate_take: replaces `subs r3,#1 ; strh r5,[r2] ; strh r5,[r1]` in the gate's removal loop
    # (r2 = slot, r3 = still wanted).  The patch keeps `cmp r3,#0`.
    "gate_take": """
    push {lr}
    adds r0, r2, #0
    adds r1, r3, #0
    bl   sc_take
    adds r3, r0, #0
    pop  {pc}
""",
    # pick_check: replaces the "bag full" test of EnqueueLinkFieldItemPickupRequest (r0 = field record,
    # item at +0x10).  Gold keeps its own test; a consumable whose whole count fits an existing stack
    # may be picked up into a full bag.  r0 = 1 accept, 0 refuse.
    "pick_check": """
    push {r4, lr}
    adds r4, r0, #0
    adds r4, #0x10
    ldrh r0, [r4]
    cmp  r0, #10
    bne  pk_cons
    bl   HAS_GOLD_ROOM
    pop  {r4, pc}
pk_cons:
    adds r0, r4, #0
    bl   sc_elig
    cmp  r0, #0
    beq  pk_out
    adds r0, r4, #0
    bl   sc_count
    adds r1, r0, #0
    adds r0, r4, #0
    bl   sc_find
    cmp  r0, #0
    beq  pk_out
    movs r0, #1
pk_out:
    pop  {r4, pc}
""",
    # consolidate: merges every stackable consumable in the bag into the earliest slot of the same id,
    # up to 99 per slot.  Counts are conserved by construction (sc_take moves exactly the room that is
    # left).  Run when a menu task ends (see exit_ring / exit_npc), so bought items, items moved out of
    # storage and old saves' separate potions end up stacked.  Preserves r0-r7.
    "consolidate": """
    push {r0, r1, r2, r3, r4, r5, r6, r7, lr}
    ldr  r4, =CHAR_PTR
    ldr  r4, [r4]
    ldr  r0, =0x15C
    adds r4, r4, r0
    movs r6, #0
co_i:
    adds r0, r4, #0
    bl   sc_elig
    cmp  r0, #0
    beq  co_next
    adds r0, r4, #0
    bl   sc_count
    adds r7, r0, #0
    adds r5, r4, #0
    adds r5, #16
    adds r2, r6, #1
co_j:
    cmp  r2, #24
    bhi  co_store
    ldrh r0, [r5]
    cmp  r0, #1
    bne  co_nj
    ldrh r0, [r5, #2]
    ldrh r1, [r4, #2]
    cmp  r0, r1
    bne  co_nj
    movs r0, #MAXSTACK
    subs r3, r0, r7
    beq  co_store
    adds r0, r5, #0
    adds r1, r3, #0
    bl   sc_take
    subs r3, r3, r0
    adds r7, r7, r3
co_nj:
    adds r5, #16
    adds r2, #1
    b    co_j
co_store:
    adds r0, r4, #0
    adds r1, r7, #0
    bl   sc_set
co_next:
    adds r4, #16
    adds r6, #1
    cmp  r6, #24
    bls  co_i
    pop  {r0, r1, r2, r3, r4, r5, r6, r7, pc}
    .ltorg
""",
    # exit_ring: replaces `bl 0x08065FDC`, the first call after the ring-menu item menu task's loop
    # ends (0x0807BA8C).  Consolidates, then runs the original call with the caller's lr.
    "exit_ring": """
    push {lr}
    bl   consolidate
    pop  {r3}
    mov  lr, r3
    ldr  r3, =RING_EXIT_CALL
    bx   r3
    .ltorg
""",
    # exit_npc: the same for the shop / storage / forge menu task (StartItemCollectionInteractionMenuTask,
    # callback 0x08082468), whose common exit calls 0x08084B2C at 0x08082F9C.
    "exit_npc": """
    push {lr}
    bl   consolidate
    pop  {r3}
    mov  lr, r3
    ldr  r3, =MENU_EXIT_CALL
    bx   r3
    .ltorg
""",
}

# Which chunk each routine goes in (order inside a chunk = list order).  "data" entries are raw bytes.
LAYOUT = {
    85: ["elig3", "sc_elig", "sc_count", "sc_set", "sc_take", "sc_find"],
    86: ["add_hook", "honour_table", "bitmap"],
    87: ["clear_hook", "use_remove", "throw_spawn", "value_hook"],
    88: ["stock_wrap", "hud_count", "panel_count", "icon_count"],
    89: ["trade_count", "trade_take", "gate_count", "gate_take", "pick_check"],
    90: ["consolidate", "exit_ring", "exit_npc"],
}

DATA = {
    "honour_table": lambda: b"".join(struct.pack("<I", a) for a in HONOUR_COUNT_CALLERS),
    "bitmap": _bitmap,
}

ADD_RESUME = 0x0805AA59      # TryAddItemToBag after its first four instructions
VALUE_RESUME = 0x0805ADDD    # CalculateItemValue after its first four instructions
MENU_EXIT_CALL = 0x08084B2C  # what the NPC item menu's common exit calls (at 0x08082F9C)
RING_EXIT_CALL = 0x08065FDC  # what the ring item menu task calls when its loop ends (at 0x0807BA8C)


def _symbols(addrs):
    s = {
        "CHAR_PTR": CHAR_PTR, "MARKER": MARKER, "MAXSTACK": MAX_STACK, "COPY_TO_BAG": COPY_TO_BAG,
        "REMOVE_LOC": REMOVE_LOC, "DRAW_ICON": DRAW_ICON, "DRAW_NUMBER": DRAW_NUMBER,
        "BUILD_STOCK": BUILD_STOCK, "HAS_GOLD_ROOM": HAS_GOLD_ROOM, "SPAWN": SPAWN_FIELD_ITEM | 1,
        "ADD_RESUME": ADD_RESUME, "VALUE_RESUME": VALUE_RESUME, "DX": COUNT_DX, "DY": COUNT_DY,
        "NHONOUR": len(HONOUR_COUNT_CALLERS), "MENU_EXIT_CALL": MENU_EXIT_CALL | 1,
        "RING_EXIT_CALL": RING_EXIT_CALL | 1,
        "HONOUR": addrs.get("honour_table", 0x08000000), "BITMAP": addrs.get("bitmap", 0x08000000),
    }
    return s


def _subst(asm, addrs):
    import re
    syms = _symbols(addrs)
    # routine names used as call targets: `bl name` -> `bl 0x...`
    def repl_bl(m):
        name = m.group(1)
        if name in ROUTINES:
            return f"bl   {addrs.get(name, ROM_BASE):#x}"
        return m.group(0)
    asm = re.sub(r"\bbl\s+([A-Za-z_][A-Za-z0-9_]*)\b", repl_bl, asm)
    # value_hook calls its own local label value_orig: keep local labels untouched (re above only
    # rewrites names of other routines).
    for name in sorted(syms, key=len, reverse=True):
        v = syms[name]
        asm = re.sub(rf"\b{name}\b", f"{v:#x}" if isinstance(v, int) else str(v), asm)
    return asm


def _code(name, addr, addrs):
    if name in DATA:
        return DATA[name]()
    return _assemble(_subst(ROUTINES[name], addrs), addr)


def layout():
    """Two passes: sizes with placeholder addresses, then final code.  Returns {name: (offset, bytes)}."""
    addrs = {}
    for _ in range(2):
        placed = {}
        for rec, names in LAYOUT.items():
            off = CHUNKS[rec]
            for name in names:
                off = (off + 3) & ~3
                code = _code(name, ROM_BASE + off, addrs)
                placed[name] = (off, code)
                off += len(code)
            assert off <= CHUNKS[rec] + CHUNK_SIZE, f"chunk {rec} overflows by {off - CHUNKS[rec] - CHUNK_SIZE} bytes"
        new = {n: ROM_BASE + o for n, (o, _) in placed.items()}
        if new == addrs:
            break
        addrs = new
    # final pass with settled addresses
    placed = {}
    for rec, names in LAYOUT.items():
        off = CHUNKS[rec]
        for name in names:
            off = (off + 3) & ~3
            code = _code(name, ROM_BASE + off, addrs)
            assert ROM_BASE + off == addrs[name], name
            placed[name] = (off, code)
            off += len(code)
    return placed


def _place_all(rom, placed):
    for name, (off, code) in placed.items():
        rom.write(off, code, f"stackables: {name} ({len(code)} bytes)", expect=bytes(len(code)))


def _bl_to(src_off, name, placed):
    return _assemble(f"bl {ROM_BASE + placed[name][0]:#x}", ROM_BASE + src_off)


def _jump_head(src_off, name, placed):
    """8 bytes at a 4-aligned function head: ldr r3,[pc,#0] ; bx r3 ; .word routine|1."""
    assert src_off % 4 == 0
    return bytes.fromhex("004b1847") + struct.pack("<I", (ROM_BASE + placed[name][0]) | 1)


NOP = bytes.fromhex("c046")

# Every hook: (file offset, original bytes, builder(placed) -> new bytes, note)
HOOKS = [
    (0x5AA50, "f0b5071c38880349", lambda p: _jump_head(0x5AA50, "add_hook", p),
     "TryAddItemToBag head -> add_hook (merge into a stack)"),
    (0x5D548, "011c182908d80548", lambda p: _jump_head(0x5D548, "clear_hook", p),
     "ClearInventoryItemKindAtIndex head -> clear_hook (field use / throw take one)"),
    (0x7E216, "fdf783fc", lambda p: _bl_to(0x7E216, "use_remove", p),
     "item menu, after a successful use: remove -> use_remove (take one)"),
    (0x5BC02, "0af08bfb", lambda p: _bl_to(0x5BC02, "throw_spawn", p),
     "thrown item lands: spawn -> throw_spawn (landed item is always one)"),
    (0x5ADD4, "f0b54f464646c0b4", lambda p: _jump_head(0x5ADD4, "value_hook", p),
     "CalculateItemValue head -> value_hook (stack value = value x count)"),
    (0x82894, "daf714f9", lambda p: _bl_to(0x82894, "stock_wrap", p), "shop stock 2 -> stock_wrap"),
    (0x828AC, "daf708f9", lambda p: _bl_to(0x828AC, "stock_wrap", p), "shop stock 3 -> stock_wrap"),
    (0x828C4, "daf7fcf8", lambda p: _bl_to(0x828C4, "stock_wrap", p), "shop stock 4 -> stock_wrap"),
    (0x61218, "38048023", lambda p: _bl_to(0x61218, "hud_count", p), "field quick-item HUD counts items"),
    (0x80C0C, "08880128", lambda p: _bl_to(0x80C0C, "panel_count", p), "menu quick panel counts items"),
    (0x808C4, "dff7c8f9", lambda p: _bl_to(0x808C4, "icon_count", p), "bag grid, selected icon + count"),
    (0x808F6, "dff7aff9", lambda p: _bl_to(0x808F6, "icon_count", p), "bag grid, icon + count"),
    (0x44620, "10888842", lambda p: _bl_to(0x44620, "trade_count", p), "trade: count items, not slots"),
    (0x44A8C, "013a27800f80002a", lambda p: _bl_to(0x44A8C, "trade_take", p) + NOP + bytes.fromhex("002a"),
     "trade: take items, not slots"),
    (0x56986, "0888a842", lambda p: _bl_to(0x56986, "gate_count", p), "inventory gate: count items"),
    (0x56B10, "013b15800d80002b", lambda p: _bl_to(0x56B10, "gate_take", p) + NOP + bytes.fromhex("002b"),
     "inventory gate: take items"),
    (0x68544, "208a0a2803d1f4f7e1fe", lambda p: bytes.fromhex("201c") + _bl_to(0x68546, "pick_check", p) + NOP * 2,
     "pickup request: a full bag still accepts what fits a stack"),
    (0x82F9C, "01f0c6fd", lambda p: _bl_to(0x82F9C, "exit_npc", p),
     "shop / storage / forge menu exit: merge separate consumables into stacks"),
    (0x7BA8C, "eaf7a6fa", lambda p: _bl_to(0x7BA8C, "exit_ring", p),
     "ring item menu exit: merge separate consumables into stacks"),
]


def stackables(rom):
    """Identical consumables stack in one bag slot up to 99, with the count drawn on the bag icon (all parts)."""
    placed = layout()
    _place_all(rom, placed)
    for off, orig, build, note in HOOKS:
        new = build(placed)
        assert len(new) == len(bytes.fromhex(orig)), (note, len(new))
        rom.write(off, new, note, expect=bytes.fromhex(orig))
    rom.report.append("stackables: consumables stack to %d (%d ids); untested in play" % (MAX_STACK, len(STACKABLE)))


PATCHES = {
    "stackables": (stackables, False),
}
