"""Step 1 of ai_only_map_plan.md: does a short list of page names help as much as the full map?

    python short_map_test.py <model folder> practice [how many]
    python short_map_test.py <model folder> test <answers file>      the real test, once
"""
import json, os, sys, time
from pathlib import Path

os.environ["USE_HUB_KERNELS"] = "NO"     # never swap in code from the internet
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

import clicking_test as t
from settings_copy import HERE, MENU, PAGES, shortest
from step3_test import check_lock, practice_questions, rows

INSTRUCTIONS, t.ENDING = t.WORDINGS[1]          # the wording already picked for this model
SHORT_INTRO = ("Here is a map of the Settings app. It shows only the names of the pages. "
               "A page that opens from another page is indented under it.\n\n")
WAYS = {1: "no map", 3: "full map", 4: "short map"}


def short_map():
    lines = []
    for m in MENU:
        lines.append(m)
        lines += ["  " * p.count(" > ") + p.split(" > ")[-1] for p in sorted(PAGES) if p.startswith(m + " > ")]
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder, job = sys.argv[1], sys.argv[2]
    check_lock()
    if job == "test":
        out = Path(sys.argv[3])
        if out.exists():
            raise SystemExit(f"{out.name} already exists. The real test runs once.")
        questions = rows("questions.jsonl")
    else:
        questions = (practice_questions() + rows("practice_tasks.jsonl"))[-int(sys.argv[3]):]

    tok = AutoTokenizer.from_pretrained(folder)
    model = AutoModelForCausalLM.from_pretrained(folder, dtype=torch.bfloat16, device_map={"": 0}).eval()
    full = (HERE / "settings_map.txt").read_text(encoding="utf-8")
    clickers = {1: t.Clicker(model, tok, INSTRUCTIONS),
                3: t.Clicker(model, tok, t.MAP_INTRO + full + "\n\n" + INSTRUCTIONS),
                4: t.Clicker(model, tok, SHORT_INTRO + short_map() + "\n\n" + INSTRUCTIONS)}
    order = list(clickers)
    for way in order:                           # one warm-up task each, not counted
        t.do_task(clickers[way], "How do I turn on Game Mode?", "Gaming > Game Mode", way != 1)
    sizes = {way: clickers[way].read - clickers[1].read for way in order}
    print("map tokens:", sizes)

    done, start = [], time.time()
    for n, q in enumerate(questions):
        row = {k: q[k] for k in ("id", "from", "question", "answer")} | {"shortest": len(shortest(q["answer"]))}
        for i in range(3):                      # take turns going first
            way = order[(n + i) % 3]
            row[f"way{way}"] = t.do_task(clickers[way], q["question"], q["answer"], way != 1)
        done.append(row)
        if n % 50 == 49:
            print(n + 1, "tasks done,", round(time.time() - start), "s", flush=True)
    if job == "test":
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"map_tokens": sizes}) + "\n")
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)
    summary(done)


def compare(g, a, b):
    d = [r[b]["finished"] - r[a]["finished"] for r in g]
    m = sum(d) / len(d)
    s = 1.96 * (sum((x - m) ** 2 for x in d) / len(d) ** 2) ** 0.5
    time_a, time_b = (sum(r[k]["seconds"] for r in g) for k in (a, b))
    return f"{100 * m:+.1f} per 100 (likely {100 * (m - s):+.1f} to {100 * (m + s):+.1f}), time {100 * (time_b / time_a - 1):+.0f}%"


def summary(done):
    print(f"most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")
    groups = {"all": done, "help questions": [r for r in done if r["from"] in ("Microsoft", "Super User")],
              "Super User": [r for r in done if r["from"] == "Super User"],
              "search phrases": [r for r in done if r["from"] == "Windows search list"]}
    for name, g in groups.items():
        if not g:
            continue
        print(f"\n{name} ({len(g)})")
        for way, label in WAYS.items():
            w = [r[f"way{way}"] for r in g]
            mean = lambda k: sum(x[k] for x in w) / len(w)
            print(f"  way {way} ({label}): finished {sum(x['finished'] for x in w)} = {100 * mean('finished'):.1f}% | clicks {mean('clicks'):.2f} | "
                  f"ran out {sum(not x['said_done'] for x in w)} | tokens {mean('tokens'):.0f} | most filled {max(x['fill'] for x in w)} | "
                  f"seconds {mean('seconds'):.3f} | seconds per pick {sum(x['seconds'] for x in w) / sum(len(x['picks']) for x in w):.3f}")
        print("  way 4 against way 3:", compare(g, "way3", "way4"))
        print("  way 4 against way 1:", compare(g, "way1", "way4"))
        print("  way 3 against way 1:", compare(g, "way1", "way3"))


if __name__ == "__main__":
    main()
