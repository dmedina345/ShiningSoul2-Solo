# Shining Soul II · Solo playtest

A solo-focused patch for **Shining Soul II (USA)** on Game Boy Advance. Bind a spellbook to a rod, turn campaign boss trophies into gear, and follow your next level from the dungeon HUD. The build also revises summon attacks, loot odds and equipment sets.

**[Download the BPS patch](https://github.com/dmedina345/ShiningSoul2-Solo/releases/download/playtest-2026-11-30.3/ss2-hack.bps)** · [Patch notes](CHANGELOG.md) · [Boss rewards and merchant stock](docs/adventure-rewards.md) · [All 33 boss recipes](docs/boss-forge-and-sets.md)

## Apply the patch

1. Start with a clean, uncompressed dump of your own **Shining Soul II (USA)** cartridge. The source `.gba` is **16,777,216 bytes** and its SHA-1 is `541469b319a72ef4bc262483745526ac3eddd925`.
2. Download **ss2-hack.bps** above. On desktop or Android, open [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/). Choose your original `.gba` under **ROM file** and the downloaded `.bps` under **Patch file**. Check the SHA-1 displayed for the ROM, then choose **Apply patch**.
3. Save the resulting `.gba` under its own name and open it in your GBA emulator. A source checksum error usually means the input is a different region, a modified ROM, or still inside an archive. For each update, apply the new patch to the clean USA dump.
4. **Using an existing character?** Back up the battery save first. Give the patched game its own copy of the `.sav` with the same base name as the patched ROM (for example, `ss2-hack.gba` and `ss2-hack.sav`), or use the emulator's battery-save import. Load from the title screen. Keep the original game on its own save. Restoring an old emulator state and saving afterward can roll back the warehouse for all characters.

## Controls worth knowing

| In game | What to do |
| --- | --- |
| Skip the opening | On a new solo character, choose **No** at **Play the full opening?** to start in the throne room after the King's audience with the tutorial EXP and starting items. **Yes** plays the full sequence. |
| See EXP | The bar beside SOUL tracks the current level. **Start → Left → A** opens Status. **EXP** is the total earned and **NEXT** is the amount still needed. |
| Reset a build | Press **Select on Status** for a free stat and skill refund. |
| Bind a rod | Have **10G** between your bag and bank. Put an identified rod and an identified spellbook your class can use on any two smith trays. Leave the third empty. After placing the second item, press **Select** when you see **Select to bind  10G**. The smith confirms **Spell bound to rod**. Close the bench, equip the rod and hold and release attack to cast. Tap to swing. |
| Check a rod's spell | Look for the little open book on the rod in your bag, weapon slots, warehouse or smith tray. Highlight it in **Start → Item** and press **Select** for the spell name and level. |
| Claim boss spoils | After the trophy, choose **Yes** for the offered accessory or **No** to choose between permanent stat food and forge ore. Each solo clear gives one choice. |
| Buy from the traveling merchant | In six dungeons the tutorial guide can visit the second room. Face him and press **A** for Trail Gloves or regional ore. [Locations and prices](docs/adventure-rewards.md#find-the-traveling-merchant) |
| Spend bank gold | Town shops, the traveling merchant and smith services spend the gold in your bag first, then draw the rest from the bank automatically. |
| Swap or recover a spell | Place the bound rod and a new identified book on the trays and press **Select** to swap. The previous book returns with its upgrades. To recover the book and restore the ordinary rod charge, place just the bound rod on the bench and press **Select**. Each service costs **10G**. |
| Make trophy gear | Inspect a trophy with **Select** to see all three item names and your carried materials. **Ready** means you have both pieces. Put the trophy and both materials on the smith’s trays in any order. Highlight an ingredient and press **Select** to preview the result. **B** returns to the bench to pay and forge. |
| Pay for a forge recipe | With three valid ingredients on the trays and an empty hand, press **Down** from any tray. **Left/Right** selects a digit and **Up/Down** changes the offer. Press **A** to review the price. **Yes** pays. **No** or **B** lets you edit the offer. **B** in the editor returns to your tray. |
| Specialize a Cinder Rod | After clearing Goblin Fort in Advance, put your Cinder Rod on the left tray and a second Cinder Crest in the middle. Add Mithril on the right for quicker charging, or Scale for fire resistance. Preview with **Select**, then pay at the bench. |
| Reach a Force secret | Equip the Force Ring, face the object from the path, and hold attack. At the Cemetery tomb a small **STEP BACK** clue appears while the puzzle is active. |
| Inspect set bonuses | With a complete set active, **hold R** on its set-detail screen for additional effects. |

## Playtest coverage

The maintainer played through dungeon two and liked the early damage balance. Controlled mGBA checks covered all 33 recipes, all 11 trophy awards in Normal and Advance, and EXP rollover at levels 2 and 200. Late-game combat balance, link play and Android/Pizza Boy remain open. Test reports give the setup and distinguish controller play from injected items or damage. [Verification records](docs/checks/)

## Continue development

From the repository root, use Python 3.10 or newer and the Keystone assembler. Supply your own ROM path.

```sh
python -m pip install keystone-engine==0.9.2
python tools/build.py --list
python tools/build.py --rom "path/to/Shining Soul II (USA).gba"
```

The builder checks the base SHA-1 and writes `build/ss2-hack.gba` and `build/ss2-hack.bps`. Use `--only experience_display` for one feature or `--skip experience_display` to omit it. Give experimental builds their own output path with `--out build/experiment.gba`. Game images, saves and emulator states stay local. The repository includes the extracted tables as CSVs. Distribute the BPS through release assets.

- [Browse the original USA and Solo item tables, monster drops, forge pools and loot research](references/usa-tables/)
- [Make your own hack with the pinned decompilation, USA symbols and inspection tools](docs/modding.md)
- [Maintainer handoff and build checks](HANDOFF.md)
- [Gameplay improvement review](docs/gameplay-roadmap.md)
- [USA ROM map](docs/rom-map.md) and [emulator testing](docs/testing-in-emulator.md)
