# Results

The `.jsonl` files hold the clicks of every test. `logs/` has what the programs printed, without the lines about my account. The `notes/` folder has what was
written down at each step, unchanged. Claude wrote those notes, so "the user" in them is me. The reviewer they mention was another AI agent.

| Test | Finished | Notes | Clicks |
|---|---|---|---|
| Quiz, small model: name the right page | no map 1, full map 41 | `step3_result.md` | `step3_answers.jsonl` |
| Clicking, small model | no map 1, full map 24, full map with changes only 14 | `clicking_result.md` | `clicking_answers.jsonl` |
| Clicking, Qwen3 32B. **Missed both rules** | 117, 135, 136 | `clicking_result_32b.md` | `clicking_answers_32b.jsonl` |
| Short list of page names | 104 | `short_map_result.md` | `short_map_answers_32b.jsonl` |
| Short list, reading the whole screen | 121 | `short_full_result.md` | `short_full_answers_32b.jsonl` |
| Training on the small model, to get the code working | | `rehearsal_result.md` | |
| Training the map for Qwen3 32B, with 167 held-back practice tasks | short list 85, AI-only map 107, full map 111 (of 167) | `step4_result.md` | `held_back/` |
| **Test 1. All three rules pass** | no map 117, short list 104, full map 136, **AI-only map 131** | `final_result.md` | `final_answers_32b.jsonl` |
| Choosing the best search, on the same 167 practice tasks | 97 to 114 (of 167) | `search_test_result.md` | `search_choose.json` |
| **Test 2. Can't tell the map and search apart. The map is faster** | no help 63, no map 117, full map 136, search 137, **AI-only map 131** | `search_test_result.md` | `search_answers_32b.jsonl` |

Out of 200 where it doesn't say otherwise. The rules, written before each test: `plan.md`, `clicking_test.md`, `ai_only_map_plan.md` and
`search_test_plan.md`. How the 200 tasks were collected: `question_rules.md`. The fingerprints of the files locked before tests 1 and 2:
`final_frozen.txt` and `search_frozen.txt`.

In the notes, way 1 is no map, way 2 the full map with whole screens, way 3 the full map with changes only, way 4 the short list, way 5
the AI-only map, way 6 the short list with whole screens, way 7 search, and way 8 no help.

`pictures.json` has a tiny piece of the trained map and the full-map model's scores for one practice step. `make_pictures.py` draws them.

The seconds in test 2 replace the ones in test 1, because test 2 uses a faster software setting for every way.
