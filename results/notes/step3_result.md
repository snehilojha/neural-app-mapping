# Step 3 result: does the text map help?

Run once on 2026-12-29. Model: Qwen3 1.7B, on the laptop. Every answer is in
`step3_answers.jsonl`.

| Questions | No map | Text map | Gain |
|---|---|---|---|
| All 200 | 1 right (0.5%) | 41 right (20.5%) | **+20 points** |
| Windows search list (148) | 0 | 36 (24%) | +24 points |
| Microsoft help (31) | 1 (3%) | 5 (16%) | +13 points |
| Super User, real people (21) | 0 | 0 | 0 points |

**By our rule (at least 10 points on all 200), the map helps.** The likely range is
14 to 26 points.

## What to be careful about

- **The model is still wrong 4 times out of 5, even with the map.** So it reads the
  map badly. An AI-only map that only matches 20% would not prove much.
- **None of the 21 questions from real people were right,** with or without the map.
- The 52 help questions together gained 8 points (1 right against 5). That is below
  10, and too few questions to be sure either way.
- Most of the gain comes from the Windows search list, which only covers buttons in
  our map. We knew before the test that this could favour the map.
- Our scoring is strict. If "right page, then a button" also counted, it would be
  14 right (7%) with no map and 74 right (37%) with the map.

The map is 10,207 tokens. That is 25% of all the text this model can hold at once.
