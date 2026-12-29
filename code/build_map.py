"""Turn raw_pages.jsonl into settings_map.txt, a map a person can read.

Run:   python build_map.py

For every page it lists what is on it, and where each button leads.
Nothing is made up: if we did not see where a button leads, it says so.
"""
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = {"ToggleSwitch": "switch", "ComboBox": "choice", "CheckBox": "tick box",
         "RadioButton": "option", "Slider": "slider", "TextBox": "text box",
         "Button": "button", "GridView": "choice"}
ENDINGS = re.compile(r"_(ButtonEntityItem|EntityItem\w*|ToggleSwitch|ComboBox|CheckBox|"
                     r"RadioButton|Slider|TextBox|Button|HyperlinkButton)$")
OTHER_WINDOW = re.compile(r"XLinks|_CPL_")
# Parts of a name that change from day to day, so they are not layout.
CHANGING = [re.compile(r"(?<=^Clean up) [\d.,]+ \w+ of"), re.compile(r"\. \d+ selected$"),
            re.compile(r",? [\d.,]+ [KMGT]B out of .*$"), re.compile(r", \d+ available$"),
            re.compile(r" \(\d+\)$"), re.compile(r": \d+$"), re.compile(r"\. Status: .*$"),
            re.compile(r" (Actions recommended|Action needed|No actions? needed)$"),
            re.compile(r"(?<=^Background) Windows spotlight$|(?<=^Color) Custom color$|"
                       r"(?<=^Sounds) Windows Default$|(?<=^Mouse cursor) Windows Default$")]
# Real words with a capital in the middle, so they are not mistaken for two
# pieces of text stuck together.
ONE_WORD = {"AutoPlay", "OneDrive", "BitLocker", "ClearType", "PowerShell", "DirectX",
            "HyperTerminal", "PowerToys", "PlayReady", "TrueColor"}


def clean_path(path):
    """Settings hides the start of long paths behind a "More" button."""
    return path.removeprefix("More > ")


def clean_name(name):
    """Some rows glue the title and its description together. Keep the title."""
    for glued in re.finditer(r"(?<=[a-z)])(?=[A-Z][a-z]* )", name):
        cut = glued.start()
        word = re.search(r"\w*$", name[:cut]).group() + re.match(r"\w*", name[cut:]).group()
        if word not in ONE_WORD and len(name[cut:].split()) >= 4:
            name = name[:cut]
            break
    name = name.strip().rstrip(".")
    for value in CHANGING:
        name = value.sub("", name)
    if len(name) > 90:
        name = re.split(r"(?<=[a-z])\. ", name)[0]
    return name.strip(" ,").rstrip(".")


def kind_of(item):
    if item["class"] == "SubPage":
        return "page"
    if item["type"] == "Group":
        if not item["id"].endswith("ButtonEntityItem"):
            return "row"
        return "window" if OTHER_WINDOW.search(item["id"]) else "page"
    if item["type"] == "Hyperlink":
        return "window" if OTHER_WINDOW.search(item["id"]) else None
    return KINDS.get(item["class"])


def page_items(raw):
    """List of (kind, name), joining a row with the control that sits in it."""
    found = []
    items = [(kind_of(i), clean_name(i["name"]), ENDINGS.sub("", i["id"])) for i in raw]
    items = [i for i in items if i[0] and i[1]]
    for n, (kind, name, stem) in enumerate(items):
        if kind == "row":
            inside = [i for i in items[n + 1:] if i[2] == stem and i[0] != "row"]
            if inside:
                continue
            kind = "section"
        elif kind == "button":
            row = [i for i in items[:n] if i[2] == stem and i[0] == "row"]
            if row and row[-1][1] != name:
                name = f"{row[-1][1]}: {name}"
        if (kind, name) not in found:
            found.append((kind, name))
    return found


def where_to(path, name, paths):
    """Where a button leads. A sub-page of this page is certain, because Settings
    shows that path itself. Otherwise the only page with the same name is a guess."""
    if f"{path} > {name}" in paths:
        return f"{path} > {name}"
    same_name = [p for p in paths if p.split(" > ")[-1] == name and p != path]
    return f"{same_name[0]} (same name, not checked)" if len(same_name) == 1 else "(not checked)"


def build(records):
    """All pages, with the buttons from every time the page was read."""
    pages = {}
    for r in records:
        if r["status"] == "ok":
            items = pages.setdefault(clean_path(r["path"]), [])
            items += [i for i in page_items(r["items"]) if i not in items]
    return dict(sorted(pages.items()))


def as_text(pages):
    lines = []
    for path, items in pages.items():
        lines.append(path)
        for kind, name in items:
            if kind == "page":
                lines.append(f"  - {name} -> {where_to(path, name, pages)}")
            elif kind == "window":
                lines.append(f"  - {name} -> (opens another window)")
            else:
                lines.append(f"  - {name} [{kind}]")
        lines.append("")
    return "\n".join(lines)


def main():
    with open(HERE / "raw_pages.jsonl", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]
    for r in records:
        if isinstance(r["items"], dict):
            r["items"] = [r["items"]]
    pages = build(records)
    text = as_text(pages)
    (HERE / "settings_map.txt").write_text(text, encoding="utf-8", newline="\n")

    print("links tried:", len(records), dict(Counter(r["status"] for r in records)))
    print("pages in the map:", len(pages), "| with nothing on them:", sum(not i for i in pages.values()))
    print("items:", dict(Counter(kind for items in pages.values() for kind, _ in items)))
    unknown, guess = text.count("-> (not checked)"), text.count("(same name, not checked)")
    window = text.count("(opens another window)")
    print("buttons that lead somewhere:", text.count(" -> "), "| certain:",
          text.count(" -> ") - unknown - guess - window, "| same name only:", guess,
          "| not checked:", unknown, "| another window:", window)
    print("words in the map:", len(text.split()))


if __name__ == "__main__":
    main()
