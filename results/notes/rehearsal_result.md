# Step 2: training rehearsal on the laptop (2026-12-29)

Small model (Qwen3 1.7B), free. The 200 test tasks were only used to throw out practice
tasks that are worded like them.

**In short: the training code works. It is not shown yet that the notes learn the map well.**
The small model is a poor teacher: even with the full map it finishes only 6 of 90 tasks.

## The four programs

1. `make_practice.py`: the model writes practice tasks from our map (1,809 to practise on, 208 held back)
2. `save_answers.py`: the model with the full map does them, and we save what it thinks
3. `train_map.py`: trains 536 notes to choose like the model with the full map
4. `try_map.py`: loads the saved notes and clicks with them

## What works

- Reading many steps at once gives the same clicks as one by one (96 of 96 with the full map).
  With trained notes, 6 of 200 first choices flipped, all of them near ties.
- Saving and loading the file works (61 MB). Ready in about 0.3 seconds.
- Seconds per step: 0.09 no map, 0.14 full map, 0.10 AI-only map.
- Training speed: about 18 practice steps a second, 6.6 GB.

## Mistakes found

- **Compared the wrong thing.** The first version compared every word the model knows. On the
  start screen 99.5% of that was about words that can't be clicked, and the first click got worse
  than with no training (33% against 61%). Now only real buttons are compared.
- **"Same click" looked better than it was.** The small model often says "Back", so a lazy guess
  that never reads the task gets 59%. The lazy guess is now always shown.
- Batches too big for the card, and nudges too big (0.02 jumped around, 0.005 was steady).

## Scores: same click as the full map

On the 317 held-back steps, which were also used to pick the best notes:

| | Same click | Hard steps | Start screen |
|---|---|---|---|
| Lazy guess | 59% | 0% | 43% |
| Before training (first part of the map) | 41% | 62% | 69% |
| Start from the short list, 300 tasks, 4 minutes | 79% | 63% | 75% |
| Start from the first part of the map, 300 tasks, 4 minutes | 80% | 69% | 78% |
| The same, 6 minutes | 82% | 71% | 84% |
| 900 tasks, 6 minutes | 84% | 72% | 84% |

"Hard steps" are those where the lazy guess is wrong. Which steps are hard changes a little
with 900 tasks. The difference (0 is a perfect match) was 0.38 with 300 tasks and 0.35 with 900.

First click only, on 90 tasks not used for anything before:

| | All 90 | 39 spare tasks | 51 held-back tasks |
|---|---|---|---|
| Lazy guess (Accessibility) | 53% | 23 | 25 |
| Short list, no training | 59% | 23 | 30 |
| AI-only map, 300 tasks | 68% | 23 | 38 |
| AI-only map, 900 tasks | 62% | 22 | 34 |

Finished tasks: no map 3, full map 6, short list 1, AI-only map 4 and 5. Too few to mean anything.

- **On the 39 spare tasks, the notes are no better than the lazy guess.** Those are worded
  differently: 98% of our practice tasks start with "I need" or "I want". Rewording held-back tasks
  as "How do I" made no difference in the first version, so the reason is not known.
- **It is not clear that 900 tasks is better than 300.** It was a little better on the held-back
  steps and a little worse on the 90 tasks. Both gaps are small enough to be luck.

## What to change for the big model

- Practice tasks in mixed styles: questions, short phrases, and "I want to".
- Use all the practice tasks, so that every page is covered.
- Look at finished tasks on held-back practice tasks early, and stop if the notes don't beat the short list.
- Time the training for a few minutes first. Guess for step 4: $2 to $5, not measured on a big card.
