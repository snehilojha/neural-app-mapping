"""Is the AI-only map worth it against a simple search? Rules: search_test_plan.md

    python search_test.py <model folder> <notes file> choose <tasks.jsonl> <answers file> [how many]    held-back practice tasks only
    python search_test.py <model folder> <notes file> practice <tasks.jsonl> <kind> <setting> <how many>
    python search_test.py <model folder> <notes file> test <answers file> <kind> <setting>              the real test, once
"""
import hashlib, json, math, os, re, sys, time
from collections import Counter
from pathlib import Path

import torch

import clicking_test as t
from final_test import NOTES
from make_practice import FILLER
from settings_copy import HERE, shortest
from short_map_test import compare
from step3_test import check_lock, rows
from train_map import FULL_MAP, INSTRUCTIONS, SHORT_MAP, load_model
from try_map import NotesClicker

INTRO = ("Here are the pages of the Settings app that fit the task best, found by a word search. The right page may not be one of them. "
         "Each full path to a page is on its own line. Under it is a list of what is on that page.\n\n")
UNCHANGED = "\nNothing on this page has changed since the map was made."
WAYS = {"way1": "no map", "way3": "full map", "way5": "AI-only map", "way7": "search", "way8": "no help"}
SETTINGS = {"usual": "0", "no copying": "1"}        # does the library copy the saved notes 8 times on every step, or not


def use(setting):
    os.environ["TRANSFORMERS_SDPA_FORCE_GQA"] = SETTINGS[setting]


class Search:
    """BM25, the usual word search: rare words count more, and long pages count a little less."""

    def __init__(self):
        self.text, page = {}, None
        for line in (HERE / "settings_map.txt").read_text(encoding="utf-8").splitlines():
            if line and not line[0].isspace():
                page, self.text[line] = line, [line]
            elif line.strip():
                self.text[page].append(line)
        self.words = {p: Counter(self.split(" ".join(re.sub(r" -> .*| \[[^]]*\]$", "", l) for l in lines))) for p, lines in self.text.items()}
        self.size = {p: sum(w.values()) for p, w in self.words.items()}
        self.usual_size = sum(self.size.values()) / len(self.size)
        self.pages_with = Counter(w for words in self.words.values() for w in words)

    @staticmethod
    def split(text):
        words = re.findall(r"[a-z0-9']+", text.lower())
        words = [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in words]
        return [w for w in words if w not in FILLER]

    def best(self, question, k):
        score = {}
        for page, words in self.words.items():
            score[page] = sum(math.log(1 + (len(self.words) - self.pages_with[w] + 0.5) / (self.pages_with[w] + 0.5))
                              * words[w] * 2.2 / (words[w] + 1.2 * (0.25 + 0.75 * self.size[page] / self.usual_size))
                              for w in self.split(question) if w in words)
        return sorted(score, key=lambda p: -score[p])[:k]


class SearchClicker(t.Clicker):
    """Way 7. The instructions are read once and kept. The pages it found are read once per task and kept for that task."""

    def __init__(self, model, tok, search, kind):
        self.search, self.found = search, ""
        self.k, self.whole_screen = int(re.search(r"\d+", kind)[0]), "screen" in kind
        super().__init__(model, tok, (SHORT_MAP if "list" in kind else "") + INSTRUCTIONS)
        self.always = self.kept = self.read                     # how much is always kept, and how much is kept now

    def ids(self, text):
        text = self.tok.apply_chat_template(
            [{"role": "system", "content": self.system}, {"role": "user", "content": self.found + text}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False)
        return self.tok(text, add_special_tokens=False).input_ids

    def begin(self, question):
        if self.kept > self.always:
            self.cache.crop(self.always - self.kept)
        self.found = INTRO + "\n".join("\n".join(self.search.text[p]) for p in self.search.best(question, self.k)) + "\n\n"
        a, b = self.ids("one"), self.ids("two")
        self.kept, self.read = self.always, next(i for i in range(len(a)) if a[i] != b[i])
        self.start = a[:self.read]

    def pick(self, text, names):
        ids = self.ids(text)
        assert ids[:self.read] == self.start, "the saved part is not the same"
        missing, new = ids[self.kept:self.read], self.read - self.kept
        self.first, self.kept = missing, self.read              # read together with the first screen, which is faster
        name, tokens, total = super().pick(text, names)
        return name, tokens + new, total

    def next_word(self, ids):
        if getattr(self, "first", None):
            ids, self.first = self.first + ids, None
        return super().next_word(ids)


class NoHelpClicker(t.Clicker):
    """Way 8. It only sees the name of the page."""

    def pick(self, text, names):
        assert UNCHANGED in text
        return super().pick(text.replace(UNCHANGED, ""), names)


def do(clicker, q, way):
    start = time.perf_counter()
    if way == "way7":
        clicker.begin(q["question"])
    ready = time.perf_counter() - start
    r = t.do_task(clicker, q["question"], q["answer"], way != "way1" and not getattr(clicker, "whole_screen", False))
    return r | {"seconds": round(r["seconds"] + ready, 4)}


def warm_up(clickers):
    for way, c in clickers.items():                             # not counted
        do(c, {"question": "How do I turn on Game Mode?", "answer": "Gaming > Game Mode"}, way.split("|")[0])


def held_back(file, many=None):
    return [x for x in map(json.loads, open(file, encoding="utf-8")) if x["held_back"]][:many]


def line(name, w):
    mean = lambda k: sum(x[k] for x in w) / len(w)
    print(f"  {name:28}: finished {sum(x['finished'] for x in w):3} of {len(w)} = {100 * mean('finished'):.1f}% | clicks {mean('clicks'):.2f} | ran out "
          f"{sum(not x['said_done'] for x in w):2} | tokens {mean('tokens'):.0f} | seconds {mean('seconds'):.3f} | "
          f"per step {sum(x['seconds'] for x in w) / sum(len(x['picks']) for x in w):.3f}", flush=True)


def choose(tok, model, notes, file, out, many):
    """On held-back practice tasks: which setting is fastest for the full map, and which kind of search finishes the most."""
    tasks, search = held_back(file, many), Search()
    ranks = [search.best(q["question"], 200).index(q["answer"]) for q in tasks]
    print(f"{len(tasks)} held-back tasks. The search alone: right page first {sum(r < 1 for r in ranks)}, in the top 5 {sum(r < 5 for r in ranks)}, top 10 {sum(r < 10 for r in ranks)}")

    clickers = {"way1": t.Clicker(model, tok, INSTRUCTIONS), "way3": t.Clicker(model, tok, FULL_MAP + INSTRUCTIONS), "way5": NotesClicker(model, tok, notes)}
    times, picks = {}, {}
    for s in SETTINGS:
        use(s)
        warm_up(clickers)
    for n, q in enumerate(tasks[:24]):
        for s in list(SETTINGS)[::1 if n % 2 else -1]:          # take turns going first
            use(s)
            for way, c in clickers.items():
                r = do(c, q, way)
                times[s, way] = times.get((s, way), 0) + r["seconds"]
                picks.setdefault((s, way), []).append(r["picks"])
    print("\nsettings, seconds per task:")
    for s in SETTINGS:
        print(f"  {s:11}: " + ", ".join(f"{WAYS[w]} {times[s, w] / len(tasks[:24]):.3f}" for w in clickers) +
              f" | same clicks as usual in {sum(a == b for w in clickers for a, b in zip(picks[s, w], picks['usual', w]))} of {len(clickers) * len(tasks[:24])}")
    fast = min(SETTINGS, key=lambda s: times[s, "way3"])
    use(fast)
    print("fastest for the full map:", fast)
    del clickers
    torch.cuda.empty_cache()

    done = {}

    def attempt(kinds):
        c = {f"way7|{kind}": SearchClicker(model, tok, search, kind) for kind in kinds}
        warm_up(c)
        for n, q in enumerate(tasks):
            for i in range(len(kinds)):
                kind = kinds[(n + i) % len(kinds)]
                done.setdefault(kind, []).append(do(c[f"way7|{kind}"], q, "way7"))
        for kind in kinds:
            line(kind, done[kind])

    better = lambda kind: (sum(x["finished"] for x in done[kind]), -sum(x["seconds"] for x in done[kind]))
    print("\nkinds of search:")
    attempt(["5 pages", "10 pages", "5 pages + list", "10 pages + list"])
    attempt([max(done, key=better) + " + screen"])
    best = max(done, key=better)
    Path(out).write_text(json.dumps({"kind": best, "setting": fast, "tasks": [q["id"] for q in tasks], "walks": done}, ensure_ascii=False), encoding="utf-8")
    print(f"\nCHOSEN: {best!r}, setting {fast!r}")


def rules(done):
    print("\nTHE RULES")
    d = [r["way5"]["finished"] - r["way7"]["finished"] for r in done]
    print("  A. AI-only map against search:", compare(done, "way7", "way5"), "| only the map", d.count(1), "| only search", d.count(-1))
    for way in ("way1", "way3"):
        print(f"  B. AI-only map against {WAYS[way]}:", compare(done, way, "way5"))
    print("  C. AI-only map against no help:", compare(done, "way8", "way5"))
    print("  also: search against no map:", compare(done, "way1", "way7"), "| search against the full map:", compare(done, "way3", "way7"))


def run(tok, model, notes, questions, kind, setting, out):
    use(setting)
    clickers = {"way1": t.Clicker(model, tok, INSTRUCTIONS), "way3": t.Clicker(model, tok, FULL_MAP + INSTRUCTIONS), "way5": NotesClicker(model, tok, notes),
                "way7": SearchClicker(model, tok, Search(), kind), "way8": NoHelpClicker(model, tok, INSTRUCTIONS)}
    warm_up(clickers)
    order, done, usual = list(clickers), [], []
    for n, q in enumerate(questions):
        row = {k: q[k] for k in ("id", "from", "question", "answer") if k in q} | {"shortest": len(shortest(q["answer"]))}
        for i in range(len(order)):                             # take turns going first
            way = order[(n + i) % len(order)]
            row[way] = do(clickers[way], q, way)
        done.append(row)
        if n % 50 == 49:
            print(n + 1, "tasks done", flush=True)
    use("usual")                                                # every fourth task again with the usual setting, only to compare the times
    warm_up(clickers)
    for q in questions[::4]:
        usual.append({way: do(clickers[way], q, way) for way in order})
    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"kind": kind, "setting": setting, "card": torch.cuda.get_device_name(0), "usual_setting_every_4th": usual}, ensure_ascii=False) + "\n")
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)
    groups = {"all": done} | {g: [r for r in done if r.get("from") == g] for g in ("Super User", "Microsoft", "Windows search list")}
    for name, g in groups.items():
        if g:
            print(f"\n{name} ({len(g)})")
            for way in order:
                line(WAYS[way], [r[way] for r in g])
    print(f"\nthe same {len(usual)} tasks, seconds per task, {setting} / usual:")
    for way in order:
        print(f"  {WAYS[way]:12} {sum(r[way]['seconds'] for r in done[::4]) / len(usual):.3f} / {sum(u[way]['seconds'] for u in usual) / len(usual):.3f}")
    rules(done)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder, notes, job, a = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    check_lock()
    if job == "test":
        if Path(a[0]).exists():
            raise SystemExit("already run. The real test runs once.")
        if hashlib.sha256(Path(notes).read_bytes()).hexdigest() != NOTES:
            raise SystemExit("These are not the notes that were fixed for this test.")
    tok, model = load_model(folder)
    if job == "choose":
        choose(tok, model, notes, a[0], a[1], int(a[2]) if len(a) > 2 else None)
    elif job == "practice":
        run(tok, model, notes, held_back(a[0], int(a[3])), a[1], a[2], None)
    else:
        run(tok, model, notes, rows("questions.jsonl"), a[1], a[2], a[0])
    print(f"most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
