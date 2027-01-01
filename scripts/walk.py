"""The walking pose-estimation skeleton and its knee-angle plot."""
from math import cos, pi, radians, sin

LEFT, RIGHT, BONE, BG, DIM = "#3ddc97", "#ff8f45", "#c9d8d1", "#0e1614", "#93a89f"

# Joint angles in degrees over one gait cycle, starting at heel strike. Shapes
# follow textbook side-view curves for normal walking.
HIP = [(0, 28), (.12, 25), (.3, 8), (.5, -11), (.6, -5), (.75, 20), (.87, 31), (1, 28)]
KNEE = [(0, 4), (.13, 18), (.38, 5), (.5, 12), (.62, 38), (.73, 60), (.87, 24), (.96, 3), (1, 4)]
ANKLE = [(0, 0), (.08, -6), (.3, 6), (.46, 11), (.61, -17), (.75, 0), (1, 0)]
FRAMES, CYCLE = 30, 1.5  # keyframes per stride, seconds per stride
THIGH, SHANK, FOOT, TORSO, UPPER, FORE = 62, 60, 21, 78, 42, 38


def smooth(points, harmonics=6, n=120):
    """Turn (phase, value) points into a smooth periodic function."""
    def raw(t):
        for (a, va), (b, vb) in zip(points, points[1:]):
            if a <= t <= b:
                return va + (vb - va) * (1 - cos(pi * (t - a) / (b - a))) / 2

    ys = [raw(i / n) for i in range(n)]
    terms = [(k, 2 / n * sum(y * cos(2 * pi * k * i / n) for i, y in enumerate(ys)),
              2 / n * sum(y * sin(2 * pi * k * i / n) for i, y in enumerate(ys)))
             for k in range(1, harmonics + 1)]
    mean = sum(ys) / n
    return lambda t: mean + sum(a * cos(2 * pi * k * t) + b * sin(2 * pi * k * t) for k, a, b in terms)


hip_angle, knee_angle, ankle_angle = smooth(HIP), smooth(KNEE), smooth(ANKLE)


def leg(t):
    """Joint rotations, then knee, ankle and toe positions relative to the hip."""
    hip, knee, ankle = hip_angle(t), knee_angle(t), ankle_angle(t)
    a, b, c = radians(hip), radians(hip - knee), radians(hip - knee + ankle)
    k = (THIGH * sin(a), THIGH * cos(a))
    an = (k[0] + SHANK * sin(b), k[1] + SHANK * cos(b))
    return hip, knee, ankle, k, an, (an[0] + FOOT * cos(c), an[1] - FOOT * sin(c))


def arm(t):
    """Arms swing opposite to the leg on the same side."""
    swing = cos(2 * pi * (t - .02))
    return -24 * swing, 28 - 6 * swing


def poses():
    for i in range(FRAMES + 1):
        t = i / FRAMES
        left, right = leg(t), leg(t + .5)
        joints = (*left[3:], *right[3:])
        y = -5 - max(p[1] for p in joints)  # the lowest foot stays on the floor
        xs = [-14, 20, *(p[0] for p in joints)]
        for phase in (t, t + .5):
            s, e = arm(phase)
            elbow = UPPER * sin(radians(s))
            xs += [5 + elbow, 5 + elbow + FORE * sin(radians(s + e))]
        yield t, left, right, y, (min(xs) - 15, y - TORSO - 56, max(xs) + 15, 14)


POSES = list(poses())


def figure():
    """Return (svg, css). The hip is at x=0 and the floor at y=0."""
    css = [f".wk{{animation-duration:{CYCLE}s;animation-timing-function:linear;animation-iteration-count:infinite}}"]

    def joint(name, fn):
        frames = "".join(f"{100 * p[0]:.2f}%{{transform:{fn(p)}}}" for p in POSES)
        css.append(f"@keyframes w{name}{{{frames}}}.w{name}{{animation-name:w{name};transform:{fn(POSES[3])}}}")

    joint("body", lambda p: f"translate(0px,{p[3]:.1f}px)")
    for side, i, off in (("l", 1, 0), ("r", 2, .5)):
        joint(side + "h", lambda p, i=i: f"rotate({-p[i][0]:.1f}deg)")
        joint(side + "k", lambda p, i=i: f"rotate({p[i][1]:.1f}deg)")
        joint(side + "a", lambda p, i=i: f"rotate({-p[i][2]:.1f}deg)")
        joint(side + "s", lambda p, o=off: f"rotate({-arm(p[0] + o)[0]:.1f}deg)")
        joint(side + "e", lambda p, o=off: f"rotate({-arm(p[0] + o)[1]:.1f}deg)")
    for name, i, j in (("tl", 0, 1), ("tr", 2, 1), ("bl", 0, 3), ("br", 2, 3)):
        joint(name, lambda p, i=i, j=j: f"translate({p[4][i]:.1f}px,{p[4][j]:.1f}px)")

    def bone(x, y, col):
        return f'<path d="M0 0L{x} {y}" stroke="{col}" stroke-width="6" stroke-linecap="round"/>'

    def dot(col, r=5.5):
        return f'<circle r="{r}" fill="{BG}" stroke="{col}" stroke-width="3"/>'

    def leg_svg(s, col):
        return (f'<g class="wk w{s}h">{bone(0, THIGH, col)}<g transform="translate(0 {THIGH})">'
                f'<g class="wk w{s}k">{bone(0, SHANK, col)}<g transform="translate(0 {SHANK})">'
                f'<g class="wk w{s}a">{bone(FOOT, 0, col)}{dot(col)}</g></g>{dot(col)}</g></g></g>')

    def arm_svg(s, col):
        return (f'<g transform="translate(5 {-TORSO})"><g class="wk w{s}s">{bone(0, UPPER, col)}'
                f'<g transform="translate(0 {UPPER})"><g class="wk w{s}e">{bone(0, FORE, col)}'
                f'<g transform="translate(0 {FORE})">{dot(col, 4.5)}</g>{dot(col)}</g></g></g></g>')

    torso = (f'<path d="M0 0L5 {-TORSO}L9 {-TORSO - 16}" fill="none" stroke="{BONE}" stroke-width="6" '
             f'stroke-linecap="round" stroke-linejoin="round"/><circle cx="11" cy="{-TORSO - 30}" r="14" '
             f'fill="{BG}" stroke="{BONE}" stroke-width="5"/>{dot(BONE)}'
             f'<g transform="translate(5 {-TORSO})">{dot(BONE)}</g>')
    corners = {"tl": "M0 18V0H18", "tr": "M0 18V0H-18", "bl": "M0 -18V0H18", "br": "M0 -18V0H-18"}

    # Floor ticks move at the speed of the planted foot, so the feet don't slide.
    stride = (POSES[4][1][4][0] - POSES[12][1][4][0]) * FRAMES / 8
    gap = stride / 6
    ticks = "".join(f"M{-132 + i * gap:.1f} 3v7" for i in range(int(264 / gap) + 7))
    css.append(f"@keyframes wfloor{{to{{transform:translateX({-stride:.1f}px)}}}}.wfloor{{animation-name:wfloor}}")
    body = (f'<path d="M-132 3H132" stroke="{DIM}" stroke-width="2" opacity=".5"/>'
            f'<clipPath id="floor"><rect x="-132" width="264" height="14"/></clipPath><g clip-path="url(#floor)">'
            f'<path class="wk wfloor" d="{ticks}" stroke="{DIM}" stroke-width="2"/></g>'
            f'<g class="wk wbody"><g opacity=".75">{arm_svg("r", RIGHT)}{leg_svg("r", RIGHT)}</g>'
            f'{torso}{leg_svg("l", LEFT)}{arm_svg("l", LEFT)}</g>')
    for name, d in corners.items():
        body += f'<g class="wk w{name}"><path d="{d}" fill="none" stroke="#eaf2ee" stroke-width="3"/></g>'
    return body, "".join(css)


def knee_plot(width, height, period, stroke=3):
    """Scrolling knee angles, the same numbers that bend the legs. Returns (svg, css)."""
    def trace(off):
        steps = range(-40 * (width // period + 1), 41)
        return "M" + "L".join(
            f"{width + period * i / 40:.1f} {height * (1 - knee_angle(i / 40 + off) / 62):.1f}" for i in steps)

    css = f"@keyframes wscan{{to{{transform:translateX({-period}px)}}}}.wscan{{animation-name:wscan}}"
    dots = ""
    for name, i, col in (("nr", 2, RIGHT), ("nl", 1, LEFT)):
        frames = "".join(f"{100 * p[0]:.2f}%{{transform:translateY({-height * p[i][1] / 62:.1f}px)}}" for p in POSES)
        css += f"@keyframes w{name}{{{frames}}}.w{name}{{animation-name:w{name}}}"
        dots += f'<g class="wk w{name}"><circle cx="{width}" cy="{height}" r="{stroke * 1.7:.1f}" fill="{col}"/></g>'
    return (f'<clipPath id="plot"><rect x="-10" y="-10" width="{width + 10}" height="{height + 20}"/></clipPath><g clip-path="url(#plot)">'
            f'<g class="wk wscan" fill="none" stroke-width="{stroke}" stroke-linejoin="round">'
            f'<path d="{trace(.5)}" stroke="{RIGHT}" opacity=".8"/><path d="{trace(0)}" stroke="{LEFT}"/></g></g>{dots}'), css


def panel(x, y, scale):
    """A figure placed with its feet at (x, y)."""
    body, css = figure()
    return f'<g transform="translate({x} {y}) scale({scale})">{body}</g>', css
