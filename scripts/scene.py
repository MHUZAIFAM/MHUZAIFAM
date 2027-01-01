"""The desk scene: a window with the weather, a laptop, and things on a table."""
import random
from math import pi, sin

import breakout
import walk
from svgkit import svg, text, text_width

THEMES = {
    "dark": dict(wall="#20243a", wall2="#1a1d30", ink="#f4f1ff", dim="#b9bcd6", frame="#e9e4da", frame2="#bdb6a8",
                 desk="#7a4f35", desk2="#5f3b27", edge="#4a2d1d", curtain="#c9574b", fold="#a84339",
                 leaf="#4fae79", leaf2="#398a5d", card="#171a2b", line="#343957"),
    "light": dict(wall="#c9d9ea", wall2="#b9cce0", ink="#16203a", dim="#3f4d6b", frame="#ffffff", frame2="#d5dbe3",
                  desk="#cf935f", desk2="#b67c4b", edge="#99643a", curtain="#e0705f", fold="#c95a4a",
                  leaf="#2f8f5b", leaf2="#237048", card="#ffffff", line="#cdd6e2"),
}
W, H = 900, 524
WIN_X, WIN_Y, WIN_W, WIN_H = 62, 52, 350, 244

DAY_SKY = dict(clear=("#4aa6ec", "#bfe5fb"), partly=("#5aaae4", "#cfe8f6"), cloudy=("#8fa3b5", "#cbd5dc"),
               fog=("#b3bdc4", "#dde2e4"), rain=("#5d7389", "#a3b3bf"), storm=("#39465a", "#76859a"),
               snow=("#a9b9c9", "#e6edf3"))
DAY_CLOUD = dict(partly="#ffffff", cloudy="#eef2f5", fog="#e9edef", rain="#8697a8", storm="#57647a", snow="#eff4f8")


def cloud(x, y, scale, color):
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="{color}" opacity=".95"><circle r="22"/>'
            f'<circle cx="26" cy="-13" r="28"/><circle cx="58" cy="-2" r="22"/>'
            f'<rect x="-22" y="-2" width="102" height="24" rx="12"/></g>')


def sky(kind, phase, rng):
    clear = kind in ("clear", "partly")
    if phase == "night":
        top, bottom = ("#0b1233", "#2c3a73") if clear else ("#121a2e", "#33405c")
    elif phase == "dusk":
        top, bottom = "#4b4a8c", "#ff9e6b"
    else:
        top, bottom = DAY_SKY[kind]
    out = (f'<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" '
           f'stop-color="{bottom}"/></linearGradient></defs><rect width="{WIN_W}" height="{WIN_H}" fill="url(#sky)"/>')
    css = ""
    if clear and phase == "night":
        for _ in range(34):
            out += (f'<circle class="star" style="animation-delay:-{rng.uniform(0, 4):.1f}s" cx="{rng.uniform(5, 345):.0f}" '
                    f'cy="{rng.uniform(5, 140):.0f}" r="{rng.choice([1, 1.3, 1.9])}" fill="#fff"/>')
        css = "@keyframes star{50%{opacity:.25}}.star{animation:star 4s ease-in-out infinite}"
        out += ('<circle cx="268" cy="58" r="44" fill="#fff" opacity=".08"/>'
                '<path d="M276 32a27 27 0 1 0 16 42a22 22 0 0 1-16-42z" fill="#fdf3cf"/>')
    elif clear:
        y, col = (150, "#ffe08a") if phase == "dusk" else (64, "#ffd84d")
        rays = "".join(f'<path d="M0 -42V-54" transform="rotate({i * 30})"/>' for i in range(12))
        out += (f'<g transform="translate(255 {y})"><circle r="66" fill="{col}" opacity=".22"/><g class="sun" '
                f'stroke="{col}" stroke-width="5" stroke-linecap="round">{rays}</g><circle r="31" fill="{col}"/></g>')
        css = "@keyframes sun{to{transform:rotate(360deg)}}.sun{animation:sun 40s linear infinite}"
    return out, css


def clouds(kind, phase, wind):
    color = {"day": DAY_CLOUD[kind], "dusk": "#ffd0bb", "night": "#4d5a80"}[phase]
    spots = [(10, 34, 1.15), (125, 26, 1.35), (245, 40, 1.2)]
    if kind == "partly":
        spots = [(30, 46, .9), (210, 38, 1.05)] if phase == "night" else [(40, 52, .95), (215, 92, .9)]
    span = WIN_W + 90
    out = "".join(cloud(x + dx, y, s, color) for x, y, s in spots for dx in (0, span))
    return (f'<g class="cloud">{out}</g>',
            f"@keyframes cloud{{to{{transform:translateX(-{span}px)}}}}.cloud{{animation:cloud {max(18, 60 - wind)}s linear infinite}}")


def city(kind, phase, wind, rng):
    """Hills, buildings and trees."""
    if phase == "night":
        far, near, wall, tree = "#1d2850", "#161f40", "#10172f", "#14233a"
    elif phase == "dusk":
        far, near, wall, tree = "#7d6a9c", "#5d4f80", "#3d3560", "#3b4a52"
    elif kind == "snow":
        far, near, wall, tree = "#c6d6e2", "#b0c4d3", "#8c9fb0", "#8aa79b"
    elif kind in ("clear", "partly"):
        far, near, wall, tree = "#8fc0d8", "#6ba7bf", "#5b87a3", "#4e9a68"
    else:
        far, near, wall, tree = "#8fa2ad", "#73899a", "#5a6b7c", "#4d6f5f"
    lit_share = .5 if phase == "night" else .32 if phase == "dusk" or kind in ("rain", "storm") else 0
    out = (f'<path d="M0 178L48 140L92 166L150 122L214 168L262 134L310 160L350 138V244H0Z" fill="{far}"/>'
           f'<path d="M0 196L70 168L140 190L220 160L290 188L350 170V244H0Z" fill="{near}"/>')
    x = -4
    while x < WIN_W:
        w, h = rng.choice([24, 30, 36, 42]), rng.randint(34, 76)
        out += f'<rect x="{x}" y="{226 - h}" width="{w - 3}" height="{h + 20}" fill="{wall}"/>'
        for wx in range(x + 5, x + w - 8, 8):
            for wy in range(233 - h, 216, 11):
                lit = rng.random() < lit_share
                out += (f'<rect x="{wx}" y="{wy}" width="4" height="5.5" '
                        + ('fill="#ffd479"/>' if lit else 'fill="#fff" opacity=".13"/>'))
        x += w
    out += f'<rect y="224" width="{WIN_W}" height="20" fill="{tree}"/>'
    sway = min(7, 1.5 + wind / 7)
    css = (f"@keyframes sway{{0%,100%{{transform:rotate({-sway / 3:.1f}deg)}}50%{{transform:rotate({sway:.1f}deg)}}}}"
           f".sway{{animation:sway {max(1.6, 5 - wind / 14):.1f}s ease-in-out infinite}}")
    for i, (tx, s) in enumerate([(38, 1), (300, 1.2), (332, .85)]):
        snow = '<path d="M-14 -44a16 16 0 0 1 28 0q-14 -6 -28 0z" fill="#fff"/>' if kind == "snow" else ""
        out += (f'<g transform="translate({tx} 232) scale({s})"><g class="sway" style="animation-delay:-{i * .7:.1f}s">'
                f'<path d="M0 0V-26" stroke="{wall}" stroke-width="4"/><g fill="{tree}"><circle cy="-38" r="16"/>'
                f'<circle cx="-10" cy="-28" r="11"/><circle cx="10" cy="-28" r="11"/></g>{snow}</g></g>')
    return out, css


def rain(wind, rng):
    out, css, slant = "", "", min(40, wind * .9)
    for k, (n, length, secs, op, sw) in enumerate([(60, 13, .75, .5, 1.4), (36, 22, .5, .8, 2)]):
        d = ""
        for _ in range(n):
            x, y = rng.uniform(-10, 390), rng.uniform(0, WIN_H)
            d += "".join(f"M{x + slant * (1 - (y + q) / WIN_H):.0f} {y + q:.0f}l{-slant * length / WIN_H:.1f} {length}"
                         for q in (0, -WIN_H))
        out += f'<path class="rain{k}" d="{d}" stroke="#dcebf7" stroke-width="{sw}" opacity="{op}" stroke-linecap="round"/>'
        css += (f"@keyframes rain{k}{{to{{transform:translate({-slant:.0f}px,{WIN_H}px)}}}}"
                f".rain{k}{{animation:rain{k} {secs}s linear infinite}}")
    for _ in range(13):  # drops running down the glass
        out += (f'<path class="drop" style="animation-delay:-{rng.uniform(0, 7):.1f}s;animation-duration:{rng.uniform(5, 9):.1f}s" '
                f'd="M{rng.uniform(8, 342):.0f} {rng.uniform(-10, 120):.0f}q5 8 0 12q-5-4 0-12z" fill="#fff" opacity=".7"/>')
    css += ("@keyframes drop{0%,35%{transform:translateY(0)}55%{transform:translateY(38px)}"
            "70%{transform:translateY(46px)}100%{transform:translateY(260px)}}.drop{animation:drop 7s ease-in infinite}")
    return out, css


def snow(rng):
    out, css = "", ""
    for k, (n, r, secs) in enumerate([(40, 1.8, 9), (26, 3, 6)]):
        flakes = [(rng.uniform(0, WIN_W), rng.uniform(0, WIN_H)) for _ in range(n)]
        out += f'<g class="snow{k}" fill="#fff">' + "".join(
            f'<circle cx="{x:.0f}" cy="{y + q:.0f}" r="{r}"/>' for x, y in flakes for q in (0, -WIN_H)) + "</g>"
        css += (f"@keyframes snow{k}{{25%{{transform:translate(7px,{WIN_H * .25:.0f}px)}}75%{{transform:translate(-7px,"
                f"{WIN_H * .75:.0f}px)}}to{{transform:translate(0,{WIN_H}px)}}}}.snow{k}{{animation:snow{k} {secs}s linear infinite}}")
    return out, css


def outside(kind, phase, wind):
    """Everything behind the glass, in a WIN_W x WIN_H box."""
    rng = random.Random(5)
    layers = [sky(kind, phase, rng)]
    if kind != "clear":
        layers.append(clouds(kind, phase, wind))
    if kind == "storm":
        layers.append((
            f'<rect class="flash" width="{WIN_W}" height="{WIN_H}" fill="#e6ecff" opacity="0"/><path class="bolt" '
            f'd="M232 52l-26 48h20l-16 46 44-60h-22l18-34z" fill="#ffe680" opacity="0"/>',
            "@keyframes flash{0%,60%,64%,100%{opacity:0}61%{opacity:.6}62%{opacity:.1}63%{opacity:.45}}"
            ".flash{animation:flash 7s linear infinite}@keyframes bolt{0%,60%,67%,100%{opacity:0}61%,65%{opacity:1}}"
            ".bolt{animation:bolt 7s linear infinite}"))
    layers.append(city(kind, phase, wind, rng))
    if kind == "fog":
        col = "#8a93ad" if phase == "night" else "#eef1f2"
        layers.append(("".join(
            f'<rect class="fog" style="animation-delay:-{i * 3}s" x="-80" y="{y}" width="520" height="30" rx="15" '
            f'fill="{col}" opacity="{op}"/>' for i, (y, op) in enumerate([(96, .5), (136, .6), (176, .65), (212, .6)])),
            "@keyframes fog{50%{transform:translateX(56px)}}.fog{animation:fog 14s ease-in-out infinite}"))
    if kind in ("rain", "storm"):
        layers.append(rain(wind, rng))
    if kind == "snow":
        layers.append(snow(rng))
    return "".join(x[0] for x in layers), "".join(x[1] for x in layers)


# --- laptop ---------------------------------------------------------------
LOOP = 24  # seconds for the laptop to go through code, game and skeleton
PLAIN, KEYWORD, CALL, NOTE, EDITOR = "#e8eaf6", "#ff8f7a", "#8ecbff", "#8fd18a", "#12152a"
CODE = [[("for", KEYWORD), (" step ", PLAIN), ("in", KEYWORD), (" range(n):", PLAIN)],
        [("  obs, r = ", PLAIN), ("env.step", CALL), ("(act)", PLAIN)],
        [("  buf.", PLAIN), ("add", CALL), ("(obs, act, r)", PLAIN)],
        [("  loss = ppo.", PLAIN), ("loss", CALL), ("(buf)", PLAIN)],
        [("  loss.", PLAIN), ("backward", CALL), ("()", PLAIN)],
        [("  # reward is going up", NOTE)]]


def typed_code():
    out, css, size = "", "", 17.5
    for i, line in enumerate(CODE):
        x, y, drawn = 13, 32 + i * 25, ""
        for s, col in line:
            drawn += text(s, x, y, size, col, "code")
            x += text_width(s, size, "code")
        letters = sum(len(s) for s, _ in line)
        start = 100 * (.3 + i * 1.05) / LOOP
        end = start + 100 * .95 / LOOP
        rest = end + (3 if i == len(CODE) - 1 else 0)
        # A cover slides off the line one letter at a time, carrying the cursor.
        out += (f'{drawn}<g class="type{i}"><rect x="12" y="{y - 17}" width="290" height="24" fill="{EDITOR}"/>'
                f'<rect class="cursor{i}" x="13" y="{y - 15}" width="9" height="20" fill="#ffc861"/></g>')
        css += (f"@keyframes type{i}{{0%,{start:.2f}%{{transform:translateX(0);animation-timing-function:steps({letters})}}"
                f"{end:.2f}%,99.9%{{transform:translateX({x - 13:.0f}px)}}}}.type{i}{{animation:type{i} {LOOP}s infinite}}"
                f"@keyframes cursor{i}{{0%,{start:.2f}%{{opacity:0}}{start + .05:.2f}%,{rest:.2f}%{{opacity:1}}"
                f"{rest + .05:.2f}%,100%{{opacity:0}}}}.cursor{i}{{opacity:0;animation:cursor{i} {LOOP}s infinite}}")
    return f'<rect width="300" height="170" fill="{EDITOR}"/>{out}', css


def laptop_screen():
    code, css = typed_code()
    game, game_css = breakout.game()
    figure, fig_css = walk.panel(82, 156, .56)
    plot, plot_css = walk.knee_plot(180, 86, 120, 5)
    css += game_css + fig_css + plot_css
    css += ("@keyframes show0{0%,32.1%{opacity:1}33.3%,99.9%{opacity:0}100%{opacity:1}}"
            "@keyframes show1{0%,32.1%{opacity:0}33.3%,65.5%{opacity:1}66.7%,100%{opacity:0}}"
            "@keyframes show2{0%,65.5%{opacity:0}66.7%,98.8%{opacity:1}100%{opacity:0}}"
            f".show0{{opacity:0;animation:show0 {LOOP}s linear infinite}}.show1{{opacity:0;animation:show1 {LOOP}s linear infinite}}"
            f".show2{{animation:show2 {LOOP}s linear infinite}}")
    return (f'<rect width="300" height="170" fill="{EDITOR}"/><g class="show0">{code}</g>'
            f'<g class="show1"><rect width="300" height="170" fill="#0b0b10"/><g transform="scale(.5)">{game}</g></g>'
            f'<g class="show2"><rect width="300" height="170" fill="{walk.BG}"/>{figure}'
            f'{text("Knee angle", 168, 50, 21, walk.DIM)}'
            f'<svg x="164" y="64" width="128" height="70" viewBox="-6 -10 198 108">{plot}</svg></g>'), css


def laptop(x, y):
    """`x`, `y` is the top left of the display."""
    screen, css = laptop_screen()
    base = y + 186
    out = (f'<rect x="{x - 10}" y="{y - 10}" width="320" height="202" rx="11" fill="#2b2f3d" stroke="#596076" stroke-width="1.5"/>'
           f'<g transform="translate({x} {y + 2})"><g clip-path="url(#screen)">{screen}</g></g>'
           f'<path d="M{x - 10} {base}H{x + 310}L{x + 342} {base + 48}H{x - 42}Z" fill="#8b92a6"/>'
           f'<path d="M{x + 8} {base + 5}H{x + 292}L{x + 306} {base + 32}H{x - 6}Z" fill="#3a3f50"/>')
    for j in range(3):
        out += (f'<path d="M{x + 6 - j * 4} {base + 9 + j * 8}H{x + 294 + j * 4}" stroke="#6d7489" stroke-width="5" '
                f'stroke-dasharray="{14 + j * .4} 4"/>')
    out += (f'<rect x="{x + 112}" y="{base + 35}" width="76" height="9" rx="2" fill="#737a8f"/>'
            f'<path d="M{x - 42} {base + 48}H{x + 342}V{base + 52}Q{x + 340} {base + 56} {x + 334} {base + 56}H{x - 34}'
            f'Q{x - 42} {base + 56} {x - 42} {base + 52}Z" fill="#646b80"/>')
    return out, css


# --- the room -------------------------------------------------------------
def display(weather):
    """The little screen on the desk."""
    mid, amber = 262, "#ffd27a"
    out = ('<path d="M156 472L164 462H360L368 472Z" opacity=".25"/><rect x="152" y="358" width="220" height="110" rx="14" '
           'fill="#f2efe8"/><rect x="161" y="367" width="202" height="92" rx="8" fill="#14182a"/>')
    if not weather:
        return out + text("Hi!", mid, 409, 42, amber, "bold", "middle") + text("Welcome", mid, 444, 27, "#d7dcf0", anchor="middle")
    number = str(weather["temp"])
    n, c = text_width(number, 42, "bold"), text_width("C", 42, "bold")
    x = mid - (n + 18 + c) / 2
    return (out + text(number, x, 409, 42, amber, "bold")
            + f'<circle cx="{x + n + 9:.1f}" cy="384" r="5" fill="none" stroke="{amber}" stroke-width="3.2"/>'
            + text("C", x + n + 18, 409, 42, amber, "bold")
            + text(weather["label"], mid, 444, 27, "#d7dcf0", anchor="middle"))


def room(theme, weather):
    """Draw the header. Without weather data the display just says hello."""
    c = THEMES[theme]
    view = weather or dict(kind="clear", phase="night" if theme == "dark" else "day", wind=8)
    kind, phase = view["kind"], view["phase"]
    scenery, css = outside(kind, phase, view["wind"])
    desk_y = 416
    out = (f'<defs><clipPath id="room"><rect width="{W}" height="{H}" rx="16"/></clipPath><clipPath id="glass"><rect '
           f'width="{WIN_W}" height="{WIN_H}"/></clipPath><clipPath id="screen"><rect width="300" height="170" rx="3"/></clipPath>'
           f'<radialGradient id="glow"><stop stop-color="#9fc4ff" stop-opacity=".5"/><stop offset="1" stop-color="#9fc4ff" '
           f'stop-opacity="0"/></radialGradient></defs><g clip-path="url(#room)"><rect width="{W}" height="{H}" fill="{c["wall"]}"/>'
           f'<rect y="{desk_y - 22}" width="{W}" height="22" fill="{c["wall2"]}"/>')
    right, bottom = WIN_X + WIN_W, WIN_Y + WIN_H
    if kind in ("clear", "partly") and phase != "night":  # light falling on the wall
        out += (f'<path d="M{right + 30} 60L760 {desk_y}H520L{right + 30} 250Z" fill="{"#ffb37a" if phase == "dusk" else "#fff3c4"}" '
                f'opacity="{.1 if theme == "dark" else .38}"/>')

    # Window
    out += (f'<rect x="{WIN_X - 14}" y="{WIN_Y - 14}" width="{WIN_W + 28}" height="{WIN_H + 28}" rx="4" fill="{c["frame"]}"/>'
            f'<g transform="translate({WIN_X} {WIN_Y})"><g clip-path="url(#glass)">{scenery}'
            f'<path d="M30 244L150 0H196L76 244Z" fill="#fff" opacity=".07"/></g></g>'
            f'<path d="M{WIN_X + WIN_W / 2} {WIN_Y}V{bottom}M{WIN_X} {WIN_Y + 92}H{right}" stroke="{c["frame"]}" stroke-width="9"/>'
            f'<path d="M{WIN_X} {WIN_Y + 97.5}H{right}" stroke="{c["frame2"]}" stroke-width="2"/>'
            f'<rect x="{WIN_X - 28}" y="{bottom + 10}" width="{WIN_W + 56}" height="16" rx="3" fill="{c["frame"]}"/>'
            f'<rect x="{WIN_X - 28}" y="{bottom + 22}" width="{WIN_W + 56}" height="5" fill="{c["frame2"]}"/>')
    for side, x in ((1, WIN_X - 34), (-1, right + 34)):
        out += (f'<g transform="translate({x} 30) scale({side} 1)"><g class="curtain"><path d="M0 0H64Q62 120 34 210Q30 250 36 292H0Z" '
                f'fill="{c["curtain"]}"/><path d="M20 0Q20 150 12 292M42 0Q40 130 24 230" fill="none" stroke="{c["fold"]}" '
                f'stroke-width="6"/></g></g>')
    out += (f'<path d="M14 28H460" stroke="{c["edge"]}" stroke-width="8" stroke-linecap="round"/><circle cx="14" cy="28" r="8" '
            f'fill="{c["edge"]}"/><circle cx="460" cy="28" r="8" fill="{c["edge"]}"/>')
    css += "@keyframes curtain{50%{transform:skewX(-1.2deg)}}.curtain{animation:curtain 7s ease-in-out infinite}"

    # String lights
    bulbs = [(498 + i * 47, 24 + 11 * sin(pi * (i % 4) / 4) + (6 if i % 4 else 0)) for i in range(9)]
    wire = "".join(f"Q{x - 23} {y + 9:.0f} {x} {y:.0f}" for x, y in bulbs)
    out += f'<path d="M462 22{wire}" fill="none" stroke="{c["dim"]}" stroke-width="2"/>'
    glowing = theme == "dark" or phase != "day" or kind in ("rain", "storm")
    for i, (x, y) in enumerate(bulbs):
        col = ["#ffcf6b", "#ff9a7a", "#8fd8c8"][i % 3]
        if glowing:
            out += (f'<circle class="bulb" style="animation-delay:-{i * .5}s" cx="{x}" cy="{y + 9:.0f}" r="17" fill="{col}" '
                    f'opacity=".25"/>')
        out += f'<ellipse cx="{x}" cy="{y + 8:.0f}" rx="5" ry="7" fill="{col}"/>'
    css += "@keyframes bulb{50%{opacity:.08}}.bulb{animation:bulb 3.5s ease-in-out infinite}"

    out += (text("Muhammad", 490, 108, 62, c["ink"], "heading") + text("Huzaifa", 490, 163, 62, c["ink"], "heading")
            + text("AI Engineer at Isentia", 491, 203, 34, c["dim"]))

    # Desk
    out += (f'<rect y="{desk_y}" width="{W}" height="{H - desk_y}" fill="{c["desk"]}"/><rect y="{desk_y}" width="{W}" height="5" '
            f'fill="#fff" opacity=".14"/><path d="M0 448H150M380 456H470M0 486H120M180 494H520M840 464H900M600 498H900" '
            f'stroke="{c["desk2"]}" stroke-width="3" opacity=".7"/><rect y="506" width="{W}" height="18" fill="{c["edge"]}"/>')
    if theme == "dark":
        out += '<ellipse cx="668" cy="449" rx="270" ry="120" fill="url(#glow)"/>'
    machine, machine_css = laptop(518, 236)
    out += machine
    css += machine_css

    # Plant
    leaves = [(-58, 62, "leaf2"), (56, 62, "leaf2"), (-32, 84, "leaf"), (34, 82, "leaf"), (-8, 96, "leaf2"), (12, 90, "leaf")]
    plant = "".join(
        f'<g transform="rotate({a})"><g class="leaf" style="animation-delay:-{i * .9:.1f}s"><path d="M0 0Q{-n * .26:.0f} {-n * .55:.0f} '
        f'0 {-n}Q{n * .26:.0f} {-n * .55:.0f} 0 0Z" fill="{c[col]}"/></g></g>' for i, (a, n, col) in enumerate(leaves))
    out += (f'<g transform="translate(76 426)">{plant}</g><path d="M46 422H106L98 472H54Z" fill="#e6ddd0"/>'
            f'<path d="M42 416H110V430H42Z" fill="#f5eee3"/>')
    css += "@keyframes leaf{50%{transform:rotate(3deg)}}.leaf{animation:leaf 5s ease-in-out infinite}"

    out += display(weather)

    # Mug
    out += ('<g fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"><path class="steam" d="M406 408q-8-12 0-22t0-22"/>'
            '<path class="steam" style="animation-delay:-1.6s" d="M424 408q8-12 0-22t0-22"/></g>'
            '<path d="M438 432q24-2 22 14t-26 14" fill="none" stroke="#3c8f9c" stroke-width="8"/>'
            '<path d="M390 420H440V458Q440 474 424 474H406Q390 474 390 458Z" fill="#4aa9b8"/>'
            '<ellipse cx="415" cy="420" rx="25" ry="5" fill="#7b4a2c"/><path d="M390 438H440V448H390Z" fill="#f2efe8"/>')
    css += ("@keyframes steam{0%{opacity:0;transform:translateY(8px)}40%{opacity:.5}100%{opacity:0;transform:translateY(-16px)}}"
            ".steam{opacity:.3;animation:steam 3.4s ease-out infinite}")

    # Dev board, plugged into the laptop
    out += ('<path d="M334 492C400 506 440 486 482 474" fill="none" stroke="#20242f" stroke-width="4"/><g transform="translate(232 479)">'
            '<rect width="104" height="25" rx="3" fill="#1f6fb2"/><path d="M6 4H98M6 21H98" stroke="#f0c75e" stroke-width="4" '
            'stroke-dasharray="4 3"/><rect x="38" y="7" width="22" height="11" fill="#14161d"/><circle class="led" cx="78" cy="12.5" '
            'r="4" fill="#7dff9a"/><rect x="95" y="8" width="11" height="10" fill="#c9ced8"/></g>')
    css += "@keyframes led{0%,45%{opacity:1}50%,95%{opacity:.15}}.led{animation:led 1.2s linear infinite}"

    label = "Muhammad Huzaifa, AI Engineer at Isentia."
    if weather:
        label += f' Outside the window: {weather["label"].lower()}, {weather["temp"]} degrees Celsius.'
    return svg(W, H, out + "</g>", css, label)


# --- contributions --------------------------------------------------------
def skyline(theme, total, weeks):
    """One building a week, one window a day. `weeks` holds daily counts, or None before the first update."""
    rng = random.Random(3)
    w, h, step, ground = 900, 340, 16, 286
    waiting = weeks is None
    weeks = weeks or [[0] * 7] * 53
    left = (w - len(weeks) * step) / 2
    best_week, best_day = max(map(sum, weeks)) or 1, max(map(max, weeks)) or 1
    top, bottom = ("#0b1233", "#39407f") if theme == "dark" else ("#3c4a94", "#ffb48a")
    walls = ["#151b3a", "#1b2248", "#111631"] if theme == "dark" else ["#232a5a", "#2b336a", "#1c2249"]
    out = (f'<defs><linearGradient id="dusk" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/>'
           f'</linearGradient><clipPath id="frame"><rect width="{w}" height="{h}" rx="16"/></clipPath></defs>'
           f'<g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="url(#dusk)"/>')
    for _ in range(46):
        out += (f'<circle class="star" style="animation-delay:-{rng.uniform(0, 4):.1f}s" cx="{rng.uniform(5, 895):.0f}" '
                f'cy="{rng.uniform(5, 150):.0f}" r="{rng.choice([1, 1.4, 2])}" fill="#fff"/>')
    css = ("@keyframes star{50%{opacity:.2}}.star{animation:star 4s ease-in-out infinite}"
           "@keyframes rise{from{transform:translateY(240px)}}")
    title = f"{total:,} contribution{'' if total == 1 else 's'} in the last year"
    if waiting:
        title = "Contributions in the last year"
    for i, days in enumerate(weeks):
        x = left + i * step
        tall = 92 + 104 * (rng.random() * .6 if waiting else sum(days) / best_week)
        y = ground - tall
        out += (f'<g style="animation:rise 1.1s cubic-bezier(.2,.8,.3,1) {i * .018:.2f}s backwards"><rect x="{x:.1f}" y="{y:.0f}" '
                f'width="{step - 1.5}" height="{tall:.0f}" fill="{walls[i % 3]}"/>')
        for k, n in enumerate(days):
            paint = f'fill="#ffd072" opacity="{.5 + .5 * n / best_day:.2f}"' if n else 'fill="#fff" opacity=".07"'
            out += f'<rect x="{x + 3:.1f}" y="{y + 6 + k * 12:.0f}" width="{step - 7.5}" height="8" {paint}/>'
        out += "</g>"
    note = "The lights come on after the first update" if waiting else "One building per week, one window per day"
    out += (f'<rect y="{ground}" width="{w}" height="{h - ground}" fill="#0a0e22"/>{text(title, left, 50, 36, "#fff", "heading")}'
            f'{text(note, left, 322, 28, "#c9cdea")}</g>')
    return svg(w, h, out, css, f"{title}. {note}.")
