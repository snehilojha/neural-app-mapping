"""Make questions.jsonl (kept) and crossed_out.jsonl from the two candidate files.

Each question was read once on 2026-12-29, before any model had answered.
A question is crossed out only if it is unclear or the page does not do what
it asks. See question_rules.md.
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
WANTED, PER_PAGE = 200, 10
MENTION = "the page is only mentioned in passing"
NOT_TASK = "does not ask where to change something"
DEEPER = "the setting is on a different page than the one named"
WORKAROUND = "only a workaround or repair, the page is not about this"
CROSSED_OUT = {
    "What operational factors and settings allow": NOT_TASK,
    "How do I install the Store package": MENTION,
    "How do I get rich image descriptions": MENTION,
    "How do I make captions easier to read": MENTION,
    "What is the difference between voice access": NOT_TASK,
    "How can I install Windows updates on metered": DEEPER,
    "How do I send us feedback": MENTION,
    "How to disable taskbar grouping": "the page controls snap groups, not taskbar grouping",
    "How do I hide the volume icon": "the answer says it cannot be done",
    "How do I pin the Recycle Bin": MENTION,
    "Windows 11 Taskbar Calendar only showing": WORKAROUND,
    "How to fix extremely slow Microsoft Store": DEEPER,
    "Windows 11 Taskbar disappears when switching": WORKAROUND,
    "How to remove the Control Center button": "the answer says it cannot be done",
    "Win11 Notepad Issues": "too vague",
    "How can I get rid of the File Explorer folder name": MENTION,
    "How to fix Windows 11 widgets not loading": WORKAROUND,
    "Surround sound on Windows 11": DEEPER,
    "Windows 11 PC wakes up after a short bit": WORKAROUND,
    "How to instruct Windows Update not to install": DEEPER,
    "Adding and removing items from Windows 11 Right": WORKAROUND,
    'How to resolve "server could not bind': WORKAROUND,
    "Non-integer mouse pointer scaling": "the answer says the page will not work for this",
    "Edit Windows 11 theme": MENTION,
}

UNCLEAR, TWO_PAGES = "unclear without seeing the answer", "fits two pages equally well"
WRONG_PAGE = "most people would mean a different page"
CROSSED_OUT_PHRASES = {
    "change cursor size": TWO_PAGES,
    "numeric percentage on or off": UNCLEAR,
    "positions for a short time": UNCLEAR,
    "turn on phone app settings": UNCLEAR,
    "turn off phone app settings": UNCLEAR,
    "sign-in screen settings": UNCLEAR,
    "Manage suggested apps": TWO_PAGES,
    "slow down pointer": TWO_PAGES,
    "control speed of pointer": TWO_PAGES,
    "phone privacy settings": UNCLEAR,
    "virtual desktop popup": UNCLEAR,
    "single channel audio": TWO_PAGES,
    "see my data": UNCLEAR,
    "view my data": UNCLEAR,
    "my device history": UNCLEAR,
    "your device history": UNCLEAR,
    "blue light filter": TWO_PAGES,
    "change the size of apps": TWO_PAGES,
    "turn off reader": UNCLEAR,
    "clear temp files": TWO_PAGES,
    "xbox one settings": UNCLEAR,
    "show notifications for": UNCLEAR,
    "microsoft defender antivirus": WRONG_PAGE,
    "show a warning message": UNCLEAR,
    "default installation settings": TWO_PAGES,
    "around the mouse pointer when i press the ctrl key": UNCLEAR,
    "make them a double click": UNCLEAR,
    "manage audio devices": TWO_PAGES,
    "gif panel settings": TWO_PAGES,
    "black and white": UNCLEAR,
    "use num pad": UNCLEAR,
    "use numeric keypad": UNCLEAR,
    "clipboard picker settings": WRONG_PAGE,
    "system volume settings": WRONG_PAGE,
    "caps lock key": TWO_PAGES,
    "force new window": UNCLEAR,
    "remap keyboard shortcuts": WRONG_PAGE,
    "task bar icons": WRONG_PAGE,
    "handoff phone settings": TWO_PAGES,
    "free up disk space": TWO_PAGES,
    "under the mouse pointer": UNCLEAR,
    "follow the caret": TWO_PAGES,
    "file explorer settings": WRONG_PAGE,
    "setting up my device": UNCLEAR,
    "easier to see by showing previous positions for a short time": UNCLEAR,
}


ACTIONS = set("""adjust allow change choose control get go hide improve pick read rebuild rename
reset save set share show toggle turn""".split())


def as_question(phrase):
    """Put a search phrase in a fixed question frame, without changing its words."""
    if phrase.split()[0].lower() in ACTIONS:
        return f"How do I {phrase}?"
    if phrase.lower().endswith(" settings"):
        return f"Where are the {phrase}?"
    return f"Where is the setting for {phrase}?"


def save(name, rows):
    with open(HERE / name, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def save_readable(kept):
    """The same list as questions.jsonl, laid out for a person to check."""
    lines = ["# The 200 test questions", "", "Put an x in front of the number of any that look wrong.", ""]
    for name, title in (("Microsoft", "From Microsoft's help pages"), ("Super User", "From real people on Super User"),
                        ("Windows search list", "From Windows' own Settings search list")):
        lines += [f"## {title}", ""]
        lines += [f"{r['id']}. {r['question']}  \n   **{r['answer']}**" for r in kept if r["from"] == name] + [""]
    (HERE / "questions_to_check.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    if (HERE / "questions_lock.json").exists():
        raise SystemExit("The 200 questions are locked (see question_rules.md), so this script no longer runs.")
    rows = [json.loads(line) for line in open(HERE / "candidates.jsonl", encoding="utf-8")]
    kept, crossed, used = [], [], set()
    for r in rows:
        start = next((s for s in CROSSED_OUT if r["question"].startswith(s)), None)
        if start:
            used.add(start)
            crossed.append({**r, "crossed_out_because": CROSSED_OUT[start]})
        else:
            kept.append({k: r[k] for k in ("from", "question", "answer", "source")})
    assert used == set(CROSSED_OUT), set(CROSSED_OUT) - used

    per_page, phrases = Counter(r["answer"] for r in kept), []
    for line in open(HERE / "search_candidates.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if len(kept) + len(phrases) == WANTED:
            break
        if per_page[r["answer"]] >= PER_PAGE:
            continue
        if r["question"] in CROSSED_OUT_PHRASES:
            crossed.append({**r, "crossed_out_because": CROSSED_OUT_PHRASES[r["question"]]})
            continue
        per_page[r["answer"]] += 1
        phrases.append({"from": r["from"], "question": as_question(r["question"]), "phrase": r["question"],
                        "answer": r["answer"], "source": r["source"]})
    kept += phrases
    kept = [{"id": n, **r} for n, r in enumerate(kept, 1)]
    save("questions.jsonl", kept)
    save("crossed_out.jsonl", crossed)
    save_readable(kept)
    print("kept", len(kept), "| crossed out", len(crossed), "| different pages", len({r["answer"] for r in kept}))
    print(dict(Counter(r["from"] for r in kept)), "| most for one page:", max(per_page.values()))


if __name__ == "__main__":
    main()
