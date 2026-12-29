"""A saved copy of Windows Settings that can be clicked through. The real app is never opened."""
import re
from collections import deque
from pathlib import Path

HERE = Path(__file__).parent
START = "Settings (start screen)"
UNKNOWN = "(not in our copy)"


def load():
    """Read settings_map.txt into {page: [(text on screen, button name, page it opens or None)]}."""
    raw, cur = {}, None
    for line in (HERE / "settings_map.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        if not line[0].isspace():
            cur = line
            raw[cur] = []
        else:
            raw[cur].append(line.strip()[2:])
    for page in list(raw):                      # main menu pages we never read, such as Bluetooth & devices
        raw.setdefault(page.split(" > ")[0], [])

    pages = {}
    for page, buttons in raw.items():
        pages[page] = []
        for b in buttons:
            name, arrow, goes = b.partition(" -> ")
            goes = goes.removesuffix(" (same name, not checked)")
            if not arrow:
                pages[page].append((b, None, None))
            elif goes == "(opens another window)":
                pages[page].append((f"{name} [opens another window]", None, None))
            else:
                pages[page].append((f"{name} [opens a page]", name, goes if goes in raw else UNKNOWN))
    for page in raw:                            # links the page paths prove, but the button lists miss
        parent, sep, name = page.rpartition(" > ")
        if sep and page not in [goes for _, _, goes in pages[parent]]:
            pages[parent].append((f"{name} [opens a page]", name, page))
    pages[START] = []
    return pages


PAGES = load()
MENU = sorted(p for p in PAGES if " > " not in p and p != START)


class Walk:
    """One task: where we are, what was clicked, and what can be clicked next."""

    def __init__(self):
        self.page, self.trail, self.visited, self.clicks, self.note = START, [], [START], 0, ""
        self.dead = set()                       # buttons that turned out not to open

    def options(self):
        found = {}
        for _, name, goes in PAGES[self.page]:
            if name and found.get(name, UNKNOWN) == UNKNOWN:
                found[name] = goes
        for name in MENU:
            found.setdefault(name, name)
        if self.trail:
            found["Back"] = self.trail[-1]
        # leave out clicks that would do nothing
        found = {n: g for n, g in found.items() if g != self.page and (self.page, n) not in self.dead}
        if self.page != START:
            found["Done"] = None
        return found

    def click(self, name):
        goes = self.options()[name]
        self.clicks += 1
        self.note = ""
        if goes == UNKNOWN:
            self.note = f'"{name}" is not in our copy. You are still on the same page.'
            self.dead.add((self.page, name))
            self.visited.append(f"{name} (did not open)")
            return
        if name == "Back":
            self.trail.pop()
        else:
            self.trail.append(self.page)
        self.page = goes
        self.visited.append(goes)

    def screen(self, only_changes=False):
        lines = [f"Page: {self.page}"]
        if only_changes:
            lines.append("Nothing on this page has changed since the map was made.")
        else:
            lines.append("Left menu: " + ", ".join(MENU))
            lines += ["- " + text for text, _, _ in PAGES[self.page]]
        return "\n".join(lines + [self.note] * bool(self.note))


def shortest(goal):
    """The fewest clicks from the start screen to a page, and which ones."""
    seen, queue = {START}, deque([(START, [])])
    while queue:
        page, path = queue.popleft()
        if page == goal:
            return path
        w = Walk()
        w.page = page
        for name, goes in w.options().items():
            if goes and goes != UNKNOWN and goes not in seen:
                seen.add(goes)
                queue.append((goes, path + [name]))
