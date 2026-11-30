# What has been tested

Check the release fingerprints against the [patch notes](../../CHANGELOG.md). These reports record controlled mGBA tests. Items, character levels and enemy health were sometimes set in RAM to isolate one mechanic.

| Feature | What the checks establish |
| --- | --- |
| Solo playtest 4.2 | Compared bound-rod icons in the item and warehouse screens, edited and canceled forge offers, checked which full-bag purchases fit, and collected boss rewards on both difficulties. [UI and transaction checks](2026-11-30-ui-polish.md) |
| Solo playtest 4.1 | Bought from all four town shop inventories and the traveling merchant, paid for rod services, and forged using carried and bank balances. Confirmed a bank deduction after a fresh boot. [Bank payment checks](2026-11-30-bank-payments.md) |
| Solo playtest 4 | Inspected bound rods, collected extra rewards in all 11 arenas on both difficulties, bought ore at all six merchant sites and entered Goblin Fort after a fresh skip and battery reload. [Adventure checks](2026-11-30-adventure.md) |
| Solo playtest 3 | Reproduced the old failure on the book tray. Bound, swapped, recovered and cast with the new build. Rechecked all 33 boss crafts and both Advance rod upgrades. [Rod binding and forge checks](2026-11-29-rod-binding.md) |
| Solo playtest 2 | Smith layout, two Advance rods through battery reload, pickups from all four Force chests, and native MISS duration. [Checks and observed rewards](2026-11-27-solo-update.md) |
| Boss crafting | All 11 campaign bosses paid the right trophy in Normal and Advance. All 33 recipes produced their expected item through the smith UI. This measures reward delivery and crafting. [Campaign forge checks](2026-11-27-campaign-forge.md) |
| Rod binding | Three caster classes charged spells from rods. Binding, replacement and recovery handled gold and book upgrades, and a bound rod survived a native save and reload. [Spellbinding checks](2026-11-27-spellbinding-and-forging.md) |
| Sets and summons | The 65 set records with extended effects changed stats when complete and lost those bonuses when broken. Archer Summon and Dagger Dance were counted against live targets. [Equipment and summon checks](2026-11-27-campaign-forge.md) |
| EXP | Tested the HUD and Status in town and Goblin Fort, plus native level-ups from 1 to 2 and from 199 to 200. [EXP display checks](2026-11-27-exp-display.md) |

## Storage

Earlier tests covered consumable pickup into a full bag with a matching stack, use, sale, deposit, withdrawal and saving and reloading a count of 37. Shared storage copies the newest valid warehouse across the eight character slots. On importing an older character, its items merge only if they fit. If they do not fit, the character retains separate storage until there is room. Loading an old emulator state and then saving can replace newer deposits across the other characters.

## Open playtests

The most valuable independent checks are a Pizza Boy battery-save round trip, natural midgame and Advance class progression, and finding each Force secret without a guide. Test Evade and Counter under actual enemy attacks and test stacked throwables and quest hand-ins. For a report, include the release tag, emulator, class, dungeon, and what you expected and observed.
