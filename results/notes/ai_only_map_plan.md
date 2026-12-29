# Plan: train the AI-only map

Written on 2026-12-29. The user said yes to step 1, so the rules below
are fixed from here on.

**Why we go on:** the clicking test with Qwen3 32B missed both of its rules. The map
helped, but it made every step slower, and the likely reason is its size. An AI-only map
should be much smaller. This is a new experiment with its own rules. It does not
turn the missed test into a pass, and any write-up must say so.

**The question:** can a small AI-only map help as much as the full text map, without
slowing the model down?

## What the AI-only map is

When the model reads text, it makes notes for every small piece of it. The full map
makes 10,207 of them. We train about 500 notes of our own that do the same job, and
give them to the model instead of the map. The model itself is never changed.

This follows the Cartridges paper (arXiv 2506.06266). Three things we copy from it:

- **Start from real notes,** taken from the text map, and not from random numbers.
- **Copy the model that has the full text map.** For each practice task, the model with
  our 500 notes should answer like the model with the full map. We don't train on the
  right answers. So it learns what the map says, and gets no extra help.
- **Lots of different practice,** so it learns the map and not a few answers.

## What we compare

| | What it knows | Size in tokens |
|---|---|---|
| **Way 1** | No map | 0 |
| **Way 3** | Full text map | 10,207 |
| **Way 4** (new) | Short text map: only the page names | 501 |
| **Way 5** (new) | AI-only map | about 500 |

Way 1 reads the whole screen. Ways 3, 4 and 5 read only the page name and what changed.

Way 4 is there to keep us honest. It costs nothing to make. If it works as well, there is
no reason to train anything.

## Steps

| Step | Where | Rough cost |
|---|---|---|
| **1. Test the short text map** on the 200 tasks | Modal | $1 |
| **2. Practice run of the training** with the small model | Laptop | Free |
| **3. Write the practice tasks,** and save how the model with the full map answers | Modal | $1 to $2 |
| **4. Train the AI-only map** for Qwen3 32B | Modal | $6 to $9 |
| **5. Final test** on the 200 tasks, once | Modal | $1 |

About $9 to $13 in all. **We stop at $15,** whatever happens. The training cost is a guess
until step 2 is done. The user says yes before step 1, and again before step 3.

## Practice tasks

- Qwen3 32B writes them from our text map: a few requests for each button.
- They never come from the Windows search list, Super User or Microsoft's help pages,
  because the 200 test tasks come from there.
- Any that is worded like one of the 200 is thrown out.
- One in ten is held back and not trained on. Every choice, such as when to stop
  training, is made on those. Never on the 200.

## Rules

**Stop early:** if way 4 finishes at most 2 fewer tasks out of every 100 than way 3, the
short text map does the job. Then we stop and write that up. Training could still be
done just to learn how, but we would say that it is not needed.

**The AI-only map is a success only if all three are true:**

1. **As good as the full map:** at most 5 fewer tasks finished out of every 100 than way 3.
2. **Really faster:** at least 20% less time per task than way 1, and at most 5 fewer tasks
   finished out of every 100. This is the same rule that way 3 missed.
3. **Worth the training:** at least 5 more tasks finished out of every 100 than way 4.

If only some are true, we say which, and we don't call it a success.

- All ways are timed on the same kind of card, in the same run, taking turns.
- The final test runs once. The rules don't change after step 1 starts.
- We always give the likely range too, because 5 out of 100 can be partly luck.

## Also reported

Tokens read, how much of the model's space is filled, file size, what the training cost,
and after how many tasks that cost is paid back.

## What could go wrong

- **It may not work.** The paper did this for long documents and questions, not for clicking
  through an app.
- **Memory is tight.** The model takes 65 of the card's 80 GB. We may need a 96 GB card,
  which costs about $3.40 an hour, not $2.70.
- **The 200 tasks are not fresh.** Ways 1 and 3 were already tested on them, and we have
  looked at some of the answers. They were never used for training or for choosing
  anything.
- **It is one app and one model,** with button lists and not pictures. A new model needs a new
  AI-only map.

## After step 1 (2026-12-29)

Step 1 is done: the short list finished 16 fewer tasks per 100 than the full map, so we
don't stop early. See `short_map_result.md`.

**One more check is suggested before training: way 6, the short list while reading the
whole screen.** It was missing from this plan. The three rules for the AI-only map stay
as they are. But if way 6 finishes at most 5 fewer tasks per 100 than way 3, and takes at least
20% less time than way 1, then a cheap text list already does what we want in this app,
and we must say that next to any result of the AI-only map. Written before way 6 was run.

**Way 6 is done (2026-12-29):** it missed both parts of its bar: 7.5 fewer tasks per 100
than way 3, and only 6% less time than way 1. See `short_full_result.md`. So the plan goes
on with step 2, the practice run of the training on the laptop.

**What the rules mean in numbers** (from the runs on 2026-12-29, big model): the AI-only
map has to finish at least 126 of the 200 tasks, and take about 0.45 seconds or less per
task. The exact time limit comes from way 1 in the final run itself.

**The user agreed to start step 2 on 2026-12-29:** the free practice run of the training,
with the small model on the laptop. It is only there to get the code working. Step 3 costs
money, so the user is asked again before it.

## After step 2 (2026-12-29)

The rehearsal is done, see `rehearsal_result.md`. The code works, but the small model is too poor
a teacher to tell if the notes learn the map well. Step 4 is now guessed at $2 to $5.

**Safety stop, agreed with the user on 2026-12-29, before step 3 started:** about halfway through the
training in step 4, the big model clicks through about 200 held-back practice tasks (never the 200 test tasks),
once with the AI-only map and once with the short list (way 4). If the AI-only map does not finish more
of them than the short list, training stops and the user sees the numbers and decides. A stop
is not the end of the idea, because notes that are still improving could fail an early check.

**The user said yes to step 3 on 2026-12-29** (about $1 to $2). Changes from the rehearsal:

- Practice tasks come in three styles: a question, a short phrase, and a sentence about a need or a problem.
- A practice task is thrown out if it shares 6 out of 10 or more of its meaning words with one of the 200.
- Only the scores of buttons that can really be clicked are saved and compared.

## After step 3 (2026-12-29)

Done, cost $1.41 (all Modal runs so far: $2.76). Files are in `big/`, and also in Modal's storage under `step3`.

- Qwen3 32B wrote 2,283 practice tasks. Thrown out: 484 copies, 124 close to one of the 200, 89 close to a
  held-back one. Kept 1,419 to practise on and 167 held back, with practice for all 131 pages.
- With the full map it did the 1,419 and 100 of the held-back ones: 7,596 and 549 steps. It finished 984 of the
  1,519 tasks, even though one click in five was made random on purpose.
- Checks passed: the scores fit the buttons in every step, the highest score is always the click, and
  no task is both practised and held back.
- About 70% of its thinking is about real buttons (0.5% on the start screen for the small model).
- A lazy guess gets the same click on 41% of the held-back steps, 28% on the start screen.

The safety stop will use the 167 held-back tasks, not 200. **Step 4 needs a yes from the user.**

## After step 4 (2026-12-29)

Trained, cost $2.21 ($4.97 in all). The safety stop was passed: 107 of 167 held-back tasks against 85 for the short
list. The full map finished 111. See `step4_result.md`. The notes for the final test are fixed there by their
fingerprint. **Step 5, the final test on the 200, runs once and needs a yes from the user.**

## After step 5 (2026-12-29): done

The final test ran once. **All three rules pass:** 131 of 200, against 136 for the full map, 117 for no map and 104 for the
short list, with 54% less time than no map. See `final_result.md`, also for what we can't say. Cost of the whole project: $5.36.
