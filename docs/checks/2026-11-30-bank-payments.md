# Bank payment checks

These controlled mGBA checks used prepared inventory and gold stacks in isolated save data. Purchases and confirmations used controller input. [Playtest 4.1 fingerprints](../../CHANGELOG.md#playtest-41-fingerprints)

| Interaction | Observed result |
| --- | --- |
| Town shops | Bought the first item from each of the four stock configurations using only the bank, a split balance, and only the bag. The bag paid first. Being 1G short prevented each purchase. |
| Traveling merchant | Bought 240G Trail Gloves using only the bank. Bought 150G ore with 60G carried and 92G deposited, leaving 2G in the bank. A full bag or insufficient funds prevented the sale and preserved both balances. |
| Rod services | Bound, swapped and recovered a book for 10G each, including bank-only and split payments. Swapping returned the upgraded book. Holding only 9G across bag and bank preserved the book, rod and balances. |
| Boss forge | Placed a Cinder Crest, Mithril and Scale from the bag, previewed the Cinder Rod, and used Down on a tray to offer 101G. Starting with 0G carried and 150G in the bank produced one rod and left 49G in the bank. An incomplete recipe did not open the offer. |
| Cancellation | Offered 111G with 6G in the bag and 173G in the bank. Canceling at the amount selector, pressing B at confirmation, and choosing No each kept the ingredients and both original balances. Confirming Yes produced the rod and left 68G in the bank. |
| Ordinary forge and persistence | Paid 300,100G from four bank stacks for a three-ore craft, saved the game and loaded the character from the title screen on a fresh boot. The bank still held 199,900G. |
| Capacity and funds | A 7G total capped the initial offer at 7G. A full bag blocked a craft unless spending an entire carried gold stack made room for the result. Lowering the available gold after the offer blocked confirmation without charging. |
| Existing controls | Moving a carried stack to the scales still forged all 33 trophy recipes and an ordinary three-Mithril recipe. |
