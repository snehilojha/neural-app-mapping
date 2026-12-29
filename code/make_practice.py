"""Program 1 of 4. The model writes practice tasks from our map.

    python make_practice.py write <model folder> <file for everything it writes> [only the first N buttons]
    python make_practice.py sort <that file> <output folder>          needs no graphics card

Only settings_map.txt is shown to the model. The 200 test tasks are opened here for one
reason: to throw out any practice task that is worded like one of them.
"""
import json, os, random, re, sys
from collections import Counter
from pathlib import Path

os.environ["HF_HUB_OFFLINE"], os.environ["USE_HUB_KERNELS"] = "1", "NO"
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from settings_copy import PAGES, START
from step3_test import check_lock, practice_questions, rows

ASK = ('In the Windows 11 Settings app, the page "{page}" has this on it: {thing}.\n{others}'
       "Write 3 requests from 3 different people who need exactly this. Use everyday words, and don't mention "
       "the name of the page.\n"
       "Line 1: a question.\n"
       "Line 2: a short phrase of 2 to 6 words, like something typed into a search box.\n"
       "Line 3: a sentence about what the person wants or what is bothering them, without using the name of the button.\n"
       "Write only the 3 lines, with no numbers or labels.")
STYLES = ["question", "short phrase", "need"]
FILLER = set("""how do does did i can could you where what which is are the a an to my on off in of for and or it its
    with when while turn change set use find see open get make this that from at by be me please want need show pc
    computer windows laptop device setting enable disable switch stop start allow adjust manage choose would like so
    if up out have has am not don't dont i'm go way let help""".split())


def core(text):
    """The words that carry the meaning: 'How do I turn on Mono audio?' -> {mono, audio}"""
    words = re.findall(r"[a-z0-9']+", text.lower())
    words = [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in words]
    return frozenset(w for w in words if w not in FILLER)


def too_close(a, b):
    """True if at least 6 out of 10 of the meaning words are shared."""
    return len(a & b) >= 0.6 * len(a | b)


def things():
    """Every page, and every button that does not just lead to another page."""
    for page, buttons in PAGES.items():
        if page == START:
            continue
        yield page, "the page itself, for everything about " + page.split(" > ")[-1]
        for text, _, goes in buttons:
            if goes is None:
                yield page, text


def write(folder, out, limit):
    tok = AutoTokenizer.from_pretrained(folder, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(folder, dtype=torch.bfloat16, device_map={"": 0}).eval()

    items, prompts = list(dict.fromkeys(things()))[:limit], []
    for page, thing in items:
        others = [t for p, t in things() if p == page and t != thing and not t.startswith("the page itself")][:8]
        others = f"The page also has: {'; '.join(others)}.\n" if others else ""
        prompts.append(tok.apply_chat_template([{"role": "user", "content": ASK.format(page=page, thing=thing, others=others)}],
                                               tokenize=False, add_generation_prompt=True, enable_thinking=False))
    written = []
    for i in range(0, len(items), 32):
        batch = tok(prompts[i:i + 32], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        with torch.inference_mode():
            r = model.generate(**batch, max_new_tokens=90, do_sample=False, temperature=None, top_p=None, top_k=None)
        for (page, thing), reply in zip(items[i:], tok.batch_decode(r[:, batch.input_ids.shape[1]:], skip_special_tokens=True)):
            lines = [re.sub(r"^\W*(line )?\d*[.):]?\s*((a )?(question|short phrase|phrase|sentence):\s*)?", "", l, flags=re.I).strip().strip('"') for l in reply.splitlines() if l.strip()]
            written += [{"question": l, "answer": page, "thing": thing, "style": style}
                        for l, style in zip(lines, STYLES) if 8 <= len(l) <= 160]
    out.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in written), encoding="utf-8")
    print(f"{len(items)} pages and buttons, {len(written)} tasks written")


def sort(raw, out):
    check_lock()
    out.mkdir(exist_ok=True)
    written = [json.loads(line) for line in open(raw, encoding="utf-8")]

    # throw out copies, empty ones, and anything close to the 200 or to the 39 tasks we try things on
    keep_away = [core(q["question"]) for q in rows("questions.jsonl") + practice_questions() + rows("practice_tasks.jsonl")]
    keep_away += [core(r["phrase"]) for r in rows("questions.jsonl") if r.get("phrase")]
    kept, seen, dropped = [], set(), {"no meaning words": 0, "copy": 0, "close to a test task": 0}
    for t in written:
        c = core(t["question"])
        if not c:
            dropped["no meaning words"] += 1
        elif c in seen:
            dropped["copy"] += 1
        elif any(too_close(c, k) for k in keep_away):
            dropped["close to a test task"] += 1
        else:
            seen.add(c)
            kept.append(t)

    # hold back one in ten, and don't practice on anything close to those either
    random.Random(1).shuffle(kept)
    n = len(kept) // 10
    held, rest = kept[:n], kept[n:]
    held_cores = [core(t["question"]) for t in held]
    train = [t for t in rest if not any(too_close(core(t["question"]), h) for h in held_cores)]
    dropped["close to a held-back task"] = len(rest) - len(train)

    with open(out / "tasks.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for i, (t, h) in enumerate([(t, False) for t in train] + [(t, True) for t in held]):
            f.write(json.dumps({"id": i, "held_back": h} | t, ensure_ascii=False) + "\n")
    print("styles kept:", dict(Counter(t["style"] for t in train)))
    print(f"{len(written)} tasks written, thrown out: {dropped}")
    print(f"kept {len(train)} to practice on and {len(held)} held back; "
          f"{len({t['answer'] for t in train})} of {len(PAGES) - 1} pages have practice")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "write":
        write(sys.argv[2], Path(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None)
    else:
        sort(Path(sys.argv[2]), Path(sys.argv[3]))
