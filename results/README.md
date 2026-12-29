# Results

The `.jsonl` files hold every click of every test. The `notes/` folder has what was written down at each step, unchanged. Claude wrote those
notes, so "the user" in them is me.

| Test | Finished | Notes | Clicks |
|---|---|---|---|
| Quiz, small model: name the right page | no map 1, full map 41 | `step3_result.md` | `step3_answers.jsonl` |
| Clicking, small model | no map 1, full map 24, full map with changes only 14 | `clicking_result.md` | `clicking_answers.jsonl` |
| Clicking, Qwen3 32B. **Missed both rules** | 117, 135, 136 | `clicking_result_32b.md` | `clicking_answers_32b.jsonl` |
| Short list of page names | 104 | `short_map_result.md` | `short_map_answers_32b.jsonl` |
| Short list, reading the whole screen | 121 | `short_full_result.md` | `short_full_answers_32b.jsonl` |
| Training on the small model, to get the code working | | `rehearsal_result.md` | |
| Training the map for Qwen3 32B | | `step4_result.md` | |
| **Final test. All three rules pass** | no map 117, short list 104, full map 136, **AI-only map 131** | `final_result.md` | `final_answers_32b.jsonl` |

All out of 200. The rules, written before each test: `plan.md`, `clicking_test.md` and `ai_only_map_plan.md`. How the 200 tasks were
collected: `question_rules.md`.

In the notes, way 1 is no map, way 2 the full map with whole screens, way 3 the full map with changes only, way 4 the short list, way 5
the AI-only map, and way 6 the short list with whole screens.
