# Make your own Shining Soul II patch

The patch builder works on the USA cartridge. The optional decompilation is MatyMeatBoy’s matching European project. This repository pins the version used for the USA research, so the C files, headers, function catalog and address examples stay in sync. [Upstream decompilation](https://github.com/MatyMeatBoy/SS2Decomp/tree/c87a9e3c4a8a7f77fb72665bf9b791956ef24ce9)

## Get the source and reference

```sh
git clone --recurse-submodules --shallow-submodules https://github.com/dmedina345/ShiningSoul2-Solo.git
cd ShiningSoul2-Solo
python -m pip install keystone-engine==0.9.2 capstone
```

If you already cloned the project, run `git submodule update --init --depth 1`. A GitHub ZIP download omits the submodule contents. You can build the USA hack without the reference or Capstone. Use Python 3.10 or newer.

## Build a small change

Supply your own clean USA dump. Replace `clean-usa.gba` in these examples with its path. A file offset of `0x2244C` corresponds to GBA bus address `0x0802244C`.

```sh
python tools/build.py --list
python tools/build.py --rom clean-usa.gba --only readable_misses --out build/my-miss-test.gba
python tools/gbadis.py clean-usa.gba 0x22438 0x18
python tools/gbadis.py build/my-miss-test.gba 0x22438 0x18
```

In `readable_misses` the counter limit changes from 19 to 35. The routine starts counting at zero, giving the animation 36 frames. To try a different duration, edit the replacement halfword in that function, preserve its original-byte expectation, rebuild, and compare again. The builder also writes a BPS beside your ROM. [Patch registry](../hack/patches.py)

## Browse the research

The [data index](../references/usa-tables/) links the original item and monster tables, the matching Solo exports, native forge outputs, loot tiers and alternative ore edits. Use the [checked USA symbols](../references/usa-verified.sym) for established addresses. The [1,373 candidate symbols](../references/usa-candidates.sym) give leads for further disassembly.

The technical reports include [EU routines and tables](research/decomp-mining.md), [item effect IDs](research/item-effects.md), [loot and forging](research/usa-loot-and-forge.md), [boss HP](research/usa-bossbar.md), [inventory and other quality-of-life research](research/usa-qol.md), [chests and respec](research/usa-solo-chests-and-respec.md), [stackable items](research/usa-stackables.md) and [warehouse save layout](research/usa-warehouse.md). They record findings at the time of investigation. Scratch paths in these historical reports refer to local research sessions. The data index gives reproducible commands for the published exports. Use the [release checks](checks/) for current behavior.

## Locate a game system

| I want to change | Start here |
| --- | --- |
| A weapon, spell reward or smith recipe | Run `python tools/ss2data.py clean-usa.gba build/tables`. Compare item IDs, names and raw stat bytes with the [USA table notes](rom-map.md) and [recipe definitions](../hack/boss_recipes.py). |
| A dungeon object or puzzle | Run `python tools/room_objects.py clean-usa.gba 2 6`. The Cemetery room contains object 24 at (328, 464), with chest 35 initially parked at (800, 800). The numbers are room pixels. [Solo puzzle code](../hack/force_secrets.py) |
| A breakpoint in mGBA | Start with the [annotated USA address list](../references/usa-verified.sym). It includes the smith event, object placement, field-item pickup and MISS effect. |
| The original control flow | Find a routine in the upstream function catalog, follow its canonical `sub_...` symbol into `references/SS2Decomp/src`, then compare the instructions and callers in the USA ROM. [EU function catalog](https://github.com/MatyMeatBoy/SS2Decomp/blob/c87a9e3c4a8a7f77fb72665bf9b791956ef24ce9/docs/progress/functions.json) |
| A larger candidate symbol map | After a build creates `build/`, run `python tools/port_symbols.py clean-usa.gba references/SS2Decomp/docs/progress/functions.json build/usa-candidates.sym`. This revision produces 1,373 candidate names. Matching neighbouring function sizes can produce a plausible name at the wrong address. Verify the code before installing a hook. |

For example, the generated map calls `0x080066A8` a horizontal scroll callback. The USA instructions there allocate a task stack. The USA smith event at `0x08031BB8`, on the other hand, can be followed through the fade, camera handling, and call into the item menu at `0x080847DC`. Starting the inner menu directly skips that setup and can produce a split panel in screenshots.

Keep emulator work on a copy of a battery save. For a new hook, check the base instructions, branch range and available space, build it alone and together with the other patches, then try the player-facing action. [Emulator guide](testing-in-emulator.md) · [Maintainer handoff](../HANDOFF.md)
