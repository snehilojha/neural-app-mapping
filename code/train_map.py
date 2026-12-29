"""Program 3 of 4. Train the AI-only map.

    python train_map.py <model folder> <output folder> <start: short | first> <minutes> [learning rate]

The model is never changed. The only thing that is trained is a small set of notes.
A note is what the model keeps in its memory for one piece of text: in every layer, one
"key" (how to find the note) and one "value" (what the note says).
"""
import json, os, random, sys, time
from collections import Counter
from pathlib import Path

os.environ["HF_HUB_OFFLINE"], os.environ["USE_HUB_KERNELS"] = "1", "NO"
import torch
import torch.nn.functional as F
from safetensors.torch import load_file, save_file
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache

import clicking_test as t
from settings_copy import HERE
from short_map_test import INSTRUCTIONS, SHORT_INTRO, short_map     # also picks the frozen wording

FULL_MAP = t.MAP_INTRO + (HERE / "settings_map.txt").read_text(encoding="utf-8") + "\n\n"
SHORT_MAP = SHORT_INTRO + short_map() + "\n\n"
BATCH = 16                                      # practice steps read together when we only look
TRAIN_BATCH = 6                                 # and when we train: more than this does not fit on the laptop


# ---------- reading ----------

def split_prompt(tok, map_text, text):
    """The prompt of the clicking test, cut in two: up to the end of the map, and everything after it."""
    whole = tok.apply_chat_template(
        [{"role": "system", "content": map_text + INSTRUCTIONS}, {"role": "user", "content": text}],
        tokenize=False, add_generation_prompt=True, enable_thinking=False)
    cut = whole.index(INSTRUCTIONS)
    ids = lambda s: tok(s, add_special_tokens=False).input_ids
    head, tail = ids(whole[:cut]), ids(whole[cut:])
    assert head + tail == ids(whole), "cutting here changes how the text is split into tokens"
    return head, tail


def real_notes(model, ids):
    """Let the model read some text, and hand back the notes it made: [layers, 1, heads, notes, numbers]"""
    with torch.no_grad():
        cache = model.model(input_ids=torch.tensor([ids], device="cuda"), use_cache=True).cache
    return torch.stack([l.keys for l in cache.layers]), torch.stack([l.values for l in cache.layers])


def same_start(lists):
    n = 0
    while all(len(x) > n and x[n] == lists[0][n] for x in lists):
        n += 1
    return n


def read_many(model, keys, values, shared, batch):
    """Read many practice steps at once, all of them behind the same notes.

    They sit in one long line: [notes][instructions][step 1][step 2]... The mask lets each step
    look at the notes, the instructions and itself, but never at another step.
    Gives the model's thoughts at every place where it has to choose the next piece of the answer.
    """
    n, s = keys.shape[3], len(shared)
    ids, place = list(shared), list(range(n, n + s))
    want, blocks = [], []
    for step in batch:
        x = step["ids"] + step["answer_ids"][:-1]
        blocks.append((len(ids), len(ids) + len(x)))
        want += range(len(ids) + len(step["ids"]) - 1, len(ids) + len(x))
        ids += x
        place += range(n + s, n + s + len(x))
    q = len(ids)
    mask = torch.zeros(q, n + q, dtype=torch.bool, device="cuda")
    mask[:, :n] = True                                              # everyone sees the notes
    mask[s:, n:n + s] = True                                        # everyone sees the instructions
    mask[:s, n:n + s] = torch.ones(s, s, dtype=torch.bool, device="cuda").tril()
    for a, b in blocks:                                             # and each step sees itself
        mask[a:b, n + a:n + b] = torch.ones(b - a, b - a, dtype=torch.bool, device="cuda").tril()
    cache = DynamicCache([(k, v) for k, v in zip(keys.to(model.dtype), values.to(model.dtype))])
    out = model.model(input_ids=torch.tensor([ids], device="cuda"), attention_mask=mask[None, None],
                      position_ids=torch.tensor([place], device="cuda"), cache=cache, use_cache=True)
    return out.last_hidden_state[0, want]


# ---------- how far off are we ----------

def difference(model, thoughts, batch):
    """How differently we and the full-map model choose. 0 means exactly the same.

    Only buttons that can really be clicked are compared. In the first try we compared every word
    the model knows, and 99% of that was about words it is never allowed to write.
    Also gives, for each step, whether we would click the same thing.
    """
    mine = model.lm_head(thoughts).float()
    off, same, row = [], [], 0
    for s in batch:
        hit = True
        for (at, allowed), scores in zip(s["choices"], s["scores"]):    # each place where there is a real choice
            a, b = F.log_softmax(mine[row + at][allowed], -1), F.log_softmax(torch.tensor(scores, device="cuda"), -1)
            off.append((b.exp() * (b - a)).sum())
            hit = hit and allowed[int(a.argmax())] == s["answer_ids"][at]
        same.append(hit)
        row += len(s["answer_ids"])
    return torch.stack(off), same


def check(model, keys, values, shared, steps):
    """On held-back steps: the difference, and how often we click the same thing as the full map:
    on all steps, on hard steps (where a lazy guess that never reads the task is wrong), and on the start screen."""
    off, same = [], []
    with torch.no_grad():
        for i in range(0, len(steps), BATCH):
            batch = steps[i:i + BATCH]
            o, h = difference(model, read_many(model, keys, values, shared, batch), batch)
            off += o.tolist()
            same += h
    share = lambda kind: 100 * sum(h for h, s in zip(same, steps) if s[kind]) / max(1, sum(s[kind] for s in steps))
    return sum(off) / len(off), 100 * sum(same) / len(same), share("hard"), share("start")


# ---------- the practice steps ----------

def real_choices(tok, names, answer):
    """A name is written piece by piece. These are the places where there is more than one way to go on:
    [(which piece, the pieces that are allowed there), ...]"""
    end = tok.convert_tokens_to_ids("<|im_end|>")
    words = lambda name: tok(name, add_special_tokens=False).input_ids + [end]
    left, found = [words(n) for n in names], []
    for at, piece in enumerate(words(answer)):
        allowed = sorted({w[at] for w in left})
        if len(allowed) > 1:
            found.append((at, allowed))
        left = [w for w in left if w[at] == piece]
    return found


def load_steps(tok, folder):
    """The saved steps, turned into tokens, with the full-map model's scores for each choice."""
    rows = [json.loads(l) for f in sorted(folder.glob("steps_*.jsonl")) for l in open(f, encoding="utf-8")]
    tails = [split_prompt(tok, SHORT_MAP, r["text"])[1] for r in rows]
    s = same_start(tails)
    end = tok.convert_tokens_to_ids("<|im_end|>")
    for r, tail in zip(rows, tails):
        r["ids"], r["choices"] = tail[s:], real_choices(tok, r["names"], r["answer"])
        r["answer_ids"] = tok(r["answer"], add_special_tokens=False).input_ids + [end]
    train, held = [r for r in rows if not r["held_back"]], [r for r in rows if r["held_back"]]
    page = lambda r: r["text"].split("\nPage: ")[-1].split("\n")[0]
    usual = {}                                                      # the lazy guess: the usual answer on each page
    for r in train:
        usual.setdefault(page(r), Counter())[r["answer"]] += 1
    everywhere = Counter(r["answer"] for r in train).most_common(1)[0][0]
    for r in rows:
        guess = usual[page(r)].most_common(1)[0][0] if page(r) in usual else everywhere
        r["hard"], r["start"] = r["answer"] != guess, page(r).startswith("Settings (start")
    return tails[0][:s], train, held


def load_model(folder):
    tok = AutoTokenizer.from_pretrained(folder)
    model = AutoModelForCausalLM.from_pretrained(folder, dtype=torch.bfloat16, device_map={"": 0}).eval()
    model.requires_grad_(False)                                     # frozen: the model never changes
    return tok, model


# ---------- training ----------

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder, start_from, minutes = Path(sys.argv[2]), sys.argv[3], float(sys.argv[4])
    rate = float(sys.argv[5]) if len(sys.argv) > 5 else 0.02
    random.seed(1)
    tok, model = load_model(sys.argv[1])
    shared, train, held = load_steps(tok, folder)

    # 1. Start from real notes: of the short list, or of the first part of the full map.
    short = split_prompt(tok, SHORT_MAP, "x")[0]
    keys, values = real_notes(model, short if start_from == "short" else split_prompt(tok, FULL_MAP, "x")[0][:len(short)])
    size = [x.float().pow(2).mean((1, 2, 3, 4), keepdim=True).sqrt() for x in (keys, values)]   # normal size in each layer
    first = [x.float() for x in (keys, values)]
    change = [torch.zeros_like(x, requires_grad=True) for x in first]
    notes = lambda: [f + c * s for f, c, s in zip(first, change, size)]
    learn = torch.optim.Adam(change, lr=rate)
    print(f"{len(train)} steps to practice on, {len(held)} held back, {keys.shape[3]} notes, start: {start_from}, rate {rate}")
    lazy = lambda steps: 100 - 100 * sum(s["hard"] for s in steps) / max(1, len(steps))
    print(f"a lazy guess gets the same click {lazy(held):.1f}% of the time, {lazy([s for s in held if s['start']]):.1f}% on the start screen")

    best, begin, n, order, seen = None, time.time(), 0, [], []
    while True:
        spent = (time.time() - begin) / 60
        if n % 100 == 0 or spent > minutes:
            with torch.no_grad():
                now = notes()
            off, same, hard, front = check(model, *now, shared, held)
            print(f"{spent:5.1f} min | round {n:5d} | practice {sum(seen) / max(1, len(seen)):.3f} | "
                  f"held back {off:.3f} | same click {same:.1f}% | hard steps {hard:.1f}% | start screen {front:.1f}%", flush=True)
            seen = []
            if best is None or off < best[0]:                       # keep the notes that did best on held-back tasks
                best = off, same, hard, front, n, [x.to(model.dtype).cpu().contiguous() for x in now]
        if spent > minutes:
            break
        if len(order) < TRAIN_BATCH:
            order = random.sample(train, len(train))
        batch, order = order[:TRAIN_BATCH], order[TRAIN_BATCH:]

        # 2. Read a batch behind our notes, and see how far we are from the full-map model.
        thoughts = read_many(model, *notes(), shared, batch)
        loss = difference(model, thoughts, batch)[0].mean()
        # 3. Work out which way to nudge every number in the notes, and nudge.
        loss.backward()
        for c in change:
            c.grad[:, :, :, 0] = 0                                  # the very first note holds the model steady: leave it
        for g in learn.param_groups:
            g["lr"] = rate * min(1, (n + 1) / 20) * max(0.02, 1 - spent / minutes)     # start gently, end gently
        learn.step()
        learn.zero_grad()
        seen.append(loss.item())
        n += 1

    off, same, hard, front, at, (k, v) = best
    name = folder / f"ai_map_{start_from}_{rate}.safetensors"
    save_file({"keys": k, "values": v}, name, metadata={"start": start_from, "rounds": str(at)})
    print(f"best: round {at}, held back {off:.3f}, same click {same:.1f}%, hard steps {hard:.1f}%, start screen {front:.1f}% | {n / (time.time() - begin):.2f} rounds a second | "
          f"most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB | {name.name}, {name.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
