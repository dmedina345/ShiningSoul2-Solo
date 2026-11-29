# Rod binding at the blacksmith

These checks ran in mGBA against the USA Solo build. The bench test used a prepared town state, Dark Wizard, bag and gold balance. It opened the smith through the game's NPC event, including its fade and camera setup. All tray placement, cursor movement, confirmations and bench exit in the binding test used controller input.

## Reproducing the reported failure

On playtest 2, placing the rod on the left and the book in the middle left the cursor on the book. Pressing Select opened item details. The rod stayed unbound with 120G still in the bag. Closing item details, moving the cursor back to the rod and pressing Select then succeeded and left 20G.

## Playtest 3 results

| Action | Observed result |
| --- | --- |
| Place a rod, then Dagger Dance, and press Select on the book | The bench offered **Select to bind  10G**, then showed **Spell bound to rod**. The rod acquired the book and the bag went from 30G to 20G. |
| Place a second compatible book and swap | Gold went from 20G to 10G. The original Dagger Dance book returned to the tray with the same four upgrade and affix bytes. |
| Put the returned book away and press Select with the bound rod alone | Gold went from 10G to 0G. The second book returned to an empty tray and the rod’s binding tag cleared. |
| Try again with 0G or a book the Dark Wizard cannot use | The bench displayed the reason. Both items and the gold balance survived the attempt. |
| Place the book first, put the rod on the right and pay with exactly 10G | Binding succeeded in this order. Closing the bench returned the bound rod to the bag. |
| Charge the returned rod in Goblin Fort | In a separate field fixture, the rod and the original upgraded Dagger Dance book each reached charge tier 2, spent 30 SP and activated the dagger effect. The field test equipped the same 16-byte rod record returned by the bench. |

The forge regression checks used prepared ingredients and cursor positions. All 33 boss recipes paid out the expected item, and both Advance Cinder Rod upgrades preserved the rod and book attributes. Three Mithril with a combined grade of 300 also produced a native tier-1 forge result through the payment screen.

The build and emulator checks cover the controller flow in mGBA. Android touch controls and physical hardware have not been tested for this release.
