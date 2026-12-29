"""Check the final result yourself. No graphics card and nothing to install: python check_results.py

It walks through the saved copy of Settings again with every click the model made, checks that each
click was possible and that the saved score is right, and works out the table and the rules again.
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "code"))
from settings_copy import Walk

WAYS = {"way1": "No map", "way4": "Short list", "way3": "Full text map", "way5": "AI-only map"}
MOST_CLICKS = 10


def load():
    lines = (HERE / "results" / "final_answers_32b.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines[1:]]             # the first line is about the run itself


def replay(picks, goal):
    """Click through the saved copy again. Gives what the score should be."""
    walk = Walk()
    for name in picks:
        assert name in walk.options(), f"{name} can't be clicked on {walk.page}"
        if name == "Done":
            return walk.page == goal, walk.clicks, walk.page
        if walk.clicks == MOST_CLICKS:
            break
        walk.click(name)
    return False, walk.clicks, walk.page


def compare(tasks, a, b):
    """How many more tasks b finishes than a, out of every 100, with the likely (95%) range."""
    d = [t[b]["finished"] - t[a]["finished"] for t in tasks]
    mean = sum(d) / len(d)
    spread = 1.96 * (sum((x - mean) ** 2 for x in d) / len(d) ** 2) ** 0.5
    return 100 * mean, 100 * (mean - spread), 100 * (mean + spread)


def main():
    lock = json.loads((HERE / "code" / "questions_lock.json").read_text(encoding="utf-8"))["sha256"]
    for name, print_ in lock.items():
        assert hashlib.sha256((HERE / "code" / name).read_bytes()).hexdigest() == print_, f"{name} was changed"
    tasks = load()
    for t in tasks:
        for way in WAYS:
            w = t[way]
            assert replay(w["picks"], t["answer"]) == (w["finished"], w["clicks"], w["ended_on"]), (t["id"], way)
    print(f"{len(tasks) * len(WAYS)} walks replayed, all match. The tasks and the map are the locked ones.\n")

    print(f"{'':15}finished  clicks  tokens read  seconds   (per task)")
    for way, label in WAYS.items():
        w = [t[way] for t in tasks]
        mean = lambda k: sum(x[k] for x in w) / len(w)
        print(f"{label:15}{sum(x['finished'] for x in w):4} of {len(w)}{mean('clicks'):7.2f}{mean('tokens'):13,.0f}{mean('seconds'):9.2f}")

    print("\nFinished, by where the tasks come from")
    for source in ("Super User", "Microsoft", "Windows search list"):
        g = [t for t in tasks if t["from"] == source]
        print(f"  {source} ({len(g)}): " + ", ".join(f"{label} {sum(t[way]['finished'] for t in g)}" for way, label in WAYS.items()))

    lost = [t["way5"] for t in tasks if not t["way5"]["finished"]]
    print(f"\nThe AI-only map failed {len(lost)}: {sum(x['said_done'] for x in lost)} times it stopped on the wrong page, "
          f"{sum(not x['said_done'] for x in lost)} times it ran out of clicks.")

    total = lambda way: sum(t[way]["seconds"] for t in tasks)
    less = round(100 * (1 - total("way5") / total("way1")), 6)
    full, none, short = (compare(tasks, way, "way5") for way in ("way3", "way1", "way4"))
    say = lambda c: f"{c[0]:+.1f} per 100 (likely {c[1]:+.1f} to {c[2]:+.1f})"
    print("\nThe three rules, fixed before training")
    for ok, text in [(full[0] >= -5, f"1. against the full map: {say(full)}, needs -5 or better"),
                     (less >= 20 and none[0] >= -5, f"2. against no map: {less:.0f}% less time, needs 20%; {say(none)}, needs -5 or better"),
                     (short[0] >= 5, f"3. against the short list: {say(short)}, needs +5")]:
        print("  PASS " if ok else "  MISS ", text)


if __name__ == "__main__":
    main()
