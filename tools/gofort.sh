#!/bin/sh
# Walk from the town save's bedroom to the entrance of Goblin Fort (the first dungeon) and stop there
# with control.  A replay of the key presses that worked on 2026-11-24, wasted steps included, because
# the walk depends on bumping into the same walls.  About two minutes.
# usage: sh tools/gofort.sh <rom>          (loads a copy of build/saves/town-warrior.sav first)
ROM="$1"
cd "$(dirname "$0")/.." || exit 1
sh tools/loadgame.sh "$ROM" build/saves/town-warrior.sav >/dev/null || exit 1
k() { python tools/emu.py keys "$1" >/dev/null; }
# bedroom -> landing -> tavern -> stairs down -> outside
k "up*40 w10"
k "down*60 w10"
k "right*120 w10"
k "left*18 w5 up*80 w60"
k "down*120 w60"
k "up*20 w5 left*12 up*80 w60 right*120 w20"
k "right*150 w20"
k "down*30 w5 right*200 w20"
k "down*30 w5 left*110 w5 down*100 w60"
k "up*30 w5 left*90 w5 down*50 w5 left*80 w5 down*80 w60"
k "right*32 w5 down*100 w80"
# garden terrace -> dirt path through the south wall -> world map
k "left*20 w5 down*200 w30"
k "up*10 left*75 w5 down*220 w30"
k "up*8 right*47 w5 down*240 w30"
# world map: move the hand onto the fort (the brick walls south-east of the castle) and press A
k "w60 right*5 w40"
k "right*5 w40"
k "right*30 w10 up*14 w40"
k "left*9 w10 down*9 w40"
k "a*10 w120"
k "w200"
# the two goblins' scene: 24 boxes
i=0
while [ "$i" -lt 24 ]; do k "a*10 w70"; i=$((i + 1)); done
python tools/emu.py shot build/run/gofort.png
python tools/gdb.py u32 0x03003598
