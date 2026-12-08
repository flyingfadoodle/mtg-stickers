# mtg-stickers

The ten best Unfinity sticker sheets for every card that uses stickers, for Commander.

In constructed formats you bring at least ten different sticker sheets, and three are picked at random each game. How to use it:

1. **Pick your sticker card.** You get the 10 best sheets for it, ranked, with the sticker to place from each.
2. **Bring 10 sheets.** Use the recommended 10, or choose your own.
3. **Several sticker cards?** The deck builder finds one set of 10 for all of them and shows how close each card gets to its own ideal.
4. **Draw 3.** A simulated game picks 3 at random, and the best sticker for your card is starred.

**Live site:** https://flyingfadoodle.github.io/mtg-stickers/

## Rebuild

```
cd tools
python3 run.py     # scores every sheet for every card -> results.json
python3 build.py   # writes ../index.html
```

- `tools/sheets_raw.txt`: the 48 sheets' ability and P/T stickers, from Scryfall
- `tools/model.py`: Commander scores for each ability sticker (`ABILITY_SCORES`), P/T valuation, and the optimizer
- `tools/run.py`: each card's profile (which sticker types it can place, tickets it gives, special rules) and the batch run
- `tools/template.html` and `tools/method.html`: the page

Card data comes from Scryfall. Unofficial fan project, not affiliated with Wizards of the Coast.
