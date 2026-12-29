"""Step 4 of ai_only_map_plan.md: train the AI-only map for the big model, with the safety stop.

    python train_big.py <model folder> <folder with steps and tasks> <output folder>

1. time a few rounds, and stop if the whole job would cost more than the limit
2. race: both starting points get the same practice, the better one on held-back tasks goes on
3. train to halfway
4. safety stop: if the notes don't finish more held-back tasks than the short list, stop
5. train to the end, keep the notes that did best on held-back steps, and compare once more
"""
import argparse, json, random, sys, time
from pathlib import Path

import torch
from safetensors.torch import save_file

import clicking_test as t
from train_map import FULL_MAP, INSTRUCTIONS, SHORT_MAP, check, difference, load_model, load_steps, read_many, real_notes, split_prompt
from try_map import NotesClicker

BEGIN = time.time()


class Notes:
    """One set of notes in training. The loop is the same as in train_map.py: compare, nudge, repeat."""

    def __init__(self, model, name, ids, shared, train, args):
        self.model, self.name, self.shared, self.train, self.args = model, name, shared, train, args
        self.first = [x.float() for x in real_notes(model, ids)]
        self.size = [x.pow(2).mean((1, 2, 3, 4), keepdim=True).sqrt() for x in self.first]    # normal size in each layer
        self.change = [torch.zeros_like(x, requires_grad=True) for x in self.first]
        self.learn = torch.optim.Adam(self.change, lr=args.rate)
        self.n, self.order, self.dice, self.seen, self.best = 0, [], random.Random(1), [], None

    def now(self):
        return [f + c * s for f, c, s in zip(self.first, self.change, self.size)]

    def round(self, total):
        size = self.args.batch
        if len(self.order) < size:
            self.order = self.dice.sample(self.train, len(self.train))
        batch, self.order = self.order[:size], self.order[size:]
        loss = difference(self.model, read_many(self.model, *self.now(), self.shared, batch), batch)[0].mean()
        loss.backward()
        for c in self.change:
            c.grad[:, :, :, 0] = 0                                  # leave the very first note alone
        for g in self.learn.param_groups:                           # start gently, end gently
            g["lr"] = self.args.rate * min(1, (self.n + 1) / 20) * max(0.02, 1 - self.n / total)
        self.learn.step()
        self.learn.zero_grad()
        self.seen.append(loss.item())
        self.n += 1

    def look(self, held, out):
        with torch.no_grad():
            now = self.now()
        off, same, hard, front = check(self.model, *now, self.shared, held)
        practice = sum(self.seen) / max(1, len(self.seen))
        print(f"{(time.time() - BEGIN) / 60:5.1f} min | {self.name:5} round {self.n:5} | practice {practice:.3f} | held back {off:.3f} | "
              f"same click {same:.1f}% | hard steps {hard:.1f}% | start screen {front:.1f}%", flush=True)
        self.seen = []
        if self.best is None or off < self.best[0]:
            self.best = off, self.n
            save_file({k: x.to(self.model.dtype).cpu().contiguous() for k, x in zip(("keys", "values"), now)},
                      self.file(out), metadata={"start": self.name, "round": str(self.n)})

    def file(self, out):
        return out / f"ai_map_{self.name}.safetensors"

    def go(self, until, total, held, out):
        while self.n < until:
            self.round(total)
            if self.n % self.args.every == 0 or self.n == until:
                self.look(held, out)


def click(model, tok, notes_file, tasks, watched, full, out):
    """Do the held-back tasks with the short list and with our notes (and with the full map if asked)."""
    clickers = {"short list": t.Clicker(model, tok, SHORT_MAP + INSTRUCTIONS), "AI-only map": NotesClicker(model, tok, notes_file)}
    if full:
        clickers["full map"] = t.Clicker(model, tok, FULL_MAP + INSTRUCTIONS)
    for c in clickers.values():                                     # one warm-up task each, not counted
        t.do_task(c, "How do I turn on Game Mode?", "Gaming > Game Mode", True)
    names, done = list(clickers), []
    for n, x in enumerate(tasks):
        row = {"id": x["id"], "watched": x["id"] in watched}
        for i in range(len(names)):                                 # take turns going first
            name = names[(n + i) % len(names)]
            row[name] = t.do_task(clickers[name], x["question"], x["answer"], True)
        done.append(row)
    print(f"\n{len(done)} held-back tasks:")
    for name in names:
        w = [r[name] for r in done]
        fresh = [r[name]["finished"] for r in done if not r["watched"]]
        print(f"  {name:11}: finished {sum(x['finished'] for x in w)} | of the {len(fresh)} never used to pick notes: {sum(fresh)} | "
              f"clicks {sum(x['clicks'] for x in w) / len(w):.2f} | seconds {sum(x['seconds'] for x in w) / len(w):.3f}", flush=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in done), encoding="utf-8")
    del clickers
    torch.cuda.empty_cache()
    return {name: sum(r[name]["finished"] for r in done) for name in names}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    for name in ("model", "data", "out"):
        p.add_argument(name)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--rate", type=float, default=0.005)
    p.add_argument("--passes", type=float, default=4)               # how often each practice step is seen
    p.add_argument("--rounds", type=int)                            # instead of passes, for a quick try
    p.add_argument("--race", type=int, default=150)
    p.add_argument("--every", type=int, default=100)
    p.add_argument("--tasks", type=int, default=10000)              # held-back tasks to click through
    p.add_argument("--limit", type=float, default=52)               # minutes for the whole job
    args = p.parse_args()
    data, out = Path(args.data), Path(args.out)
    out.mkdir(exist_ok=True, parents=True)
    tok, model = load_model(args.model)
    shared, train, held = load_steps(tok, data)
    tasks = [x for x in map(json.loads, open(data / "tasks.jsonl", encoding="utf-8")) if x["held_back"]][:args.tasks]
    watched = {s["task"] for s in held}
    total = args.rounds or int(args.passes * len(train) / args.batch)
    lazy = lambda steps: 100 - 100 * sum(s["hard"] for s in steps) / max(1, len(steps))
    print(f"loaded after {(time.time() - BEGIN) / 60:.1f} min | {len(train)} steps to practice on, {len(held)} held back | {total} rounds of {args.batch}")
    print(f"a lazy guess gets the same click {lazy(held):.1f}% of the time, {lazy([s for s in held if s['start']]):.1f}% on the start screen", flush=True)

    short = split_prompt(tok, SHORT_MAP, "x")[0]
    starts = {"short": short, "first": split_prompt(tok, FULL_MAP, "x")[0][:len(short)]}

    # 1. time it
    trial = Notes(model, "trial", short, shared, train, args)
    for n in range(12):
        if n == 2:
            torch.cuda.synchronize()
            start = time.time()
        trial.round(total)
    torch.cuda.synchronize()
    each = (time.time() - start) / 10
    del trial
    torch.cuda.empty_cache()
    whole = (time.time() - BEGIN) / 60 + (total + args.race) * each / 60 * 1.15 + 6
    print(f"{each:.2f} s a round | the whole job would take about {whole:.0f} min | most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)
    if whole > args.limit:
        print(f"STOPPED: longer than the limit of {args.limit:.0f} min. Nothing was trained.")
        return

    # 2. race
    racers = [Notes(model, name, ids, shared, train, args) for name, ids in starts.items()]
    for r in racers:
        r.look(held, out)
        r.go(args.race, total, held, out)
    notes = min(racers, key=lambda r: r.best[0])
    print(f"going on with: {notes.name}\n", flush=True)
    del racers, r
    torch.cuda.empty_cache()

    # 3 and 4. halfway, and the safety stop
    notes.go(total // 2, total, held, out)
    got = click(model, tok, notes.file(out), tasks, watched, False, out / "halfway.jsonl")
    if got["AI-only map"] <= got["short list"]:
        torch.save({"name": notes.name, "round": notes.n, "total": total, "change": notes.change, "learn": notes.learn.state_dict(),
                    "best": notes.best}, out / "stopped_here.pt")                   # so it could go on from here
        print("SAFETY STOP: the notes don't finish more than the short list. The state is saved.")
        return
    print("the notes finish more than the short list, going on\n", flush=True)

    # 5. the rest
    notes.go(total, total, held, out)
    print(f"best notes: round {notes.best[1]}, held back {notes.best[0]:.3f}, {notes.file(out).stat().st_size / 1e6:.0f} MB")
    click(model, tok, notes.file(out), tasks, watched, True, out / "end.jsonl")
    print(f"DONE after {(time.time() - BEGIN) / 60:.1f} min | most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
