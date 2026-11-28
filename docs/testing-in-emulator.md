# Testing a build in mGBA by remote control

The Windows automation uses one mGBA window and debugger port at a time. For a clean checkout,
create your own town save in mGBA. Make `build/run/` and `build/saves/` and use a disposable
copy named `build/saves/town-warrior.sav` for the route scripts.

## Tools

| Command | Does |
|---|---|
| `python tools/build.py [--with a,b] [--only a,b] [--out file.gba]` | Builds a ROM. Defaults = patches on in `hack/patches.py` plus `ENABLED_EXTRA`; `--with` adds more. The build fails if the output file is open in a running emulator: close it first. |
| `sh tools/newgame.sh <rom> "<class cursor keys>"` | Fresh session, new character, intro skipped, opening dialogue fast-forwarded. Prints the character record. |
| `sh tools/loadgame.sh <rom> <save file>` | Fresh session with a COPY of a save next to the ROM, continues file 1. Prints the character record. |
| `python tools/emu.py keys "<script>" [out.png]` | Presses buttons in the running window without taking focus. |
| `python tools/emu.py shot out.png` | Screenshot (720x501; the top 21 px are the emulator's menu bar). |
| `python tools/gdb.py char` / `read <addr> <len>` / `u16 <addr> [n]` / `write <addr> <hex>` | Reads and writes the running game's memory (the bridge is started by the two scripts above). |
| `python tools/enemy_slots.py` | Live enemies: defence and status slots. |
| `python tools/gdb.py quit` then `taskkill //IM mGBA.exe` | End the session (needed before rebuilding the ROM it runs). |

Key script: `a b l r start select up down left right`; `name*N` holds for N ticks of 16 ms;
`wN` waits; `+a` / `-a` press and release separately; `!file.png` takes a screenshot mid-script;
`ffon` / `ffoff` hold and release fast-forward.

**Use `a*10`, not `a`.** At normal speed a 6-tick press is often missed; 10 ticks registers. Leave
`w70` to `w100` between dialogue presses. Lines with a scripted pause ("Well...") ignore A for
several seconds. B does not advance dialogue. Never use a foreground `sleep`: wait with
`python tools/emu.py keys "w300"`.

## Things learned the slow way

- Ring menu (Start): the four icons are fixed, pick one with a direction, then A. Left = Status,
  Up = Item, Right = Window, Down = Save. In the opening forest the Item entry is locked.
- Item menu: the bag grid is in the middle, weapon slots top-left (L), quick item slots top-right
  (R), DROP at the bottom right. B closes it; a second B closes the ring.
- Status menu: SELECT = respec (our patch). A = edit, Right = spend a point, A = confirm, B = back.
- Class select (after `a*10` shows the cursor on the Warrior): Left = Dark Wizard, Left twice =
  Archer, Right twice = Brawler, Down = Priestess, Down twice = Dragonute.
- Save from the menu: Start, Down, A, then A through six explanation boxes; "Data saved." and the
  game returns to the title. mGBA writes `<rom name>.sav` next to the ROM.
- The opening, start to town (Warrior, about four minutes of key scripts):
  1. `newgame.sh` leaves you beside a Paste. Face right and attack: `right*10 a*4 w30` repeated
     about twelve times kills it (level-up).
  2. Two dialogue boxes follow by themselves; press `a*10` to clear them.
  3. Talk to the companion on the left (`left*30 w20 a*10`), four boxes; the third pauses for
     about four seconds. Stop pressing A as soon as the last box closes or you start the talk again.
  4. Step away and walk north: `right*30 w10 up*250`. "Good luck and good-bye!", then the colosseum
     cutscene and the throne room: about seventy boxes, `a*10 w70` each.
  5. You have control in the throne room when the HP bar is back on screen. Save from the menu.
- The tutorial Paste never attacks, the colosseum duel is a cutscene, and no fight happens before
  town. For combat tests, use the Goblin Fort route below.

- `newgame.sh` expects no save next to the ROM. After `loadgame.sh` on the same ROM, delete the
  `<rom name>.sav` copy first, or the title menu starts on a different option.
- In menus use `down*5` / `left*5` for one step; `*10` moves two.
- Equipping through the item menu: A on a bag item picks it up, move left out of the grid onto HEAD
  (down for BODY, down again for HAND), A puts it on. The old piece goes back to the bag by itself.
- Worn gear in the character record: ten weapon slots of 16 bytes from `+0x7C` (byte `+9` = 1 on
  the one in hand; the last 4 bytes of a slot can hold leftovers), body armour at `+0x11C`, gloves
  or shield at `+0x12C`. The helmet slot has NOT been found: test sets by equipping through the menu.
- Live stats (`0x03003E00`): STR `+0x44`, DEX `+0x46`, INT `+0x48`, VIT `+0x4A`, walk `+0x4C`,
  attack `+0x64`, defence `+0x66`, swing delay `+0x6A`, max SP x 10 `+0x6C`, max HP `+0x6E`, leech
  byte `+0x76`, SP on hit `+0x77`, spell cost `+0x78`, SP regen `+0x7C`, charge-up `+0x7D` (10 with
  no bonus), item find `+0x80`, soul gauge `+0x85`. They are rebuilt when a menu opens.
- To fake a boss on the tutorial monster: enemy pool pointer at `0x03005844`, write 3 to byte
  `+0x39A` of the first actor.

## Getting to Goblin Fort (the first dungeon) and moving in it

- `sh tools/gofort.sh <rom>` loads the town save and replays the walk: bedroom door (top right) ->
  landing -> east through the tavern -> its stairs (bottom wall, west part) -> outside -> the dirt
  path through the south wall of the garden terrace -> world map -> the fort (brick walls south-east
  of the castle) -> the two goblins' scene (24 boxes). It ends at the fort entrance with control.
  The world-map hand accelerates, so the replay can stop a few pixels off the fort: if the script's
  last line prints 40 (still on the map) nudge with `left*6 up*3` and press `a*10`.
- World map: a free-moving hand; point its fingertip at a place and press A.
- `python tools/hunt.py status | kill [steps] | goto <x> <y>`: an auto-pilot. `kill` walks to the
  nearest live actor of the enemy pool and attacks until the pool is empty; `goto` walks to room
  coordinates. It is blind to walls (it sidesteps when stuck), so use `goto` in short legs.
- Positions in room pixels: player = u32 at `0x03003E98` (x) and `0x03003E9C` (y), shifted right 8;
  an enemy-pool actor has them at `+0x14` / `+0x18`. A screenshot is 3 x, so an object 30 screen
  pixels right of the character is 10 room pixels right. The character's feet are its position.
- Picking up: stand exactly on the item and press A (`a*10`). A few pixels off just swings.
- Chests break when struck. Doors with a keyhole open when struck, or need the key a guard monster
  of that area drops. The exit of a cleared area shows a big up arrow.
- Dying costs nothing visible (gold stayed 400): you wake in the town bedroom with full HP.
- A level 2 Warrior dies to the first two goblins in about ten seconds. For test runs make a test
  rig: write VIT (`record +0x22`) = 150 and STR (`+0x1C`) = 200, sword rank (`+0x40`) = 7, open and
  close the Status screen, then write max HP to `0x03003ED0`. Skill order for the Warrior from
  `+0x40`, 4 bytes each: Sword, Axe, Spear, Shield, Armor Up, Efficacy, Counter, Tactics.
- Fort layout as far as explored (2026-11-24). Area 1: clearing, then east and north through the
  palisade gap; two goblins, then a goblin and two Pastes by the gate at the top. Area 2: yard with
  a Paste hole; north through a gap at x 293 to a stone building; strike its door; inside, west
  wing has a second door down to a courtyard with a chest and a 90 HP guard that drops the gate key;
  the gate is outside the building's north-east corner (walk around its east side, about 425,58).
  Area 3: chest in a pen to the north-west, exit at the top (about 120,20). Area 4: a larger keep;
  the walking route from the entrance yard (160,227) to its archway (250,222) was NOT found (the
  sand corridor to the south-east is a dead end; the top-left door cannot be struck open); a
  90 HP guard spawns at the archway, stairs lead to a roof with two goblins, and the exit arrow is
  at about (365,36), north-east of the roof. Area 5: arrive at (120,288); a scene of about 55
  boxes plays; stairs at (110,150) lead into a room with tables and goblins. The boss was not
  reached.
- Teleport (test shortcut): write x << 8 to `0x03003E98` and y << 8 to `0x03003E9C` (u32 each).
  Do not land inside walls: (125,185) in area 4 is a pocket the character cannot leave on foot.
- Using an item from the menu: pick it up with A, carry it left onto the character figure (from
  the second bag row: `left*5` until it sits on the figure), press A. The Angel Wing returns you
  to town this way.
- Quick slots: three, top right of the item menu; R cycles the selected one in the field and B
  uses it. The field HUD shows no icon when the selected slot is empty.

## Fixtures (git-ignored, in `build/saves/`)

- `town-warrior.sav`: file 1 = Eric, Warrior, level 2, in Klantol, made with the hack's default
  build of 2026-11-24 (no stacking, no shared warehouse). Bag: 3 Herbs, Angel Wing, Force, 400
  gold. Loading it puts you in the bedroom with the storage shelf.

Always load a copy (`loadgame.sh` does). Never write to a fixture.

## Memory map for tests

See `docs/rom-map.md`. The ones used most: character record pointer `0x03003600` (record at
`0x02003C10` in every session so far); bag 25 x 16 bytes at record `+0x15C` (`0x02003D6C`);
equipped weapons from `+0x7C`; skills `+0x40 + 4i`; live HP `0x03003ED0`, SP `0x03003ECE`
(SP x 10); storage 75 x 16 bytes at record `+0x2EC`; shelf count u16 at `+0x76`.
