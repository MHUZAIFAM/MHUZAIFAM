#!/usr/bin/env python3
"""Draw the header and the link / tech chips. Run by hand after editing:

    python3 scripts/build_static.py
"""
import json
from math import cos, pi, radians, sin
from pathlib import Path

from svgtext import text, width
from theme import THEMES

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
ICONS = json.loads((ROOT / "scripts/icons.json").read_text())

# --- walk cycle -----------------------------------------------------------
# Joint angles in degrees over one gait cycle, starting at heel strike.
# Shapes follow textbook sagittal-plane curves for normal walking.
HIP = [(0, 28), (.12, 25), (.3, 8), (.5, -11), (.6, -5), (.75, 20), (.87, 31), (1, 28)]
KNEE = [(0, 4), (.13, 18), (.38, 5), (.5, 12), (.62, 38), (.73, 60), (.87, 24), (.96, 3), (1, 4)]
ANKLE = [(0, 0), (.08, -6), (.3, 6), (.46, 11), (.61, -17), (.75, 0), (1, 0)]
FRAMES = 30
CYCLE = 1.5  # seconds per stride
THIGH, SHANK, FOOT, TORSO, UPPER, FORE = 62, 60, 21, 78, 42, 38
GROUND = 262
SCALE = .88  # size of the figure in the header


def smooth(pts, harmonics=6, n=120):
    """Turn (phase, value) points into a smooth periodic function."""
    def raw(t):
        for (a, va), (b, vb) in zip(pts, pts[1:]):
            if a <= t <= b:
                return va + (vb - va) * (1 - cos(pi * (t - a) / (b - a))) / 2

    ys = [raw(i / n) for i in range(n)]
    co = [(k, 2 / n * sum(y * cos(2 * pi * k * i / n) for i, y in enumerate(ys)),
           2 / n * sum(y * sin(2 * pi * k * i / n) for i, y in enumerate(ys)))
          for k in range(1, harmonics + 1)]
    mean = sum(ys) / n
    return lambda t: mean + sum(a * cos(2 * pi * k * t) + b * sin(2 * pi * k * t) for k, a, b in co)


hip_angle, knee_angle, ankle_angle = smooth(HIP), smooth(KNEE), smooth(ANKLE)


def leg(t):
    """Return hip and knee rotation, foot rotation, and the joint positions."""
    hip, knee, ankle = hip_angle(t), knee_angle(t), ankle_angle(t)
    th, sh = radians(hip), radians(hip - knee)
    k = (THIGH * sin(th), THIGH * cos(th))
    a = (k[0] + SHANK * sin(sh), k[1] + SHANK * cos(sh))
    ft = radians(hip - knee + ankle)
    toe = (a[0] + FOOT * cos(ft), a[1] - FOOT * sin(ft))
    return hip, knee, ankle, k, a, toe


def arm(t):
    """Arms swing opposite to the leg on the same side."""
    sh = -24 * cos(2 * pi * (t - .02))
    return sh, 22 + 12 * (1 - cos(2 * pi * (t - .02))) / 2


def frames():
    for i in range(FRAMES + 1):
        t = i / FRAMES
        L, R = leg(t), leg(t + .5)
        y = GROUND - 5 - max(p[1] for p in (*L[3:], *R[3:]))  # lowest foot stays on the floor
        xs, ys = [-14, 20], [y - TORSO - 46]
        for p in (*L[3:], *R[3:]):
            xs.append(p[0]); ys.append(y + p[1])
        for ph in (t, t + .5):
            s, e = arm(ph)
            ex = UPPER * sin(radians(s)); hx = ex + FORE * sin(radians(s + e))
            xs += [5 + ex, 5 + hx]
        yield t, L, R, y, (min(xs) - 15, min(ys) - 10, max(xs) + 15, GROUND + 14)


FR = list(frames())


def keyframes(name, fn):
    body = "".join(f"{100 * f[0]:.2f}%{{transform:{fn(f)}}}" for f in FR)
    return f"@keyframes {name}{{{body}}}"


def rot(v):
    return f"rotate({v:.1f}deg)"


def header(c):
    W, H, PX = 900, 320, 742
    css = []

    def joint(name, fn):
        css.append(keyframes(name, fn))
        css.append(f".{name}{{animation-name:{name};transform:{fn(FR[3])}}}")

    joint("body", lambda f: f"translate(0px,{f[3]:.1f}px)")
    for side, idx, off in (("l", 1, 0), ("r", 2, .5)):
        joint(f"{side}h", lambda f, i=idx: rot(-f[i][0]))
        joint(f"{side}k", lambda f, i=idx: rot(f[i][1]))
        joint(f"{side}a", lambda f, i=idx: rot(-f[i][2]))
        joint(f"{side}s", lambda f, o=off: rot(-arm(f[0] + o)[0]))
        joint(f"{side}e", lambda f, o=off: rot(-arm(f[0] + o)[1]))
    for n, (i, j) in {"tl": (0, 1), "tr": (2, 1), "bl": (0, 3), "br": (2, 3)}.items():
        joint(n, lambda f, i=i, j=j: f"translate({f[4][i]:.1f}px,{f[4][j]:.1f}px)")

    def bone(x2, y2, col):
        return f'<path d="M0 0L{x2} {y2}" stroke="{col}" stroke-width="6" stroke-linecap="round"/>'

    def dot(col, r=5.5):
        return f'<circle r="{r}" fill="{c["bg"]}" stroke="{col}" stroke-width="3"/>'

    def legsvg(s, col):
        return (f'<g class="j {s}h">{bone(0, THIGH, col)}<g transform="translate(0 {THIGH})">'
                f'<g class="j {s}k">{bone(0, SHANK, col)}<g transform="translate(0 {SHANK})">'
                f'<g class="j {s}a">{bone(FOOT, 0, col)}{dot(col)}</g></g>{dot(col)}</g></g></g>')

    def armsvg(s, col):
        return (f'<g transform="translate(5 {-TORSO})"><g class="j {s}s">{bone(0, UPPER, col)}'
                f'<g transform="translate(0 {UPPER})"><g class="j {s}e">{bone(0, FORE, col)}'
                f'<g transform="translate(0 {FORE})">{dot(col, 4.5)}</g>{dot(col)}</g></g></g></g>')

    torso = (f'<path d="M0 0L5 {-TORSO}L9 {-TORSO - 16}" fill="none" stroke="{c["bone"]}" stroke-width="6" '
             f'stroke-linecap="round" stroke-linejoin="round"/>'
             f'<circle cx="11" cy="{-TORSO - 30}" r="14" fill="{c["bg"]}" stroke="{c["bone"]}" stroke-width="5"/>'
             f'<g>{dot(c["bone"])}</g><g transform="translate(5 {-TORSO})">{dot(c["bone"])}</g>')
    figure = (f'<g transform="translate({PX} {GROUND}) scale({SCALE}) translate(0 {-GROUND})"><g class="j body">'
              f'<g opacity=".75">{armsvg("r", c["right"])}{legsvg("r", c["right"])}</g>{torso}'
              f'{legsvg("l", c["left"])}{armsvg("l", c["left"])}</g>')
    corner = {"tl": "M0 18V0H18", "tr": "M0 18V0H-18", "bl": "M0 -18V0H18", "br": "M0 -18V0H-18"}
    for n, d in corner.items():
        figure += (f'<g class="j {n}"><path d="{d}" fill="none" stroke="{c["ink"]}" stroke-width="3"/></g>')
    figure += "</g>"

    # Floor ticks move at the speed of the planted foot, so the feet don't slide.
    stance = [FR[i][1][4][0] for i in (4, 12)]
    stride = (stance[0] - stance[1]) * FRAMES / 8 * SCALE
    gap = stride / 6
    ticks = "".join(f'M{600 + i * gap:.1f} {GROUND + 3}v7' for i in range(int(300 / gap) + 9))
    css.append(f"@keyframes floor{{to{{transform:translateX({-stride:.1f}px)}}}}.floor{{animation-name:floor}}")

    # Knee-angle trace: the same numbers that drive the legs above.
    TX, TY, TW, TH, P = 52, 226, 440, 50, 176

    def trace(off):
        # The right edge is "now": phase p sits at x = right + P * p, and the
        # path scrolls left by one period per stride.
        return "M" + "L".join(
            f"{TX + TW + P * i / 40:.1f} {TY + TH - TH * knee_angle(i / 40 + off) / 62:.1f}"
            for i in range(-40 * (TW // P + 1), 41))
    css.append(f"@keyframes scan{{to{{transform:translateX({-P}px)}}}}.scan{{animation-name:scan}}")
    css.append(keyframes("nl", lambda f: f"translateY({-TH * f[1][1] / 62:.1f}px)") + ".nl{animation-name:nl}")
    css.append(keyframes("nr", lambda f: f"translateY({-TH * f[2][1] / 62:.1f}px)") + ".nr{animation-name:nr}")

    style = (f".j,.floor,.scan,.nl,.nr{{animation-duration:{CYCLE}s;animation-timing-function:linear;"
             "animation-iteration-count:infinite}" + "".join(css) +
             "@media (prefers-reduced-motion:reduce){.j,.floor,.scan,.nl,.nr{animation:none}}")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Muhammad Huzaifa, AI Engineer at Isentia">
<style>{style}</style>
<defs><clipPath id="t"><rect x="{TX}" y="{TY - 6}" width="{TW}" height="{TH + 12}"/></clipPath><clipPath id="f"><rect x="610" y="{GROUND}" width="264" height="24"/></clipPath></defs>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="14" fill="{c["bg"]}" stroke="{c["edge"]}" stroke-width="1.5"/>
{text("Muhammad", 48, 92, 68, c["ink"], "800")}
{text("Huzaifa", 48, 156, 68, c["ink"], "800")}
{text("AI Engineer at Isentia", 51, 194, 25, c["dim"])}
<path d="M{TX} {TY + TH}H{TX + TW}" stroke="{c["edge"]}" stroke-width="1.5"/>
<g clip-path="url(#t)" fill="none" stroke-width="3" stroke-linejoin="round"><g class="scan"><path d="{trace(.5)}" stroke="{c["right"]}" opacity=".75"/><path d="{trace(0)}" stroke="{c["left"]}"/></g></g>
<g transform="translate({TX + TW} {TY + TH})"><g class="nr"><circle r="5" fill="{c["right"]}"/></g><g class="nl"><circle r="5" fill="{c["left"]}"/></g></g>
{text("Knee angle while walking", TX, TY + TH + 24, 16, c["dim"])}
<path d="M610 {GROUND + 3}H874" stroke="{c["edge"]}" stroke-width="2"/>
<g clip-path="url(#f)"><path class="floor" d="{ticks}" stroke="{c["dim"]}" stroke-width="2"/></g>
{figure}
</svg>
'''


# --- chips ----------------------------------------------------------------
TECH = {"python": ("Python", "#ffd43b"), "cpp": ("C++", "#659ad2"), "java": ("Java", "#f89820"),
        "pytorch": ("PyTorch", "#ff6a4d"), "tensorflow": ("TensorFlow", "#ff9a2e"),
        "opencv": ("OpenCV", "#a58bff"), "docker": ("Docker", "#4aa8ff"),
        "linux": ("Linux", "#fcc624"), "git": ("Git", "#ff6a4d")}
LINKS = {"portfolio": "Portfolio", "linkedin": "LinkedIn", "scholar": "Google Scholar",
         "x": "X", "email": "Email"}


def chip(label, icon, bg, edge, ink, icon_ink):
    """One solid chip that stays readable on both GitHub themes."""
    w, h = round(width(label, 16) + 58), 38
    paint = f'fill="none" stroke="{icon_ink}" stroke-width="2"' if icon == "portfolio" else f'fill="{icon_ink}"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{label}"><rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="8" fill="{bg}" '
            f'stroke="{edge}" stroke-width="1.5"/><path transform="translate(14 10) scale(.75)" {paint} '
            f'd="{ICONS[icon]}"/>{text(label, 42, 24.7, 16, ink)}</svg>\n')


def main():
    (OUT / "tech").mkdir(parents=True, exist_ok=True)
    (OUT / "links").mkdir(exist_ok=True)
    for name, c in THEMES.items():
        (OUT / f"header-{name}.svg").write_text(header(c))
    for k, (label, col) in TECH.items():
        (OUT / f"tech/{k}.svg").write_text(chip(label, k, "#15201c", "#34473f", "#eaf2ee", col))
    for k, label in LINKS.items():
        (OUT / f"links/{k}.svg").write_text(chip(label, k, "#3ddc97", "#3ddc97", "#0a1f16", "#0a1f16"))


if __name__ == "__main__":
    main()
