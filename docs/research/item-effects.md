# More kinds of item effects: what the game supports and what we could add

Historical research. For current playtest behavior see the [release checks](../checks/).

## What the game already does

Gear that drops "enchanted" can carry up to three random things: a suffix ("of Power"), an element
(fire, ice, lightning, light, dark, poison) and a "+N". Weapons roll all three kinds; armour never
rolls an element.

- **Suffixes:** 71 exist. A suffix is up to three (bonus type, amount) pairs, and the engine has
  about 35 bonus types (full list: `docs/research/decomp-mining.md` 3.6). Several utility effects already have an engine bonus type.

  | Equipment effect | Engine bonus type | On a suffix today? |
  |---|---|---|
  | faster walk speed | 7 | no (only two rings and a cap have it) |
  | faster charge speed | 30 | yes, "of Faith", 0.3% of weapon rolls |
  | more health | 5 (max HP) | no (only VIT suffixes) |
  | more SP | 6 (max SP) | no |
  | cheaper charges and spells | 23 | yes, "of Elders / Old / Dawn", 1.2% together |
  | SP regeneration | 29 | yes, "of Magic", 0.3% |
  | life leech, SP on hit | 24, 25 | yes, 0.7% and 0.7% |
  | attack speed | 16 | yes, "of Ruin / Storms", 0.5% |
  | better drops | 35 (item find) | "of Luck" +1, 0.2%; too small to notice |
  | soul gauge fills faster | 40 | no (only the Soul Charm) |
  | potion recovery | none | no. The only thing like it is the Warrior's Efficacy skill |

- **Where the rolls go today** (weapons, weights out of 16,280): the 16 plain stat suffixes take 34%,
  the 12 single-resistance suffixes 29%, and every utility suffix together about 5%. That is why
  drops read as "just numbers".
- **Status effects:** an elemental weapon already burns, freezes, stuns, flashes or poisons on hit.
  Rolled elements are weighted fire 28%, ice 9%, lightning 16%, light 9%, dark 16%, poison 22%.

## Step 1, built: utility suffixes (`hack/affixes.py`, patch `utility_suffixes`)

Data only, no new code. Ten new suffixes in the suffix table's empty slots:

| Suffix | Effect | Rolls on |
|---|---|---|
| of Haste / of Gales | walk speed +20 / +40 (the Speed Ring is +30) | everything |
| of Vigor / of Giants | max HP +20 / +50 | weapons, armour, shields |
| of Mana / of Tides | max SP +10 / +25 | spell books and rods, armour, shields |
| of Zeal | faster charge-up, stronger than "of Faith" | weapons |
| of Fortune / of Riches | item find +6 / +12 (each +6 adds 2.3 points to the 12.5% drop chance) | everything |
| of Summons | soul gauge fills faster, as the Soul Charm does | weapons |

To make room without moving any table, each of the four roll tables gives up eight entries: the six
"+10 to one resistance" suffixes and the two that only raised the price (Gaiety, Glory). The "+20"
resistance suffixes and the two-resistance ones stay. The existing rare utility suffixes get more
weight (for example life leech 80 -> 200, attack speed 50 -> 150, "of Faith" 50 -> 150).

Arithmetic, as a share of suffix rolls on that kind of gear (a rate conditional on the item having
a suffix at all):

| Gear | Utility suffixes before | After |
|---|---|---|
| Weapons | 850 of 16,280 = 5% | 3,050 of 14,860 = 21% |
| Spell books and rods | 990 of 16,420 = 6% | 3,410 of 15,220 = 22% |
| Armour, helmets, gloves | 310 of 13,760 = 2% | 1,720 of 11,780 = 15% |
| Shields | 310 of 14,400 = 2% | 1,720 of 12,420 = 14% |

Stat suffixes keep their weights, so their share of rolls rises slightly as the total shrinks.
Status: builds; NOT tested in play yet (the emulator was in use). To test: poke a suffix id + 1
into an equipped item's slot (`+4`), reopen the Status screen, read the name and the stat.

## Step 2, built: new weapons (`hack/newweapons.py`, patch `new_weapons`)

Three uniques per weapon family in the family's empty records,
at skill ranks 1, 3 and 5. One way of playing per family:

| Family (who uses it) | Rank 1 / 3 / 5 | Effects, rank 1 / 3 / 5 |
|---|---|---|
| Sword (Warrior, Ninja) | Scout Sword / Courier Sword / Zephyr Sword | walk speed +20 / +35 / +50, swing delay -1 / -2 / -3 |
| Axe (Warrior, Dragonute) | Guard Axe / Bastion Axe / Titan Axe | max HP +25 / +50 / +80, defence +3 / +6 / +10 |
| Spear (Warrior, Archer) | Chant Spear / Hymn Spear / Requiem Spear | soul gauge fills faster (-6 / -10 / -14), SP on hit +4 / +6 / +9 |
| Flail (Dragonute, Priestess) | Leech Whip / Drain Flail / Vampire Flail | life leech 2% / 3% / 5%, max HP +15 / +30 / +50 |
| Rod (Sorceress, Priestess, Dark Wizard) | Sage Rod / Sage Staff / Archmage Staff | SP regen +1 / +1 / +2, max SP +10 / +20 / +35, spells cost -1 / -2 from rank 3 |
| Bow (Archer) | Quick Bow / Rapid Bow / Storm Bow | charge-up +5 / +7 / +10, walk speed +15 / +25 / +35 |
| Knife (Brawler, Ninja) | Thief's Knife / Bandit Knife / Phantom Knife | item find +6 / +10 / +14, walk speed +15 / +25 / +35 |
| Claw (Brawler) | Focus Claw / Trance Claw / Zen Claw | charge-up +4 / +6 / +8, SP on hit +4 / +6 / +9 |

- Attack, swing timing, class mask and icon are copied from the plain weapon at the same rank (4th,
  10th and 16th of the family's 20), so a unique is never the biggest number; it wins on its effects.
- Fixed effects mean it never rolls a suffix, element or "+N" (the game's own rule).
- No elements: the game already has Fire / Ice / Bolt / Shining / Darkness / Venom lines at ranks
  3, 5 and 7 for every family (forged), so a poison unique would repeat "Venom Claw".
- The knives are loot-and-movement knives. Existing knife records retain their stats.
- Source: in every iron and gold chest list (320 lists: 10 areas x 2 modes x 8 classes x 2 chest
  kinds), the weakest of the four plain weapons a family offers gives its place to the family's
  unique at the same weight. Sorceress and Dark Wizard lists hold one family, so they give two
  places. Which rank: by the weakest plain weapon of that list (up to the 5th of the ladder: rank 1;
  up to the 11th: rank 3; later: rank 5).
- Arithmetic, conditional on the chest giving an item: a gold chest rolls a unique 4.8% to 8.0% of
  the time (Warrior 7.9%: 3 families x 2.6%; Brawler and Dragonute 8.0%; Archer 7.1%; Sorceress and
  Dark Wizard 6.5%; Ninja 5.8%; Priestess 4.8%), an iron chest 4.2% (Priestess) to 7.0% (Brawler,
  Dragonute). The same in every area and in both modes. How many chests a run opens is not known,
  so the uniques-per-playthrough number is NOT known.

## Step 3, built: utility effects on sets (`hack/sets.py`, patch `set_effects`)

93 of the 142 named set records (54 set names) gain one
or two utility effects in their EMPTY effect places; nothing is removed. Cloth sets: max SP, later SP
regen and cheaper spells. Vest sets: walk speed +30 to +60. Leather-to-chain and metal sets: max HP
+10 to +70. Archer sets: charge-up and walk speed. Ninja sets: walk speed. Elemental sets: fire
charge-up, ice max SP, lightning walk speed, light max HP, poison life leech. The Kitty Set's item
find goes from +1 to +6. Sets already using all three places are untouched (the eight class sets,
Bone, Burial, Shadow, Fighter's, Soul...). Full table in the module.

How a set is found (from the code): each piece's record carries a set number (the set's id + 1; 0 =
none); the game tries the weapon's set first, then helmet, armour, glove, accessory, and the first
set whose listed pieces are all worn wins. So only one set is ever active.

## Further possibilities

1. **Potion recovery as an item effect.** Needs new code: a new bonus type stored in a free byte of
   the player's bonus block and read where consumables heal. Then "of Remedy" style suffixes and an
   accessory can carry it. About a day with testing.
2. **More status play.** Options: (a) make elements roll more often and more evenly on weapons
   (data only); (b) a real poison build: poison that scales, or a suffix that raises the chance a
   status lands (the engine's "status chance" byte only protects the wearer today; new code).
3. **Brand-new sets around the new weapons.** 26 set records are empty. A unique weapon can anchor
   a set with armour that already drops in its area (the weapon's set is tried first), so "Scout
   Sword + a vest and beret" could be a runner's set. Data only; needs the piece choices.
4. **A sure source for the new weapons.** Today they are chest luck. Options: a shop shelf (the shop
   stock tables are not decoded yet), a forge recipe, or a fixed boss reward.
