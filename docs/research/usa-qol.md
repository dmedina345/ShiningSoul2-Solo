# USA comfort fixes (round five)

Historical research. For current playtest behavior see the [release checks](../checks/).

Module: `hack/qol.py` (every patch off by default). Check script: `build/ref/scratch-qol/check_qol.py`
(loads `build/run/base.gba` into `tools.build.Rom`, runs each patch alone and all together, checks every
`expect=`, that code stays inside the reserved slots and that the only 32-bit Thumb instruction is `bl`).
Static analysis only; nothing here has been run in an emulator. Claims are marked VERIFIED (I read the bytes
in this session) or UNVERIFIED.

Offsets are file offsets (address = offset + 0x08000000). Free space used: helmet-table records 50, 51, 52
(`0x403110 + id * 0x194 + 0x7C`); all ten reserved records are zero over their whole 0x194 bytes (VERIFIED by
`_free_record` at build time and by `scratch-qol/chkzero.py`).

| Record | Offset | Used for | Bytes |
|---|---|---|---|
| 50 | `0x408074` | dialogue burst hook (text_fast) | 36 |
| 51 | `0x408208` | town heal stub | 60 |
| 52 | `0x40839C` | two damage-gate functions | 80 |
| 53 to 59 | | free | |

## 1. Faster dialogue text: text_fast and text_instant (choose one, they edit the same bytes)

### What the original does (VERIFIED, USA disassembly + the Europe C of TaskDialogueScriptWindow)
The dialogue box is the task at `0x0805E1DC` (Europe name TaskDialogueScriptWindow; started by
`StartFixedLayoutDialogueTask` `0x0805DF00`). Its state variable is at task + 0x74 (jump table at
`0x0805E4D8`: 0 init, 1 wait for window, 3 type text, 4 wait for A at end of box, 6 end of message, 7 close).
Stack variables used by the typing state (state 3, code `0x0805E540`..`0x0805EAE0`):

- `[sp+0xF8]` delay counter, `[sp+0xFC]` speed, `[sp+0xF4]` count of characters shown (the voice blip is played
  when the count's low two bits are 0, i.e. every 4th character), `[sp+0x100]` hold counter for state 4.
- Each pass of the loop: `delay = delay - 1 (u8)`; if it did not wrap to 0xFF and no A/B was newly pressed
  (`0x03001444 & 3`), yield one frame and come back. Otherwise one character is shown and `delay = speed`.
  Initial speed is 1, so one character per 2 frames = 30 characters per second.
- Script control words that change the speed: `0xFFF8` sets 1, `0xFFFA` sets 10, `0xFFF9` sets 20 (slow, very
  slow). `0xFFFF` line break, `0xFFFE` end of box, `0xFFFD` end of message, `0xFFFC` player name, `0xFFF6`..`0xFFF2`
  party names, `0xFFFB` a number.
- If the box is "untimed" (the word at task + 0x84 is negative: -1 press A to close, -2 yes/no question) and
  A or B is newly pressed on a frame where a character is due, a loop at `0x0805E90A` prints everything up to
  the next control word at once. Timed boxes (task + 0x84 >= 0, the story captions) never take that path; after
  their text is typed they stay for a fixed time (state 4: 0x8C frames of hold, state 6: the timer) so a faster
  typewriter only shortens the typing part, not the hold.

### text_fast: about three times faster
Sites (all `expect` bytes checked at build time):

| offset | expect | new | why |
|---|---|---|---|
| `0x5E4B6` | `0125` | `0025` | starting speed 1 -> 0: one character per frame (2x) |
| `0x5E5D8` | `0127` | `0027` | control word FFF8 ("normal") also 0 |
| `0x5E598` | `0a20` | `0320` | FFFA slow 10 -> 3 (about 3x faster pauses) |
| `0x5E5AE` | `1422` | `0722` | FFF9 very slow 20 -> 7 |
| `0x5EADC` | `3f9d 3e95` | `bl 0x08408074` | `delay = speed` (the 2 instructions we replaced) now runs in the hook |
| `0x408074` | zeros | 36 bytes | hook: redo `delay = speed`; n = `[sp+0xF4]`; if n mod 3 == 1 jump to the loop top `0x0805E4BF` (skip the draw and the frame wait), else `bx lr` |

Result: 3 characters per 2 frames = 90 per second = 3.0x the original 30 per second. The skipped iterations
only skip the tilemap redraw and the yield; the character, the voice blip (every 4th) and the line/box control
words are handled exactly as before. The hook only uses r0 to r2 and r5 (r5 was already written by the
replaced instruction; every register is reloaded from the stack after the jump back; r8, sb, sl are untouched).
UNVERIFIED in play: that nothing else in the loop depends on a frame having passed (I read the whole of state 3
and the draw tail at `0x0805EEFE`; the draw only queues text rows, the only other work is the voice blip).

### text_instant
Same four speed edits with 0 for all of them (the FFFA / FFF9 pauses disappear too), plus:

| offset | expect | new | why |
|---|---|---|---|
| `0x5E908` | `e8e0` | `c046` | after the "A or B pressed?" test `bne fast ; b slow`: remove the `b slow`, so untimed boxes always take the print-the-whole-line loop |

Each line is printed in one pass (no voice blips, the same as pressing A). Timed boxes still type one character
per frame (that path needs the timer to stay in step with captions; they are not changed beyond the speed).

### Does waiting for A still work? Cutscene text?
- End of box (state 4) and end of message (state 6) wait for a newly pressed A exactly as before (`0x0805EAE2`
  onwards and `0x0805ECD4` are not touched). VERIFIED by reading; UNTESTED.
- Timed messages go through the same task with the timer >= 0: their text just types faster; the hold after the
  text is still the original number of frames. Scripts that start a timed box and then wait a fixed number of
  frames will see the box finish a little earlier. UNVERIFIED which scripts do that.
- Not touched: the ending epilogue narration (`DisplayTypewriterNarrationText`, USA about `0x0802A500`, its own
  loop: one character per 7 passes) and the credits / `TaskDisplayTimedCenteredText` (`0x08065884`): different
  code, still original speed.

### Test plan
New game or any save, talk to an NPC in the castle (the first conversation is fine). text_fast: the line
should finish in about a third of the usual time, voice blips still audible (every 4th letter), line breaks
and the "press A" arrow appear as before, A closes the box. text_instant: each line appears whole after about
2 frames, still needs A to advance. Memory to watch while typing: `[task + 0x74]` state (3 while typing, 4 at
a box end, 6 at message end). Check a timed caption (the story text on the first screen after the title, or a
boss intro) still disappears by itself.

## 2. Heal on return to town: town_return_heal

### What the original does (VERIFIED)
- `RestoreLocalPlayerVitals` = USA `0x08029828` (symbol file has it). It takes the local player struct
  (`0x03003E00 + 0x158 * LinkGetLocalPlayerId()`), copies max HP `+0x6E` to current HP `+0xD0` (so current HP
  of player 0 is `0x03003ED0`, as in the brief) and max SP `+0x6C` to current SP `+0xCE`, sets active `+0x74`
  = 1, clears flags `+0x3C` bits `0x2002`, and then repeatedly removes the status records of kinds 6, 7, 5, 4, 2
  (so it also cures the ailments).
- Its 6 callers, VERIFIED by a `bl` scan: `0x08037BFA`, `0x0808853A`, `0x08088AD6`, `0x08088F00`,
  `0x0808DE58`, `0x0808EED4` (the Europe name RestoreLocalPlayerVitalState, about `0x0801DF08` there, is a
  smaller sibling and not what the arena uses). The arena-exit script is one of the `0x0808xxxx` callers; at
  `0x0808853A` it tests flag `+0x3C & 0x2000`, clears it, then restores.
- The town entry point: the "warp" function `0x08056EE0` (symbol `SelectSceneMapAreaDestinationWithWindowHide`):
  `warp(area, entry)` zero-extends both and calls the map loader `0x08026B14(area, entry, 0)` at `0x08056EEC`.
  Area 0 is the town. Its 21 callers (VERIFIED by `bl` scan): the Angel Wing / area-departure task
  (`0x0806396A` link variant, `0x0806398C` warp(0,4) with flag 0x2000, `0x080639C0` the normal warp(0,0)),
  `0x0806748E`, and the area scripts `0x0808A7AA` to `0x0808FA12` (boss teleporters etc.).
- The loader itself has only three callers: the warp function, `0x080639A6` (area 0xB) and `0x080279CE`
  `movs r0,#0 ; movs r1,#2 ; movs r2,#0 ; bl loader` inside the scene start function at `0x0802799C`
  (taken when bit 4 of the halfword `[[0x03005E44] + 4]` is set; what sets that bit I did not trace, so
  UNVERIFIED that it is a dungeon exit; it always goes to area 0, so healing there is right either way). So two
  sites bring you to town.
- Same logic as the community's town_return_heal (it retargets the warp's `bl`).

### The patch
| offset | expect | new | why |
|---|---|---|---|
| `0x408208` | zeros | 60 bytes | stub: `cmp r0,#0 ; bne go` (not town: untouched); save r0-r2, lr; get the local player id (`0x080020F4`); read that player's current HP (`0x03003ED0 + id*0x158`); if HP is 0 skip (a dead player returns as the original does); else call `0x08029828`; restore; tail call `0x08026B14` |
| `0x56EEC` | `cff712fe` | `bl 0x08408208` | warp(): call the stub instead of the loader |
| `0x279CE` | `fff7a1f8` | `bl 0x08408208` | scene start: same, area 0 entry 2 |

Registers: r0-r2 reach the loader unchanged; only r3 is clobbered (the loader's third argument is already in r2).
The HP-0 test keeps whatever the game does for a defeated character (UNVERIFIED how death returns to town; I
did not find which path death uses).

Side effects: every return to town heals, also the Angel Wing; leaving the arena heals twice (harmless);
ailments are cured; a boss teleporter in a dungeon that goes to town at less than full HP heals too.

### Test plan
In a dungeon get hurt (poke `0x03003ED0`, u16, to 1) and use an Angel Wing: after the beam-out, current HP
`[0x03003ED0]` should equal max HP `[0x03003E6E]` and SP `[0x03003ECE]` equal `[0x03003E6C]`. Repeat by walking onto
a boss teleporter after a boss and by leaving a dungeon through its exit. Also confirm that entering the
Angel Wing's other branch (`warp(0,4)`, from the arena) still lands in the arena and that using an Angel Wing at
HP 0 behaves as before.

## 3. Hardware speed fix: waitcnt_speed_fix

### What the original does (VERIFIED)
`main` at `0x08000618`:
```
0800061C ldr r1,=0x04000204 ; 0800061E ldr r2,=0x4014 ; adds r0,r2,#0 ; strh r0,[r1]
08000624 movs r0,#0xE0 ; bl 0x080B7FF8   (the BIOS wrapper `svc 1` = RegisterRamReset(0xE0))
```
RegisterRamReset with flag bit 7 resets the I/O registers, including WAITCNT, to 0 right after our 0x4014 was
written. Then every function of the flash library (10 sites in `0xB82xx`-`0xB89xx`, VERIFIED) does
`WAITCNT = (WAITCNT & 0xFFFC) | 3` or reads the bits from `[0x03007830]+0x10` and merges them the same way,
so the game ran with `0x0003` for ever: ROM wait state 0 at 4/2 cycles and no prefetch buffer.

0x4014 = bit 14 (game-pak prefetch buffer on) + WS0 first access 3 cycles (bits 2-3 = 01) + WS0 second access 1
cycle (bit 4); SRAM wait (bits 0-1) = 0 (4 cycles); WS1/WS2 left at 4/8 (nothing is mapped there).
The community fix swaps the order: reset first, then write.

### The patch (one write of 14 bytes at `0x61C`)
| offset | expect | new | why |
|---|---|---|---|
| `0x61C` | `3d49 3e4a 101c 0880 e020 b7f0 e7fc` | `e020 b7f0 ebfc 3c49 3c4a 0a80 c046` | `movs r0,#0xE0 ; bl RegisterRamReset` first, then `ldr r1,[0x714] ; ldr r2,[0x718] ; strh r2,[r1] ; nop`. The two literals (`0x04000204`, `0x4014`) stay in the same pool (VERIFIED at `0x714` / `0x718`); only the `ldr` offsets change (to `[pc,#0xF0]`). r0 to r2 are reloaded by the next code before use (`0x62A..0x634`) |

### Value written, and is it safe with the flash save?
It writes **0x4014**; with the flash library's own `| 3` the register settles at **0x4017**: prefetch on, ROM at
3/1, SRAM/flash at the slowest 8 cycles. The save type is Flash 64 KB (`FLASH512_V131`, VERIFIED in the ROM
map): the library sets the low two bits itself at every entry (`& 0xFFFC | 3`, all 10 sites checked) and runs
its erase/program code copied to RAM (the function at `0x80B829C` copies itself to the stack), so ROM speed does
not matter while it works. 0x4014 is also what the developers wrote themselves (so retail cartridges are rated
for it). UNTESTED on a real cartridge or flash cart: the community's own note says only mGBA was tried. If a
flash cart misbehaves, drop this patch; it only affects speed.
Savestates keep the old WAITCNT: test from a cold boot (reset), not a state made before the patch.

### Test plan
Boot the patched ROM, read I/O `0x04000204` (u16) after the title screen: expect `0x4017` (original: `0x0003`).
Save in the inn and reload from the save: must still work. Expect fewer slow frames in crowded rooms.

## 4. Menus pause the game: menus_pause_damage (partial: nothing can hurt you; the world still moves)

### How the game is scheduled (VERIFIED)
- Cooperative tasks: `StartTask` `0x08000274(task_record, ...)`, `TaskWaitForSignal1` `0x080003F0` is the yield, the
  scheduler loop is at `0x080002E6`..`0x08000348` and calls `ProcessSchedulerFrame` `0x08001204` once per frame.
  Task record fields: `+4` state (1 ready, 2 running, 4 waiting for a signal), `+8` priority (menu tasks use
  0x64), `+0xC` entry, `+0x10` stack, `+0x14` signal being waited for.
- The player task (`TaskPlayerGameplayState`, entry `0x0800CD4D`, started at `0x080131B2`) is one task per player.
  It opens the menus itself: around `0x08063074` it calls `MarkFullScreenMenuActive` (`0x0800C68C`: sets bit 2 of the
  scene flag word `0x03003598`), `StartInventoryMenuTask` (`0x08084764`, call at `0x08063078`) or
  `StartCharacterStatAndSkillMenuTask` (`0x080846EC`, call at `0x080630EC`; its task entry is the `0x0807A4C1` literal
  in it), then blocks in
  `TaskWaitForSignal` (`0x080003F4`, `r0 = 0x11201100`) until the menu task signals; then `MarkFullScreenMenuInactive`
  (`0x0800C69C`). So **only the player's own task stops** while a menu is open. Enemy and projectile tasks
  keep running, which is the complaint.
- There is no global "freeze all gameplay tasks" switch. The flags that exist (scene flag word `0x03003598`):
  bit 2 full-screen menu active; bit 8 `IsWorldTaskSuspendRequested` (`0x0800C7DC`), set only by the save / soft
  reset code (`0x08061C14`, `0x08061ED2`, `0x08064C86`), checked by about 590 call sites; bit 11
  `IsLocalPlayerEventLockActive` (`0x0800CB00`), set by `BeginLocalPlayerEventLock` (`0x0800CAD8`) at the start of
  every NPC dialogue and cleared at the end.
- **How dialogue protects you:** the enemy melee function `0x080204B4` starts with
  `if (IsWorldTaskSuspendRequested() || IsLocalPlayerEventLockActive()) return;` (VERIFIED at `0x080204C2`/`0x080204CC`).
  The two player-damage queues (`QueueRandomizedLocalPlayerDamage` `0x08029938` and
  `QueueLocalPlayerDamageAndAttemptResistanceGrowth` `0x08029BA8`) start with
  `IsWorldTaskSuspendRequested()` too (`0x08029958`, `0x08029BCC`); the projectile and contact hit functions
  also call it and then call these queues. Enemy movement tasks are not gated: during a dialogue they keep
  moving but cannot hurt you. That is the existing "pause" mechanism.
- Why we cannot just set bit 8 while a menu is open: the item menu code `0x0807C044` tests it on every frame
  (`0x0807C0A2`) and closes itself when it is set (`[menu+0x24] = 0` at `0x0807C0C4`). Setting bit 11 (event lock) works for
  melee but not for projectiles and contact hits (they only test bit 8).
- Also not safe: the Angel Wing task `0x08063514`.. checks bit 8 once (`0x08063918`) and quits if set; if
  bit 8 were set while the menu that used the wing is still open, the teleport would silently fail.

### The patch: three call sites redirected to "original answer OR a full-screen menu is open (and no link cable)"
`pause_suspend` and `pause_lock` (80 bytes at `0x40839C`) read the scene flag word, return the original bit
(8 or 11) OR (bit 2 AND NOT link flag `[0x030028F0] & 2`; the same flag the game's player-count function
`0x08002164` uses: when it is 0 the count is 1). They preserve r2 and r3 and use only r0, r1 (like the
originals).

| offset | expect | new | why |
|---|---|---|---|
| `0x29958` | `e2f7 40ff` (bl `0x0800C7DC`) | `bl 0x0840839C` | QueueRandomizedLocalPlayerDamage: suspend check |
| `0x29BCC` | `e2f7 06fe` (bl `0x0800C7DC`) | `bl 0x0840839C` | QueueLocalPlayerDamageAndAttemptResistanceGrowth: suspend check |
| `0x204CC` | `ecf7 18fb` (bl `0x0800CB00`) | `bl 0x084083C4` | enemy melee function: event-lock check |

Effect: while the item, status or any other full-screen menu is open (single player only) nothing hurts you:
no melee, no contact hits, no projectiles. The menu code and everything else is untouched, so menus cannot
close themselves, the Angel Wing still works, and link play is unchanged (the extra condition is off).

What it does not do (the honest limit): enemies keep walking and attacking in the background, so there are
monsters standing next to you when you close the menu, and timed effects (poison, buffs, cool-downs, your own
projectiles in flight) keep ticking. A true freeze needs a change to the scheduler loop (skip tasks below
priority 0x64 while bit 2 is set) which would also stop the sprite request tasks that draw the world and the
sound/music tasks (priorities not mapped); I judged it too risky to do without the emulator.

### Test plan
In a dungeon room with an enemy: stand next to a goblin, open the item menu (START) and wait 10 seconds: HP
(`0x03003ED0`) must not drop (original: it drops). Close the menu: you are hit again normally. Repeat with a
ranged enemy (an archer or a mage: projectiles). Open the status menu: same. In link play with a cable (or the
emulator's link): behaviour unchanged. Check the menu closes with B and using a Herb in the menu works.

## 5. Enemy HP bars: feasibility only (not implemented)

Source read: the community's `Docs/mods/enemy_hp_bars.md` (a port of another modder's
`field_living_character_hp_display`; shipped for the Japanese-derived ROM, tested only there).

What it does: a hook on the per-frame `bl RenderQueuedSpriteDrawRequests` runs a stub that jumps to about
2 KB of Thumb code. The code walks the 5 enemy records, skips enemies that are not "hostile class 2" or are
inactive, and writes sprite entries into the OAM shadow for a bar over each one (a boss gets a wide bar at the
bottom of the screen). It adds a 128-byte tile image (the "Boss" label) and, at first use, grows the game's
queue heap block from 4,800 to 6,144 bytes. Three bugs they fixed afterwards: the boss layout was chosen from a
flag that normal enemies also have (needs `+0x39A == 3` as well), the hostile class must be read as a byte, and
bars must not draw in town because the enemy pool keeps stale records after a warp.

USA equivalents (each VERIFIED by the disassembly unless marked):
| What | CN notes | USA |
|---|---|---|
| hook: `bl RenderQueuedSpriteDrawRequests` inside the per-frame scheduler function | `0x08001208`, to `0x08008B18` | **`0x08001208`** (file `0x1208`, `07f0 d6fc`) to `0x08008BB8`; same position in `ProcessSchedulerFrame` `0x08001204` |
| enemy pool pointer, stride 0x454, 5 records | `0x030057B4` | **`0x03005844`** (`QueueEnemyDamage` `0x08029CC8` multiplies by 0x454), in-use bit mask at `0x0300584C` |
| hostile / active byte | `+0x1DC` (2) | `+0x1DC` (`ldrb`, tested non-zero at `0x08029D0C`) |
| enemy state | | `+0xC` (10 = hit, 11 = dying) |
| boss flag | `+0x39A == 3` | `+0x39A == 3` (`0x08029D22`) |
| world position, 8.8 fixed | | `+0x14`, `+0x18`; camera in the pointer passed as `r3` (`0x0801EEF4`) |
| current / max HP | `+0x5C` / `+0x1D6` | UNVERIFIED (not found in the combat code I read; confirm with a memory dump of a live enemy) |
| OAM shadow buffer | `0x030013D0` | **`0x03001450`** (the scheduler function fills it with `0xA0`, then queues a 0x400-byte copy to `0x07000000`) |

So the structure is the same as the Japanese-derived ROM (stride 0x454, `+0x1DC`, `+0x39A`), only the globals moved.

Cost per frame: the loop is 5 iterations of a handful of loads plus 2 to 4 sprite entries per visible enemy;
well under 1,000 cycles. The real costs are elsewhere: (1) sprite slots (128 OAM entries shared with the world,
HUD and effects: the existing code "grows" its heap for the same reason), (2) VRAM tiles and an object palette
entry for the bar (the game's object tiles are managed by the sprite-descriptor system, `0x08064FC0` and friends,
and I have not found a free tile range or palette bank), (3) 2 KB of code does not fit the reserved slots
(10 x 248 bytes, in separate pieces), so it would have to be split across records with jumps.

A readable-by-brightness bar would be a light fill on a dark outline (the colour-blind rule), which needs two
palette colours and 3 tiles (end cap, fill, empty) anyway.

Verdict: **not small, not implemented.** Smallest useful slice if wanted later: only the 5-record loop plus a
3-tile bar using an existing solid-colour tile, about 300 to 400 bytes, after finding a free object tile range and
palette bank in a live VRAM dump (needs the emulator).

## 6. Other small things noticed (ideas with sites; nothing written)

- **16 items on the floor.** `InitializeWorldItemPoolAndStartDrawTask` `0x0805B178` allocates `0x80 << 2 = 0x200`
  bytes at `[0x03005EA8]` = 16 records of 0x20 bytes (VERIFIED: `0x0805B17E..0x0805B182`). Every user loops `0..0xF`
  (`cmp rX,#0xF`: `0x0805B0..` draw task `0x0805B11C`, init `0x0805B1AA`, find-free `0x0805D41C`, find-by-id `0x0805D454`,
  reset `0x0805D4D2`, and others at `0x0805B27A`, `0x0805B278`). When all 16 are in use,
  `PlaceFieldItemNearPosition` `0x0805B220` throws away the oldest one (smallest id counter at `+0xC`; code at
  `0x0805B27A..0x0805B288`). Doubling the pool means changing the allocation to `0x400` and every `#0xF` to `#0x1F`
  (about 10 to 15 one-byte edits across `0x0805B...`, `0x0805D...`, `0x0061xxx`, `0x00A0368` and the two literal users
  at `0x22780`, `0x2296C`, `0x22A48`) plus the sprite cost of drawing 32 icons; it is data-only but not one line,
  so I left it.
- **Dropped item time on the ground:** there is none. The draw task `0x0805B09C` has no timer; an item stays until
  you pick it up or until it is the oldest of 16 and the floor is full. (So nothing to change; the cap above is the
  real "items vanish" complaint.)
- **Starting gold:** the class starting-gear table (12-byte records from `0x4DC428`, 8 per class) holds only item
  (type 2 weapon / 3 armour) records, no gold; gold lives in the last bag slot (type 10, amount at +4). I did not
  find the write that sets the initial amount (UNVERIFIED that it is not simply zero), so no edit offered.
- **Dialogue skip:** pressing A or B already prints the whole current line (see item 1); text_instant makes that
  the default.
- **The ending epilogue narration** (`DisplayTypewriterNarrationText` about `0x0802A500`) shows one character per 7
  loop passes with a fixed 180-frame hold per box; not changed (a one-byte compare constant, `(tick++ > 5)`,
  would speed it; not located in the USA code, UNVERIFIED).
