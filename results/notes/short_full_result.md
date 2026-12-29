# Extra test result: the short list, while reading the whole screen

Run once on 2026-12-29 with Qwen3 32B on one rented A100 (80 GB). Every click is in
`short_full_answers_32b.jsonl`. All 600 walks were replayed and match. Ways 1 and 3 made
exactly the same clicks as before.

| 200 tasks | Way 1: no map | Way 3: full map, only changes | Way 6: short list, whole screen |
|---|---|---|---|
| **Finished** | 117 (58.5%) | **136 (68%)** | 121 (60.5%) |
| Super User, real people (21) | 5 | 15 | 11 |
| Microsoft help (31) | 18 | 20 | 19 |
| Windows search list (148) | 94 | 101 | 91 |
| Clicks per task | 4.5 | 3.0 | 4.0 |
| Size of the map (tokens, with its intro) | 0 | 10,240 | 533 |
| Seconds per task | 0.56 | 0.67 | 0.53 |

## Against the bar we wrote down before running it

- **About as good as the full map (at most 5 fewer per 100): no.** 7.5 fewer (likely 1 to 14).
- **At least 20% faster than no map: no.** 6% faster.

So the cheap text list does not do the job, and training the AI-only map is still worth
trying. Against no map, the short list finished 2 more per 100 (likely -4 to +8), so we
can't say it helps at all.

## Not tested

A middle-sized text map: all the buttons, but written as briefly as possible. It would
still be thousands of tokens, but smaller than the full map.
