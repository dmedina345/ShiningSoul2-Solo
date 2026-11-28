#!/bin/sh
# Start a fresh emulator session on a ROM with a COPY of a save file and continue file 1.
# usage: sh tools/loadgame.sh <rom> <save file to copy>
# The copy goes next to the ROM (mGBA reads <rom name>.sav), so the fixture itself is never changed.
# Leaves mGBA running with the debugger bridge (tools/gdb.py) connected and the character in play.
ROM="$1"
SAV="$2"
cd "$(dirname "$0")/.." || exit 1
python tools/gdb.py quit >/dev/null 2>&1
taskkill //IM mGBA.exe >/dev/null 2>&1
python tools/emu.py keys "w60" >/dev/null 2>&1
cp "$SAV" "${ROM%.gba}.sav" || exit 1
"/c/Program Files/mGBA/mGBA.exe" -3 -g -C mute=1 -C pauseOnFocusLost=0 -C pauseOnMinimize=0 "$ROM" >/dev/null 2>&1 &
n=0
until python tools/emu.py keys "w30" >/dev/null 2>&1; do
  n=$((n + 1)); [ "$n" -gt 40 ] && { echo "no emulator window"; exit 1; }
done
python tools/emu.py keys "w120" >/dev/null
python tools/gdb.py serve >/dev/null 2>&1 &
python tools/emu.py keys "w900 start*10 w150 start*10 w150 a*10 w150 a*10 w120 a*10 w300" >/dev/null
python tools/gdb.py char
