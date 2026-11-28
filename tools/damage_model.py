"""Paper model of damage per cast for the knife Brawler versus the two summoners, before and after
the summoner patch.  Uses the formulas read from the game code; the character builds, gear and the
enemies picked for each stage are ASSUMPTIONS listed below, so read the output as ratios, not truth.

  physical:  dmg = P*P/(P+D) * 0.6225          (average of the 100-149 roll, / 200; no crit)
  spell:     dmg = 20 * power * (rank+1) * sqrt(INT+15) * 109.5 / 27000   (109.5 = average of the 100-119 roll), then * 5000/(r*r+2500)
  knife charge: P = (ATK + INT/4) * (tier+8)/8, 2+tier hits on everything around the Brawler
  ATK = weapon + weapon*rank/10 + rank + STR   (rank 7 counts as 8)
  max SP (as shown) = 2 * INT

Usage: python tools/damage_model.py
"""
import math

KERNEL = 0.6225

# stage: (level, skill rank, knife ATK, enemy name, enemy DEF, enemy HP, dark resist, neutral resist)
STAGES = [
    ("early (lv 8, Orc)",        8, 2,  9, 15,  90, 50, 50),
    ("mid   (lv 35, Viking Lord)", 35, 5, 30, 43, 204, 50, 50),
    ("late  (lv 70, Demon)",     70, 7, 51, 60, 345, 70, 50),
    ("late  (lv 70, Golem)",     70, 7, 51, 150, 300, 60, 50),
]

OLD = {"summon": (16, 4, [3, 5, 7, 9, 11, 13, 15]), "dagger": (32, 2, [3, 5, 7, 9, 11, 13, 15])}
NEW = {"summon": (36, 12, [1, 1.5, 2, 2.5, 3, 3.5, 4]), "dagger": (44, 6, [2, 3, 4, 5, 6, 7, 8])}


def eff_rank(rank):
    return 8 if rank >= 7 else rank


def phys(p, d):
    return p * p / (p + d) * KERNEL


def spell(power, rank, intel, resist):
    base = 20 * power * (rank + 1) * math.sqrt(intel + 15) * 109.5 / 27000
    return base * 5000 / (resist * resist + 2500)


def main() -> None:
    for name, lv, rank, knife, d, hp, r_dark, r_none in STAGES:
        print(f"\n== {name}: enemy DEF {d}, HP {hp}")
        # Brawler: 2 STR per level into a 16 STR start, INT untouched
        strength, intel_b = 16 + 2 * lv, 5
        atk = knife + knife * eff_rank(rank) / 10 + eff_rank(rank) + strength
        p = (atk + intel_b / 4) * (rank + 8) / 8
        hit = phys(p, d)
        hits = 2 + rank
        print(f"  Brawler knife charge   {hit:6.0f} x {hits:2d} hits = {hit * hits:6.0f} to EACH enemy around, "
              f"{rank + 1} SP of {2 * intel_b}")
        # Dark Wizard: 3 INT per level into a 21 INT start
        intel = 21 + 3 * lv
        sp = 2 * intel
        db = spell(39, rank, intel, r_dark)
        print(f"  Dark Wizard Demon Breath {db:5.0f} per cast, {rank + 1} SP of {sp}  (unchanged)")
        for label, cfg in (("before", OLD), ("after ", NEW)):
            power, bonus, cost = cfg["dagger"]
            raw = spell(power, rank, intel, r_none)
            n = rank + bonus
            print(f"  Dagger Dance {label}     {raw:5.0f} x {n:2d} strikes = {raw * n:6.0f} if armor is ignored, "
                  f"{phys(raw, d) * n:6.0f} if armor applies; {cost[rank - 1]} SP of {sp}")
        # Archer: half a point of INT per level into an 8 INT start
        intel_a = 8 + lv // 2
        sp_a = 2 * intel_a
        for label, cfg in (("before", OLD), ("after ", NEW)):
            power, bonus, cost = cfg["summon"]
            raw = spell(power, rank, intel_a, r_none)
            n = rank + bonus
            print(f"  Archer Summon {label}    {raw:5.0f} x {n:2d} strikes = {raw * n:6.0f}; "
                  f"{cost[rank - 1]} SP of {sp_a}")


if __name__ == "__main__":
    main()
