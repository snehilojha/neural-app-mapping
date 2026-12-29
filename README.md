# Latent App Map: a map of an app that only the AI can read

An AI agent that uses an app usually has to find its way around from scratch every time. My idea was to give it
**one small file per app that only the AI can read**, so it already knows the app when it starts.
"Latent" means the map is stored as numbers inside the model, not as text.

I tested this on a saved copy of Windows Settings with Qwen3 32B. The file is 536 trained notes. With it, the model finished
**131 of 200 tasks, against 136 with a full text map of about 10,000 tokens, and took 58% less time per task.**

![Tasks finished and seconds per task for the four ways](chart.svg)

| | Finished | Clicks per task | Tokens read per task | Seconds per task |
|---|---|---|---|---|
| No map | 117 of 200 | 4.50 | 1,086 | 0.62 |
| Short list of page names | 104 of 200 | 3.60 | 391 | 0.37 |
| Full text map | 136 of 200 | 2.96 | 326 | 0.69 |
| **AI-only map** | **131 of 200** | **2.57** | **288** | **0.29** |

Making the map cost $3.62 in rented GPU time. The whole project, with every test, cost $5.36.

## One task as an example

**"How do I save apps to different drive?"**

- **No map:** Apps → Advanced app settings → Apps → Advanced app settings → … It ran out after 10 clicks.
- **AI-only map:** System → Storage → Where new content is saved. Done in 3 clicks.

I picked this one because it shows the idea well. Over all 200 tasks, 35 were finished only with the AI-only map, and 21
only without a map.

## How it works

When a language model reads text, it keeps notes on every token: a key and a value in each layer (the KV cache). A
10,000-token map means carrying 10,000 of these notes through every click. So I trained a much smaller set to do the same job.

1. **Start** from the notes the model makes when it reads a short list of page names (536 of them).
2. **Practise.** The model wrote its own practice tasks from the full map. It then did them *with* the full map, and I saved how it
   scored each button it could click.
3. **Train the notes, not the model.** The model with only the 536 notes should score the buttons the same way (KL divergence, Adam).
   The model's own weights never change. The notes come to about 0.2% of the model's size.

In other words: prefix tuning on the KV cache, with the full-map model as the teacher. The method comes from
[Cartridges](https://arxiv.org/abs/2506.06266) (Eyuboglu et al., 2025), which used it for long documents. The main part of the code is
[`code/train_map.py`](code/train_map.py).

## How it was tested

- **200 tasks, locked before any model saw them:** 21 questions from Super User, 31 from Microsoft's help pages, and 148 made from
  the search phrases built into Windows Settings.
- **Finished** means the model stopped on the right page by itself, within 10 clicks.
- **All four ways can only pick buttons that are really there.** With no map, the model reads the whole screen. With a map, it only reads the
  page name and whether anything changed.
- **The 200 tasks were never used for training or for choosing anything.** Practice tasks worded like one of them were thrown out.
- **Three pass rules were fixed before training,** and the final test ran once:

| Rule | Needed | Result | |
|---|---|---|---|
| About as good as the full map | at most 5 fewer finished per 100 | 2.5 fewer (95% range: 8.6 fewer to 3.6 more) | Pass |
| Really faster than no map | at least 20% less time, and at most 5 fewer finished per 100 | 54% less time, and 7.0 more (0.3 fewer to 14.3 more) | Pass |
| Worth training, compared with the short list | at least 5 more finished per 100 | 13.5 more (7.4 to 19.6 more) | Pass |

## What this does not show

- **It is not proven equal to the full map.** The range goes down to 8.6 fewer per 100.
- **Finishing more tasks than no map could still be luck,** because that range just touches zero. Most of the gain comes from the 21 Super User
  questions (5 → 15). On the 148 search phrases it is only 94 → 96. The gain in speed is clear.
- **Updating the map is not tested.** Nothing ever changed in this copy of the app. Fixing only the part that changed is the next step.
- **It is one app and one model,** with button lists and no screenshots. Another model needs its own map.
- **The speed is the model's own time,** one task at a time with Hugging Face transformers. Other software could change the gaps.
- **The file is not small on disk:** 141 MB, against 43 KB for the text map. It is small for the model to *read*.
- **It still fails 69 of 200.** In 62 of those it stopped on the wrong page.
- The three other ways had been run on these 200 tasks before. The AI-only map had not.

## What went wrong on the way

- **An earlier test missed both of its rules.** With the full text map, the model finished 9 more tasks per 100 than with no map (it needed 10),
  and each task took longer. The map's size looked like the reason, and that led to the small trained one. This is a new
  experiment, and it doesn't turn that miss into a pass.
- **The first training version compared the wrong thing.** It compared every word the model knows, and almost all of that was about words
  it could never click. On the small test model, the first click matched the full map 61% of the time before training and only 33% after.
  Comparing only real buttons fixed it.
- **One of my scores looked better than it was.** In an early trial, the notes picked the same button as the full map 52% of the time. Always guessing
  the usual answer for that page, without reading the task, gets 59%. Since then, that lazy guess is always shown next to the score.

## Check it yourself

This replays all 800 walks and works out the tables again. It needs Python and nothing else:

```
python check_results.py
```

To run everything from the start you need a [Modal](https://modal.com) account. The steps are in [`code/README.md`](code/README.md).

| Folder | What is in it |
|---|---|
| [`code/`](code/) | the programs, the text map and the 200 tasks |
| [`results/`](results/) | every click of every test, and the notes written after each one |
| [`practice_data/`](practice_data/) | the practice tasks and the saved button scores the map was trained on |

## Sources and related work

- **Model:** [Qwen3 32B](https://huggingface.co/Qwen/Qwen3-32B). Qwen3 1.7B was used for trying things out.
- **Method:** [Cartridges: Lightweight and general-purpose long context representations via self-study](https://arxiv.org/abs/2506.06266).
- **Others also build maps of apps for agents,** such as [PG-Agent](https://arxiv.org/abs/2509.03536) and
  [UI-KOBE](https://arxiv.org/abs/2605.29534), which turn an app's pages into a graph. Here the map is a set of trained notes.
- **AI-only memory for agents exists too:** [Mem-W](https://arxiv.org/abs/2605.09317) makes it from an agent's past tasks. Here it is made from
  a map of the app.
- **Questions:** the Super User titles belong to their authors (CC BY-SA), and each one has its link in `code/questions.jsonl`. The help
  headings, search phrases and button names are Microsoft's. This project has no connection to Microsoft.
