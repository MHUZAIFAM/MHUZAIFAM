#!/usr/bin/env python3
"""Draw the contribution graph and language bar from live GitHub data.

Runs daily from .github/workflows/activity.yml. Nothing is written unless all
the data arrives, so a failed run leaves yesterday's images in place.
"""
import json
import os
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

from svgtext import text, width
from theme import LANG, THEMES

OUT = Path(__file__).resolve().parent.parent / "assets"
USER = os.environ.get("PROFILE_USER", "mhuzaifam")
QUERY = """query($login:String!,$after:String){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount weekday}}}}
  repositories(first:100,after:$after,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
    pageInfo{hasNextPage endCursor} nodes{primaryLanguage{name}}}}}"""


def query(after=None):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": USER, "after": after}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]


def fetch():
    user = query()
    cal = user["contributionsCollection"]["contributionCalendar"]
    langs, repos = Counter(), user["repositories"]
    while True:
        langs.update(n["primaryLanguage"]["name"] for n in repos["nodes"] if n["primaryLanguage"])
        if not repos["pageInfo"]["hasNextPage"]:
            break
        repos = query(repos["pageInfo"]["endCursor"])["repositories"]
    weeks = [[(d["date"], d["contributionCount"], d["weekday"]) for d in w["contributionDays"]]
             for w in cal["weeks"]]
    return cal["totalContributions"], weeks, langs


def longest_streak(days):
    best = run = 0
    for _, n, _ in days:
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b}"


def activity(c, total, weeks):
    """Contribution grid. A detection box visits the five busiest days."""
    W, H, S, X0, Y0 = 900, 232, 15.4, 42, 78
    days = [d for w in weeks for d in w]
    top = max((n for _, n, _ in days), default=0)
    cells, pos = [], {}
    for i, w in enumerate(weeks):
        for iso, n, wd in w:
            x, y = X0 + i * S, Y0 + wd * S
            lvl = 0 if not n else min(4, 1 + int(3.999 * (n / top) ** .6))
            pos[iso] = (x, y)
            cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="12.4" height="12.4" rx="2.5" fill="{c["ramp"][lvl]}"/>')
    busiest = sorted((d for d in days if d[1]), key=lambda d: -d[1])[:5]
    busiest.sort()
    streak = longest_streak(days)
    n, boxes, css = len(busiest), "", ""
    if n:
        slot = 100 / n
        css = (f"@keyframes hit{{0%{{opacity:0;transform:scale(1.9)}}{slot * .14:.1f}%,{slot * .9:.1f}%"
               f"{{opacity:1;transform:scale(1)}}{slot:.1f}%,100%{{opacity:0;transform:scale(1)}}}}"
               f".b{{opacity:0;animation:hit {n * 2.4:.1f}s ease-out infinite both}}"
               f"@media (prefers-reduced-motion:reduce){{.b{{animation:none}}.b0{{opacity:1}}}}")
        if n == 1:
            css = ""
        for i, (iso, count, _) in enumerate(busiest):
            x, y = pos[iso]
            label = f"{count} on {nice_date(iso)}"
            lw = width(label, 15) + 16
            lx = min(max(x + 6.2 - lw / 2, 14), W - 14 - lw) - x - 6.2
            boxes += (f'<g transform="translate({x + 6.2:.1f} {y + 6.2:.1f})"><g class="b b{i}" style="animation-delay:{i * 2.4:.1f}s">'
                      f'<path d="M-12 -5V-12H-5M5 -12H12V-5M12 5V12H5M-5 12H-12V5" fill="none" stroke="{c["right"]}" stroke-width="2.5"/>'
                      f'<rect x="{lx:.1f}" y="-41" width="{lw:.1f}" height="24" rx="5" fill="{c["right"]}"/>'
                      f'{text(label, lx + 8, -24, 15, c["bg"])}</g></g>')
    left = plural(total, "contribution") + " in the last year"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{left}. Longest streak: {plural(streak, "day")}.">
<style>{css}</style>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="14" fill="{c["bg"]}" stroke="{c["edge"]}" stroke-width="1.5"/>
{text(left, X0, 44, 22, c["ink"], "800")}
{text(f"Longest streak {plural(streak, 'day')}", W - X0, 44, 18, c["dim"], anchor="end")}
{"".join(cells)}
{text("The box marks the busiest days", X0, 212, 15, c["dim"]) if n else ""}
{boxes}
</svg>
'''


def languages(c, langs):
    """One bar, split by how many public repositories use each main language."""
    W, H, X0 = 900, 128, 42
    ranked = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    shown = ranked[:5]
    rest = sum(v for _, v in ranked[5:])
    if rest:
        shown.append(("Other", rest))
    total = sum(v for _, v in shown)
    bar, legend, x, lx = "", "", X0, X0
    for (name, v), col in zip(shown, LANG):
        name = "Jupyter" if name == "Jupyter Notebook" else name
        w = (W - 2 * X0) * v / total
        bar += f'<rect x="{x:.1f}" y="58" width="{max(w - 3, 2):.1f}" height="14" rx="3" fill="{col}"/>'
        legend += f'<circle cx="{lx + 6}" cy="98" r="6" fill="{col}"/>'
        legend += text(name, lx + 19, 104, 17, c["ink"])
        lx += 19 + width(name, 17) + 7
        legend += text(str(v), lx, 104, 17, c["dim"])
        lx += width(str(v), 17) + 27
        x += w
    label = "Main language by number of public repos"
    alt = ", ".join(f"{k} {v}" for k, v in shown)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}: {alt}">
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="14" fill="{c["bg"]}" stroke="{c["edge"]}" stroke-width="1.5"/>
{text(label, X0, 40, 18, c["dim"])}
{bar}{legend}
</svg>
'''


def main():
    total, weeks, langs = fetch()
    files = {}
    for name, c in THEMES.items():
        files[f"activity-{name}.svg"] = activity(c, total, weeks)
        if langs:
            files[f"languages-{name}.svg"] = languages(c, langs)
    for name, svg in files.items():
        (OUT / name).write_text(svg)


if __name__ == "__main__":
    main()
