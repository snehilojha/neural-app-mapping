# Step 1 result: is a short list of page names enough?

Run once on 2026-12-29 with Qwen3 32B on one rented A100 (80 GB). Every click is in
`short_map_answers_32b.jsonl`. All 600 walks were replayed and match. Ways 1 and 3 made
exactly the same clicks as in the run before.

| 200 tasks | Way 1: no map | Way 3: full map | Way 4: short list |
|---|---|---|---|
| **Finished** | 117 (58.5%) | **136 (68%)** | 104 (52%) |
| Super User, real people (21) | 5 | 15 | 12 |
| Microsoft help (31) | 18 | 20 | 20 |
| Windows search list (148) | 94 | 101 | 72 |
| Clicks per task | 4.5 | 3.0 | 3.6 |
| Size of the map (tokens, with its intro) | 0 | 10,240 | 533 |
| Seconds per task | 0.57 | 0.67 | **0.37** |
| Seconds per step | 0.10 | 0.17 | **0.08** |

## By the rules

**We do not stop early.** The short list finished 16 fewer tasks out of every 100 than the
full map (likely 10 to 22 fewer). The rule for stopping was at most 2 fewer.

## What it shows

- **The details in the full map matter.** Page names alone don't say which page has which
  button, and way 4 doesn't show the buttons on the screen either.
- **Size is what slows the full map down.** With a map of about 500 tokens, a step takes less than
  half the time. So an AI-only map of that size could be fast enough. It still has to
  finish as many tasks as the full map.

## A gap in the plan

We did not test the short list together with reading the whole screen. The list would
show where things are, and the screen would show the buttons. In our copy the screens
are short, so that could be both good and fast, with no training. It should be tested
before paying for training. It does not change the rules for the AI-only map.
