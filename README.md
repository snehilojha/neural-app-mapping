# Neural App Mapping: a map of an app that only the AI can read

An AI agent that uses an app usually has to find its way around from scratch every time. My idea was to give it **one small file per app that
only the AI can read**, so it already knows the app when it starts. The file is 536 trained notes, stored as numbers and not as text.

I tested it with Qwen3 32B on a saved copy of Windows Settings, using lists of buttons and no screenshots. Two things came out:

1. **A map of the app helps.** I first made a text map: every page and what is on it. With no map, the model finished 117 of 200 tasks.
   With the full text map it finished 136, and with a simple word search over that map 137.
2. **The AI-only map is much faster.** It is the same map, trained into the small file. It finished 131, **too close to 136 and 137 to tell
   apart**. It takes **75% less time per task than search, and 54% less than the full text map.** It also reads 87% fewer tokens per task than
   search.

![Tasks finished and seconds per task for the five ways](chart.svg)

| | Finished, of 200 | Clicks per task | Tokens read per task | Context fill | Seconds per task | GPU price per 1,000 tasks |
|---|---|---|---|---|---|---|
| No help: only the name of the page it is on | 63 | 4.47 | 407 | 182 | 0.40 | $0.30 |
| No map: reads the whole screen | 117 | 4.50 | 1,086 | 370 | 0.62 | $0.46 |
| Full text map | 136 | 2.96 | 326 \* | 10,430 | 0.61 | $0.46 |
| Search: finds 10 pages of the text map, then clicks | 137 | 4.15 | 2,236 | 1,593 | 1.12 | $0.84 |
| **AI-only map** | **131** | **2.57** | **288** \* | **721** | **0.28** | **$0.21** |

\* The map itself is not counted here. It is read once and kept: about 10,240 tokens for the text map, 536 notes for the AI-only map.
**Context fill** does count it: the most tokens and notes the model had to hold at once, averaged over the tasks. **Price** is the model's own time on
an A100 at $2.69 an hour. Training the map ($3.62, once) is not in it.

## When is it worth it?

- **Use search** if the app changes often or there are few tasks. There is nothing to train, and the text is easy to edit.
- **Use a trained map** if an agent uses the same app thousands of times and speed matters. Making this one cost $3.62 of rented GPU time. At
  that price it pays for itself after about 6,000 tasks against search, or 14,000 against the full text map or no map.

The whole project, with every test, cost $6.53.

## One task as an example

A real question from Super User: **"Windows 11 pen drawing over controls instead of interacting with them"**

![The clicks of the pen task on a map of the app, with no map and with the AI-only map](one_task.svg)

- **No map:** Accessibility → Mouse → Mouse pointer → … It stopped on the wrong page after 6 clicks.
- **Search, full text map and AI-only map:** Bluetooth & devices → Pen & Windows Ink. All three got there in 2 clicks, in 0.67, 0.46 and 0.23 seconds.

I picked this one because it shows the idea well. Over all 200 tasks, 24 were finished with the AI-only map and not with search, and 30 the
other way round.

## How it works

When a language model reads text, it keeps notes on every token: a key and a value in each layer (the KV cache). A
10,000-token map means carrying 10,000 of these notes through every click. So I trained a much smaller set to do the same job.

![How the AI-only map is made and used, in three steps](how_it_works.svg)

1. **Start** from the notes the model makes when it reads a short list of page names (536 of them).
2. **Practise.** The model wrote its own practice tasks from the full map. It then did them *with* the full map, and I saved how it
   scored each button it could click.
3. **Train the notes, not the model.** The model with only the 536 notes should score the buttons the same way (KL divergence, Adam).
   The model's own weights never change. The notes come to about 0.2% of the model's size.

In other words: [prefix tuning](https://arxiv.org/abs/2101.00190) on the KV cache, with the full-map model as the teacher. The method comes from
[Cartridges](https://arxiv.org/abs/2506.06266) (Eyuboglu et al., 2025), which used it for long documents. The main part of the code is
[`code/train_map.py`](code/train_map.py).

## How it was tested

- **200 tasks, locked before any of the tested models saw them:** 21 questions from Super User, 31 from Microsoft's help pages, and 148 made from
  the search phrases built into Windows Settings.
- **Finished** means the model stopped on the right page by itself, within 10 clicks.
- **All ways can only pick buttons that are really there.** With a map, the model reads only the page name and whether anything
  changed. With search it also reads the whole screen, because that version did best.
- **The 200 were never used to train the map or to pick its best version.** Practice tasks that share most of their words with one of them were
  thrown out. Some that mean nearly the same got through.

**Test 1: is it as good as the full text, and worth training?** The rules were fixed before training. All three passed:

| Rule | Needed | Result (95% range) |
|---|---|---|
| About as good as the full text map | at most 5 fewer finished per 100 | 2.5 fewer (8.6 fewer to 3.6 more) |
| Really faster than no map | at least 20% less time, and at most 5 fewer finished per 100 | 54% less time, and 7.0 more (0.3 fewer to 14.3 more) |
| Better than just a short list of page names | at least 5 more finished per 100 | 13.5 more (7.4 to 19.6 more) |

I already knew the scores of no map and the full text map on these 200 tasks when I set the rules. So for finished tasks, the first rule was the one
that counted, and it meant "at least 126 of 200".

**Test 2: is it worth it against a simple search?** I added this later, with its own rules fixed before it ran. To give search a fair chance, I tried five
versions on other tasks and used the best one.

| Question | Result (95% range) |
|---|---|
| Does it finish more than search? | Can't tell: 3.0 fewer per 100 (10.2 fewer to 4.2 more) |
| Is it at least 20% faster? | Yes: 75% less time than search, 54% less than the full text map, 55% less than no map |
| Do the notes teach the model anything? | Yes: 34 more per 100 than no help (27 to 41 more) |

I also tried these, in earlier runs: the short list of page names (104 finished, 0.37 s), the same list with the whole screen (121, 0.53 s), and the full
text map with the whole screen (135, 0.86 s).

## What this does not show

- **It is not proven equal to search or the full text map.** 200 tasks are too few for that. On 67 practice tasks that were never used to pick the
  notes, it finished 41 and the full text map 46.
- **For the AI-only map, finishing more tasks than no map could still be luck.** That range just touches zero. The gain in speed is clear. The full
  text map (9.5 more per 100, 2.2 to 16.8) and search (10.0 more, 2.9 to 17.1) stay above zero.
- **Updating the map is not tested.** Nothing ever changed in this copy of the app. Fixing only the part that changed is the next step.
- **It is one app, one model and one training run.** Another model needs its own map, and Qwen probably knew a lot about Windows Settings already.
- **The tasks have weak spots.** The locked answer of task 32 is wrong. With that fixed, it is 118 for no map, 137 for the full text map, 138 for
  search and 131 for the AI-only map. Eight help headings about Magnifier lost the word "Magnifier", and only search finished one of them. The 148 search phrases
  only cover buttons that are in the map, which can favour any map over no map.
- **No map often goes in circles.** It ran out of clicks 39 times. On the 96 tasks that both finished, the AI-only map took 33% less time, not 55%.
- **The speed is the model's own time,** one task at a time with Hugging Face transformers. A proper serving engine or a smarter search could change
  the gaps.
- **The file is not small on disk:** 141 MB, against 43 KB for the text map. It is small for the model to *read*.
- **It still fails 69 of 200.** In 62 of those it stopped on the wrong page.

## What went wrong on the way

- **An earlier test missed both of its rules.** With the full text map, the model finished 9 more tasks per 100 than with no map (it needed 10),
  and each task took longer. The map's size looked like the reason, and that led to the small trained one. This is a new
  experiment, and it doesn't turn that miss into a pass.
- **The first training version compared the wrong thing.** It compared every word the model knows, and almost all of that was about words
  it could never click. On the small test model, the first click matched the full map 61% of the time before training and only 33% after.
  Comparing only real buttons fixed it.
- **One of my scores looked better than it was.** That first version picked the same button as the full map 64% of the time. But always guessing the
  usual answer for the page, without reading the task, gets 59%. Since then, that lazy guess is always shown next to the score.
- **I left out the obvious rival.** At first I only compared the map with other maps. A later review pointed out that a simple search might do as well. It
  does, so test 2 is here and at the top of this page.

## Check it yourself

This replays every click of tests 1 and 2 and works out their numbers again. It needs Python and nothing else:

```
python check_results.py
```

To run everything from the start you need a [Modal](https://modal.com) account. The steps are in [`code/README.md`](code/README.md).

| Folder | What is in it |
|---|---|
| [`code/`](code/) | the programs, the text map and the 200 tasks |
| [`results/`](results/) | the clicks of every test, the logs, and the notes written after each one |
| [`practice_data/`](practice_data/) | the practice tasks and the saved button scores the map was trained on |

## Sources and related work

- **Model:** [Qwen3 32B](https://huggingface.co/Qwen/Qwen3-32B). Qwen3 1.7B was used for trying things out.
- **Trained or squeezed notes instead of text:** [Cartridges](https://arxiv.org/abs/2506.06266) and
  [Cartridges at Scale](https://arxiv.org/abs/2606.04557), which adds retrieval. [Gist tokens](https://arxiv.org/abs/2304.08467) squeeze prompts, and
  [Anchor](https://arxiv.org/abs/2612.02283) squeezes skill documents for agents.
- **Maps of apps for agents:** [AutoDroid](https://arxiv.org/abs/2308.15272), [PG-Agent](https://arxiv.org/abs/2509.03536) and
  [UI-KOBE](https://arxiv.org/abs/2605.29534) build graphs of an app's pages. Here the map is a set of trained notes.
- **AI-only memory for agents:** [Mem-W](https://arxiv.org/abs/2605.09317) makes it from an agent's past tasks. Here it is made from a map of the app.
- **Questions:** the Super User titles belong to their authors (CC BY-SA), and each one has its link in `code/questions.jsonl`. The help
  headings, search phrases and button names are Microsoft's. This project has no connection to Microsoft.
