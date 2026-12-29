"""Draw chart.svg from the saved answers. Nothing to install: python make_chart.py"""
from check_results import HERE, SEARCH as WAYS, load

INK, SOFT, LINE, GREY, BLUE = "#191919", "#666666", "#d9d9d9", "#b3b3b3", "#257de0"
WIDTH, TOP, ROW, BAR = 860, 118, 42, 22
PANELS = [("Tasks finished, out of 200", "more is better", 150, 270, 200, lambda w: sum(x["finished"] for x in w), "{:.0f}"),
          ("Seconds per task", "less is better", 540, 230, 1.2, lambda w: sum(x["seconds"] for x in w) / len(w), "{:.2f}")]


def text(x, y, words, size=14, color=INK, weight=400, anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{words}</text>'


def bar(x, y, length, color):
    """Square at the start line, rounded at the end."""
    r = 4
    return (f'<path d="M{x},{y} h{length - r:.1f} a{r},{r} 0 0 1 {r},{r} v{BAR - 2 * r} a{r},{r} 0 0 1 -{r},{r} h-{length - r:.1f} z" fill="{color}"/>')


def main():
    tasks = load("search_answers_32b.jsonl")
    height = TOP + ROW * len(WAYS) + 44
    title = "About as many tasks finished as search or the full map, in much less time"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" role="img" '
           f'font-family="Segoe UI, system-ui, -apple-system, Helvetica, Arial, sans-serif">', "TITLE",
           f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>', text(24, 38, title, 18, weight=600)]
    said = []
    for heading, hint, left, wide, most, value, look in PANELS:
        out.append(text(left, 82, heading, 14, weight=600))
        out.append(text(left, 101, hint, 12, SOFT))
        for n, (way, label) in enumerate(WAYS.items()):
            y, v = TOP + n * ROW, value([t[way] for t in tasks])
            ours = way == "way5"
            out.append(bar(left, y, wide * v / most, BLUE if ours else GREY))
            out.append(text(left + wide * v / most + 8, y + 16, look.format(v), 14, weight=600 if ours else 400))
            if left == PANELS[0][2]:
                out.append(text(left - 12, y + 16, label, 14, weight=600 if ours else 400, anchor="end"))
            said.append(f"{label}: {look.format(v)}")
        out.append(f'<line x1="{left}" y1="{TOP - 8}" x2="{left}" y2="{TOP + ROW * len(WAYS) - 12}" stroke="{LINE}"/>')
    out.append(text(24, height - 16, "Qwen3 32B on one A100, 200 locked tasks in a saved copy of Windows Settings. Seconds are the model's own time.", 12, SOFT))
    half = len(said) // 2
    out[1] = f"<title>{title}. Finished: {', '.join(said[:half])}. Seconds: {', '.join(said[half:])}.</title>"
    (HERE / "chart.svg").write_text("\n".join(out + ["</svg>"]), encoding="utf-8", newline="\n")
    print("saved chart.svg")


if __name__ == "__main__":
    main()
