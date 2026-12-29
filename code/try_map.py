"""Program 4 of 4. Load the trained AI-only map and let the model click with it (way 5).

    python try_map.py <model folder> <output folder> <how many tasks> <map file> [more map files]

Practice tasks only. The 200 test tasks are never used here.
"""
import json, sys, time
from collections import Counter
from pathlib import Path

import torch
from safetensors.torch import load_file
from transformers import DynamicCache

import clicking_test as t
from settings_copy import shortest
from step3_test import check_lock, practice_questions, rows
from train_map import FULL_MAP, INSTRUCTIONS, SHORT_MAP, load_model, split_prompt

WAYS = {1: "no map", 3: "full map", 4: "short list"}


class NotesClicker(t.Clicker):
    """Like the normal clicker, but the notes come from our file. No map text is read at all."""

    def __init__(self, model, tok, file):
        self.model, self.tok = model, tok
        start = time.perf_counter()
        notes = load_file(file, device="cuda")
        self.size = notes["keys"].shape[3]
        self.cache = DynamicCache([(k, v) for k, v in zip(notes["keys"], notes["values"])])
        a, b = self.ids("one"), self.ids("two")
        self.read = next(i for i in range(len(a)) if a[i] != b[i])
        self.next_word(a[self.size:self.read])              # read the instructions once, after our notes
        self.seconds = time.perf_counter() - start
        self.end = tok.convert_tokens_to_ids("<|im_end|>")

    def ids(self, text):
        # the zeros only hold the places of our notes, they are never read
        return [0] * self.size + split_prompt(self.tok, SHORT_MAP, text)[1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    check_lock()
    folder, how_many = Path(sys.argv[2]), int(sys.argv[3])
    held = [json.loads(l) for l in open(folder / "tasks.jsonl", encoding="utf-8")]
    used = {json.loads(l)["task"] for l in open(folder / "steps.jsonl", encoding="utf-8")}
    held = [x | {"from": "held back"} for x in held if x["held_back"] and x["id"] not in used]     # never used for anything yet
    tasks = (practice_questions() + rows("practice_tasks.jsonl") + held)[:how_many]

    tok, model = load_model(sys.argv[1])
    clickers = {1: t.Clicker(model, tok, INSTRUCTIONS), 3: t.Clicker(model, tok, FULL_MAP + INSTRUCTIONS),
                4: t.Clicker(model, tok, SHORT_MAP + INSTRUCTIONS)}
    for file in sys.argv[4:]:
        name = f"5 {Path(file).parent.name}/{Path(file).stem.removeprefix('ai_map_')}"
        assert name not in clickers, "two map files with the same name"
        clickers[name], WAYS[name] = NotesClicker(model, tok, file), "AI-only map"
    order = list(clickers)
    for way in order:                                       # one warm-up task each, not counted
        t.do_task(clickers[way], "How do I turn on Game Mode?", "Gaming > Game Mode", way != 1)
    done = []
    for n, q in enumerate(tasks):
        row = {"question": q["question"], "answer": q["answer"], "shortest": len(shortest(q["answer"]))}
        for i in range(len(order)):                                  # take turns going first
            way = order[(n + i) % len(order)]
            row[way] = t.do_task(clickers[way], q["question"], q["answer"], way != 1)
        done.append(row)

    lazy = Counter(r[3]["picks"][0] for r in done).most_common(1)[0]
    print(f"lazy guess for the first click: {lazy[0]}, {100 * lazy[1] / len(done):.0f}%")
    print(f"{len(done)} practice tasks | most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")
    for way in order:
        w = [r[way] for r in done]
        picks = sum(len(x["picks"]) for x in w)
        alike = 100 * sum(r[way]["picks"][0] == r[3]["picks"][0] for r in done) / len(done)
        print(f"way {way} ({WAYS[way]:11}): map {clickers[way].read - clickers[1].read:5} notes, ready in {clickers[way].seconds:5.2f} s | "
              f"finished {sum(x['finished'] for x in w):2} | first click like the full map {alike:3.0f}% | "
              f"clicks {sum(x['clicks'] for x in w) / len(w):.1f} | seconds per step {sum(x['seconds'] for x in w) / picks:.3f}")


if __name__ == "__main__":
    main()
