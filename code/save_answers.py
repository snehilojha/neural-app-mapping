"""Program 2 of 4. The model with the FULL text map does the practice tasks, and we save how it chooses.

    python save_answers.py <model folder> <tasks file> <output folder> <tasks to practice on> <tasks held back> [part] [of how many parts]

At every click we save the score it gives to each button that is really there. That is what the
AI-only map has to copy. The right answers are not used.
"""
import json, random, sys, time
from pathlib import Path

import torch

import clicking_test as t
from train_map import FULL_MAP, INSTRUCTIONS, load_model, real_choices

WANDER = 0.2        # one click in five is a random one, so the map also learns what to do on a wrong page


class Recorder(t.Clicker):
    heard = []

    def next_word(self, ids):
        scores = super().next_word(ids)
        self.heard.append(scores)
        return scores

    def pick(self, text, names):
        self.heard = []
        name, new, total = super().pick(text, names)
        choices = real_choices(self.tok, names, name)
        assert len(choices) == len(self.heard)              # the model was asked once for every real choice
        self.steps.append({"text": text, "answer": name, "names": list(names),
                           "scores": [[round(x, 4) for x in h[allowed].float().tolist()] for h, (_, allowed) in zip(self.heard, choices)],
                           "about_buttons": round(float(self.heard[0].float().softmax(-1)[choices[0][1]].sum()), 4)})
        if self.dice.random() < WANDER:
            name = self.dice.choice([n for n in names if n != "Done"])
        return name, new, total


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tasks = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8")]
    folder, n_train, n_held = Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    part, parts = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 6 else (0, 1)
    tasks = [x for x in tasks if x["held_back"]][:n_held] + [x for x in tasks if not x["held_back"]][:n_train]
    tasks = tasks[part::parts]
    tok, model = load_model(sys.argv[1])
    folder.mkdir(exist_ok=True)

    begin, clicker, steps, finished = time.time(), Recorder(model, tok, FULL_MAP + INSTRUCTIONS), 0, 0
    with open(folder / f"steps_{part}.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for n, x in enumerate(tasks):
            clicker.steps, clicker.dice = [], random.Random(x["id"])
            finished += t.do_task(clicker, x["question"], x["answer"], True)["finished"]
            steps += len(clicker.steps)
            f.writelines(json.dumps({"task": x["id"], "held_back": x["held_back"]} | s, ensure_ascii=False) + "\n" for s in clicker.steps)
            if n % 100 == 99:
                f.flush()
                print(f"part {part}: {n + 1} of {len(tasks)} tasks, {time.time() - begin:.0f} s", flush=True)
    print(f"part {part}: {len(tasks)} tasks, {steps} steps, {time.time() - begin:.0f} s | finished {finished}, with one click in five at random | "
          f"most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
