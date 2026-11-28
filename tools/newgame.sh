#!/bin/sh
# Start a fresh emulator session on a ROM and create a new character, ready to test.
# usage: sh tools/newgame.sh <rom> "<keys that move the class cursor from the Warrior>"
#   class cursor moves seen so far:  ""  = Warrior,  "left*8" = Dark Wizard,  "right*8 w70 right*8" = Brawler
# Leaves mGBA running with the debugger bridge (tools/gdb.py) connected, the intro skipped and the
# opening dialogue fast-forwarded.  Uses emu.py waits instead of sleep.
ROM="$1"
NAV="$2"
cd "$(dirname "$0")/.." || exit 1
python tools/gdb.py quit >/dev/null 2>&1
taskkill //IM mGBA.exe >/dev/null 2>&1
"/c/Program Files/mGBA/mGBA.exe" -3 -g -C mute=1 -C pauseOnFocusLost=0 -C pauseOnMinimize=0 "$ROM" >/dev/null 2>&1 &
# wait for the window, then attach the bridge (the emulator waits for a debugger before running)
n=0
until python tools/emu.py keys "w30" >/dev/null 2>&1; do
  n=$((n + 1)); [ "$n" -gt 40 ] && { echo "no emulator window"; exit 1; }
done
python tools/emu.py keys "w120" >/dev/null
python tools/gdb.py serve >/dev/null 2>&1 &
python tools/emu.py keys "w900 start w150 start w150 a w150 a w120 a w150 a w120 a w120 $NAV w90" >/dev/null
python tools/emu.py keys "a w120 a w120 start w120 a w120 a w300 start w250 start w250" >/dev/null
FF="ffon"
i=0
while [ "$i" -lt 30 ]; do FF="$FF a w20"; i=$((i + 1)); done
python tools/emu.py keys "$FF ffoff w40 b w40 b w40" >/dev/null
python tools/gdb.py char | head -2
