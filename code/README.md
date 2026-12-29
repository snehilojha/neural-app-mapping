# The code

These are the programs exactly as they ran, so their fingerprints still match the ones written down before the tests.

| File | What it does |
|---|---|
| `train_map.py` | **the main part:** trains the notes. Start here |
| `train_big.py` | the real training run on Qwen3 32B: a race between two starting points, a safety stop halfway, then the rest |
| `make_practice.py`, `save_answers.py` | write the practice tasks, and save how the model with the full map scores each button |
| `final_test.py` | test 1, with the three rules built in |
| `search_test.py` | test 2: the word search, the way with no help, and the rules |
| `settings_copy.py` | the saved copy of Windows Settings that can be clicked through |
| `clicking_test.py` | one task: read the screen, pick a button, repeat |
| `try_map.py` | loads a trained map and clicks with it |
| `modal_run.py` | runs all of this on rented GPUs |
| `short_map_test.py`, `short_full_test.py`, `step3_test.py`, `choose_wording.py`, `other_model.py` | the earlier tests |
| `read_settings.ps1`, `build_map.py` | read the pages of Windows Settings and make the text map |
| `collect_questions.py`, `collect_search_phrases.py`, `export_search_list.ps1`, `review_questions.py` | collected the 200 tasks |

## Run it from the start

This rents GPUs and costs money. It cost me about $5: $3.62 to make the map, $0.39 for test 1 and $1.17 for test 2.

```
pip install -r ../requirements.txt
modal setup
modal run modal_run.py::fetch_big
modal run --detach modal_run.py::practice_write
python make_practice.py sort big/written.jsonl big
modal run --detach modal_run.py::practice_answers
modal run --detach modal_run.py::train
modal run modal_run.py::final_practice
modal run --detach modal_run.py::final
modal run --detach modal_run.py::search_choose
modal run --detach modal_run.py::search_final --kind "10 pages + screen" --setting "no copying"
```

- **The practice files are made again.** The programs write them to `code/big/`. The ones my map was trained on are in `../practice_data/`.
- **Your own map has another fingerprint.** Both tests only accept the exact notes that were fixed before the test. To test yours, put its
  sha256 in `NOTES` in `final_test.py`.
- **The trained map is not in here,** because it is 141 MB.
- **The rough page data (`raw_pages.jsonl`) is not in here either,** because it comes from a personal computer. Without it, `build_map.py`
  and the programs that collected the tasks can be read but not run. What they made is here: `settings_map.txt` and `questions.jsonl`.
- In `crossed_out.jsonl`, the text copied from the help pages was taken out.
