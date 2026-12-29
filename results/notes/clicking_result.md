# Clicking test result

Run once on 2026-12-29. Model: Qwen3 1.7B, on the laptop. Every click is in
`clicking_answers.jsonl`. All 600 walks were replayed and match.

| 200 tasks | Way 1: no map | Way 2: map, reads everything | Way 3: map, reads only changes |
|---|---|---|---|
| **Finished** | 1 (0.5%) | 24 (12%) | 14 (7%) |
| Right first click | 61 | 68 | 67 |
| Clicks per task | 1.0 | 2.3 | 6.3 |
| Tokens read per task | 309 | 573 | 674 |
| Most of its space filled (tokens) | 485 | 10,761 | 10,492 |
| Seconds per task | 0.18 | 0.53 | 1.05 |

Reading the map once: 0.7 seconds, 10,240 tokens with its short introduction.

## By our rules

- **The map helps it find its way: passes, barely.** 11.5 more tasks finished out of
  every 100. The rule needed 10. The likely range is 7 to 16.
- **Reading only changes works: fails.** It finished enough tasks, but took almost
  6 times as long as way 1, not 20% less.

## Why the pass does not mean much

- **Way 1 gave up at once.** In 199 of 200 tasks it clicked one main menu page and said
  Done there. We saw this in practice, and it comes partly from the wording.
- **The map hardly improved the direction.** The first click was right 68 times with the
  map and 61 times without it.
- **With the map it mostly just clicked "Accessibility",** the first page in the map: 135
  of 200 first clicks. 16 of its 24 finished tasks are Accessibility tasks. On the 158
  other tasks, the first click was right 26 times with the map and 43 times without it.
- Way 1 was fast only because it gave up. So the time comparison is not fair either.
- None of the 21 tasks from real people were finished in any way.

So this test shows that the model is too weak to use an app. It does not show that the
idea is good, and it does not show that it is bad.
