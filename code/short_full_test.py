"""Way 6: the short list of page names, while reading the whole screen. See ai_only_map_plan.md.

    python short_full_test.py <model folder> practice [how many]
    python short_full_test.py <model folder> test <answers file>     the real test, once
"""
import json, sys, time
from pathlib import Path

import torch
import short_map_test as s                      # same list, wording and settings as step 1
from short_map_test import AutoModelForCausalLM, AutoTokenizer, compare, t

WAYS = {1: "no map, whole screen", 3: "full map, only changes", 6: "short list, whole screen"}
ONLY_CHANGES = {1: False, 3: True, 6: False}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder, job = sys.argv[1], sys.argv[2]
    s.check_lock()
    if job == "test":
        out = Path(sys.argv[3])
        if out.exists():
            raise SystemExit(f"{out.name} already exists. The real test runs once.")
        questions = s.rows("questions.jsonl")
    else:
        questions = (s.practice_questions() + s.rows("practice_tasks.jsonl"))[-int(sys.argv[3]):]

    tok = AutoTokenizer.from_pretrained(folder)
    model = AutoModelForCausalLM.from_pretrained(folder, dtype=torch.bfloat16, device_map={"": 0}).eval()
    full = (s.HERE / "settings_map.txt").read_text(encoding="utf-8")
    clickers = {1: t.Clicker(model, tok, s.INSTRUCTIONS),
                3: t.Clicker(model, tok, t.MAP_INTRO + full + "\n\n" + s.INSTRUCTIONS),
                6: t.Clicker(model, tok, s.SHORT_INTRO + s.short_map() + "\n\n" + s.INSTRUCTIONS)}
    order = list(clickers)
    for way in order:                           # one warm-up task each, not counted
        t.do_task(clickers[way], "How do I turn on Game Mode?", "Gaming > Game Mode", ONLY_CHANGES[way])
    sizes = {way: clickers[way].read - clickers[1].read for way in order}
    print("map tokens:", sizes)

    done, start = [], time.time()
    for n, q in enumerate(questions):
        row = {k: q[k] for k in ("id", "from", "question", "answer")} | {"shortest": len(s.shortest(q["answer"]))}
        for i in range(3):                      # take turns going first
            way = order[(n + i) % 3]
            row[f"way{way}"] = t.do_task(clickers[way], q["question"], q["answer"], ONLY_CHANGES[way])
        done.append(row)
        if n % 50 == 49:
            print(n + 1, "tasks done,", round(time.time() - start), "s", flush=True)
    if job == "test":
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"map_tokens": sizes}) + "\n")
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)

    groups = {"all": done} | {name: [r for r in done if r["from"] == name] for name in dict.fromkeys(r["from"] for r in done)}
    for name, g in groups.items():
        print(f"\n{name} ({len(g)})")
        for way, label in WAYS.items():
            w = [r[f"way{way}"] for r in g]
            mean = lambda k: sum(x[k] for x in w) / len(w)
            print(f"  way {way} ({label}): finished {sum(x['finished'] for x in w)} = {100 * mean('finished'):.1f}% | clicks {mean('clicks'):.2f} | "
                  f"ran out {sum(not x['said_done'] for x in w)} | tokens {mean('tokens'):.0f} | most filled {max(x['fill'] for x in w)} | "
                  f"seconds {mean('seconds'):.3f} | seconds per pick {sum(x['seconds'] for x in w) / sum(len(x['picks']) for x in w):.3f}")
        print("  way 6 against way 3:", compare(g, "way3", "way6"))
        print("  way 6 against way 1:", compare(g, "way1", "way6"))


if __name__ == "__main__":
    main()
