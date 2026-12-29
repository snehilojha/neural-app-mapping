# Result: the AI-only map against a simple search (2026-12-29)

**We can't tell them apart on finished tasks. The AI-only map takes 75% less time per task. Search needs no training.**
Qwen3 32B, the 200 locked tasks, one A100 80 GB, run once. Rules: `search_test_plan.md`.

| 200 tasks | Finished | Clicks | Tokens read per task | Seconds per task |
|---|---|---|---|---|
| No map | 117 | 4.50 | 1,086 | 0.62 |
| Full text map | 136 | 2.96 | 326 | 0.61 |
| **AI-only map** | **131** | **2.57** | **288** | **0.28** |
| Search (10 pages, and the whole screen) | 137 | 4.15 | 2,236 | 1.12 |
| No help (only the page name) | 63 | 4.47 | 407 | 0.40 |

By source (no map / full map / AI-only map / search / no help): Super User (21): 5 / 15 / 15 / 12 / 11. Microsoft (31): 18 / 20 / 20 / 20 / 16.
Windows search list (148): 94 / 101 / 96 / 105 / 36.

## By the rules

- **A. Against search: can't tell them apart.** 3.0 fewer per 100 (likely 10.2 fewer to 4.2 more). 24 tasks were finished only with the map, 30 only
  with search. So a simple search with no training does about as well in this test. Speed is what is left for the map: 75% less time.
- **B. Speed, with the faster software setting.** 54% less time than the full map (it was 58%) and 55% less than no map. The setting made the full
  map about 10% faster and the others hardly at all, so slow software was only a small part of the gap.
- **C. The notes do teach the model something.** 34 more per 100 than with no help (likely 27 to 41 more).

## Also worth knowing

- Search clearly finishes more than no map: 10.0 more per 100 (likely 2.9 to 17.1). For the AI-only map that range still touches 0.
- With the wrong answer of task 32 fixed: 118 / 137 / 131 / 138 / 63. With each button counted once, the AI-only map is 2.8 fewer per 100 than search
  (likely 10.4 fewer to 4.8 more) and 4.8 fewer than the full map (likely 11.0 fewer to 1.4 more). Nothing changes by the rules.
- **How the search was picked,** on 167 held-back practice tasks (finished, seconds): 5 pages 97, 0.57. 10 pages 105, 0.78. 5 pages and the list of page names 98,
  0.59. 10 pages and the list 98, 0.81. 10 pages and the whole screen 114, 0.86. So every version was slower than the AI-only map (about 0.31 in that run,
  on the first 24 tasks).

## What we can't say

- That the two are equal. The range is wide.
- That no search can be faster or better. This is a plain word search. One with embeddings, or a proper serving engine, could change it.
- One app, one model, one training run. Nothing changed in the app. If it did, search would only need the text map edited.

## Checks

All 1,000 walks were replayed and match. No map, full map and AI-only map made exactly the same clicks as in the final test, in all 200 tasks. The
locked files did not change (`search_frozen.txt`). Cost: $1.17 for both runs, $6.53 for the whole project.
Answers: `search_answers_32b.jsonl`, `big/search_choose.json`.
