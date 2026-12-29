"""Pick test phrases from Windows' own Settings search list.

Run:   python collect_search_phrases.py <list.json from export_search_list.ps1>

Follows the "Third source" part of question_rules.md. Writes the phrases, in
the order they must be read, to search_candidates.jsonl.
"""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from build_map import ENDINGS, clean_path

HERE = Path(__file__).resolve().parent
SEED = 2026


def words(text):
    return re.sub(r"[\W_]+", " ", text.lower()).strip()


def pages_by_button():
    """For each button ID, the pages where it was seen."""
    seen = defaultdict(set)
    for line in (HERE / "raw_pages.jsonl").read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        items = record["items"] if isinstance(record["items"], list) else [record["items"]]
        for item in items if record["status"] == "ok" else []:
            if item["id"] != "settingPagesList":
                for button in (item["id"], ENDINGS.sub("", item["id"])):
                    seen[button].add(clean_path(record["path"]))
    return seen


def link_buttons():
    """Buttons that only open another page. The setting is not on this page."""
    ids = re.findall(r'"id": ?"(\w+)_ButtonEntityItem"', (HERE / "raw_pages.jsonl").read_text(encoding="utf-8"))
    return set(ids) | {f"{i}_ButtonEntityItem" for i in ids}


def main(list_file):
    entries = json.loads(Path(list_file).read_text(encoding="utf-8"))
    seen, why = pages_by_button(), Counter()

    codes = defaultdict(set)
    for entry in entries:
        for phrase in entry["phrases"].split(";"):
            codes[words(phrase)].add(entry["page_code"])

    by_page, used, rng = defaultdict(list), set(), random.Random(SEED)
    for entry in entries:
        pages = set().union(*(seen.get(b, set()) for b in entry["buttons"]))
        if len(pages) != 1:
            why["button seen on no page" if not pages else "button seen on several pages"] += 1
            continue
        page = pages.pop()
        name = words(page.split(" > ")[-1])
        good = []
        for phrase in (p.strip() for p in entry["phrases"].split(";")):
            plain = words(phrase)
            if len(plain.split()) >= 3 and name not in plain and len(codes[plain]) == 1 and plain not in used:
                good.append(phrase)
        if not good:
            why["no phrase passed the rules"] += 1
            continue
        phrase = rng.choice(sorted(good))
        used.add(words(phrase))
        by_page[page].append({"from": "Windows search list", "question": phrase, "answer": page,
                              "source": next(b for b in entry["buttons"] if b in seen), "title": entry["title"]})

    pages = sorted(by_page)
    rng.shuffle(pages)
    for page in pages:
        rng.shuffle(by_page[page])
    order = [by_page[p][turn] for turn in range(10) for p in pages if turn < len(by_page[p])]
    links = link_buttons()
    why["button only links to another page"] = sum(q["source"] in links for q in order)
    order = [q for q in order if q["source"] not in links]
    with open(HERE / "search_candidates.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(q, ensure_ascii=False) + "\n" for q in order)
    print("entries:", len(entries), "| passed:", sum(map(len, by_page.values())), "| pages:", len(pages), "| in reading order:", len(order))
    for reason, count in why.most_common():
        print(f"  left out {count:>5}  {reason}")


if __name__ == "__main__":
    main(sys.argv[1])
