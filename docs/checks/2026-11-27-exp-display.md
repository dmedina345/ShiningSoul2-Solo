# EXP display

The EXP meter beside SOUL follows progress through the character’s current level. Open Status
with Start → Left → A to read total EXP and the exact amount still needed under NEXT.
At level 200 the meter stays full and Status shows MAX. The patch reads the existing
character record and the USA game's level thresholds at `0x084DC7F8`.

## mGBA checks

Used a copy of the town and Goblin Fort fixtures. RAM edits selected the starting EXP for
boundary checks. The game’s own EXP award routine ran both level transitions.

| Character state | Observed result |
| --- | --- |
| Level 1, 0 then 8 EXP | 0 then 26 of 30 pixels filled. The signboard routine returned 9 then 1 remaining. |
| Award 1 EXP at 8 | Level 2 at 9 total. After the level-up animation the meter reset to empty, with 271 EXP to go. |
| Award another 135 EXP | 14 of 30 pixels. Status showed EXP 144 and NEXT 136. |
| Level 199 | Status displayed 328808 at the start of the level and 1 at 23413399 total. With 1 to go, 29 of 30 pixels were filled. |
| Award the final 1 EXP | Level 200 with a full meter. Status displayed MAX and cleared the numeric remainder. |

Checked the meter in town, in the field and alongside Gobovich’s boss HP bar. Opened
Status with the normal ring-menu controls and checked the rendered labels and digits.
Android/Pizza Boy was not tested.
