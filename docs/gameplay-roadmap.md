# Where to take the solo game next

The best next playtest is a Dark Wizard trying to make a Cinder Rod after Gobovich. It exercises the new trophy, ore supply, smith and spellbinding in one trip. Record whether the player can discover the recipe, find the missing materials and get back to fighting without looking up a guide. Playtest 2 implements the carried counts, solo Force chest reveals, longer MISS cue and Advance Cinder choice described below. Targeted loot highlighting, recipe pinning, an ore exchange and a full menu pause remain ideas. [Playtest 2 results](checks/2026-11-27-solo-update.md)

Playtest 4 adds two routes to a missing forge ore. Choose it as a boss reward, or buy regional stock on a traveling merchant visit. For the Cinder Rod playtest, record which route supplied the Mithril and how long it took to find the Bone. [Boss rewards and merchant stock](adventure-rewards.md)

## 1. Show what a recipe still needs

Inspecting a trophy already reveals three recipes. Add carried-material counts beside each ingredient, for example **Bone 1/2**. Start with bag counts and the existing inspect screen. A later version could let the player pin one recipe and see a small notification when it becomes craftable. Monster Hunter Rise uses a wishlist to tell hunters when they have collected the needed materials. An on-demand list suits the GBA screen and keeps the combat HUD clear. [Existing recipes](boss-forge-and-sets.md) · [Capcom’s wishlist description](https://game.capcom.com/manual/MHRISE/en/switch/page/4/2)

**First check:** start with a Cinder Crest, one Bone and one Mithril. The shield should show one Bone missing, the rod should show ready, and spending the Bone on the rod should update the shield count. This can improve crafting even if the existing ore rates are already right.

## 2. Let solo players discover the Force secrets

GameSpot called out puzzles that required multiple players. The hack can project a solo Force orb 48 pixels, but the important test is whether an ordinary character can open the chest and collect the reward. Start in the Cemetery, then check the Pyramid, Demon's Tower and Unknown Derelict. Add one optional clue near a puzzle once its trigger is confirmed. A hint about where to stand preserves the pleasure of discovering what is inside. [GameSpot review](https://www.gamespot.com/reviews/shining-soul-ii-review/1900-6100929/)

**First check:** enter the Cemetery normally with one character and a Force Ring. Record the player’s position and input, the chest opening, the pickup, and the room state on re-entry. A failed trigger gives a concrete fix before writing the clue.

## 3. Make important drops recognizable at a glance

Recipes gave Bone and Scale a new role. Try one static marker on a material needed for a tracked recipe, or a distinctive outline on trophies and set pieces if recipe tracking comes later. Keep all drops visible and manually collectible. Last Epoch lets players emphasize desirable items. A single GBA marker captures that benefit without a rule editor. Automatic material pickup can follow after testing full-bag and stack behavior. [Last Epoch’s loot filter](https://support.lastepoch.com/hc/en-us/articles/46361669143067-Loot-Filter)

**First check:** scatter gold, a common weapon, a trophy and a needed ore in one room. Can a player identify the useful drop on a phone screen while moving? Check that the same item stays recoverable with a full bag and that the marker remains legible during a summon.

## 4. Make a missed attack easier to understand

RPGFan singled out uncertain hitboxes and flashing projectiles. The early damage playtest was encouraging, and the Brawler knife is a useful benchmark. Before adjusting damage again, compare tap and charged attacks on a stationary target, then a moving one, for a bow, rod and knife at matched levels. Separate a failed accuracy roll from a swing that never overlaps the target. If accuracy rolls are the issue, try a brief miss cue. If the sprite and its collision disagree, start with that enemy. [RPGFan review](https://www.rpgfan.com/review/shining-soul-ii/)

**First check:** choose one troublesome enemy in dungeons three or four. Log inputs, contact, misses, damage and time to defeat across the three weapons. Recheck the same encounter after any change and preserve the knife’s timing.

## 5. Give Advance players a reason to revisit a favorite boss

Try one optional trophy upgrade after the first Advance clear. For example, a player could bring a Cinder Rod and a second Cinder Crest to choose between faster charging and stronger fire protection. This gives repeat clears a specific goal and makes an early favorite worth keeping. Prototype one item before extending the idea to 33. A bound rod would need to retain its book and upgrades.

**First check:** compare the upgraded rod, its original version and a natural Advance drop on the same mage. Each should have a reason to equip it. Measure how many clears it took to assemble the upgrade and verify a battery-save round trip.

## Two decisions that need play data

- **Ore dry spells.** Trophies are guaranteed and three ores already drop more frequently. Log time to the first desired craft across fresh runs. If one ingredient repeatedly stalls a player who has already earned the trophy, test a smith exchange for that ingredient. This gives players a predictable fallback while keeping rare drops exciting.
- **A true solo menu pause.** Combat currently continues during inventory and Status screens with incoming damage suppressed. GameSpot documented the underlying inventory problem. Try opening a menu mid-projectile and during a timed summon. If lost summon time or repositioned enemies still spoil the encounter, prototype freezing combat timers and verify that the menu, audio and scene transitions still run. [GameSpot review](https://www.gamespot.com/reviews/shining-soul-ii-review/1900-6100929/)
