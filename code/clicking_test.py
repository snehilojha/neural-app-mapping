"""The clicking test. Rules: clicking_test.md

    python clicking_test.py --practice    try it on spare questions that are not in the 200
    python clicking_test.py               the real test, once, on the 200 locked questions
"""
import argparse, json, os, sys, time

os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from settings_copy import HERE, Walk, shortest
from step3_test import MAP_INTRO, MODEL, check_lock, practice_questions, rows

ANSWERS = HERE / "clicking_answers.jsonl"
MOST_CLICKS = 10
WAYS = {1: "no map", 2: "map, reads everything", 3: "map, reads only changes"}

JOB = (
    "You are using the Windows 11 Settings app. Your job is to get to the page where a task can be done. "
    "You do not have to change any setting. At each step, reply with one thing:\n"
    "- the name of a left menu item, or of a button that opens a page, to go there\n"
    "- Back, to return to the page before\n"
)
# Three wordings to choose from, on practice tasks only. See choose_wording.py.
WORDINGS = {
    1: (JOB + "- Done, if the page you are on now is the right page for the task",
        "Is this the right page for the task? If yes, reply Done. If not, what do you click?"),
    2: (JOB + "- Done, if the page you are on now is the right page for the task",
        "What do you click?"),
    3: (JOB + "- Done, but only when the setting for the task is on the page you are on now. "
        "The left menu pages mostly just lead to other pages, so you usually have to go further",
        "What do you click?"),
}
INSTRUCTIONS, ENDING = WORDINGS[1]


class Clicker:
    """Reads the instructions (and the map) once, saves that, and picks clicks after it."""

    def __init__(self, model, tok, system):
        self.model, self.tok, self.system = model, tok, system
        start = time.perf_counter()
        a, b = self.ids("one"), self.ids("two")
        self.read = next(i for i in range(len(a)) if a[i] != b[i])
        self.cache = None
        self.next_word(a[:self.read])
        self.seconds = time.perf_counter() - start
        self.end = tok.convert_tokens_to_ids("<|im_end|>")

    def ids(self, text):
        text = self.tok.apply_chat_template(
            [{"role": "system", "content": self.system}, {"role": "user", "content": text}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False)
        return self.tok(text, add_special_tokens=False).input_ids

    def next_word(self, ids):
        with torch.inference_mode():
            r = self.model(input_ids=torch.tensor([ids], device="cuda"), cache=self.cache,
                           use_cache=True, logits_to_keep=1)
        self.cache = r.cache
        return r.logits[0, -1]

    def pick(self, text, names):
        """The model writes a name piece by piece. It can only write names that are really there."""
        ids = self.ids(text)
        left = {n: self.tok(n, add_special_tokens=False).input_ids + [self.end] for n in names}
        feed, at = ids[self.read:], 0
        while len(left) > 1:
            allowed = sorted({w[at] for w in left.values()})
            if len(allowed) > 1:
                scores = self.next_word(feed)
                word = allowed[int(scores[torch.tensor(allowed, device="cuda")].argmax())]
                feed = []
            else:
                word = allowed[0]               # only one way to go on, no need to ask
            feed = feed + [word]
            left = {n: w for n, w in left.items() if w[at] == word}
            at += 1
        self.cache.crop(self.read - self.cache.get_seq_length())     # forget this screen, keep the map
        return next(iter(left)), len(ids) - self.read, len(ids)


def do_task(clicker, question, goal, only_changes):
    walk, picks, tokens, fill = Walk(), [], 0, 0
    reached = finished = False
    start = time.perf_counter()
    while True:
        text = (f"Task: {question}\n\nPages visited so far: {', then '.join(walk.visited)}\n\n"
                f"{walk.screen(only_changes)}\n\n{ENDING}")
        name, new, total = clicker.pick(text, walk.options())
        tokens, fill = tokens + new, max(fill, total)
        picks.append(name)
        if name == "Done":
            finished = walk.page == goal
            break
        if walk.clicks == MOST_CLICKS:
            break
        walk.click(name)
        reached = reached or walk.page == goal
    return {"finished": finished, "reached": reached, "clicks": walk.clicks, "ended_on": walk.page,
            "said_done": picks[-1] == "Done", "picks": picks, "tokens": tokens, "fill": fill,
            "seconds": round(time.perf_counter() - start, 4)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--practice", action="store_true")
    practice = p.parse_args().practice
    check_lock()
    if not practice and ANSWERS.exists():
        raise SystemExit(f"{ANSWERS.name} already exists. The real test runs once.")
    questions = practice_questions() + rows("practice_tasks.jsonl") if practice else rows("questions.jsonl")

    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16).to("cuda").eval()
    map_text = (HERE / "settings_map.txt").read_text(encoding="utf-8")
    plain = Clicker(model, tok, INSTRUCTIONS)
    mapped = Clicker(model, tok, MAP_INTRO + map_text + "\n\n" + INSTRUCTIONS)
    clickers = {1: plain, 2: mapped, 3: mapped}
    for way, c in clickers.items():             # one warm-up task each, not counted
        do_task(c, "How do I turn on Game Mode?", "Gaming > Game Mode", way == 3)
    print(f"reading the map once: {mapped.seconds:.1f} s, {mapped.read - plain.read} tokens")

    done, start = [], time.time()
    for n, q in enumerate(questions):
        row = {k: q[k] for k in ("id", "from", "question", "answer")} | {"shortest": len(shortest(q["answer"]))}
        for i in range(3):                      # take turns going first, so heat or other programs hit all three alike
            way = (n + i) % 3 + 1
            row[f"way{way}"] = do_task(clickers[way], q["question"], q["answer"], way == 3)
        done.append(row)
        if n % 50 == 49:
            print(n + 1, "tasks done,", round(time.time() - start), "s", flush=True)
    print(f"most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")

    if practice:
        for r in done:
            print(f"\n{r['question']}  [{r['answer']}, {r['shortest']} clicks]")
            for way in WAYS:
                w = r[f"way{way}"]
                print(f"   way {way}: {' / '.join(w['picks'])} | {'FINISHED' if w['finished'] else 'no'}")
    else:
        with open(ANSWERS, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"reading_the_map_seconds": round(mapped.seconds, 2),
                                "map_tokens": mapped.read - plain.read}) + "\n")
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)
    summary(done)


def summary(done):
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    groups = {"all": done, "help questions": [r for r in done if r["from"] in ("Microsoft", "Super User")],
              "search phrases": [r for r in done if r["from"] == "Windows search list"]}
    for name, g in groups.items():
        if not g:
            continue
        print(f"\n{name} ({len(g)})")
        for way in WAYS:
            w = [r[f"way{way}"] for r in g]
            extra = [r[f"way{way}"]["clicks"] - r["shortest"] for r in g if r[f"way{way}"]["finished"]]
            print(f"  way {way} ({WAYS[way]}): finished {sum(x['finished'] for x in w)} = {100 * mean([x['finished'] for x in w]):.1f}% | "
                  f"was on the right page at some point {sum(x['reached'] for x in w)} | ran out of clicks {sum(not x['said_done'] for x in w)} | "
                  f"clicks {mean([x['clicks'] for x in w]):.2f} | wrong turns when finished {mean(extra):.2f} | "
                  f"tokens {mean([x['tokens'] for x in w]):.0f} | most filled {max(x['fill'] for x in w)} | seconds {mean([x['seconds'] for x in w]):.3f}")
        for way in (2, 3):
            d = [r[f"way{way}"]["finished"] - r["way1"]["finished"] for r in g]
            m = mean(d)
            spread = 1.96 * (sum((x - m) ** 2 for x in d) / len(d) ** 2) ** 0.5
            both = [r for r in g if r["way1"]["finished"] and r[f"way{way}"]["finished"]]
            a, b = mean([r["way1"]["clicks"] for r in both]), mean([r[f"way{way}"]["clicks"] for r in both])
            t = mean([r[f"way{way}"]["seconds"] for r in g]) / mean([r["way1"]["seconds"] for r in g])
            print(f"  way {way} against way 1: {100 * m:+.1f} points (likely {100 * (m - spread):+.1f} to {100 * (m + spread):+.1f}) | "
                  f"both finished {len(both)}, clicks {a:.2f} and {b:.2f} | time {100 * (t - 1):+.0f}%")


if __name__ == "__main__":
    main()
