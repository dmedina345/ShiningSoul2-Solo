# USA boss HP bar

Historical research. For current playtest behavior see the [release checks](../checks/).

Module: `hack/bossbar.py`, patch `boss_hp_bar` (off by default). Build:
`python tools/build.py --with boss_hp_bar --out build/run/bossbar.gba`. Scratch: `build/ref/scratch-bossbar/`.
Local test captures: `build/bossbar/`. Tested in mGBA on 2026-11-24 on the tutorial Paste with its boss
flag poked; **no real boss has been tested** (none is reachable by remote control yet).
VERIFIED = read in the ROM or in live memory in this session; UNVERIFIED = inferred.

## What I found

### HP offsets (VERIFIED in the emulator)
- Current HP: actor `+0x5C` (s16). Max HP: actor `+0x1D6` (s16). The community's offsets hold for USA.
- Tutorial Paste at `0x02006CAC`: `+0x5C` = 60 and `+0x1D6` = 60; one Warrior hit took `+0x5C` 60 -> 49, and
  the Paste died when it reached 0 (state `+0xC` became 11, mask bit cleared a few frames later).
- The tutorial Paste has 60 HP, not 30: its live stat copy (actor `+0x378`..) reads STR 8, VIT 20, so this
  Paste is spawned with doubled VIT. HP = VIT x 3 still holds (the Europe C: `f5C = f1D6 = VIT * 3`).
- Other fields used: hostile byte `+0x1DC` (2 for the Paste), state `+0xC` (0 idle, 1 moving, 10 hit,
  11 dying), in-use mask `0x0300584C` (bit per actor; 1 while the Paste lives, 0 after).

### Boss and elite markers (VERIFIED in ROM data and live memory)
- Actor `+0x378` onwards is a copy of the monster record's stat block from stat `+0x00` (STR, DEX, INT, VIT,
  speed, DEF, ..., EXP at `+0x388`), so **actor `+0x39A` = monster stat byte `+0x22`**, a "kind" byte:
  - 0: ground monsters: pastes, rats, spiders, worms, hounds, lizards, goblins, orcs, knights, golems and the
    named uniques (105 records)
  - 1: flyers: bats, clouds, wisps, fairies, eyes, harpies, gargoyles, demons, dragons (36)
  - 2: undead: ghosts, reapers, skeletons, mummies, vampires (19)
  - **3: the 31 boss records (ids 153 to 187 except 154, 156, 158, 170), all unnamed in the USA name table**
  - 4 to 7: six VIT-1 objects (ids 190 to 196: breakables or switches)
  - stat byte `+0x23` (actor `+0x39B`) is 0 or 1 (1 for goblins, orcs, knights, fairies, harpies, skeletons
    and other humanoid-shaped families); it is 0 for every boss and marks nothing special.
- Poking `+0x39A` = 3 on the Paste gave 90 EXP instead of 9 (the x10 boss rule), confirming the flag.
- **Elites: no reliable marker.** The named uniques that look like mini-bosses or colosseum fighters
  (146 Flaming Eye, 147 Frigid Eye, 148 Dark Eye, 149 Sunmoon, 150 Kitten Champ, 151 Muga, 152 Captain Gully,
  154 Giant, 156 Haunted Armor, 170 Yeti King, VIT 40 to 450) have kind 0 like ordinary monsters and no other
  flag in their stat block; the only thing that sets them apart is their monster id (146 and up, no card),
  and I found no field in the live actor that holds the monster id (`+2` was 9 for the Paste, id 1). So the
  bar is bosses only, as designed. If the lead wants them later: find where the actor keeps its monster id
  or record pointer, then test against a 10-id list (+197 for Advance mode).

### What is free during play (VERIFIED by reading VRAM, OAM and palette RAM in the forest and in town)
- Display mode 0, all four BGs on, OBJ 1D mapping. The HUD (HP / SP / SOUL bars, digits) is **BG0** (priority 0,
  char base `0x06008000`, map `0x0600E000`, palette 15), rows 0 and 1 of the map only.
- OAM: in the tutorial forest only 3 entries are used (player, companion, Paste); the rest are `y = 160`.
  OBJ tiles are not reserved: the game's sprite system hands out OAM entries and object tiles from 0 upwards
  **every frame** (counters `0x030029D4` OAM used, `0x030029D8` tiles used, reset each frame) and queues each
  tile copy for VBlank (`0x08001348`, 400-entry queue). So there is no fixed free tile range to claim, but
  any code that draws through the same allocator gets fresh space each frame.
- Object palettes: banks 9 to 12 and 14 are identical in the forest and in town; **bank 12 is the HUD glyph
  palette** (the sprite digits' record `0x0893C7A0` uses palette 12) with colour 1 = `0x6FFF` (near white),
  3 = `0x41EE` (mid grey), 6 = `0x1063` (near black), 15 = `0x0000` (black). Bank 13 was all zero in both
  scenes but is allocated dynamically (`AcquireSharedObjectPaletteSlot`), so I did not use it.

### Why sprites, and why through the game's emitter
BG tiles would mean writing into BG0's map, whose row 18/19 is where the dialogue box and menu frames go,
and the HUD's own bar tiles are the player's cyan / orange / green bars (a boss bar drawn with them would look
like the player's own HP). Sprites drawn through `EmitSpriteObjectsWithTiles` (`0x08007894`, the routine the
HUD's sprite numbers use, called from `DrawNumber 0x0805FA98`) cost no reserved VRAM, OAM or palette: each call
takes the next OAM entry and the next object tiles of the frame and queues the tile copy. The bar's colours
come from palette 12, which is always loaded with the HUD.

## Design as built
- Round two (2026-11-24): a fresh reader shown a raw capture of round one noticed the bar but could not say
  what it measured ("a timer or turn/action gauge, or maybe enemy health or a charge meter"), so it now carries
  the word **BOSS** on its left, in the style of the HUD's HP / SP / SOUL labels: light 4 x 5 capitals on a black
  band, 21 x 7 px, at x 67..87, y 146..152 (the bar's own row), corners open like the bar's. 2 px gap, then the bar.
- The bar, still 80 px: inside 80 x 5 px at screen x 91..170 (was 80..159), y 147..151, a 1 px black outline
  around it (82 x 7 px overall, x 90..171, the outline's corners open so the ends look rounded). Label plus bar
  span x 67..171 (105 px): 67 px of margin on the left, 68 on the right. Fill = near white `0x6FFF`, track =
  mid grey `0x41EE`, outline and label band = black, letters = `0x6FFF`. No number, no boss name.
- **One change from the default design, with evidence:** the track is mid grey, not near black. A mock on the
  forest screenshot darkened to one fifth (`scratch-bossbar/mock.png`, colour and greyscale) showed a near-black
  track vanishing on a dark floor, so the bar's length could not be read; the mid-grey track stays visible on
  bright and dark ground, and white against mid grey is still a strong brightness step (about 0.97 vs 0.48).
- Fill = ceil(HP x 80 / max HP), clamped to 80: any living boss shows at least 1 px.
- Which actor: in-use bit set, `+0x39A == 3`, `+0x1DC != 0`, state `+0xC != 11`, HP `+0x5C > 0`; among them the
  largest max HP `+0x1D6` (first one on a tie).
- Hidden whenever any of these bits of the scene flag word `0x03003598` is set: 2 full-screen menu (item,
  status), 3 town (`IsMapSetZeroActive`; set in Klantol, clear in the forest), 5 world-map selection,
  8 world suspend (save / reset), **10 ring menu** (added after the test: its label box sits over the bar),
  11 event lock (NPC dialogue, scripted dialogue), 17 player-HUD hold. Mask `0x20D2C`.
- 15 OAM entries and 15 object tiles per frame while shown (10 cells + 2 caps + 3 label tiles; measured: OAM used
  3 without the bar, 18 with it in the forest), priority 0, after all queued world sprites, so a full OAM drops
  the bar or label, never a world sprite. The label is drawn by the same routine, after the bar, so it shows and
  hides under exactly the same conditions.

## Sites

| offset | expect | new | why |
|---|---|---|---|
| `0x8BCE` | `10bc 01bc` (`pop {r4} ; pop {r0}`) | `bl 0x08408530` | end of `RenderQueuedSpriteDrawRequests` (`0x08008BB8`, called once per frame from `ProcessSchedulerFrame` at `0x08001208`; LR already saved). The routine draws, then does the two pops itself and returns to `bx r0` at `0x8BD2`. `0x1208` itself is out of `bl` range of the free records (`0x407324` away); `0x8BCE` reaches records 53 to 57 only |
| `0x408530` (helmet 53) | zeros | 228 bytes | routine: flag test, actor scan, divide (`0x080B8FDD`), 10 cell draws + 2 caps, then `bl 0x08408BE0` (label) |
| `0x4086C4` (helmet 54) | zeros | 224 bytes | 4bpp tiles: cells with 0..6 px of fill |
| `0x408858` (helmet 55) | zeros | 224 bytes | tiles: cells with 7 and 8 px, left cap, right cap; a 48-byte one-object sprite record (`0x084088D8`); palette map `[12]` (`0x08408908`); 11-word tile pointer table (`0x0840890C`) |
| `0x4089EC` (helmet 56) | zeros | 52 bytes | draw helper: `EmitSpriteObjectsWithTiles(x, 146, 0, 0, prio 0, palmap, record, tile)` via `bx r7` |
| `0x408B80` (helmet 57) | zeros | 96 bytes | label tiles: BOSS as three 8x8 4bpp tiles (palette 12: 1 letters, 15 band) |
| `0x408BE0` (helmet 57) | zeros | 32 bytes | label routine: three draw-helper calls at x 67, 75, 83 |

Helmet records 53 to 57 were checked all zero (whole 0x194-byte record) in the base ROM and in the built image
at build time (`_free_record`); 58 and 59 stay free. Every instruction is 16-bit Thumb except `bl` (checked by
`_check_thumb1` at build time; disassembly read in `scratch-bossbar/code.dis`).

Collisions: none. The default build (27 patches) does not touch `0x8BCE` or records 53 to 56 (build log
`scratch-bossbar/default-build.log`); qol.py uses 50 to 52. The status-loop hook (`dragonute_break_armor` at
`0x1C598`) only reads `+0x39A`. Stackables draw their bag counts with `DrawNumber` through the same emitter in
the item menu, where the bar is hidden (bit 2); both take OAM / tiles from the same per-frame allocator, so they
cannot overwrite each other.

## Per-frame cost
- Hidden (menu, town, dialogue): a load and a `tst`, about 10 cycles.
- No boss: the 5-actor scan, about 150 cycles.
- Bar shown: scan + one division + 15 emitter calls (each walks a one-object record) ~ 4,000 to 5,000 cycles,
  about 1.6 % of a 280,896-cycle frame, plus 15 tile copies (480 bytes) in the VBlank queue. UNVERIFIED by
  measurement; estimated from the instruction counts.

## Test results (mGBA, build `build/run/bossbar.gba`, 2026-11-24)
- PASS: HP offsets `+0x5C` / `+0x1D6` confirmed on the tutorial Paste (60/60, 49 after one hit, 0 at death).
- PASS: boss flag `+0x39A == 3` confirmed (x10 EXP after poking it: 90 instead of 9).
- PASS: flag clear, Paste alive: no bar (OAM used 3).
- PASS: flag poked: bar appears full (`build/bossbar/bar-full.png`, OAM used 15 = 3 + 12).
- PASS: bar shrinks with real hits: 50, 40, 29, 19, 18, 8 of 60 each drawn to the right length.
- PASS: HP poked to 30 and 3: half and nearly empty (`bar-half.png`, `bar-nearly-empty.png`).
- PASS: bar disappears when the boss dies (state 11 on the killing frame; no bar from then on).
- PASS: dialogue box with a "boss" alive (dead Paste poked back to life during the post-kill dialogue): no bar
  while the box is up (bit 11), bar back the frame the dialogue ends (`dialogue-open-boss-alive.png`).
- PASS: status menu with a boss alive: no bar (bit 2) (`menu-status-open.png`); bar back on closing.
- FIXED: ring menu (Start) with a boss alive: the bar showed under the ring's label box; bit 10 added to
  the mask, re-tested: no bar while the ring is open, back after B.
- PASS: item menu: same bit 2 as the status menu (read 0x40C with the item menu open); the item menu itself is
  locked in the forest, so it was seen with the bar hidden in town only.
- PASS: town (`town-warrior.sav`): no bar, also with a fake boss actor poked into the pool (bit 3).
- PASS: stale record (mask bit 0, record still kind 3 with HP): no bar.
- PASS: two bosses (fake second actor, 50/200 next to the Paste at 30/60): bar shows the larger one (25 %).
- PASS: greyscale check of every capture (`scratch-bossbar/crop1.png`, `crop2.png`, `mont_*.png`): fill, track
  and outline separate by brightness alone.
- PASS: default build plus `--with boss_hp_bar`, and `--only boss_hp_bar`, build cleanly; bag menu unchanged.
- NOT RUN: any real boss; Pizza Boy (phone); link play; Advance mode.

### Round two: BOSS label (mGBA, rebuilt `build/run/bossbar.gba` with the current defaults + `boss_hp_bar`)
- PASS: label and bar appear together when the flag is poked; OAM used 18 (3 + 15).
- PASS: label reads as BOSS at full size and in greyscale (`scratch-bossbar/crop_label.png`).
- PASS: bar shrinks with real hits, label unchanged (60 -> 52 -> 34 -> 11).
- PASS: ring menu, status menu: label and bar both hidden; both back on closing (`scratch-bossbar/mont_hide.png`).
- PASS: dialogue (Paste poked back to life during the post-kill dialogue): both hidden for all 11 boxes, both
  back the frame it ends (`scratch-bossbar/mont_dlg2.png`).
- PASS: town with a fake boss in the pool: neither shows.
- PASS: HUD unmoved: rows 0..19 of the screen are pixel-identical with and without the bar.
- PASS: raw mid-fight capture, HP 34 of 60: `build/bossbar/bar-labelled.png` (720 x 480, the game frame at 3x,
  emulator menu bar cut off, nothing drawn on it) and `build/bossbar/bar-labelled-grey.png`.
- NOT RUN: the cold-read test on the new capture (the lead runs it); real bosses; Pizza Boy.

## Risks and what could differ for real bosses
- **Untested on any real boss.** The marker and the HP fields were confirmed on a poked Paste only.
- Multi-part bosses (ids 166 to 169, four parts of VIT 150; 172 to 175; 184 to 186): each part has its own HP,
  so the bar shows the part with the largest max HP (on a tie, the first live one) and jumps to the next part
  when that one dies. If a boss's real HP lives in a "core" part with a smaller max, or parts share one pool,
  the bar will show the wrong part.
- Boss intro cutscenes: hidden only if the scene sets the event lock (bit 11) or the HUD hold (bit 17);
  a cutscene that does neither will show the bar over it.
- Bosses that change form: if the second form is a new actor, the bar restarts full; if the boss
  respawns its record with a new max HP, the bar follows it. Bosses that hide off screen or turn
  invulnerable keep the bar.
- More than 113 OAM entries in a busy boss fight: the label and bar (drawn last) lose tiles rather than a world
  sprite; the label is drawn after the bar, so it goes first.
- Palette 12 was checked in the forest and in town only; a boss room that reloads object palette 12 would
  recolour the bar.
- The scene flag bits 5, 8 and 17 are taken from the function names ported from Europe; only bits 2, 3, 10 and
  11 were seen set in play.
