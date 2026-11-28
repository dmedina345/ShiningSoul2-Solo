# Solo playtest 2 checks

These checks used mGBA with the USA build. Room loads, test inventories, enemy positions and the Advance clear flag were prepared to isolate individual behaviors.

## Smith and save

All 33 base recipes passed through the smith’s tray, payment and bag delivery logic. Each accepted every distinct ordering of its three ingredients. A smith event opened through the game’s normal fade and camera reset showed a single continuous frame. With a Cinder Crest, one Bone and one Mithril in the bag, the panel showed Cinder Shield at Bone 1/2, Cinder Rod marked Ready, and Cinder Hatchet at Scale 0/1. The title and ingredients occupy separate lines. The count is capped at the recipe requirement.

The Advance classifier rejected the specialization in Normal and before the first Advance Goblin Fort clear. After setting the native clear flag, both choices went through preview and payment. A +7 bound test rod kept every instance byte after its item ID, including the book ID and the book’s own affix data. A fresh emulator process loaded both specialized rods and those same bytes from a battery save.

The native Advance tier-91 loot generator rolled an Archmage Staff for the same Dark Wizard. All four rods equipped successfully. The dropped staff had 40 base attack, +2 SP regeneration and a spell-cost reduction of 2. The three Cinder rods each had 14 base attack, with the specializations offering either charge speed or fire resistance.

## Force chests

A solo character faced each object and held the attack button. The targets took orb damage. The original chest appeared and opened, and pressing A over its drop added the item to the bag. A fresh load of the same floor placed the chest back in its starting position. These are examples of random rewards.

| Room | Targets broken | Chest position | Observed pickup |
| --- | ---: | --- | --- |
| Cemetery | 1 tombstone | 408, 344 | Cotton Robe |
| Driazhek Desert pyramid | 1 | 136, 200 | Army Gloves |
| Demon’s Tower | 1 | 264, 344 | Mighty Orb |
| Unknown Derelict | 5 cubes in sequence | 672, 296 | Studded Helm |

The first checks positioned the character near each object. A separate Cemetery run entered the room at (200, 248) and used directional input the rest of the way. The character stood on the path at (326, 548), faced the tomb at (328, 464), and held attack until its 150 HP reached zero. The chest appeared across the room. Enemy positions were controlled to prevent knockback during this check. The earlier image with the character inside the brickwork came from directly writing a position the walking route never required.

## Combat

On the same dungeon enemy, a Dark Wizard staff, Brawler knife and Archer bow each produced damage and accuracy misses at close range. At a separation of 140 pixels the tap sequences produced zero damage and zero MISS cues. In 1,080 frames of close-range taps the three weapons produced 4, 6 and 7 MISS events respectively in both builds. Charged sequences on fixed and moving targets also gave the same damage and miss frames as the first release. The native effect task ran for 36 frames in this release and 20 in the first.

## Remaining playtests

The room and smith checks verify access and delivery. A campaign run can measure how soon the first desired ore arrives, whether players discover the Force clue and how the two Cinder specialties compete with found Advance rods. Link play, hardware and Pizza Boy still need independent coverage.
