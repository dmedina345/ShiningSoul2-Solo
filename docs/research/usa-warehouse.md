# Shared warehouse (USA): save format, storage code, design, patch

Historical research. For current playtest behavior see the [release checks](../checks/).

Helper report, 2026-11-24. Parts 1-8 were written from static analysis; part 9 ("Test results")
records the in-play test in mGBA done afterwards (same day). VERIFIED = I read the USA bytes or disassembly in this session. UNVERIFIED = from the
Europe decompilation, the community repo or reasoning, not checked in USA code.

Module: `hack/warehouse.py` (`PATCHES = {"shared_warehouse": (shared_warehouse, False)}`), plus a
save-file inspector: `python -m hack.warehouse show <copy.sav>`.
Check script: `build/ref/scratch-warehouse/check_warehouse.py` (builds into a copy of `base.gba`,
lists writes, disassembles). Design model test: `build/ref/scratch-warehouse/model_test.py`
(26 scenario checks, all pass; it tests the rules, not the assembled code).

## Summary

- **Save layout.** 64 KB Flash = 16 sectors of 4 KB. Slot s (0-7) is sector s (the character
  record, 0xCB0 bytes + checksum) plus sector s + 8 (a second 0x51C-byte block + checksum). All 16
  sectors belong to the eight slots. **The storage lives inside the character record**: 75 slots of
  16 bytes at record + 0x2EC, shelf count at + 0x76.
- **Recommended design: "newest copy wins".** Each save made by the hack writes a 16-byte tag
  (generation number + hash of the storage) into the unused tail of its own sector (offset 0xCC0,
  past everything the game reads). When a character is loaded or created, it takes the storage of
  the slot with the highest valid tag. Each save still writes only its own slot. No new flash area,
  no writes to other characters' sectors, saves stay readable by the unmodified game.
- **Old saves** join one at a time: the first one loaded and saved becomes the shared
  storage; each other old character's own items are merged into the free slots the first time it is
  loaded, followed at once by one save of that character (so the merge can never run twice). If its
  items do not fit, nothing changes and it keeps its own storage until it has room.
- **Delivered:** the patch (built and disassembled, all Thumb-1, 988 bytes in glove records 91-96,
  three 4-byte hooks), the inspector, a fixture writer, and this test plan. **Not delivered:** the
  world-map warehouse byte (its USA site could not be found statically; see part 5).

## 1. Save layout (VERIFIED unless marked)

| What | Where (USA) | Notes |
|---|---|---|
| Flash library | `FLASH512_V131` at file `0x3664E0`; `IdentifyFlash` `0x080B8524` | stores `ProgramFlashSector` ptr at `0x0300782C`, `EraseFlashChip` `0x03007838`, `EraseFlashSector` `0x0300783C` |
| Read wrapper | `ReadFlashBytes` `0x08001B04` (sector, offset, dest, size) -> `ReadFlash` `0x080B829C` | |
| Program wrapper | `ProgramSupportedFlashSector` `0x08001B14` (sector, src): IME off, `[0x0300782C]` (erase 4 KB + program 4 KB from src), IME on | returns 1 if flash flag `0x03000018` is 0 |
| Verify wrapper | `VerifySupportedFlashSector` `0x08001B54` | |
| **Save** | `SaveCurrentCharacterSlot` `0x0807A00C` | see below |
| **Load** | `LoadCharacterSaveSlotIfChecksumsValid` `0x0807A0F4` (slot) | see below |
| **Delete** | `InvalidateCharacterSaveSlot` `0x0807A1C8` (slot) | see below |
| File-select summaries | `0x0807A25C` (8 slots, 0x74-byte entries) | |
| Select / create | `0x0807A39C` (summary table, slot) | only caller `0x08003684` |
| Unused reader | `0x0807A458` reads 0xCB4 bytes of sector s, checks the record checksum | no `bl` callers found |

**Who touches Flash.** `0x08001B14` is called only by the save (`0x0807A086`, `0x0807A096`) and
the delete (`0x0807A204`, `0x0807A22E`). The `ProgramFlashSector` pointer is loaded only by that
wrapper and the library's own NBytes/verify variants (which have no callers). `EraseFlashChip`
and `EraseFlashSector` pointers are only stored by `IdentifyFlash` (erase-sector runs inside
program-sector). Readers: the loader (`0x0807A118`, `0x0807A126`) and `0x0807A472`. Save callers:
`0x080036A2` (right after select), `0x08061E62`, `0x08062206`, `0x0806231E`, `0x080624C8`,
`0x08064ECC` (all save the current character; their purposes from Europe names, UNVERIFIED).
No function pointers to the save/load/delete functions exist in the ROM.

**Save (0x0807A00C).** Allocates two 4 KB heap buffers; copies 0xCB0 bytes from `[0x03003600]`
(the character record) into the first and 0x51C bytes from `[0x03004360]` into the second; stores
`~(8-bit byte sum)` at +0xCB0 and +0x51C; programs sector `record+0x18` with the first buffer and
sector `record+0x18 + 8` with the second (each a full 4 KB erase + program; the bytes after the
checksum are whatever the heap held); then verifies both sectors. Returns 0 on success.

**Load (0x0807A0F4).** Reads both sectors (4 KB each) into heap buffers; if both checksums match it
copies 0xCB0 / 0x51C bytes into the two RAM blocks and returns 1, else returns 0 and copies nothing.
Nothing past +0xCB0 / +0x51C is read. (The record checksum is the only integrity check: no magic,
no version.)

**Delete (0x0807A1C8).** Programs sector s from a zeroed 0xCB4-byte buffer and sector s + 8 from a
zeroed 0x520-byte buffer, checksum byte 0 (all-zero data needs 0xFF), so both fail verification.
The library programs 4 KB from those short buffers, so the sector tails get heap bytes.

**File select (0x0807A25C).** For each of the 8 slots it calls the loader (which loads that slot
into the RAM record!) and builds a 0x74-byte entry (class +0x14, +0x16, level +0x2C, EXP +0x28,
mode bits from block 2, stats, name from record +0x00, 10 halfwords). A slot that fails either
checksum gets a zero entry and is shown as empty. **A failed slot is shown as empty, not erased:
its bytes stay on the cartridge until a new character is saved into it.**

**Select / create (0x0807A39C).** Calls `0x080132B4` (frees and re-allocates the two RAM blocks
and resets the record: all 75 storage slots cleared, shelves +0x76 = 1, VERIFIED at
`0x080134DC-0x0801355E`), then the loader. Loaded: continues at `0x0807A3F4`. Failed: a new
character: class from the entry, `record+0x18 = slot`, name copied, then
`InitializeNewCharacterStatsAndItems` `0x0801A888` at `0x0807A3EA`. So a new character is only
ever created in a slot that failed to load.

**One slot on the cartridge (.sav offsets, slot s):**

| .sav offset | Size | Content |
|---|---|---|
| `0x1000*s + 0x000` | 0xCB0 | character record (name +0x00, class +0x14, slot +0x18, STR.. +0x1C, EXP +0x28, level +0x2C, shelves +0x76, bag 25x16 at +0x15C, **storage 75x16 at +0x2EC..+0x79B**) |
| `0x1000*s + 0xCB0` | 1 | `~bytesum(record)` |
| `0x1000*s + 0xCB1..0xFFF` | | unused tail (heap garbage in the original) |
| `0x1000*s + 0xCC0..0xCCF` | 16 | **the hack's tag** (`53 53 57 31` "SSW1", gen u32, storage hash u32, check u32) |
| `0x8000 + 0x1000*s` | 0x51C | second block (from `[0x03004360]`; per-character progress state, not decoded) |
| `0x8000 + 0x1000*s + 0x51C` | 1 | `~bytesum(block 2)` |

Comparison with Europe: record 0xCA4 bytes, storage at +0x2E0, shelves +0x6A, slot +0x0E; USA adds
12 bytes before the bag (bag +0x15C instead of +0x150). The Japanese-derived ROM used by the
community: record 0xCAC, storage +0x2E8, shelves +0x72 (read from their patch code).

## 2. The storage in RAM and the code that uses it (VERIFIED unless marked)

- RAM: record pointer `[0x03003600]` (a heap block of 0xCB0, re-allocated at every file select;
  a fresh game had it at `0x02003C10`, so storage at `0x02003EFC`, shelves at `0x02003C86`).
  Storage = record + 0x2EC, 75 x 16 bytes (u16 type, u16 id, then item-specific bytes; type 0 =
  empty). Shelf count u16 at record + 0x76; usable slots = 15 x shelves; the menus switch on
  shelves 1-5. **The cheat-site claim "+0x2A" is wrong; it is +0x76.**
- Gold in storage is ordinary type-10 items in storage slots (amount at +4), so it is shared with
  the rest automatically.
- Readers/writers found (by the `movs #0xBB; lsls #2` = 0x2EC idiom and the +0x76 reads; the list
  may not be complete, but the design does not depend on it because no game code is changed):
  `FindFirstEmptyStashSlotInFirst25` `0x0805CF88`, `CopyItemToStashSlot` `0x0805CFE4` (index
  clamped to 15 x shelves), `SumBagAndStashCurrency` `0x0805B04C`, `SumStashCurrency` `0x0805D3CC`
  (all 75), `FindLargestUncappedStashCurrencyStack` `0x0805D618`, `TryAddItemToBag` (`0x0805AB6A`,
  `0x0805ABA0`, `0x0805ABF6`), `SpendInventoryCurrency` `0x0807BE5A`, gold-spending dialogues
  `0x0803C05E` / `0x0803C902`, and the item menu `ProcessItemMenuInteractionState` (storage page at
  `0x08082962`, `0x08082ED0`-`0x08082EE0`, shelf switches `0x080824D4`, `0x08082C22`). Buying a
  shelf: `0x0807F044` adds 1 to record + 0x76 (after a payment call `0x0807BDBC`; the "You can buy
  another shelf" lines belong to the keeper Azie). Other idiom hits (`0x080134E4` reset,
  `0x0802BC5E`, `0x0804811E`, `0x08049D4A`, `0x0804AB1C`, `0x08057FE2`, `0x0805802E`) are scene
  code that sums or clears storage; not read in detail.
- Forging from storage: not found (the forge reads the bag; UNVERIFIED).
- Selling from storage: not traced. Irrelevant to this design: whatever the menus do happens in RAM
  and is saved by the one save function.

## 3. Design options

All three must live with one fact: **there is no free sector.** 16 sectors, 8 slots x 2. Erase
granularity is one 4 KB sector, and every save of a slot erases both of its sectors. The only spare
Flash bytes are sector tails (0x34F bytes after each record checksum, 0xAE3 after each block-2
checksum), and each tail is rewritten (with heap garbage, by the original code) whenever its own
slot saves.

**(a) Everyone uses one character's storage area in Flash** (the community's beta is a variant:
it lets you browse another character's storage and, on leaving the page, re-programs that
character's whole sector with the edited storage and a new checksum; read from their code at
`0x090015DC`-`0x09001646`, which calls `ProgramSupportedFlashSector`). Risk: every deposit or
withdraw rewrites a sector of another character, so a power cut or emulator close during that write
destroys a character you were not playing; if the owner slot is empty or deleted, the storage has
no valid home (writing a valid checksum there would make a ghost character appear in the
unmodified game). It also used an EWRAM word (`0x020037E0`) whose freeness is not proven. Why it is
beta, from their own notes: never run in a combined test ("dynamic_combination_test: not_run"),
the save function differs from the one their earlier tests ran on, and the case list they still
need (power cut, empty slots, full storage, switching characters) was never run. **Rejected.**

**(b) A separate shared block in Flash.** No unused sector exists, so a "separate" block can only
sit in a sector tail, and any tail belongs to a slot whose saves erase it. A single shared copy in
one fixed tail would be wiped by that slot's saves (and by the unmodified game, which fills tails
with garbage). **Not possible as a separate block**; (c) below is the safe form of it.

**(c) Copy between blocks, chosen form: "newest copy wins" (recommended, built).** Every slot's
record already holds a full storage. The hack only adds a tag that says how new that copy is, and
copies the newest one into the character at load time.

- Load or create: find the slot with the highest valid tag (record checksum good, tag check word
  good, storage hash matches its storage bytes). A tagged character replaces its storage with it
  (and shelves = the larger count). A new character takes it. An untagged character (an original
  save) merges: its own items stay, the shared items go into its free slots (up to 15 x max
  shelves); then the hack saves that character once, tagged. If they do not fit: no change at all.
- Save (every save goes through `0x0807A00C`): write a tag (gen = newest + 1) unless this is an
  original save that has not joined while a shared copy exists; in that case the tag area is zeroed.
- Power cut during a save: as in the original, that slot can be lost. The other slots' copies are
  untouched; the newest surviving copy is the previous save, so the shared storage goes back to
  how it was before the interrupted save (the interrupted character's session is lost with it, as
  in the original). If the cut falls between the two sectors, the slot is shown empty but its
  sector s still carries the newest storage, which is used.
- Saves by the hack load in the unmodified game: the record and checksums are untouched; the tag is
  past +0xCB0 where nothing reads. Each character there shows the shared storage as it was at that
  character's last save.
- Cost: a copy-on-save "to every slot" variant was rejected (8x the flash writes, 8x the exposure).

## 4. The patch (`hack/warehouse.py`)

### Hook sites

| File offset | Expect | New | Why |
|---|---|---|---|
| `0x7A032` | `29 48 01 68` (`ldr r0,=0x03004360; ldr r1,[r0]`) | `a1 f3 23 f9` (`bl 0x0841B27C`) | save: write the tag into the record buffer (after the record copy, before checksums); the hook re-does both instructions |
| `0x7A3EA` | `a0 f7 4d fa` (`bl 0x0801A888`) | `a1 f3 14 f8` (`bl 0x0841B416`) | select, new character: run the original init, then take the shared storage |
| `0x7A3F4` | `74 20 70 43` (`movs r0,#0x74; muls r0,r6`) | `a1 f3 0e f8` (`bl 0x0841B414`) | select, loaded character: take the shared storage (and the one-time merge save), then re-do both instructions |

LR is safe at all three: both functions push LR at entry and have no `sub sp`. At `0x7A032`,
r4 (0xCB0), r5 (record buffer), r6 (block-2 buffer) are preserved by the hook.

### New code (file offset, glove record, length; all within the 248-byte slot-2..5 area)

| Offset | Rec | Bytes | Contents |
|---|---|---|---|
| `0x41AF4C` | 91 | 176 | veneers (+0 `rf`, +2 `hash_bytes`, +4 `hash_flash`); `rf` = far call to `ReadFlashBytes`; byte sum; hash h = h*33 + b; `sum_flash` (chunked); `hash_flash` (storage of a sector) |
| `0x41B0E4` | 92 | 232 | veneers (+0 `validate_slot`, +2 `scan_newest`). `validate_slot(slot, full)`: record checksum (and block-2 checksum if full), tag, hash -> 0 invalid / 1 valid untagged / 2 valid tagged + gen. `scan_newest`: highest gen over 8 slots (ties: lowest slot) |
| `0x41B27C` | 93 | 128 | `hook_save` |
| `0x41B414` | 94 | 196 | `hook_loaded` (+0), `hook_new` (+2), `adopt` |
| `0x41B5AC` | 95 | 196 | `merge` (copies shared items into free slots, records which) |
| `0x41B744` | 96 | 60 | `unmerge` (clears exactly those slots, restores shelves) |
| record 97 | | 0 | left free |

Records 91-97 were checked all-zero before use (`checkfree.py`). Every write carries `expect=`.
Thumb-1 check: the only 4-byte instructions are `bl`; `bf00` pads appear only before literal pools,
after a return. Calls into low ROM (`0x08001B04`, `0x0801A888`) go through `bx` on a register;
the `bl 0x0807A00C` from record 94 is in range (distance 0x3A149A, limit 0x400000). Flash is only read, always through the
game's `ReadFlashBytes` (the library's RAM-copied read routine), never by direct `ldrb` from
`0x0E000000`.

### The rules in one place

- `hook_save`: tag if (called from the merge save, recognised by the save function's own return
  address `0x0841B4AB`) or (own slot on the cartridge, both sectors, is invalid = new character or
  status 2 = already tagged) or (own slot is valid untagged and no tagged slot exists = the first
  character to save becomes the shared storage). Otherwise zero the tag area.
- `adopt`: no tagged slot anywhere -> nothing. New character -> merge (its storage is empty, so it
  takes the shared one), no save. Loaded and tagged -> copy the newest storage over its own (skip if
  it is the newest itself), shelves = max. Loaded and untagged -> merge; if it fits, save now
  (tagged). If that save fails and the old slot is still valid and untagged, undo the merge.

### Cost

About 2,800 `ReadFlash` calls of 1-16 bytes per save and per load (8 slots x checksum + hash).
Estimate: 0.1-0.3 s added to each save and to each character load (UNVERIFIED; measure). Stack:
deepest path (merge save inside the select function) is about 0x150 bytes more than the original
save path; the game's own verify routine already uses 0x10C. UNVERIFIED that every caller has the
headroom; the save callers run inside cooperative tasks whose stack sizes I did not find.

## 5. World-map warehouse: not ported

The community byte is CN-baseline `0x08059640` `18 -> 63`. That baseline (a 32 MB CN ROM) is not
here, and the decompile of that address in their repo is ARM-decoded garbage, so the instruction is
unknown. By their own CN-to-USA mapping notes (shifts of -0x6F4 to -0x708 near `0x0805C`-`0x0805D`)
the USA site would be near `0x08058F40`, which is NPC dialogue code (`RunFacingDialogue421`
`0x08058F30`); none of the candidate bytes there makes sense as "open storage". I did not guess a
byte. Finding it needs either the CN baseline bytes around `0x08059640` (a 0x40-byte window, masked
for `bl`, searched in USA) or an mGBA trace: break on the storage menu set-up (`0x08084B70`, the
task that installs `0x080832C5` / `0x08082FC5`; caller `0x080829AE`) when Azie opens it, and compare
with the world-map menu code. Record 97 is free for it.

## 6. What could be lost, and when (be honest)

| Situation | Effect | Compared with the original |
|---|---|---|
| First load of each old character after the hack goes in | **one extra save of that character right after loading** (if its items fit). A power cut / emulator kill during those ~1 s loses that character (record + its own items) | the original never writes on load: **new risk**, once per old character |
| Old character whose items do not fit (own + shared > 15 x 5 = 75) | nothing changes; it keeps its own storage, unshared, until it has room | none |
| Power cut during any save | that slot can be lost (as in the original); the shared storage falls back to the previous save's copy. Items deposited/withdrawn in the lost session are lost/restored together with that character | same |
| Delete the character that made the newest copy | storage falls back to the previous copy: its deposits since then vanish with it, its withdrawals come back | deleting always lost that character's storage |
| Playing the same save in the unmodified ROM, then back in the hack | each character has its own copy there; items moved there come back **duplicated** (merged again), never lost | n/a |
| Loading an mGBA **save state** made before another character saved, then saving | the state's older storage becomes the newest: **items deposited by others since that state disappear from the shared storage** (they stay in older copies only until those characters load and save) | in the original a state only rolled back its own character |
| Heap garbage accidentally forming a valid tag | needs magic + check word + a hash equal to the real storage hash: not a practical risk | n/a |
| Checksum weakness | the game's 8-bit sum is the only guard of a record, as before | same |

What can never happen by this design: a save writing another character's sectors; a load writing
anything except the one merge save of an untagged character.

## 7. Test plan for the lead (mGBA, always on a COPY of a save)

Setup: build with only `shared_warehouse` on. Copy a test `.sav` next to the test ROM under the
ROM's name. Keep the untouched original elsewhere. After each step, close the game normally (or
use mGBA's "save" flush) and inspect: `python -m hack.warehouse show <copy.sav>`. To compare two
saves byte by byte: `cmp -l a.sav b.sav | head` (offsets are 1-based decimal in `cmp`).
Breakpoints that prove the hooks run: `0x0841B27C` (save), `0x0841B414` (loaded), `0x0841B416`
(new). RAM: record `[0x03003600]`, storage at record + 0x2EC (75 x 16), shelves record + 0x76,
slot record + 0x18.

1. **No load, no change.** Boot, open file select, back out, quit. Whole `.sav` identical.
2. **Inspector baseline.** `show`: every valid slot "valid, untagged", "no shared copy yet".
3. **Founder.** Load character A (slot a). Storage shows only A's items (nothing written at load:
   `.sav` still identical). Save in town. Now: slot a "tagged gen 1"; only bytes in
   `0x1000*a..+0xFFF` and `0x8000+0x1000*a..+0xFFF` changed; tag at `0x1000*a+0xCC0` starts
   `53 53 57 31 01 00 00 00`; storage bytes `+0x2EC..+0x79B` equal to before (if nothing moved).
4. **Merge.** Load B (untagged). Before doing anything in game, the `.sav` already changed in
   sectors b and b+8 only (the one-time save); `show`: slot b "tagged gen 2", item count = A's + B's.
   In game, B's storage shows both sets. Expect a short pause at load.
5. **Sharing.** Load A: storage = A + B items (A's sector unchanged until A saves). Take one item
   (a rod) into A's bag, save. Load B: that item is not in storage; count = previous - 1.
   `show`: newest = slot a gen 3.
6. **New character.** Create a new character in an empty slot n: storage shows the shared items,
   shelves = the shared count; `.sav` unchanged until its first save; after it, slot n is newest.
7. **Decline.** Make a fixture: `python -m hack.warehouse fill copy.sav full.sav <slot c> 70`
   (slot c's storage = 70 items, untagged). With a shared copy of 10+ items, load c: its storage is
   unchanged (70), `.sav` unchanged, and after saving c, `show` still says c "valid, untagged" and
   the newest copy is unchanged. Withdraw items until own + shared <= 75, save, reload c: merged.
8. **Unmodified game reads hack saves.** Boot the original ROM with the tested copy: every
   character loads; each storage = the shared one as of that character's last save.
9. **Fallback.** On a copy, zero the newest slot's sector (`0x1000*s` .. `+0xFFF`) with a hex editor
   (or delete that character in game). `show` names the previous slot as newest; load another
   character: storage = that copy.
10. **Pizza Boy.** Same ROM on the phone: load a character, deposit, save, reload.
11. **Timing.** Note how long a save and a load take compared with the original.

Pass criteria: no item ever disappears outside the cases in part 6, nothing is duplicated except
case "unmodified ROM in between", and a save never changes bytes outside its own two sectors.

## 8. Open questions / not verified

- Run time and stack headroom (part 4 Cost).
- Whether the item menu or any scene code assumes a single gold stack in storage (the merge can
  add a second one; `SumStashCurrency` sums all, UNVERIFIED for spending).
- Interaction with `hack/stackables.py` (another helper): merge copies whole 16-byte records, so a
  quantity field is carried as is; two stacks of the same item may end up side by side.
- The world-map byte (part 5).

## 9. Test results (mGBA, 2026-11-24)

ROM `build/run/wh.gba` = `python tools/build.py --with shared_warehouse --out build/run/wh.gba`
(the default patches plus this one). Every run used a copy of a save; the .sav files compared are
kept in `build/ref/scratch-warehouse/emu/` (names below). Session helpers there: `wh.sh`
(`boot <rom> <save>`, `load <file>`, `save`), `to_azie.sh` (route to the storage, needs one manual
fix-up at the castle steps), `make_fixture.py`. "Sectors changed" = `cmp -l` of the .sav before and
after, grouped by 4 KB sector.

**The second character.** `newgame.sh` cannot save before town (the Save icon of the ring menu does
nothing in the opening forest), and driving a second class through the opening fight was slow, so
the two-character "old save" was made offline instead: `make_fixture.py` copies file 1's record
and block 2 from `town-warrior.sav` into file 2 (slot field +0x18 = 1), gives each its own storage
(file 1: weapons 1, 2 and consumable 6; file 2: weapons 3, 4), no tag, checksums recomputed. That is
exactly the format the original game writes. New fixtures in `build/saves/`:
- `two-old-warriors.sav`: two Erics in Klantol, original-game format (untagged), different storage.
- `two-shared-warriors.sav`: the same after the hack joined them (both tagged, gen 3 / gen 4,
  storage of 5 items shared, file 2 newest).

**The storage keeper.** In the castle, ground floor shop hall: the counter with a cabinet sign, the
first counter west of the red carpet (the man there; the storage screen shows a red-haired woman).
From the bedroom: get up, leave by the door at the top right of the room (past the innkeeper girl),
through the tavern east and out by its stairs at the bottom left; outside go south, west, then
north to the row of buildings and east to the castle steps (the big doorway with the carpet), up
through the entrance hall into the shop hall, then to that counter and press A twice. The
screen is "BANK": bag in the middle, storage at the right (3 columns, 5 rows per shelf), the
button right of the storage buys a shelf (500 G). Hold presses short (`right*6`): `right*10`
sometimes moves two cells.

| Step | Result | Evidence |
|---|---|---|
| 1 No load, no change | PASS | loading untagged file 1 with no shared copy and walking about: .sav byte-identical (`cmp`) |
| 2 Inspector baseline | PASS | `show two-old-warriors.sav`: both "valid, untagged", "no shared copy yet" |
| 3 Founder | PASS | file 1 saved: `f1_founder.sav` slot 0 "tagged gen 1", sectors changed only 0 and 8 (64 + 133 bytes); tag at 0xCC0 = `53 53 57 31 01 00 00 00 0e f8 3f 85 a3 54 97 4b`; storage bytes unchanged |
| 4 Merge (the unrequested save) | PASS | loading file 2 wrote the .sav before any input: only sector 1 changed (20 bytes; block 2 identical); slot 1 "tagged gen 2", 5 items (its own 2 + the 3 shared); RAM storage at 0x02003EFC showed the 5 |
| 5 Sharing | PASS | file 1 (tagged gen 1) loaded: RAM storage = the 5 items, .sav unchanged at load. Withdrew the Long Sword (2:4) **through the storage menu** to the bag, saved: slot 0 gen 3, 4 items, sectors 0 and 8 only. File 2 loaded: Long Sword gone from its storage (slot type 0). Deposit the other way (poked a Herb from file 2's bag into its storage, saved, gen 4): file 1 then showed the Herb |
| 6 New character | PASS (save NOT RUN) | new Dark Wizard in file 2 of `f1_founder.sav`, and a new Warrior in file 3 of `two-shared-warriors.sav`: RAM storage = the shared items right after creation (3 resp. 5 incl. the Herb), .sav byte-identical. Its first save not run: saving is impossible before town |
| 7 Decline | PASS | `fill` fixture: file 2 untagged with 72 Herbs, shared copy 4 items (76 > 75): load wrote nothing, storage slots 72-74 stayed empty; saving left it "valid, untagged", tag area zero (`0x1CC0`), newest still slot 0 gen 3, only sector 1 changed (5 bytes). After emptying 2 slots (70 + 4 = 74) and saving (still untagged, newest unchanged), the next load merged: 74 items, slot 1 gen 4, shelves stay 5 |
| 8 Unmodified ROM | PASS | `base.gba` with `two-shared-warriors.sav`: file 2 and file 1 load; each shows its own copy (file 2: 5 items incl. Herb; file 1: 4). Saving there removes the tag (slot 1 "valid, untagged") |
| 8b Back from the unmodified ROM | DUPLICATES (as documented) | after that original-ROM save, loading file 2 in the hack merged the 4 shared items into its own 5: 9 items, 4 of them doubled (`h2_back.sav`). Nothing lost |
| 9 Fallback | PASS | `two-shared-warriors.sav` with sector 1 zeroed: file 2 shows empty, newest = slot 0 gen 3; loading file 1 gave its 4 items, .sav unchanged |
| 10 Pizza Boy | NOT RUN | no phone access in this session |
| 11 Timing | NOT RUN | not measured; no pause was obvious in the scripted runs, but nobody watched a stopwatch |

Combined with the stacking patch (`build/run/both.gba` = `--with shared_warehouse,stackables`),
file 1 of `two-shared-warriors.sav`: a Herb stack poked into the bag (`01 00 00 00 07 c5`) was put
into storage through the menu: storage slot 8 = `01 00 00 00 07 c5` (count kept). Taken back out
through the menu: storage slot cleared, and at menu exit the stacking patch joined it with the two
loose Herbs already in the bag: one slot `01 00 00 00 09 c5` (2 + 7 = 9, count conserved). That
9-stack put into storage and saved (gen 5) showed up in file 2's storage as
`01 00 00 00 09 c5 ...` after loading: **the count survives the round trip and the share.**

Module changes after testing: none (the patch behaved as designed in every case run). Accidental
side effect of the tests: `build/run/base.sav` was overwritten by step 8 and restored from a copy
taken just before.

Verdict: no step lost an item or damaged a slot. The only duplication is the documented case of
saving in the unmodified ROM in between. Still untested: a brand-new character's first save, a
power cut during the one-time merge save, gold in storage, shelf purchase with the shared storage,
Pizza Boy, timing.
