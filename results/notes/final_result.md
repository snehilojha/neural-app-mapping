# Final test: does the AI-only map work? (2026-12-29)

**Yes, by the rules we fixed before training: all three pass.** Qwen3 32B, 200 locked tasks, a saved copy of
Windows Settings, run once. All ways ran on the same A100 80 GB, in the same run, taking turns.

| | Finished | Per 100 | Clicks | Tokens read per task | Seconds per task |
|---|---|---|---|---|---|
| No map (way 1) | 117 | 58.5 | 4.50 | 1,086 | 0.62 |
| Full text map (way 3) | 136 | 68.0 | 2.96 | 326 | 0.69 |
| Short list of page names (way 4) | 104 | 52.0 | 3.60 | 391 | 0.37 |
| **AI-only map (way 5)** | **131** | **65.5** | **2.57** | **288** | **0.29** |

## The rules

| Rule | Needed | Got | |
|---|---|---|---|
| 1. As good as the full map | at most 5 fewer per 100 | 2.5 fewer (likely 8.6 fewer to 3.6 more) | Pass |
| 2. Really faster than no map | 20% less time | 54% less time | Pass |
| | at most 5 fewer per 100 | 7.0 more (likely 0.3 fewer to 14.3 more) | |
| 3. Worth the training | 5 more per 100 than the short list | 13.5 more (likely 7.4 to 19.6 more) | Pass |

By where the tasks come from (no map / full map / short list / AI-only map):
Super User (21): 5 / 15 / 12 / 15. Microsoft (31): 18 / 20 / 20 / 20. Windows search list (148): 94 / 101 / 72 / 96.

## Size and cost

- The AI-only map is 536 notes, the full map 10,243: about 19 times fewer. It takes 58% less time per task than the full map.
- As a file it is not small: 141 MB, against 43 KB for the map as text. The notes of the full map would be about 2.7 GB.
- Making it cost $3.62: $1.41 for the practice tasks and answers, $2.21 for training. At the price of this card, and
  one task at a time, that is paid back after about 15,000 tasks against no map, or 12,000 against the full map.
- All Modal runs of the project: $5.36.

## What we can't say

- **Not proven equal to the full map.** The likely range goes down to 8.6 fewer per 100. The rule was about the
  measured number, and that passed.
- **The gain over no map in finished tasks could still be luck** (the range just touches zero). The gain in time is not.
- **The earlier clicking test missed both of its rules** (the full text map against no map). This is a new experiment and
  does not change that.
- One app, one model, a saved copy with lists of buttons and no pictures. Nothing ever changed in the app.
- Ways 1, 3 and 4 had already been run on these 200 tasks. The AI-only map had not, and the 200 were never used to train it or
  choose anything. They were used to throw out practice tasks worded like them.
- The map only fits this exact model. Another model needs its own.

## Checks

All 800 walks were replayed and match. Ways 1, 3 and 4 made exactly the same clicks as in the earlier test, in all 200 tasks.
The program, the tasks and the notes were frozen before the run (`final_frozen.txt`) and did not change.
Answers: `final_answers_32b.jsonl`.
