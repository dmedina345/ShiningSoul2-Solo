"""Auto-pilot for emulator tests: walk to the nearest live actor of the enemy pool and attack it.

Needs a running session (tools/newgame.sh, loadgame.sh or gofort.sh) with the debugger bridge up.
Positions are pixels in room space: player = u32 at 0x03003E98 / 0x03003E9C >> 8, an enemy-pool actor
(pointer 0x03005844, 0x454 bytes each, 5) = u32 at +0x14 / +0x18 >> 8.  Actor +0xC is its state (11 =
dying), +0x5C current HP, +0x39A its kind (0 ground, 1 flying, 2 undead, 3 boss, 4-7 objects).

usage: python tools/hunt.py status
       python tools/hunt.py kill [max steps]      until no live actor is left in the pool
       python tools/hunt.py goto <x> <y> [max steps]

It is greedy and blind to walls: when a step does not move the character it sidesteps and tries again.
"""
import random
import struct
import subprocess
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import gdb  # noqa: E402

EMU = os.path.join(os.path.dirname(__file__), "emu.py")
PX_PER_TICK = 1.4


def keys(script):
    subprocess.run([sys.executable, EMU, "keys", script], check=True, capture_output=True)


def player():
    b = gdb.read(0x03003E98, 8)
    x, y = struct.unpack("<ii", b)
    hp = struct.unpack("<H", gdb.read(0x03003ED0, 2))[0]
    return x >> 8, y >> 8, hp


def actors():
    pool = struct.unpack("<I", gdb.read(0x03005844, 4))[0]
    mask = struct.unpack("<I", gdb.read(0x0300584C, 4))[0]
    out = []
    if not pool:
        return out
    for k in range(5):
        base = pool + k * 0x454
        head = gdb.read(base, 0x60)
        state = struct.unpack_from("<H", head, 0xC)[0]
        x, y = struct.unpack_from("<ii", head, 0x14)
        hp = struct.unpack_from("<h", head, 0x5C)[0]
        kind = gdb.read(base + 0x39A, 1)[0]
        if (mask >> k) & 1 and hp > 0 and state != 11:
            out.append({"slot": k, "x": x >> 8, "y": y >> 8, "hp": hp, "kind": kind, "state": state})
    return out


def step_toward(tx, ty, px, py, reach_x=24, reach_y=12):
    """One move toward (tx, ty).  Returns True when already in reach."""
    dx, dy = tx - px, ty - py
    if abs(dx) <= reach_x and abs(dy) <= reach_y:
        return True
    if abs(dy) > reach_y and (abs(dy) >= abs(dx) or abs(dx) <= reach_x):
        key, dist = ("down" if dy > 0 else "up"), abs(dy) - reach_y // 2
    else:
        key, dist = ("right" if dx > 0 else "left"), abs(dx) - reach_x // 2
    ticks = max(3, min(45, int(dist / PX_PER_TICK)))
    keys(f"{key}*{ticks} w3")
    return False


def sidestep():
    key = random.choice(["up", "down", "left", "right"])
    keys(f"{key}*{random.randint(12, 30)} w3")


def kill(max_steps):
    stuck = 0
    for i in range(max_steps):
        px, py, hp = player()
        live = actors()
        if not live:
            print(f"step {i}: nothing left alive in the pool; player at {px},{py} hp {hp}")
            return True
        t = min(live, key=lambda a: abs(a["x"] - px) + abs(a["y"] - py))
        if step_toward(t["x"], t["y"], px, py):
            face = "right" if t["x"] >= px else "left"
            if abs(t["y"] - py) > abs(t["x"] - px):
                face = "down" if t["y"] > py else "up"
            keys(f"{face}*2 a*4 w8 a*4 w8")
            stuck = 0
            continue
        nx, ny, _ = player()
        if abs(nx - px) + abs(ny - py) < 2:
            stuck += 1
            sidestep()
            if stuck > 25:
                print(f"step {i}: stuck at {nx},{ny}; target slot {t['slot']} at {t['x']},{t['y']}")
                return False
        else:
            stuck = 0
    print("out of steps;", player(), actors())
    return False


def goto(tx, ty, max_steps):
    stuck = 0
    for i in range(max_steps):
        px, py, hp = player()
        if step_toward(tx, ty, px, py, 6, 6):
            print(f"at {px},{py}")
            return True
        nx, ny, _ = player()
        if abs(nx - px) + abs(ny - py) < 2:
            stuck += 1
            sidestep()
            if stuck > 20:
                print(f"stuck at {nx},{ny}")
                return False
    print("out of steps;", player())
    return False


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        print("player", player())
        for a in actors():
            print(a)
    elif cmd == "kill":
        kill(int(sys.argv[2]) if len(sys.argv) > 2 else 150)
    elif cmd == "goto":
        goto(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 60)


if __name__ == "__main__":
    main()
