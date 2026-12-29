"""Turn saved help texts into test questions, following question_rules.md.

Run:   python -I collect_questions.py <Microsoft folder> <Super User folder>

Microsoft:  the question is a heading, the answer is the path written under it.
Super User: the question is the title, the answer is the path in the best answer.
Every question that passes goes to candidates.jsonl, to be read by a person.
"""
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERBS = set("""access activate add adjust allow apply archive assign block calibrate change check
choose clean clear configure connect control copy create customize delete detect disable disconnect
display download edit enable find fix free get hide identify install join keep lock make manage
modify move mute open optimize pair pause personalize pin play prevent project read rearrange record
reduce reinstall remove rename repair replace reset resize restart restore resume return rotate run
save scan schedule see select send set share show sign silence snap sort speed start stop switch sync
test translate troubleshoot turn type uninstall unpin unlock update use verify view""".split())
QUESTION = re.compile(r"^(how|where|what|why|can|which|when|do|does|is|are|should)\b.*\?$", re.I)
BLOCK = re.compile(r"<(h[1-4])\b[^>]*>(.*?)</\1>", re.S | re.I)


def plain(fragment):
    text = html.unescape(re.sub(r"<[^>]+>", " ", fragment)).replace("\u200b", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def map_pages():
    """Pages in the map, and for each one the sub-pages we could not read."""
    pages, unread = {}, {}
    for line in (HERE / "settings_map.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith(" "):
            path = line.strip()
            pages[path.lower()], unread[path] = path, set()
        elif line.endswith("-> (not checked)"):
            unread[path].add(line[4:].split(" -> ")[0].strip().lower())
    return pages, unread


def settings_paths(section):
    """Every "Settings > A > B" in a section, as lists of names."""
    found = []
    for piece in re.split(r"</(?:p|li|td|h\d)>|<li\b|<p\b", section):
        text = plain(piece)
        for m in re.finditer(r"\bSettings\b(?: app)?\s*>\s*", text):
            steps, rest = [], text[m.end():]
            marked = [plain(b) for b in re.findall(r"<(?:strong|b)\b[^>]*>(.*?)</(?:strong|b)>", piece, re.S)]
            names = sorted({n.strip(" >.,") for b in marked for n in b.split(">") if n.strip(" >.,")}, key=len, reverse=True)
            while rest:
                hit = next((n for n in names if rest.lower().startswith(n.lower())), None)
                if not hit:
                    break
                steps.append(hit)
                rest = rest[len(hit):].lstrip()
                if not rest.startswith(">"):
                    break
                rest = rest[1:].lstrip()
            if steps:
                found.append(steps)
    return found


def same_spelling(text):
    """One spelling for the same thing, so "Colours" finds "Colors"."""
    text = re.sub(r"\s*(?:-+>|=+>|→|⇒|⟶|➔|➜|➝|›|»|▸|>)\s*", " > ", text.lower())
    for a, b in ((" and ", " & "), ("personalisation", "personalization"), ("colours", "colors")):
        text = text.replace(a, b)
    return text


STEP = r"[\"'”’\])]*\s*(?:>|,|\||:|/|-)\s*[\"'“‘\[(]*"
START = re.compile(r"\bsettings\b(?: app)?(?: \((?:win|windows)[^)]{0,12}\))?" + STEP)


def typed_paths(text, pages, unread):
    """Pages named in "Settings > ..." paths that people typed as plain text.

    People also write "Settings, System, Display". That only counts when the
    next word is a real menu name, so normal sentences are not taken for paths.
    """
    children = {}
    for page in pages.values():
        names = page.split(" > ")
        for n in range(len(names)):
            children.setdefault(" > ".join(names[:n]), {})[same_spelling(names[n])] = " > ".join(names[:n + 1])
    children[""]["accounts"] = "Accounts"
    for m in START.finditer(text):
        rest, here = text[m.end():], ""
        arrow = ">" in m.group()
        while True:
            names = children.get(here, {})
            name = max((n for n in names if re.match(re.escape(n) + r"(?!\w)", rest)), key=len, default=None)
            if name is None:
                break
            here, rest = names[name], rest[len(name):]
            step = re.match(STEP, rest)
            arrow = bool(step) and ">" in step.group()
            if not step:
                break
            rest = rest[step.end():]
        if not here:
            if arrow:
                yield None, "page not in our map"
        elif here.lower() not in pages:
            yield None, "page not in our map"
        elif any(re.match(re.escape(n) + r"(?!\w)", rest) for n in unread.get(here, ()) if n):
            yield None, "leads to a page we could not read"
        elif " > " not in here and here != "Windows Update":
            yield None, "page not in our map" if arrow else "only a main menu page"
        else:
            yield here, None


def best_answer(question):
    answers = question.get("answers", [])
    accepted = [a for a in answers if a["answer_id"] == question.get("accepted_answer_id")]
    if accepted:
        return accepted[0]
    top = max(answers, key=lambda a: a["score"], default=None)
    return top if top and top["score"] >= 2 else None


def from_superuser(folder, pages, unread, why):
    for file in sorted(folder.glob("w11_*.json"), key=lambda f: int(f.stem[4:])):
        for q in json.loads(file.read_text(encoding="utf-8"))["items"]:
            answer = best_answer(q)
            if not answer:
                why["no accepted or well-voted answer"] += 1
                continue
            text = same_spelling(plain(answer["body"]))
            found = list(typed_paths(text, pages, unread))
            if not found:
                why["no Settings path in the answer"] += 1
                continue
            bad = next((reason for page, reason in found if not page), None)
            if bad:
                why[bad] += 1
            elif len({page for page, _ in found}) > 1:
                why["paths to different pages"] += 1
            else:
                at = text.find("settings > ")
                yield {"question": plain(q["title"]), "answer": found[0][0], "source": q["link"],
                       "words_around_path": text[max(0, at - 160):at + 200]}


def answer_for(steps, pages, unread):
    """Longest start of the path that is a page in the map, with the reason if none."""
    names = [s.replace("&amp;", "&").strip() for s in steps]
    for n in range(len(names), 0, -1):
        path = pages.get(" > ".join(names[:n]).lower())
        if path:
            if n == 1 and len(names) > 1:
                return None, "page not in our map"
            if n == 1 and path != "Windows Update":
                return None, "only a main menu page"
            if n < len(names) and names[n].lower() in unread[path]:
                return None, "leads to a page we could not read"
            return path, None
    return None, "page not in our map"


def as_question(heading):
    if QUESTION.match(heading):
        return heading
    first = heading.split(" ")[0].lower().strip(":,")
    if first in VERBS and len(heading.split()) >= 2:
        return f"How do I {heading[0].lower()}{heading[1:].rstrip('.:')}?"
    return None


def from_article(text, source, pages, unread, why):
    main = re.search(r"<main\b.*?</main>", text, re.S)
    body = re.sub(r"<(script|style)\b.*?</\1>", "", main.group() if main else "", flags=re.S)
    heads = list(BLOCK.finditer(body))
    for n, head in enumerate(heads):
        title = plain(head.group(2))
        section = body[head.end():heads[n + 1].start() if n + 1 < len(heads) else len(body)]
        paths = settings_paths(section)
        if not paths:
            why["no Settings path under the heading"] += 1
            continue
        question = as_question(title)
        if not question:
            why["heading is not something to do"] += 1
            continue
        if re.search(r"windows 10", title, re.I) or (re.search(r"windows 10", section, re.I) and not re.search(r"windows 11", section, re.I)):
            why["only for Windows 10"] += 1
            continue
        answers = [answer_for(p, pages, unread) for p in paths]
        bad = next((reason for page, reason in answers if not page), None)
        if bad:
            why[bad] += 1
        elif len({page for page, _ in answers}) > 1:
            why["paths to different pages"] += 1
        else:
            yield {"question": question, "answer": answers[0][0], "source": source,
                   "words_around_path": plain(section)[:360]}


def main(microsoft, superuser):
    pages, unread = map_pages()
    urls = dict(line.split(" ", 1) for line in (microsoft / "urls.txt").read_text().splitlines())

    def articles(why):
        for file in sorted((microsoft / "pages").glob("*.html")):
            text = file.read_text(encoding="utf-8", errors="replace")
            yield from from_article(text, urls[file.stem].strip(), pages, unread, why)

    seen, kept = set(), []
    for name, questions in (("Microsoft", articles), ("Super User", lambda why: from_superuser(superuser, pages, unread, why))):
        why, count = Counter(), 0
        for q in questions(why):
            key = re.sub(r"\W+", " ", q["question"].lower()).strip()
            if key in seen:
                why["repeat"] += 1
                continue
            seen.add(key)
            count += 1
            kept.append({"from": name, **q})
        print(f"{name}: {count} passed")
        for reason, number in why.most_common():
            print(f"  left out {number:>5}  {reason}")
    print("different pages:", len({q["answer"] for q in kept}))
    with open(HERE / "candidates.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps({"id": n, **q}, ensure_ascii=False) + "\n" for n, q in enumerate(kept, 1))
    print("saved", len(kept), "questions to candidates.jsonl")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
