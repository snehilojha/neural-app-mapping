"""Step 3: does the text map help the model find the right Settings page?

    python step3_test.py --practice    try it on spare phrases that are not in the 200
    python step3_test.py               the real test, once, on the 200 locked questions
"""
import argparse, hashlib, json, os, re, sys, time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"      # everything is on this laptop; never go online
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = Path(__file__).parent
MODEL = HERE / "model" / "Qwen3-1.7B"
ANSWERS = HERE / "step3_answers.jsonl"
MAX_NEW = 48

INSTRUCTIONS = (
    "You help people find settings in the Windows 11 Settings app. "
    "Reply with only the full path to the page where the setting is. "
    "Stop at the page. Do not add the name of the button or any other words.\n\n"
    "Examples:\n"
    "How do I turn on Game Mode? -> Gaming > Game Mode\n"
    "Where can I see my update history? -> Windows Update > Update history\n"
    "How do I change the volume of one app? -> System > Sound > Volume mixer"
)
MAP_INTRO = (
    "Here is a map of the Settings app. Each full path to a page is on its own line. "
    "Under it is a list of what is on that page.\n\n"
)
SPELLING = {"colour": "color", "personalisation": "personalization", "centre": "center",
            "customise": "customize", "optimisation": "optimization", "&": "and"}


def rows(name):
    return [json.loads(line) for line in open(HERE / name, encoding="utf-8")]


def check_lock():
    lock = json.loads((HERE / "questions_lock.json").read_text(encoding="utf-8"))
    for name, saved in lock["sha256"].items():
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != saved:
            raise SystemExit(f"{name} has changed since it was locked. Stopping.")


def practice_questions():
    from review_questions import as_question
    used = {r.get("phrase") for r in rows("questions.jsonl")} | {r["question"] for r in rows("crossed_out.jsonl")}
    spare = [r for r in rows("search_candidates.jsonl") if r["question"] not in used]
    return [{"id": n, "from": "practice", "question": as_question(r["question"]), "answer": r["answer"]}
            for n, r in enumerate(spare, 1)]


def path_parts(text):
    """'**Settings → Personalisation › Colours**' -> ['personalization', 'colors']"""
    line = next((l for l in text.splitlines() if l.strip()), "").lower()
    line = re.sub(r"[*`\"“”]", "", line)
    for old, new in SPELLING.items():
        line = line.replace(old, new)
    parts = [" ".join(p.split()).strip(" .") for p in re.split(r"->|=>|[>→›»⇒]", line)]
    parts = [p for p in parts if p]
    names = ("settings", "windows settings", "windows 11 settings")
    if len(parts) > 1 and parts[0] == "start" and parts[1] in names:
        parts = parts[1:]
    if parts and parts[0] in names:
        parts = parts[1:]
    return parts


def score(reply, answer, pages):
    got, want = path_parts(reply), path_parts(answer)
    if got == want:
        return "right"
    if got[:len(want)] == want and got not in pages:
        return "right page, then a button"
    return "wrong"


class Asker:
    """Reads the instructions (and the map) once, saves that, and answers questions after it."""

    def __init__(self, model, tok, system):
        self.model, self.tok, self.system = model, tok, system
        a, b = self.ids("one"), self.ids("two")
        same = 0
        while a[0, same] == b[0, same]:
            same += 1
        self.read = same
        self.cache = self.run(a[:, :same], None).cache

    def ids(self, question):
        text = self.tok.apply_chat_template(
            [{"role": "system", "content": self.system}, {"role": "user", "content": question}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False)
        return self.tok(text, return_tensors="pt", add_special_tokens=False).input_ids.to("cuda")

    def run(self, ids, cache):
        with torch.inference_mode():
            return self.model(input_ids=ids, cache=cache, use_cache=True, logits_to_keep=1)

    def ask(self, question, fresh=False):
        ids, out = self.ids(question), []
        cache, x = (None, ids) if fresh else (self.cache, ids[:, self.read:])
        stop = {self.tok.convert_tokens_to_ids(t) for t in ("<|im_end|>", "<|endoftext|>")}
        for _ in range(MAX_NEW):
            result = self.run(x, cache)
            cache = result.cache
            token = int(result.logits[0, -1].argmax())
            if token in stop:
                break
            out.append(token)
            x = torch.tensor([[token]], device="cuda")
        if not fresh:
            self.cache.crop(self.read - self.cache.get_seq_length())   # forget this question, keep the map
            assert self.cache.get_seq_length() == self.read
        return self.tok.decode(out).strip()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--practice", action="store_true")
    practice = p.parse_args().practice
    check_lock()
    if not practice and ANSWERS.exists():
        raise SystemExit(f"{ANSWERS.name} already exists. The real test runs once.")
    questions = practice_questions() if practice else rows("questions.jsonl")

    map_text = (HERE / "settings_map.txt").read_text(encoding="utf-8")
    pages = [path_parts(l) for l in map_text.splitlines() if l and not l[0].isspace()]
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16).to("cuda").eval()
    print("running on", torch.cuda.get_device_name(0), "| map is", len(tok(map_text).input_ids), "tokens")

    done = [dict(q) for q in questions]
    for name, system in (("no_map", INSTRUCTIONS), ("text_map", MAP_INTRO + map_text + "\n\n" + INSTRUCTIONS)):
        start = time.time()
        asker = Asker(model, tok, system)
        for r in done:
            r[name] = asker.ask(r["question"])
            r[name + "_score"] = score(r[name], r["answer"], pages)
        print(f"{name}: {len(done)} questions in {time.time() - start:.0f} s, "
              f"most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")
        if practice:
            some = done[::4]
            same = sum(asker.ask(r["question"], fresh=True) == r[name] for r in some)
            print(f"   saved reading gives the same answer as fresh reading: {same} of {len(some)}")
        del asker
        torch.cuda.empty_cache()

    if practice:
        for r in done:
            print(f"\n{r['question']}\n   answer:   {r['answer']}\n   no map:   {r['no_map']!r} ({r['no_map_score']})"
                  f"\n   text map: {r['text_map']!r} ({r['text_map_score']})")
    else:
        with open(ANSWERS, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)
    summary(done)


def summary(done):
    groups = {"all": done, "help questions": [r for r in done if r["from"] in ("Microsoft", "Super User")]}
    groups |= {name: [r for r in done if r["from"] == name] for name in dict.fromkeys(r["from"] for r in done)}
    print()
    for name, g in groups.items():
        if not g:
            continue
        a, b = ([r[k] == "right" for r in g] for k in ("no_map_score", "text_map_score"))
        diff = [y - x for x, y in zip(a, b)]
        mean = sum(diff) / len(g)
        spread = 1.96 * (sum((d - mean) ** 2 for d in diff) / len(g) ** 2) ** 0.5
        near = [sum(r[k] == "right page, then a button" for r in g) for k in ("no_map_score", "text_map_score")]
        print(f"{name} ({len(g)}): no map {sum(a)} right, text map {sum(b)} right | "
              f"{100 * mean:+.1f} points, likely between {100 * (mean - spread):+.1f} and {100 * (mean + spread):+.1f} | "
              f"right page then a button: {near[0]} and {near[1]}")


if __name__ == "__main__":
    main()
