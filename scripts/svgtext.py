"""Text drawn as vector outlines, so the SVGs look the same on every device.

GitHub shows README images without access to web fonts, so normal <text>
would fall back to whatever font the visitor has. glyphs.json holds the
printable ASCII outlines of Archivo (SIL Open Font License).
"""
import json
from pathlib import Path

GLYPHS = json.loads((Path(__file__).parent / "glyphs.json").read_text())


def width(text, size, weight="500"):
    return sum(GLYPHS[weight].get(c, GLYPHS[weight]["?"])[0] for c in text) * size / 1000


def text(s, x, y, size, fill, weight="500", anchor="start"):
    """Return a <g> holding `s` with its baseline at (x, y)."""
    shift = {"start": 0, "middle": 0.5, "end": 1}[anchor] * width(s, size, weight)
    k = size / 1000
    pen, parts = 0, []
    for c in s:
        adv, d = GLYPHS[weight].get(c, GLYPHS[weight]["?"])
        if d:
            parts.append(f'<path transform="translate({pen})" d="{d}"/>')
        pen += adv
    return (f'<g fill="{fill}" transform="translate({x - shift:.2f} {y:.2f}) '
            f'scale({k:.4f} {-k:.4f})">{"".join(parts)}</g>')
