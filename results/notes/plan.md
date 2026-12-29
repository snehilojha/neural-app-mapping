# Plan: is an AI-only map better than a text map?

**The idea:** an AI that uses apps keeps one small file per app. Next time it
already knows the app, and reads only what changed.

**This test:** we have a map of Windows Settings as normal text. Can we turn it
into a file only the AI can read, that works as well but costs less to use?

## Steps

1. **Build the text map.** Done.
2. **Collect 200 questions and lock them.** Done. Never used for training.
3. **No map against text map**, on the small model (Qwen3 1.7B, on the laptop).
   Done: the map helps, 0.5% right against 20.5%. See `step3_result.md`.
4. **Clicking test** (new): does the map help the model find its way through the
   app, screen by screen? Rules in `clicking_test.md`.
   Done on the small model: it barely passes, but the model is too weak for that to
   mean much. See `clicking_result.md`.
   Done on Qwen3 32B: the map helped, but just missed both rules. See
   `clicking_result_32b.md`.
5. **Train the AI-only file** from the map, with separate practice questions.
   The model itself is not changed. New plan and rules in `ai_only_map_plan.md`.
   Waiting for the user to check.
6. **Compare four ways,** with the clicking test as well as the questions:
   - A: no map
   - B: text map, read again for every question
   - C: text map, read once and saved
   - D: AI-only file
7. **Do it all again on a bigger open model**, on a rented GPU. Same map, same
   questions, same rules. The model is chosen, and the price shown to the user,
   before anything is paid for.

## Rules

- **Correct** means the full path to the right page.
- **D wins** if it scores no more than 5 points below B **and** answers faster
  than both B and C.
- If D is only smaller, we say that plainly.

Added on 2026-12-29, before any model had answered anything:

- **If it only works on the small model,** we say "it works on a small model"
  and nothing more.
- **If the text map does not help the small model,** we check a bigger model
  before dropping the idea. The small one may just be bad at reading the map.
- **The map helps** (step 3) if the text map gets at least 10 points more than
  no map, for example 50% right instead of 40%.

## What we measure for each of the four ways

- **Accuracy:** how many of the 200 are right. Also apart: the 52 help
  questions and the 148 search phrases.
- **Speed:** seconds per answer.
- **Tokens:** how many the model has to read and write per question.
- **Context fill:** how much of the model's reading space the map takes up.
- **Memory:** how much graphics card memory the map takes, and its file size.
- **Price:** GPU time for 1,000 questions, times the same rental price for all.
- **Price to make it:** the one-time cost of training D or saving C, and after
  how many questions D has paid that back. A new model needs a new D file.

Tokens, context fill, memory and price were added on 2026-12-29, also before any
model had answered. They are always reported. They do not change who wins.

## How step 3 is run

Written on 2026-12-29, before the model had answered anything.

- Each question is asked twice: with no map, and with the text map. The
  instructions are the same. The only difference is the map.
- The model is told to reply with only the full path to the page, not the button.
- It answers straight away, without its "thinking" mode. It always gives its most
  likely answer, so running the test again should give the same result.
- **Right** means the same path as the locked answer. These differences are
  ignored: capital letters, "&" or "and", British or American spelling, the style
  of arrow, "Settings" at the start, and marks such as ** around the answer.
- If the path is right but goes on to a button, it counts as **wrong**, because
  the model was told to stop at the page. We report how often that happens.
- The map is read once and saved, to save time. Speed is measured in step 6, not
  here. On practice questions we check that this gives the same answers as
  reading the map every time.
- The script is first tried on 19 spare search phrases that are not in the 200.

**Change on 2026-12-29, after the first practice run, before any of the 200 were
asked:** the instructions showed the format as "Main page > Page > Page". With no
map, the model copied the words "Main page" into every answer, so every answer was
wrong. That would have been unfair to "no map". The instructions now show three
real examples instead, the same ones with and without the map. None of the three
pages is the answer to any of the 200 questions.

**Second change, same day, still before any of the 200 were asked:** the map now
comes first and the instructions come right after it, next to the question. Before,
the model had to remember the instructions across the whole map, which was unfair
to the text map. After this change the instructions stay as they are.

On practice questions, saved reading and fresh reading gave the same answer 9 times
out of 10. The one difference was with no map and comes from tiny rounding.

## Why the clicking test was added

Added on 2026-12-29, after step 3. The user pointed out that the idea was about an AI
using an app, but step 3 only asked where settings are. The model never had to find
its way. So the training was put on hold, and the clicking test comes first.
