"""Pick the wording for the clicking test, on practice tasks only.
Fixed rule: the most finished tasks added up over all three ways. If equal, the shorter wording."""
import sys, time
import torch
import clicking_test as t
from step3_test import practice_questions, rows

sys.stdout.reconfigure(encoding="utf-8")
tasks = practice_questions() + rows("practice_tasks.jsonl")
tok = t.AutoTokenizer.from_pretrained(t.MODEL)
model = t.AutoModelForCausalLM.from_pretrained(t.MODEL, dtype=torch.bfloat16).to("cuda").eval()
map_text = (t.HERE / "settings_map.txt").read_text(encoding="utf-8")
for number, (instructions, ending) in t.WORDINGS.items():
    start, t.ENDING = time.time(), ending
    plain = t.Clicker(model, tok, instructions)
    mapped = t.Clicker(model, tok, t.MAP_INTRO + map_text + "\n\n" + instructions)
    total, parts = 0, []
    for way, clicker in ((1, plain), (2, mapped), (3, mapped)):
        w = [t.do_task(clicker, q["question"], q["answer"], way == 3) for q in tasks]
        done = sum(x["finished"] for x in w)
        total += done
        parts.append(f"way {way}: finished {done}, on the right page at some point {sum(x['reached'] for x in w)}, "
                     f"clicks {sum(x['clicks'] for x in w) / len(w):.1f}")
    print(f"wording {number}: {total} finished in all ({len(tasks)} tasks, 3 ways) | " + " | ".join(parts) + f" | {time.time() - start:.0f} s", flush=True)
    del plain, mapped, clicker
    torch.cuda.empty_cache()
