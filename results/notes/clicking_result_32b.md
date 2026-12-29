# Clicking test result with the bigger model

Run once on 2026-12-29. Model: Qwen3 32B, on one rented A100 (80 GB) at Modal. Every
click is in `clicking_answers_32b.jsonl`. All 600 walks were replayed and match.

| 200 tasks | Way 1: no map | Way 2: map, reads everything | Way 3: map, reads only changes |
|---|---|---|---|
| **Finished** | 117 (58.5%) | 135 (67.5%) | 136 (68%) |
| Right first click | 114 | 159 | 161 |
| Clicks per task | 4.5 | 3.0 | 3.0 |
| Tokens read per task (map not counted) | 1,086 | 730 | 326 |
| Most of its space filled (tokens) | 741 | 10,981 | 10,472 |
| Seconds per task | 0.57 | 0.86 | 0.67 |

Reading the map once: 2.5 seconds, 10,240 tokens.

| Finished, by source | Way 1 | Way 2 | Way 3 |
|---|---|---|---|
| Super User, real people (21) | 5 | 13 | 15 |
| Microsoft help (31) | 18 | 18 | 20 |
| Windows search list (148) | 94 | 104 | 101 |

## By our rules: neither one passes

- **The map helps it find its way: no, just missed.** 9 more tasks finished out of every
  100, and the rule needed 10. The other way to pass was 20% fewer clicks on tasks that
  both finished, and it was 16%.
- **Reading only changes works: no.** It finished more tasks than way 1, but took 19%
  more time. The rule needed 20% less.

## What it still shows

- The map very likely helps some. The likely range is 3 to 15 more tasks per 100.
- Way 3 did as well as way 2 while reading less than half as much per task.
- This time the wins are spread over most of the menu, not only Accessibility.
- Way 3 needed fewer steps than way 1 (4.0 against 5.5, counting Done), but each step took
  longer: 0.17 against 0.10 seconds. The likely reason is the 10,240 tokens of map that
  the model carries along in every step.

## Limits

- The Super User group is small (21 tasks), so its big gap is only a hint.
- The seconds are only the model's own time. A real app also needs time to open pages.
- One app, one model, button lists and not pictures, and nothing changed in the copy.
