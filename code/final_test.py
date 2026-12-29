"""Step 5 of ai_only_map_plan.md: the final test of the AI-only map.

    python final_test.py <model folder> <notes file> practice <how many>
    python final_test.py <model folder> <notes file> test <answers file>      the real test, once

All four ways do the same tasks on the same card, taking turns. The rules are the ones in the plan.
"""
import hashlib, json, sys, time
from pathlib import Path

import torch

import clicking_test as t
from settings_copy import shortest
from short_map_test import compare
from step3_test import check_lock, practice_questions, rows
from train_map import FULL_MAP, INSTRUCTIONS, SHORT_MAP, load_model
from try_map import NotesClicker

NOTES = "f44a0e78510155eb4173eff75e0dd78e93f99511f617c40602feacad2634136e"      # fixed before this test, see step4_result.md
WAYS = {1: "no map", 3: "full map", 4: "short list", 5: "AI-only map"}


def rules(done):
    """The three rules, exactly as fixed before any training."""
    more = lambda a, b: 100 * sum(r[b]["finished"] - r[a]["finished"] for r in done) / len(done)
    time_ = lambda a: sum(r[a]["seconds"] for r in done)
    faster = round(100 * (1 - time_("way5") / time_("way1")), 6)     # rounded, so exactly 20 counts as 20
    checks = [("1. as good as the full map", more("way3", "way5") >= -5, f"{more('way3', 'way5'):+.1f} per 100, needs -5 or better"),
              ("2. really faster than no map", faster >= 20 and more("way1", "way5") >= -5,
               f"{faster:.0f}% less time, needs 20; {more('way1', 'way5'):+.1f} per 100, needs -5 or better"),
              ("3. worth the training", more("way4", "way5") >= 5, f"{more('way4', 'way5'):+.1f} per 100 against the short list, needs +5")]
    print("\nTHE RULES")
    for name, ok, why in checks:
        print(f"  {'PASS' if ok else 'MISS'}  {name}: {why}")
    print("ALL THREE PASS" if all(ok for _, ok, _ in checks) else "NOT ALL THREE, so this is not called a success")


def summary(done):
    groups = {"all": done, "Super User": [r for r in done if r["from"] == "Super User"],
              "Microsoft": [r for r in done if r["from"] == "Microsoft"], "search list": [r for r in done if r["from"] == "Windows search list"]}
    for name, g in groups.items():
        if not g:
            continue
        print(f"\n{name} ({len(g)})")
        for way, label in WAYS.items():
            w = [r[f"way{way}"] for r in g]
            mean = lambda k: sum(x[k] for x in w) / len(w)
            print(f"  way {way} ({label:11}): finished {sum(x['finished'] for x in w):3} = {100 * mean('finished'):.1f}% | clicks {mean('clicks'):.2f} | "
                  f"ran out {sum(not x['said_done'] for x in w)} | tokens {mean('tokens'):.0f} | most filled {max(x['fill'] for x in w)} | "
                  f"seconds {mean('seconds'):.3f} | seconds per pick {sum(x['seconds'] for x in w) / sum(len(x['picks']) for x in w):.3f}")
        for a in (3, 1, 4):
            print(f"  way 5 against way {a}: {compare(g, f'way{a}', 'way5')}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder, file, job = sys.argv[1], sys.argv[2], sys.argv[3]
    check_lock()
    if job == "test":
        out = Path(sys.argv[4])
        if out.exists():
            raise SystemExit(f"{out.name} already exists. The real test runs once.")
        if hashlib.sha256(Path(file).read_bytes()).hexdigest() != NOTES:
            raise SystemExit("These are not the notes that were fixed for this test.")
        questions = rows("questions.jsonl")
    else:
        questions = (practice_questions() + rows("practice_tasks.jsonl"))[-int(sys.argv[4]):]

    tok, model = load_model(folder)
    clickers = {1: t.Clicker(model, tok, INSTRUCTIONS), 3: t.Clicker(model, tok, FULL_MAP + INSTRUCTIONS),
                4: t.Clicker(model, tok, SHORT_MAP + INSTRUCTIONS), 5: NotesClicker(model, tok, file)}
    order = list(clickers)
    for way in order:                           # one warm-up task each, not counted
        t.do_task(clickers[way], "How do I turn on Game Mode?", "Gaming > Game Mode", way != 1)
    info = {"map_tokens": {way: clickers[way].read - clickers[1].read for way in order},
            "getting_ready_seconds": {way: round(clickers[way].seconds, 2) for way in order}, "card": torch.cuda.get_device_name(0)}
    print(info, flush=True)

    done = []
    for n, q in enumerate(questions):
        row = {k: q[k] for k in ("id", "from", "question", "answer")} | {"shortest": len(shortest(q["answer"]))}
        for i in range(4):                      # take turns going first
            way = order[(n + i) % 4]
            row[f"way{way}"] = t.do_task(clickers[way], q["question"], q["answer"], way != 1)
        done.append(row)
        if n % 50 == 49:
            print(n + 1, "tasks done", flush=True)
    if job == "test":
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(info) + "\n")
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)
    print(f"most graphics memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")
    summary(done)
    rules(done)


if __name__ == "__main__":
    main()
