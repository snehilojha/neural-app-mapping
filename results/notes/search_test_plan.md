# Plan: is the AI-only map worth it against a simple search?

Written on 2026-12-29, after a peer review and before any of this has run. The AI-only map is not trained again or changed.

**Why:** the review found three gaps. We never tried the obvious cheap rival. Part of the speed gain over the full map
may come from slow software. And we never checked how much the model manages with no help at all.

## What we compare, on the same 200 locked tasks

| | What it knows | What it reads on each screen |
|---|---|---|
| **Way 1** no map | nothing | the whole screen |
| **Way 3** full text map | all 10,207 tokens | page name, nothing changed |
| **Way 5** AI-only map | our 536 notes | page name, nothing changed |
| **Way 7** search (new) | the pages of the text map that fit the task best | see below |
| **Way 8** no help (new) | nothing | only the page name |

**Way 7:** for each task, a plain word search (BM25, usual settings) picks a few pages from the text map. The model reads those once per task,
and then clicks. No training. The search uses the list of filler words that was already in `make_practice.py`.

**Way 7 gets a fair chance.** We try it with 5 or 10 pages, with or without the short list of all page names, and then the best of those
with the whole screen as well. The one that finishes the most of the 167 held-back practice tasks goes to the test. If equal, the faster one.
The 200 are not used for this.

**Speed:** all ways use the same software setting. We time a few settings on practice tasks, and take the one that is fastest **for the full map**.
The time of the search itself counts too.

## Rules

**A. Is training worth it against search?** We look at finished tasks, way 5 against way 7, with the 95% range:

- The whole range is above 0: the AI-only map is better.
- The whole range is below 0: search is better, and the page says so at the top.
- The range includes 0: we can't tell them apart. The page then says that a simple search with no training does about as
  well in this test. Only speed is left for the map, and only if it takes at least 20% less time per task.

**B. Speed.** The new times replace the old ones on the page, whatever they are. We say "faster" only for at least 20% less time.

**C. Do the notes teach the model anything?** Way 5 has to beat way 8 with the whole range above 0. If not, the page says that the
notes may only help by letting the model skip the screen.

- The test runs once. The rules don't change after that.
- The locked answers count. We also give the scores with the wrong answer of task 32 fixed, and with each button counted once.
- The result goes on the page, good or bad.

## What this can't show

- Ways 1, 3 and 5 were already run on these 200, so only ways 7 and 8 are new. The reviewer and I have also seen how often the search alone
  puts the right page first on the 200: about 115 times (top 5: about 165).
- 200 tasks are few. The range will be about 7 per 100 on each side, so small differences stay open.
- A smarter search, for example with embeddings, could do better than this one.
- It is still one app, one model and one training run.

## Cost

Two short runs on one A100 80 GB: one to choose the search (about 8 minutes) and the test itself (about 10 minutes). Guess: $0.80 to $1.

**The user agreed to these rules and to both paid runs on 2026-12-29.**
