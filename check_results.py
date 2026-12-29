"""Check the results yourself. No graphics card and nothing to install: python check_results.py

It walks through the saved copy of Settings again with every click the model made, checks that each
click was possible and that the saved score is right, and works out the tables and the rules again.
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "code"))
from settings_copy import Walk

FIRST = {"way1": "No map", "way4": "Short list", "way3": "Full text map", "way5": "AI-only map"}
SEARCH = {"way8": "No help", "way1": "No map", "way3": "Full text map", "way7": "Search", "way5": "AI-only map"}
MOST_CLICKS = 10
GPU_PRICE = 2.69                                # dollars an hour for the A100


def load(name, skip=1):
    lines = (HERE / "results" / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines[skip:]]          # the first line is about the run itself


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


def check(tasks, ways):
    for t in tasks:
        for way in ways:
            w = t[way]
            assert replay(w["picks"], t["answer"]) == (w["finished"], w["clicks"], w["ended_on"]), (t["id"], way)
    return len(tasks) * len(ways)


def compare(tasks, a, b):
    """How many more tasks b finishes than a, out of every 100, with the likely (95%) range."""
    d = [t[b]["finished"] - t[a]["finished"] for t in tasks]
    mean = sum(d) / len(d)
    spread = 1.96 * (sum((x - mean) ** 2 for x in d) / len(d) ** 2) ** 0.5
    return 100 * mean, 100 * (mean - spread), 100 * (mean + spread)


def less_time(tasks, a, b):
    total = lambda way: sum(t[way]["seconds"] for t in tasks)
    return round(100 * (1 - total(b) / total(a)), 6)


def table(tasks, ways):
    print(f"{'':15}finished  clicks  tokens read  context fill  seconds   (per task)   GPU price per 1,000 tasks")
    for way, label in ways.items():
        w = [t[way] for t in tasks]
        mean = lambda k: sum(x[k] for x in w) / len(w)
        print(f"{label:15}{sum(x['finished'] for x in w):4} of {len(w)}{mean('clicks'):7.2f}{mean('tokens'):13,.0f}{mean('fill'):14,.0f}{mean('seconds'):9.2f}{'':15}${mean('seconds') / 3600 * GPU_PRICE * 1000:.2f}")
    for source in ("Super User", "Microsoft", "Windows search list"):
        g = [t for t in tasks if t["from"] == source]
        print(f"  {source} ({len(g)}): " + ", ".join(f"{label} {sum(t[way]['finished'] for t in g)}" for way, label in ways.items()))


def main():
    lock = json.loads((HERE / "code" / "questions_lock.json").read_text(encoding="utf-8"))["sha256"]
    for name, print_ in lock.items():
        assert hashlib.sha256((HERE / "code" / name).read_bytes()).hexdigest() == print_, f"{name} was changed"
    first, search = load("final_answers_32b.jsonl"), load("search_answers_32b.jsonl")
    print(f"{check(first, FIRST) + check(search, SEARCH):,} walks replayed, all match. The tasks and the map are the locked ones.")
    same = sum(a[w]["picks"] == b[w]["picks"] for a, b in zip(first, search) for w in ("way1", "way3", "way5"))
    print(f"The three ways that are in both tests made the same clicks in {same} of {3 * len(first)} walks.")
    say = lambda c: f"{c[0]:+.1f} per 100 (likely {c[1]:+.1f} to {c[2]:+.1f})"
    passed = lambda ok: "  PASS " if ok else "  MISS "

    print("\nTEST 1: is the map as good as the full text, and worth training?")
    table(first, FIRST)
    full, none, short = (compare(first, way, "way5") for way in ("way3", "way1", "way4"))
    less = less_time(first, "way1", "way5")
    print(passed(full[0] >= -5), f"1. against the full map: {say(full)}, needs -5 or better")
    print(passed(less >= 20 and none[0] >= -5), f"2. against no map: {less:.0f}% less time, needs 20%; {say(none)}, needs -5 or better")
    print(passed(short[0] >= 5), f"3. against the short list: {say(short)}, needs +5")

    print("\nTEST 2: is it worth it against a simple search?")
    table(search, SEARCH)
    a = compare(search, "way7", "way5")
    word = "the map is better" if a[1] > 0 else "search is better" if a[2] < 0 else "can't tell them apart"
    print(f"  A. against search: {say(a)}: {word}")
    print("  B. less time than: " + ", ".join(f"{SEARCH[w].lower()} {less_time(search, w, 'way5'):.0f}%" for w in ("way7", "way3", "way1")))
    print(f"  C. against no help: {say(compare(search, 'way8', 'way5'))}")

    print("\nMORE ABOUT TEST 2")
    fixed = {way: sum(t[way]["finished"] for t in search) for way in SEARCH}
    for way in SEARCH:                                          # the locked answer of task 32 is wrong, see the README
        t = search[31]
        fixed[way] += replay(t[way]["picks"], "Bluetooth & devices > Keyboard")[0] - t[way]["finished"]
    print("  with the wrong answer of task 32 fixed: " + ", ".join(f"{SEARCH[w]} {n}" for w, n in fixed.items()))
    lost = [t["way5"] for t in search if not t["way5"]["finished"]]
    print(f"  the AI-only map failed {len(lost)}: {sum(x['said_done'] for x in lost)} times it stopped on the wrong page, {sum(not x['said_done'] for x in lost)} times it ran out of clicks")
    out = [t["way1"]["picks"] for t in search if not t["way1"]["said_done"]]
    print(f"  no map ran out of clicks {len(out)} times, and clicked something twice or more in {sum(any(p != 'Back' and x.count(p) > 1 for p in x) for x in out)} of those")
    print(f"  more finished than with no map: full text map {say(compare(search, 'way1', 'way3'))}, search {say(compare(search, 'way1', 'way7'))}")
    both = [t for t in search if t["way1"]["finished"] and t["way5"]["finished"]]
    print(f"  on the {len(both)} tasks that both no map and the AI-only map finished: {less_time(both, 'way1', 'way5'):.0f}% less time")

    goals = {t["id"]: t["answer"] for t in map(json.loads, (HERE / "practice_data" / "tasks.jsonl").read_text(encoding="utf-8").splitlines())}
    held, ways = load("held_back/end.jsonl", 0), ("short list", "AI-only map", "full map")
    n = check([t | {"answer": goals[t["id"]]} for t in held], ways)
    print(f"\nON {len(held)} HELD-BACK PRACTICE TASKS ({n} walks replayed, all match)")
    for name, g in (("all", held), ("never used to pick the best notes", [t for t in held if not t["watched"]])):
        print(f"  {name} ({len(g)}): " + ", ".join(f"{w} {sum(t[w]['finished'] for t in g)}" for w in ways))


if __name__ == "__main__":
    main()
