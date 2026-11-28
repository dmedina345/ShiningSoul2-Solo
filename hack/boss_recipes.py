"""USA campaign boss completion sites and their smith offerings."""
from typing import NamedTuple

MITHRIL, ORIHALCON, DARK_MATTER, BONE, SCALE = range(5)
MATERIALS = ("Mithril", "Orihalcon", "Dark Matter", "Bone", "Scale")
HP, SP, WALK, FIRE, ICE, BOLT, LIGHT, DARK, POISON = range(5, 14)
DEF, DELAY, CRIT, COST, LEECH, SP_HIT, REGEN, CHARGE, FIND, SOUL = 15, 16, 19, 23, 24, 25, 29, 30, 35, 40


class Recipe(NamedTuple):
    ores: tuple[int, int]
    name: str
    family: str
    template: int
    item_id: int
    effects: tuple[int, int, int, int]

    @property
    def kind(self):
        return 5 if self.family == "Shield" else 2

    @property
    def ore_key(self):
        return sum(1 << (2 * ore) for ore in self.ores)


class Boss(NamedTuple):
    name: str
    finish_site: int
    part_id: int
    part: str
    recipes: tuple[Recipe, ...]


BOSSES = (
    Boss("Colonel Gobovich", 0x98608, 73, "Cinder Crest", (
        Recipe((BONE, BONE), "Cinder Shield", "Shield", 43, 57, (FIRE, 20, HP, 10)),
        Recipe((BONE, MITHRIL), "Cinder Rod", "Rod", 171, 196, (FIRE, 15, CHARGE, 3)),
        Recipe((BONE, SCALE), "Cinder Hatchet", "Axe", 38, 63, (FIRE, 10, CHARGE, 3)),
    )),
    Boss("Grove Giant", 0x99d04, 100, "Gravewood Knot", (
        Recipe((BONE, SCALE), "Gravewood Bow", "Bow", 107, 129, (CHARGE, 4, WALK, 12)),
        Recipe((BONE, BONE), "Rootbreaker", "Flail", 140, 161, (HP, 15, DEF, 2)),
        Recipe((SCALE, MITHRIL), "Barkskin Shield", "Shield", 45, 58, (HP, 20, POISON, 15)),
    )),
    Boss("Wizari", 0x9b928, 101, "Painted Lens", (
        Recipe((MITHRIL, BONE), "Mirage Wand", "Rod", 175, 197, (SP, 15, REGEN, 1)),
        Recipe((SCALE, MITHRIL), "Prism Spear", "Spear", 75, 93, (BOLT, 15, SP_HIT, 1)),
        Recipe((BONE, DARK_MATTER), "Mirror Knife", "Knife", 208, 227, (WALK, 20, FIND, 4)),
    )),
    Boss("Clione", 0x9dc34, 102, "Glacial Pearl", (
        Recipe((SCALE, SCALE), "Rime Shield", "Shield", 48, 59, (ICE, 25, SP, 15)),
        Recipe((MITHRIL, SCALE), "Rime Claws", "Claw", 243, 260, (ICE, 15, CHARGE, 5)),
        Recipe((MITHRIL, MITHRIL), "Frostglass Bow", "Bow", 111, 130, (ICE, 15, DELAY, -1)),
    )),
    Boss("Kraken", 0x9fdb4, 103, "Kraken Sucker", (
        Recipe((BONE, SCALE), "Undertow Lash", "Flail", 146, 162, (LEECH, 3, SP_HIT, 1)),
        Recipe((SCALE, MITHRIL), "Barbed Harpoon", "Spear", 79, 94, (CRIT, 3, CHARGE, 4)),
        Recipe((BONE, DARK_MATTER), "Inkblade", "Sword", 10, 30, (DARK, 20, WALK, 24)),
    )),
    Boss("Oswald", 0xa1604, 104, "Sunscar Plate", (
        Recipe((SCALE, ORIHALCON), "Dunewalker", "Sword", 12, 31, (WALK, 32, FIRE, 15)),
        Recipe((BONE, MITHRIL), "Sunscar Axe", "Axe", 48, 64, (CRIT, 4, HP, 25)),
        Recipe((MITHRIL, ORIHALCON), "Dune Aegis", "Shield", 50, 60, (DEF, 4, FIRE, 25)),
    )),
    Boss("Vaitali", 0xa2e64, 105, "Rime Fang", (
        Recipe((BONE, DARK_MATTER), "Rimefang Knife", "Knife", 216, 228, (ICE, 20, SP_HIT, 2)),
        Recipe((SCALE, ORIHALCON), "Rimefang Claw", "Claw", 249, 261, (CRIT, 4, ICE, 20)),
        Recipe((SCALE, MITHRIL), "Glacier Staff", "Rod", 183, 198, (SP, 30, COST, -1)),
    )),
    Boss("Dark Angel", 0xa5b88, 106, "Dusk Pinion", (
        Recipe((BONE, ORIHALCON), "Duskwing Bow", "Bow", 119, 131, (CHARGE, 8, WALK, 32)),
        Recipe((MITHRIL, DARK_MATTER), "Vesper Rod", "Rod", 185, 199, (DARK, 25, REGEN, 2)),
        Recipe((SCALE, DARK_MATTER), "Vesper Shield", "Shield", 53, 61, (DARK, 30, HP, 35)),
    )),
    Boss("Holy Guardian of Fire", 0xa8910, 107, "Ember Heart", (
        Recipe((ORIHALCON, SCALE), "Furnace Axe", "Axe", 53, 65, (FIRE, 35, HP, 40)),
        Recipe((MITHRIL, ORIHALCON), "Ember Lance", "Spear", 86, 95, (FIRE, 25, CHARGE, 8)),
        Recipe((BONE, DARK_MATTER), "Ashen Lash", "Flail", 153, 163, (LEECH, 5, FIRE, 25)),
    )),
    Boss("Deatharte", 0xaaa14, 108, "Nightglass", (
        Recipe((DARK_MATTER, ORIHALCON), "Nightglass Edge", "Sword", 18, 32, (LEECH, 5, DARK, 30)),
        Recipe((DARK_MATTER, MITHRIL), "Nightglass Staff", "Rod", 187, 200, (COST, -2, SP, 40)),
        Recipe((DARK_MATTER, SCALE), "Eclipse Shield", "Shield", 55, 62, (DARK, 35, HP, 45)),
    )),
    Boss("Chaos", 0xb55e4, 109, "Chaos Splinter", (
        Recipe((ORIHALCON, DARK_MATTER), "Rift Claw", "Claw", 254, 262, (CHARGE, 10, LEECH, 5)),
        Recipe((DARK_MATTER, DARK_MATTER), "Rift Knife", "Knife", 221, 229, (WALK, 40, FIND, 12)),
        Recipe((MITHRIL, DARK_MATTER), "Rift Scepter", "Rod", 188, 201, (REGEN, 3, CHARGE, 10)),
    )),
)
