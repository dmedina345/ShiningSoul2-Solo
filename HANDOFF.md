# Maintainer handoff

## Reproduce the playtest

Start with the build commands in the [README](README.md). Playtest 4.2 enables 39 patches. The [reference data](references/usa-tables/) includes the original USA and current Solo tables. The [modding guide](docs/modding.md) covers the pinned EU source, USA breakpoints and room inspector. Compare the ROM and BPS hashes with the [release fingerprints](CHANGELOG.md#playtest-42-fingerprints). The base is read-only. Generated files and personal saves stay in ignored directories.

A fast end-to-end check is to apply the release BPS to a clean USA dump in an independent BPS patcher, then compare the resulting ROM hash with a source build. Boot it in mGBA, enter Goblin Fort and open Status. The EXP bar should be visible during play, and NEXT should decrease after a kill that awards EXP within the same level.

## Where to make a change

| Area | Source |
| --- | --- |
| Build order, base-ROM hash, BPS output | [Build script](tools/build.py) |
| Default feature flags, loot and class tuning | [Patch registry](hack/patches.py) |
| Boss trophies, smith recipes, preview and EXP gear | [Recipe data](hack/boss_recipes.py) and [implementation](hack/equipment_rewards.py) |
| Solo puzzle objects and HUD clue | [Force secrets](hack/force_secrets.py) and [room inspection](tools/room_objects.py) |
| Opening choice, boss spoils and merchant stock | [Adventure events and reward tables](hack/adventure.py) and [encounter checks](docs/checks/2026-11-30-adventure.md) |
| Casting and inspecting a bound rod | [Spellbinding](hack/spellbinding.py) |
| Smith offers from carried and bank gold | [Forge payment](hack/forge_payment.py) and [payment checks](docs/checks/2026-11-30-bank-payments.md) |
| Set bonuses, unique weapons and utility affixes | [Sets](hack/sets.py), [weapons](hack/newweapons.py), [affixes](hack/affixes.py) |
| Field and Status displays | [EXP display](hack/experience_display.py) and [boss HP](hack/bossbar.py) |
| Inventory and persistent storage | [Stacks](hack/stackables.py) and [warehouse](hack/warehouse.py) |

Use the USA [ROM map](docs/rom-map.md) for addresses. For a new feature, register the module in the builder, document its patch function for `--list`, and check expected bytes before replacing original instructions. Test the feature alone and in the full build so overlapping patches are caught. Capstone is used by the optional disassembler, and Pillow by the Windows screenshot tool. The town save, ROM dumps and symbol caches mentioned in historical reports are local fixtures.

## Open work

- [Gameplay review](docs/gameplay-roadmap.md) ranks the next features and gives a first test for each. The Brawler knife remains the early combat benchmark.
- [Verification summary](docs/checks/README.md) covers trophy delivery, all recipes, rod casting, extended sets and EXP. Prioritize natural play beyond dungeon two, a Pizza Boy battery-save round trip, Evade and Counter against real attacks, stacked quest items and playing the Force rooms from a campaign save.
- Document a new release by updating the player guide and notes, rebuilding from a clean USA base, checking the BPS with an independent patcher and attaching only the BPS to the matching release tag.

## Address notes

The USA function names were cross-referenced against the [European decompilation](https://github.com/MatyMeatBoy/SS2Decomp). The [community modding environment](https://github.com/Ddhuet/SS2-Modding-Environment) informed research into class behavior and crafting. Confirm addresses against the USA base before editing.

Useful addresses found in round two (USA file offsets): spell table `0x540D4C` (24 bytes per spell
kind: power, element, flag, 7 SP costs; kinds follow spell-book order, 7 Summon, 13 Demon Breath,
17 Dagger Dance); spell damage function `0x68D84` (divisor 27000 literal at `0x68E60`); SP regen
numerator literal `0xD9F0`; Summon task `0x70EC8`, Dagger Dance task `0x6FCFC`; starting gear, 8
records of 12 bytes per class from `0x4DC428` in the order Warrior, Sorceress, Archer, Dragonute,
Priestess, Brawler, Dark Wizard, Ninja, secret; generic loot tier table `0x53BC08`; forge function
`0x83C08`; skill ranks at character record `+0x40 + 4 x index`; equipped weapons from record `+0x7C`.
