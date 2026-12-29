"""Draw how_it_works.svg and one_task.svg from the saved results. Nothing to install: python make_pictures.py"""
import json
from html import escape

from check_results import HERE, SEARCH, load
from settings_copy import MENU, PAGES, START, Walk

INK, SOFT, LINE, GREY, BLUE, ORANGE = "#191919", "#666666", "#d9d9d9", "#b3b3b3", "#257de0", "#eb6834"
CARD, PALE = "#f7f7f7", "#e9f2fd"
WIDTH, FONT = 860, "Segoe UI, system-ui, -apple-system, Helvetica, Arial, sans-serif"
TASK = 46                                       # the example in the README
SLOWER = 10                                     # one_task.svg plays this many times slower than it really was


def text(x, y, words, size=14, color=INK, weight=400, anchor="start", more=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}" {more}>{escape(words)}</text>'


def box(x, y, w, h, fill="#ffffff", edge=LINE, more=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="6" fill="{fill}" stroke="{edge}" {more}/>'


def arrow(x1, y1, x2, y2, color=SOFT):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2" marker-end="url(#tip)"/>'


def svg(height, title, body, style=""):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" role="img" font-family="{FONT}">',
        f"<title>{escape(title)}</title>",
        f'<defs><marker id="tip" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{SOFT}"/></marker></defs>',
        f"<style>{style}</style>" if style else "", f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>', *body, "</svg>"])


def shade(v, most):
    """Blue for numbers above zero, orange below, white at zero."""
    part, full = min(abs(v) / most, 1), (0x25, 0x7d, 0xe0) if v > 0 else (0xeb, 0x68, 0x34)
    return "#" + "".join(f"{round(255 + (c - 255) * part):02x}" for c in full)


def how_it_works(small, task):
    out = [text(24, 38, "How the AI-only map is made and used", 18, weight=600)]

    # 1. the app becomes a text map
    out += [text(24, 82, "1. Write the app down as text", 15, weight=600)]
    page = "Bluetooth & devices"
    out += [box(24, 98, 250, 178, CARD), text(40, 122, page, 14, weight=600)]
    out += [text(40, 146 + 19 * n, name, 13) + text(258, 146 + 19 * n, "›", 14, SOFT, anchor="end")
            for n, (_, name, _) in enumerate(PAGES[page])]
    out += [arrow(286, 187, 330, 187), box(342, 98, 494, 178, CARD)]
    lines = (HERE / "code" / "settings_map.txt").read_text(encoding="utf-8").splitlines()
    pages = sum(bool(l) and not l[0].isspace() for l in lines)
    at = lines.index("Bluetooth & devices > Mouse")
    out += [text(358, 122 + 18 * n, l if len(l) < 62 else l[:59] + "...", 12, INK if n else INK, 600 if l and not l[0].isspace() else 400,
                 more='font-family="Consolas, Menlo, monospace" xml:space="preserve"') for n, l in enumerate(lines[at:at + 8])]
    out += [text(358, 266, "...", 12, SOFT)]
    out += [text(24, 296, "A page of the app", 13, SOFT), text(342, 296, f"The text map: {pages} pages like this, about 10,240 tokens. You can read it.", 13, SOFT)]

    # 2. training
    y = 340
    step = small["practice_step"]
    best = [(n, p) for n, p in step["percent"].items() if p >= 1]
    out += [text(24, y, "2. Train 536 notes to do the same job", 15, weight=600),
            text(24, y + 22, f"A real practice task: “{step['question']}” What should it click first?", 13, SOFT)]
    for n, (who, has, color) in enumerate((("Qwen3 32B", "with the full text map", GREY), ("The same Qwen3 32B", "with only the 536 notes", BLUE))):
        top = y + 40 + n * 132
        out += [box(24, top, 250, 104, PALE if n else CARD, BLUE if n else LINE), text(40, top + 46, who, 14, weight=600), text(40, top + 67, has, 13),
                arrow(286, top + 52, 330, top + 52)]
        for k, (name, p) in enumerate(best):
            row = top + 4 + k * 25
            out += [text(470, row + 15, name, 13, anchor="end")]
            if n:
                out += [f'<rect x="480" y="{row}" width="{p * 2:.1f}" height="19" rx="3" fill="none" stroke="{BLUE}" stroke-width="1.5" stroke-dasharray="4 3"/>']
            else:
                out += [f'<rect x="480" y="{row}" width="{p * 2:.1f}" height="19" rx="3" fill="{GREY}"/>', text(488 + p * 2, row + 15, f"{p:.0f}%", 13)]
        out += [text(480 + best[0][1] * 2 + (12 if n else 48), top + 19, "its scores should become the same" if n else "how sure it is of each button", 13, SOFT)]
    out += [arrow(149, y + 172 - 24, 149, y + 172 - 4), text(24, y + 296, "Compare the two, nudge the notes a little, and repeat with thousands of practice steps. "
                                                       "The model itself never changes.", 13, SOFT)]

    # 3. using it
    y = 680
    grid = small["notes_piece"]["numbers"]
    most = sorted(abs(v) for note in grid for v in note)[int(len(grid) * len(grid[0]) * 0.97)]
    out += [text(24, y, "3. Give the model the notes instead of the text", 15, weight=600), box(24, y + 16, 400, 122, "#ffffff", BLUE)]
    out += [f'<rect x="{32 + 6 * a}" y="{y + 29 + 6 * b}" width="5.4" height="5.4" fill="{shade(v, most)}"/>' for a, note in enumerate(grid) for b, v in enumerate(note)]
    out += [text(24, y + 158, "A tiny real piece of the AI-only map. Each square is one number.", 13, SOFT),
            text(24, y + 176, "You can't read it, but the model can.", 13, SOFT)]
    clicks = [p for p in task["way5"]["picks"]]
    out += [arrow(436, y + 77, 476, y + 77), box(488, y + 16, 348, 122, CARD), text(504, y + 40, "Task", 13, SOFT), text(504, y + 58, task["question"][:36], 13),
            text(504, y + 75, task["question"][36:].strip(), 13), text(504, y + 101, "The model clicks", 13, SOFT),
            text(504, y + 121, " → ".join(clicks), 13, BLUE, 600), text(488, y + 158, "On each page it reads only the page name and", 13, SOFT),
            text(488, y + 176, "what changed, because it already knows the app.", 13, SOFT)]
    return svg(y + 200, "How the AI-only map is made and used. 1: the app is written down as text. 2: 536 notes are trained until the model scores each button "
               "the same with them as with the full text map. 3: the model gets the notes instead of the text.", out)


def one_task(task):
    # where every page sits: a column for each main page, its other pages as dots under it
    spot, column = {START: (146, 112)}, 82
    for n, main in enumerate(MENU):
        x = 24 + 40 + n * column
        spot[main] = (x, 196)
        for k, page in enumerate(p for p in PAGES if p.startswith(main + " > ")):
            spot[page] = (x - 24 + 16 * (k % 4), 224 + 16 * (k // 4))
    low = max(y for _, y in spot.values())

    ways, goal = {"way1": ORANGE, "way5": BLUE}, task["answer"]
    longest = max(task[w]["seconds"] for w in SEARCH if w != "way8")
    total = longest * SLOWER + 6                # then hold the end for 6 seconds
    style, moving = [], [0]

    def appear(start, end=None):
        """A class for something that shows up (or grows) between two real times, in seconds."""
        moving[0] += 1
        name, a = f"m{moving[0]}", 100 * start * SLOWER / total
        b = a + 0.4 if end is None else 100 * end * SLOWER / total
        hidden, shown = ("opacity:0", "opacity:1") if end is None else ("transform:scaleX(0)", "transform:scaleX(1)")
        style.append(f"@keyframes {name}{{0%,{a:.2f}%{{{hidden}}}{b:.2f}%,100%{{{shown}}}}}"
                     f".{name}{{animation:{name} {total:.2f}s linear infinite;{'' if end is None else 'transform-box:fill-box;transform-origin:left;'}}}")
        return f'class="{name}"'

    out = [text(24, 38, "One real task, on a map of the app", 18, weight=600),
           text(24, 62, f"“{task['question']}”", 14),
           text(24, 82, f"Every dot is a page of the saved Windows Settings. Slowed down {SLOWER} times, with the time spread evenly over the clicks.", 13, SOFT)]
    names = []                                  # drawn last, so the lines go behind them
    out += [text(162, 116, "Start", 13, SOFT)]
    for page, (x, y) in spot.items():
        head = page in MENU or page == START
        out.append(f'<circle cx="{x}" cy="{y}" r="{6 if head else 4}" fill="{SOFT if head else GREY}"/>')
        if page in MENU:
            words = page.split(" ")
            half = [" ".join(words[:-1]), words[-1]] if len(words) > 1 else ["", page]
            names += [text(x, 166 + 14 * k, w, 11.5, INK, anchor="middle", more='stroke="#ffffff" stroke-width="5" stroke-linejoin="round" paint-order="stroke"')
                      for k, w in enumerate(half) if w]
    gx, gy = spot[goal]

    lanes = []
    for lane, (way, color) in enumerate(ways.items()):
        w, walk, said = task[way], Walk(), []
        each = w["seconds"] / len(w["picks"])
        for n, pick in enumerate(w["picks"], 1):
            here, when = walk.page, n * each
            if pick == "Done":
                said.append(("Done" + (" ✓ right page" if walk.page == goal else " ✗ wrong page"), when, True))
                break
            walk.click(pick)
            opened = walk.page != here
            said.append((f"{n}. {pick}" + ("" if opened else " (did not open)"), when, False))
            if opened:
                (x1, y1), (x2, y2) = spot[here], spot[walk.page]
                bend = 0 if here in (START, *MENU) else (80 if x2 > x1 else 130)
                out.append(f'<g {appear(when)}><path d="M{x1},{y1} Q{(x1 + x2) / 2:.0f},{(y1 + y2) / 2 + bend:.0f} {x2},{y2}" fill="none" stroke="{color}" '
                           f'stroke-width="2.5" stroke-linecap="round"/><circle cx="{x2}" cy="{y2}" r="6" fill="{color}" stroke="#ffffff" stroke-width="1.5"/></g>')
        lanes.append((way, color, said))
    out += names + [f'<circle cx="{gx}" cy="{gy}" r="10" fill="none" stroke="{INK}" stroke-width="2"/>',
            f'<line x1="{gx + 7}" y1="{gy + 7}" x2="{gx + 24}" y2="{gy + 40}" stroke="{INK}"/>', text(gx + 28, gy + 48, "The right page: " + goal.split(" > ")[-1], 13, weight=600)]

    y = low + 48
    for way, color, said in lanes:
        out += [f'<circle cx="30" cy="{y - 5}" r="6" fill="{color}"/>', text(44, y, SEARCH[way], 14, weight=600)]
        x, row = 150, y
        for words, when, last in said:
            wide = sum(4 if c in "iljtfr.,() " else 11 if c in "mwMW&✓✗" else 7.6 for c in words) + 22
            if x + wide > WIDTH - 24:
                x, row = 150, row + 22
            out.append(text(x, row, words, 13, INK, 600 if last else 400, more=appear(when)))
            x += wide
        y = row + 34

    y += 12
    out += [text(24, y, "How long the model took on this task", 14, weight=600)]
    for n, way in enumerate(sorted((w for w in SEARCH if w != "way8"), key=lambda w: -task[w]["seconds"])):
        s, top = task[way]["seconds"], y + 16 + n * 28
        good = "right page" if task[way]["finished"] else "wrong page"
        out += [text(138, top + 14, SEARCH[way], 13, weight=600 if way == "way5" else 400, anchor="end"),
                f'<rect x="150" y="{top}" width="{s / longest * 500:.1f}" height="19" rx="3" fill="{ways.get(way, GREY)}" {appear(0, s)}/>',
                text(158 + s / longest * 500, top + 14, f"{s:.2f} s, {good}", 13, weight=600 if way == "way5" else 400, more=appear(s))]
    return svg(y + 16 + 4 * 28 + 16, f"One real task: {task['question']}. With no map the model wandered and stopped on the wrong page after {task['way1']['clicks']} clicks and "
               f"{task['way1']['seconds']:.2f} seconds. With the AI-only map it reached {goal} in {task['way5']['clicks']} clicks and {task['way5']['seconds']:.2f} seconds.",
               out, "@media (prefers-reduced-motion: no-preference){" + "".join(style) + "}")


def main():
    small = json.loads((HERE / "results" / "pictures.json").read_text(encoding="utf-8"))
    task = next(t for t in load("search_answers_32b.jsonl") if t["id"] == TASK)
    for name, picture in (("how_it_works.svg", how_it_works(small, task)), ("one_task.svg", one_task(task))):
        (HERE / name).write_text(picture + "\n", encoding="utf-8", newline="\n")
        print("saved", name, f"{len(picture) // 1024} KB")


if __name__ == "__main__":
    main()
