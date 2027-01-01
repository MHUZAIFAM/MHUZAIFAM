"""Small helpers for writing SVG by hand.

Text is drawn as vector outlines because GitHub shows README images without
web fonts. glyphs.json holds printable ASCII from Bricolage Grotesque, Archivo
and JetBrains Mono (all SIL Open Font License). icons.json holds brand marks
from Simple Icons (CC0).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
GLYPHS = json.loads((HERE / "glyphs.json").read_text())
ICONS = json.loads((HERE / "icons.json").read_text())


def text_width(s, size, font="body"):
    g = GLYPHS[font]
    return sum(g.get(c, g["?"])[0] for c in s) * size / 1000


def text(s, x, y, size, fill, font="body", anchor="start"):
    """Draw `s` with its baseline at (x, y)."""
    g = GLYPHS[font]
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * text_width(s, size, font)
    pen, out = 0, []
    for c in s:
        advance, d = g.get(c, g["?"])
        if d:
            out.append(f'<path transform="translate({pen})" d="{d}"/>')
        pen += advance
    k = size / 1000
    return (f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})">'
            f'{"".join(out)}</g>')


def paragraph(s, x, y, size, fill, width, leading):
    lines = [""]
    for word in s.split():
        longer = f"{lines[-1]} {word}".strip()
        if text_width(longer, size) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return "".join(text(line, x, y + i * leading, size, fill) for i, line in enumerate(lines))


def icon(name, x, y, size, color):
    paint = f'fill="none" stroke="{color}" stroke-width="2"' if name == "portfolio" else f'fill="{color}"'
    return f'<path transform="translate({x} {y}) scale({size / 24:.4f})" {paint} d="{ICONS[name]}"/>'


def svg(w, h, body, css="", label="", fixed=False):
    """Wrap `body`. `fixed` images keep their pixel size instead of stretching."""
    size = f'width="{w}" height="{h}" ' if fixed else ""
    style = f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>" if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" {size}viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{label}">\n{style}\n{body}\n</svg>\n')
