# Rod spellbinding, kill EXP and Goblin Fort forging

This report records the original November 27 playtest. For the current 10G price and controls, see the [November 29 binding check](2026-11-29-rod-binding.md).

## Playing the November 27 build

At the blacksmith, carry an identified rod from the bag onto the left tray. Put an identified spellbook your mage can use on the middle tray. Leave the right tray empty, highlight the rod with an empty cursor and press Select. Binding costs 100 gold from the bag. The rod keeps its ordinary tap attack. Hold and release attack to cast, using the book's normal charge tiers and SP cost. To switch spells, repeat with a different book. The old book returns to the middle tray with its upgrades. Select on the rod with the middle tray empty to recover the book and restore the standard rod charge, also for 100 gold.

The Wisdom Ring adds 10% kill EXP. The Leather Beret, Leather Vest and Leather Gloves together add 20%. The larger bonus applies when both qualify. The game rounds the extra EXP down on each award.

Colonel Gobovich awards one Cinder Crest per defeat. It goes into the bag, or onto the floor at the player's feet when the bag is full. Use the regular smith payment screen after placing these three materials in any order.

| Materials | Result | Fixed bonuses |
|---|---|---|
| Cinder Crest, Bone, Bone | Cinder Shield | +10 max HP, +20 fire resistance |
| Cinder Crest, Bone, Mithril | Cinder Rod | +3 charge speed, +15 fire resistance |

## Rod and smith checks

Automated mGBA runs used a copy of the town Warrior fixture. The harness set character class, skill ranks and inventory in RAM, entered Goblin Fort through the game's area transition and sent controller input. The charge and release used the field combat code. These checks cover the first-dungeon examples; Android and later-game balance still need a playthrough.

| Spell | Charge tier at release | SP spent with rod | SP spent with book |
|---|---:|---:|---:|
| Sorceress, Blaze Lv1 | 1 | 2 | 2 |
| Priestess, Heal Lv1 | 1 | 8 | 8 |
| Dark Wizard, Dagger Dance Lv2 | 2 | 3 | 3 |

Dagger Dance activated the dagger after both a stationary charge and a moving charge. A tap followed the same swing state as a plain rod. At zero SP the rod could still swing. An ordinary rod retained its charged attack.

At the smith, the test positioned the inventory cursor, then picked up and moved the items onto the trays with controller buttons. Binding, replacing and unbinding each deducted 100 gold. Replacement returned the previous book ID and all four upgrade bytes. The incompatible book and insufficient-funds cases preserved the staged items and gold. Closing the bench returned a bound rod and its companion book to the bag. A fresh emulator boot loaded a bound rod, including its book attributes, through the game's own flash save and character selection.

## Experience checks

The running game's award routine returned 30 EXP for the ordinary enemy fixture, 33 with the ring, 36 with all three set pieces and the ring, and 33 after one piece became ineligible. The corresponding boss-flagged fixture returned 300, 330, 360 and 330. These tests measured the award before the game adds it to the character's total.

## Boss and forge checks

The harness entered Gobovich's arena and supplied lethal incoming damage to the boss actor. The game's death and exit sequence awarded one crest. With 25 occupied bag slots the items stayed intact. After freeing a slot, the character picked up the crest from the arena floor.

The native smith payment and confirmation screens produced both Cinder items and consumed the ingredients. All distinct permutations of the two recipes resolved correctly. Invalid crest combinations and equipment on the bench disabled forge payment. With three ordinary ores the patched smith returned a byte-identical item to the original synthesis function from the same emulator state.

## Build

The default build enabled 34 patches. Each new patch also built independently with `--only`. Decoding the BPS against the original USA ROM reproduced the tested ROM byte for byte. All three BPS checksums passed.

- USA base SHA-1 `541469b319a72ef4bc262483745526ac3eddd925`
- Built ROM SHA-256 `84b52698bf532460ca9ddca689f7194285c259e1619a3c7986dc006734eae225`
