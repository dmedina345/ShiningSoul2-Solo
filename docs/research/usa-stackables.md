# Stackable consumables (USA): analysis and patch

Historical research. For current playtest behavior see the [release checks](../checks/).

Helper report, 2026-11-24. Written from static analysis, then partly tested in mGBA the same day
(see "Test results" near the end; one bug found and fixed there).
Module: `hack/stackables.py`, one patch `stackables` (flag False). Check scripts (scratch):
`build/ref/scratch-stack/check_stackables.py` (builds on `build/run/base.gba`, disassembles every
routine, flags any 32-bit instruction other than `bl`, any `bl` to an unknown target, and any
original branch that lands inside a hook) and `combo_check.py` (all default patches + this one:
applies cleanly; no byte overlap with `hack/qol.py`). Both pass.

VERIFIED = I read the bytes in the USA ROM this session. UNVERIFIED = inferred (decomp, community
notes) and not read.

## What the player gets

- Herbs, potions, foods, bombs and the other consumables in `STACKABLE` (35 ids) share one bag slot,
  up to 99.
- Picking one up joins an existing stack, even when the bag is full, if the whole count fits.
- Using one (menu, quick slot) or throwing one (quick slot) takes one; the slot empties at zero.
- Buying still takes a new slot while you shop (the shop's own placement code is untouched), but
  when the item menu closes, the bag is consolidated: separate slots of the same consumable merge
  into stacks. Same for an old save's loose potions, the first time the menu is closed.
- Selling a stack sells all of it, at the stack's value (value x count).
- The bag grid draws the count on any stack of 2 or more, with the game's own sprite digits (the
  ones the quick-item HUD uses). The quick-item HUD and the menu's quick panel, which already showed
  "how many of this item you have" by counting slots, now count items.
- Not stackable (unchanged): key items, Valuing Scroll (12), Soul Return (7), face balloons,
  trophies (dogs, beetles, machines, letters), unnamed ids. Stash/storage slots never merge.

## Step 1: every path that touches a bag item (USA)

Bag = 25 slots x 16 bytes at `[0x03003600] + 0x15C` (VERIFIED: `movs rX,#0xAE ; lsls rX,#1` in every
function below). Stash = `[0x03003600] + 0x2EC` (VERIFIED in FindFirstEmptyStashSlotInFirst25).

| Path | USA site | What it does with the slot | Status with the patch |
|---|---|---|---|
| Add (all adds funnel here) | TryAddItemToBag `0x0805AA50` (VERIFIED) | gold merges; anything else copies 16 bytes into the first empty slot via CopyItemToBagSlot `0x0805CFB4` | HOOKED (head) |
| Ground pickup | EnqueueLinkFieldItemPickupRequest `0x0806852C` refuses when FindFirstEmptyBagSlot = -1 unless gold has room (VERIFIED); the message handler `0x080671D6` calls TryAdd with the field record + 0x10 (VERIFIED) | full bag = refused | HOOKED (`0x08068544`, `0x0805AA50`) |
| Field item record | PlaceFieldItemNearPosition `0x0805B220` copies all 16 bytes (decomp, UNVERIFIED in USA bytes); link spawn `0x0806628C` copies 16 bytes into the message with CpuSet 0x04000004 (VERIFIED) | a dropped stack keeps its count on the ground | unchanged, conserving |
| Monster drop | GenerateActorDropRecord (decomp: zeroes 16 bytes first) | +4 = 0 | reads as 1 |
| Quest / NPC rewards | ~40 dialogue functions call TryAdd with a stack record (type/id set, tail often uninitialised, e.g. `0x080673E0`) (VERIFIED list via bl scan) | new slot | count forced to 1 (caller not on the honour list) |
| Starting items | InitializeNewCharacterStatsAndItems `0x0801A888`: 12-byte gear records via PlaceItemInInventoryLocation; no consumables in any class block `0x4DC428..` (VERIFIED) | none | unchanged |
| Use, item menu | `0x0807E1E0` use (item-use `0x0805BCC8` on held copy at menu+0xF4), then `0x0807E216` RemoveItemFromInventoryLocation(kind, index) unless kind 0xB (shop: pays instead) (VERIFIED) | whole slot removed | HOOKED: bag stack loses one |
| Use, quick slot (field) | TaskPlayerGameplayState `0x0800D5E0` FindBagItemOneIndex(id), `0x0800D628` use, `0x0800D634` ClearInventoryItemKindAtIndex(index) (VERIFIED) | type cleared | HOOKED (`0x0805D548` head): one taken |
| Throw, quick slot | `0x08011A46` find, `0x08011A50` ClearInventoryItemKindAtIndex (VERIFIED); RunThrownItemTrajectory `0x0805B5E4` builds the landed item at sp+0x44 with only type/id set (VERIFIED `0x0805B638`) and spawns it at `0x0805BC02` (VERIFIED) | type cleared; landed item has a junk tail | HOOKED: one taken; landed item count cleared |
| Other ClearKind callers | ClearBagCurrencyAndReturnHalfTotal `0x0805D5A4`, SpendInventoryCurrency `0x0807BE24/44` (VERIFIED) | gold only | unaffected (type 10 reads as 1, cleared as before) |
| Drop from menu | `0x0807E3A8` spawns a field item from the held copy, `0x0807E3FC` removes the slot (gold: partial amount at +0xF8) (VERIFIED) | whole slot dropped | unchanged: the whole stack goes to the ground with its count, pickup restores it |
| Sell | SellHeldInventoryItem `0x0807BEBC`: remove slot, CalculateItemValue `0x0805ADD4`, /10 for consumables (min 1), gold via TryAdd, PlaceLoc back on failure (VERIFIED) | whole slot sold for one item's price | HOOKED (`0x0805ADD4` head): value x count |
| Buy | `0x0807E54C` price check CalculateItemValue(stock) vs SumBagAndStashCurrency, copy stock to held, cursor to FindFirstEmptyBagSlot `0x0807E5AA`, placed with PlaceItemInInventoryLocation (VERIFIED) | new slot | unchanged; merged at menu exit |
| Shop stock | BuildTwelveItemRecords `0x0805CAC0` writes type/id only for consumables (VERIFIED), called at `0x08082894/AC/C4` | tail = stale menu RAM | HOOKED: count field cleared |
| Menu moves, storage, equip | ~30 RemoveItemFromInventoryLocation `0x0807BB20` and ~90 PlaceItemInInventoryLocation `0x0807BC48` calls; both copy/clear whole 16-byte records (VERIFIED for the two functions; the menu state machine itself NOT audited call by call) | whole record moves | unchanged, conserving |
| Storage (warehouse) | menu array at menu+0x104 written back to stash `+0x2EC` at `0x08082EE6` (VERIFIED) | whole records | unchanged; stash stacks never merge |
| Forge, Temple of Light | forge `0x08083C08` takes location 0x10 slots (menu+0x104..0x124), result at menu+0x134 added with TryAdd `0x0807F6B8/F712/F770`; menu exit returns leftovers with TryAdd `0x08082F4A/F98` (VERIFIED) | gear / materials | honour list keeps any count |
| Quest "has / take item" | inline loops in RunWanby, ConsumeItem29, ExchangeItem*, AttemptItem42, ProcessItemFortySix, RemoveBagItem34... all test type 1 ids 34, 35, 41, 42, 45, 46, 47, 48, or other types (VERIFIED by scanning every 0x15C/0x15E site) | count/clear slots | not stackable ids: unchanged |
| Table trade | ExecuteTableDrivenItemTrade `0x080444E4`, table `0x506A80` (0x3C bytes): Red Shoe->Blue Shoe, **Apple->300 gold, 5 Herbs->Healing Drop, 4 Healing Drops->Healing Water** (VERIFIED). Count loop `0x08044620`, removal loop `0x08044A7A` | counts slots, clears whole slots | HOOKED: counts and takes items |
| Inventory gates | RunInventoryGateTrigger `0x080566FC` count loop `0x08056986`, removal `0x08056AF8`; type/id/count come from map data (not enumerated) | counts slots, clears whole slots | HOOKED: counts and takes items |
| World map item checks | TaskSelectWorldMapDestination `0x0800BB00/46` CountMatchingBagItemSlots(1, 49 / 44) (Labyrinth Map, Dungeon Map) (VERIFIED) | key items | unchanged |
| Dead script helpers | CountMatching `0x08058064` (only the map calls), TryAddRepeated `0x080580A4`, RemoveMatching `0x0805810C`, HasEmptyBagItemSlot `0x080581EC`: no bl and no pointer anywhere (VERIFIED) | - | unused |
| Full bag wipe | TaskPlayerGameplayState `0x0801342A` zeroes all 16 bytes of every slot (VERIFIED) | - | unchanged |
| Souls at save | CoordinateSnapshotSaveFlow `0x0806308A` clears +6 of type-7 slots (VERIFIED) | - | unaffected |
| Save / load | SaveCurrentCharacterSlot `0x0807A00C` copies 0xCB0 bytes of the character record verbatim (memcpy `0x080B9114`) plus a byte checksum; load `0x0807A0F4` copies back (VERIFIED) | verbatim | count survives |
| Link play | spawn message carries 16 bytes (VERIFIED); a received "use or keep" item at `0x080673E0` is built as {1, id} (VERIFIED) | - | NOT TESTED (no second player) |
| Display | quick HUD counter `0x080611F0` (counts matching slots, draws with `0x0805FA98`) and menu quick panel `0x08080C02` (VERIFIED); bag grid icons `0x080808C4`/`0x080808F6` (5 x 16 px, x = 0x58 + 16*(i%5), y = 0x20 + 16*(i/5)) (VERIFIED) | - | HOOKED |

## Step 2: the count field

Type-1 slot: `+0` type 1, `+2` id, **`+4` count (1..99), `+5` marker 0xC5**. A slot counts as N
only when type = 1, the id is in `STACKABLE`, +5 = 0xC5 and 1 <= +4 <= 99; everything else counts
as one. Why this is safe:

- Nothing reads +4/+5 of a consumable: CalculateItemValue (decomp) reads only the record price for
  kind 1; the item-use function `0x0805BCC8` reads only [item] and [item+2] (VERIFIED for r4); the
  text drawer reads only the name (decomp); gold (type 10) uses +4 as a u32 and forge materials
  (type 9) use +4 as the grade, both outside type 1. The Chinese mod used +4 as the count for
  months (UNVERIFIED corroboration).
- Old saves and fresh items: +4/+5 may be junk (shop stock and quest rewards leave the tail
  uninitialised; I confirmed that for shop stock and the thrown-item record). The marker makes junk
  read as one; the only way junk could read as N is a stale copy of one of our own stacked records,
  which is why the three sources that can carry one are cleaned (shop stock, thrown item) or ignored
  (only the callers on the honour list keep an incoming count: ground pickup `0x080671DB` and the
  forge / menu-exit returns `0x08082F4F`, `0x08082F9D`, `0x0807F6BD`, `0x0807F717`, `0x0807F775`).
- Empty slots keep their old bytes (only the type is cleared), but every write into an empty slot
  copies a full 16-byte record, and the add hook writes the count itself after copying.

## Step 3: design

- add: if the incoming item is stackable, take its count (honour list) or 1, and look for a bag slot
  of the same id with count + n <= 99; bump it. Otherwise copy into the first empty slot and write the
  count. Otherwise refuse (return 0) **without having changed anything** (no partial top-up, so no
  caller can duplicate or lose a remainder).
- take one: ClearInventoryItemKindAtIndex and the menu's post-use removal decrement; at one, the old
  clear runs (type only, the throw code reads the id afterwards).
- full bag: the pickup request accepts a stackable item whose whole count fits an existing stack.
- sell: value of a stack = value of one x count (the sell routine then divides by 10, min 1; note a
  1-gold item sells for 10% of the stack, not 1 each).
- trades / gates: count items, take items (a partly used stack keeps the rest).
- consolidate when either menu task ends (ring item menu `0x0807BA8C`, shop / storage / forge menu
  `0x08082F9C`): merges same-id slots (count conserved by construction).

## Step 4: display

`icon_count` draws the count before the icon (the game draws the HUD number before the icon too, so
it sits on top) with DrawNumber `0x0805FA98(x, y+8, count, 0)`, the same offset the menu quick panel
uses for its counts (icon at y+0x10, number at y+0x18). Those are the game's white sprite digits on
the dark menu: brightness contrast, no hue cue. UNVERIFIED: exact pixel placement in the bag grid
(digits extend left of x: tens at x-6, hundreds at x-12 per the routine) and whether 24 extra numbers
can run out of sprites; offsets are `COUNT_DX/COUNT_DY` in the module.

## Step 5: patch sites (file offset, expect, new, why)

New code: glove records 85-90, language slots only (`0x41A5BC`, `0x41A754`, `0x41A8EC`, `0x41AA84`,
`0x41AC1C`, `0x41ADB4`; 204/200/176/134/146/116 of 248 bytes). All zero in the base ROM (VERIFIED).

| Offset | Expect | New | Why |
|---|---|---|---|
| `0x5AA50` | `f0b5071c38880349` | `004b1847 55a74108` | TryAddItemToBag head -> add_hook (replays the 4 instructions, resumes `0x0805AA58`) |
| `0x5D548` | `011c182908d80548` | `004b1847 eda84108` | ClearInventoryItemKindAtIndex -> clear_hook |
| `0x7E216` | `fdf783fc` | `9cf383fb` | menu post-use RemoveLoc -> use_remove |
| `0x5BC02` | `0af08bfb` | `bef3adfe` | thrown item spawn -> throw_spawn (clears +4) |
| `0x5ADD4` | `f0b54f464646c0b4` | `004b1847 75a94108` | CalculateItemValue head -> value_hook (resumes `0x0805ADDC`) |
| `0x82894` `0x828AC` `0x828C4` | `daf714f9` `daf708f9` `daf7fcf8` | `98f3f6f8` `98f3eaf8` `98f3def8` | shop stock -> stock_wrap |
| `0x61218` | `38048023` | `b9f342fc` | quick HUD counter -> hud_count |
| `0x80C0C` | `08880128` | `99f354ff` | menu quick panel counter -> panel_count |
| `0x808C4` `0x808F6` | `dff7c8f9` `dff7aff9` | `9af308f9` `9af3eff8` | bag grid DrawItemIcon -> icon_count |
| `0x44620` | `10888842` | `d6f3fcfa` | trade count -> trade_count |
| `0x44A8C` | `013a27800f80002a` | `d6f3d6f8 c046 002a` | trade removal -> trade_take, keeps `cmp r2,#0` |
| `0x56986` | `0888a842` | `c4f361f9` | gate count -> gate_count |
| `0x56B10` | `013b15800d80002b` | `c4f3acf8 c046 002b` | gate removal -> gate_take, keeps `cmp r3,#0` |
| `0x68544` | `208a0a2803d1f4f7e1fe` | `201c b2f399fb c046c046` | pickup "bag full" test -> pick_check |
| `0x82F9C` | `01f0c6fd` | `97f348ff` | shop / storage / forge menu exit (task `0x08082468`) -> exit_npc: consolidate, then the original `0x08084B2C` |
| `0x7BA8C` | `eaf7a6fa` | `9ff3c6f9` | ring item menu exit (task `0x0807B5FC`, after its loop) -> exit_ring: consolidate, then the original `0x08065FDC` (added after testing, see below) |

Every mid-function hook sits in a function that already calls other functions (LR saved), and
the check script found no branch into the middle of any replaced range.

## Risks: what could corrupt or lose items if a site was missed

1. **A menu path I did not audit that uses up a consumable by removing its slot** (any RemoveLoc
   other than `0x0807E216` that means "consumed"): the whole stack would vanish. I found no other
   consume path, but the item menu (`0x0807C044..0x08084700`, ~120 remove/place calls) was not
   audited call by call.
2. **A path that builds a type-1 record from a stale copy of a stacked slot and feeds it through an
   honoured caller or PlaceLoc**: duplicates. Covered for shop stock and thrown items only.
3. **Link play**: dropping a stack for a partner, or a partner's pickup, depends on code I could not
   test; a stack might arrive as one item (loss) on the partner's side. Advise: no stacks in link
   play until tested.
4. **Consolidation at menu exit** rewrites bag slots after every menu close. If some code keeps a bag
   *index* across a menu close (quick slots store ids, not indices: VERIFIED at `0x0800D5CC`), it
   would point at an emptied slot. None found.
5. **Sprites**: up to 24 extra 1-2 digit numbers in the bag grid may exhaust OAM and make other menu
   sprites flicker or vanish (display only, no data).
6. **Other helpers**: the shared-warehouse helper's module was not present when I checked; it will
   very likely touch the stash / menu exit (`0x08082EE6`, `0x08082F9C`) and must be checked against
   this one for byte overlap (`combo_check.py` does it once `hack/warehouse.py` exists).
7. Soul Return and Valuing Scroll are excluded; if the lead adds them to `STACKABLE`, the death
   revive and identify paths need their own audit first.

## Test plan (mGBA, `-g`; `python tools/gdb.py serve` running)

Slot i of the bag is at `[0x03003600] + 0x15C + 16*i` (fresh game: `0x02003D6C + 16*i`);
`python tools/gdb.py char` prints all 25 slots raw. A stack reads `01 00 <id> 00 <count> c5 ...`.
To make test stock fast: `python tools/gdb.py write <slot addr> 0100000005c5` = 5 Herbs.

1. Boot an **old save** with several loose Herbs. Open and close the item menu: the Herbs merge into
   the earliest Herb slot, `+4` = the number of loose Herbs, `+5` = c5, the other slots' type = 0.
   The bag grid shows the number on the icon (screenshot, colour and greyscale).
2. **Pickup**: kill monsters until a Herb drops; with a Herb stack of 5, walk over it: same slot,
   `+4` = 6, no new slot. Fill the bag (24 items + gold), stand on a Herb: still picked up into the
   stack. Stand on a Healing Drop with no Drop stack: refused as before.
3. **Use (menu)**: use one Herb from a stack of 6: HP rises, `+4` = 5. Use down to one, then the last:
   slot type 0. Use a non-stackable (Valuing Scroll): removed as before.
4. **Quick slot use**: put Herb on a quick slot; the HUD number equals the stack count (not 1).
   Use it in the field: `+4` drops by one, HUD number follows.
5. **Throw**: quick-slot throw a Herb from a stack of 3: `+4` = 2; the landed Herb, picked up, gives
   `+4` = 3 (not more). Throw a Bomb from a stack: one bomb used, `+4` - 1.
6. **Drop** a stack of 4 from the menu: slot cleared; pick it up again: one slot with `+4` = 4.
7. **Sell** a stack of 10 Herbs (price 20): gold rises by 20 (10 x 20 / 10). Sell a single Herb: +2.
8. **Buy** 3 Herbs with a Herb stack in the bag: three new slots while in the shop; after leaving
   the menu they merge into the stack. Check the shop shows normal prices (stock count cleared:
   shop stock records at menu+0x104 have `+4` = 00 00 for consumables).
9. **Trade** (the NPC of table `0x506A80`: 5 Herbs -> Healing Drop): with one stack of 7 Herbs the
   trade is offered and leaves `+4` = 2; with 4 Herbs it is refused. Apple -> 300 gold takes one Apple.
10. **Storage**: put a stack into storage and take it back: count unchanged (stash slot at
    `[0x03003600] + 0x2EC + 16*k` shows the same `+4/+5`). Two stacks stored stay two slots.
11. **Save and load**: save with a stack of 37, reset, load: `+4` = 0x25.
12. **Gold**: pick up, drop and spend gold, sell gear, forge once: gold slot amounts as before.
13. **Gates**: walk through any item-gated door (Tower Key / Prison Key style): works as before
    (those ids do not stack).
14. **Link** (if a second GBA or emulator link is available): drop a stack for the partner; record
    what arrives. Until then, mark link as untested.

## Test results (mGBA, 2026-11-24)

Build: `python tools/build.py --with stackables --out build/run/stack.gba`, fixture
`build/saves/town-warrior.sav` via `tools/loadgame.sh`. Scratch helpers:
`build/ref/scratch-stack/poke.py` (write bag slots), `cur.py` (item menu cursor: menu+4 index,
+0x18 location; 0 bag, 9 character, 10 DROP, 11 shop stock, 12 SELL, 20 gold amount),
`field.py` (ground items: pool pointer `0x03005EA8`, 16 x 0x20, item at +0x10).

Controls found: in the item menu, A picks an item up, A on the character portrait (location 9) uses
it, A on DROP drops it; in the field, B uses the selected quick item (tap or hold), A picks up a
ground item; in a shop, A on a stock item then A on an empty bag slot buys, A on SELL sells.

| Step | Result |
|---|---|
| 1 old save merges at menu close | FAILED first (the lead saw it): `0x82F9C` is the exit of the NPC-opened menu task (`StartItemCollectionInteractionMenuTask`, callback `0x08082468`), not of the ring item menu (`StartInventoryMenuTask`, callback `0x0807B5FC`). FIXED: `consolidate` is now a plain function called by two exit wrappers, `exit_npc` (`0x82F9C`) and the new `exit_ring` (`0x7BA8C`). Re-run: three loose Herbs became `01 00 00 00 03 c5` in slot 0, slots 1-2 emptied; Angel Wing got `01 c5`. PASS |
| 1b count on the bag icon | PASS: white digits with a black outline at the icon's lower right, readable in greyscale; "3", "5", "37" checked (2 digits stay inside the cell). Hidden under the hand cursor when the cursor is on that slot (as the game's own sprites are) |
| 2 pickup into a stack | PASS: dropped stack of 3 picked up (A) into a Herb slot of 1 -> `04 c5`, no new slot. Full bag (24 items + gold): a dropped Herb joined the stack (4 -> 5). Full bag, Angel Wing with no room: refused, stayed on the ground; picked up once a slot was freed |
| 3 use from the menu | PASS: HP 10 -> 30, count 5 -> 4; with count 1 the slot's type cleared to 0. Non-stackable use NOT RUN (same original code path) |
| 4 quick slot | PASS: field HUD showed "5" for a stack of 5; menu quick panel showed "37"; B used one (HP 10 -> 30, 5 -> 4) |
| 5 throw | NOT RUN: no throw happened in town (long B only uses; Bombs do nothing in town). Needs a dungeon |
| 6 drop / pick up a stack | PASS: stack of 3 dropped (ground record kept `03 c5`), picked up with count intact |
| 7 sell | PASS: stack of 3 Herbs showed 6G in the SELL box and paid 6 (400 -> 406); slot emptied |
| 8 buy | PASS: three Herbs bought into three slots (406 -> 346 with 20G each; stock records had a clean `+4`, prices normal); leaving the shop merged them into one `03 c5` slot |
| 9 trade (5 Herbs -> Healing Drop) | NOT RUN: trade NPC not located |
| 10 storage | NOT RUN: storage opens through Azie, not found; the bedroom shelf does not react to A |
| 11 save / load | PASS: saved with a stack of 37 (game resets to the title), reloaded: `25 c5`, and the icon shows "37" |
| 12 gold | PASS: dropped 46 of 346 gold with the amount selector, picked it up, 346 again; buy and sell amounts above correct |
| 13 gates | NOT RUN: no gate in the fixture (the gate ids found are key items, which never stack) |
| 14 link | NOT RUN: no second player |

No step lost or duplicated an item. Not covered in play: throw, the Herb trade, storage, gates,
link, monster drops and the quest rewards that use TryAdd.

## What remains

- Buying straight into an existing stack, and moving one item off a stack in the menu (split), need
  hooks inside the item menu's move/place state machine (the Chinese mod needed nine hooks there and
  four releases of fixes). Not attempted; consolidation at menu exit gives the same end state.
- Storage slots do not merge and show no count.
- Ground items show no count.
- Everything above is untested in play.
