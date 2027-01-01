#!/usr/bin/env python3
"""Draw the project cards, tool stickers and link buttons.

Run after editing the lists below:  python3 scripts/build_static.py
"""
import breakout
import walk
from scene import THEMES
from svgkit import ASSETS, icon, paragraph, svg, text, text_width

PROJECTS = {
    "reinforcement-learning": ("Reinforcement Learning", "Deep RL from scratch in PyTorch: PPO on CartPole, MuJoCo robots and Atari Breakout."),
    "real-time-ocr": ("Real-time OCR", "Reads text from a live camera feed, even in extreme lighting and poor visibility."),
    "frailty-assessment": ("Frailty Assessment", "Machine learning models applied to frailty assessment data."),
    "uniroute": ("UniRoute", "A university discovery and ranking platform."),
}
TOOLS = {"python": ("Python", "#3775a9"), "cpp": ("C++", "#00599c"), "java": ("Java", "#c74634"),
         "pytorch": ("PyTorch", "#de3412"), "tensorflow": ("TensorFlow", "#e86e00"), "opencv": ("OpenCV", "#5c3ee8"),
         "docker": ("Docker", "#1d7fd6"), "linux": ("Linux", "#2b2b2b"), "git": ("Git", "#de4c36")}
LINKS = {"portfolio": "Portfolio", "linkedin": "LinkedIn", "scholar": "Google Scholar", "x": "X", "email": "Email"}


def game_picture():
    body, css = breakout.game()
    return f'<rect width="412" height="140" fill="#0b0b10"/><svg x="56" width="300" height="140" viewBox="0 32 600 298" preserveAspectRatio="xMidYMax meet">{body}</svg>', css


def ocr_picture():
    """A dark sign that becomes readable as the scan line passes."""
    return ('<rect width="412" height="140" fill="#1e2b3d"/><g transform="rotate(-3 206 70)"><rect x="76" y="28" width="260" height="84" '
            f'rx="6" fill="#f3c94b"/>{text("EXIT 24", 206, 88, 52, "#1b1d26", "heading", "middle")}</g>'
            '<rect class="dark" width="412" height="140" fill="#0a0f1a" opacity=".12"/><g class="found" fill="none" stroke="#5dffa8" stroke-width="4">'
            '<path d="M92 46V34H108M214 34H230V46M230 98V110H214M108 110H92V98"/><path d="M244 42V30H260M308 30H324V42M324 92V104H308M260 104H244V92"/></g>'
            '<rect class="scan" x="60" y="10" width="4" height="120" fill="#5dffa8"/>',
            "@keyframes scan{0%,8%{transform:translateX(0)}50%,100%{transform:translateX(290px)}}.scan{animation:scan 5s ease-in-out infinite}"
            "@keyframes found{0%,45%{opacity:0}52%,92%{opacity:1}100%{opacity:0}}.found{animation:found 5s infinite}"
            "@keyframes dark{0%,10%,100%{opacity:.62}50%,92%{opacity:.12}}.dark{animation:dark 5s infinite}")


def gait_picture():
    figure, css = walk.panel(96, 130, .48)
    plot, plot_css = walk.knee_plot(210, 56, 150, 3.5)
    return f'<rect width="412" height="140" fill="{walk.BG}"/>{figure}<svg x="176" y="34" width="222" height="76" viewBox="-4 -10 224 76">{plot}</svg>', css + plot_css


def map_picture():
    out = ('<rect width="412" height="140" fill="#cfe6d2"/><path d="M0 96Q90 70 170 104T412 84V140H0Z" fill="#9fd0ea"/>'
           '<path d="M0 40H412M120 0V140M290 0V140M0 12L412 128" stroke="#fff" stroke-width="7"/><path class="route" '
           'd="M62 112C120 40 180 120 236 66S320 40 344 52" fill="none" stroke="#e4572e" stroke-width="5" stroke-dasharray="12 9" stroke-linecap="round"/>')
    for i, (x, y) in enumerate([(62, 112), (206, 92), (344, 58)]):
        out += (f'<g transform="translate({x} {y})"><g class="pin" style="animation-delay:{i * .5}s"><path d="M0 0C-16 -18 -18 -24 -18 -30A18 18 0 0 1 '
                '18 -30C18 -24 16 -18 0 0Z" fill="#16203a"/><path d="M-10 -32L0 -37L10 -32L0 -27Z" fill="#fff"/></g></g>')
    return out, ("@keyframes route{to{stroke-dashoffset:-84}}.route{animation:route 4s linear infinite}"
                 "@keyframes pin{0%,70%,100%{transform:translateY(0)}80%{transform:translateY(-9px)}}.pin{animation:pin 3s ease-in-out infinite}")


PICTURES = {"reinforcement-learning": game_picture, "real-time-ocr": ocr_picture, "frailty-assessment": gait_picture, "uniroute": map_picture}


def card(c, key):
    title, about = PROJECTS[key]
    picture, css = PICTURES[key]()
    return svg(412, 256, '<defs><clipPath id="card"><rect x="2" y="2" width="408" height="248" rx="13"/></clipPath></defs><rect x="1" y="1" width="410" '
               f'height="250" rx="14" fill="{c["card"]}" stroke="{c["line"]}" stroke-width="2"/><g clip-path="url(#card)">{picture}</g>'
               f'{text(title, 20, 175, 25, c["ink"], "heading")}{paragraph(about, 20, 201, 16.5, c["dim"], 374, 22)}', css, f"{title}: {about}", True)


def sticker(key, tilt):
    label, color = TOOLS[key]
    size = min(14, 14 * 62 / text_width(label, 14, "bold"))
    return svg(88, 98, f'<g transform="rotate({tilt} 44 49)"><rect x="6" y="9" width="76" height="82" rx="14" opacity=".22"/><rect x="6" y="6" width="76" '
               f'height="82" rx="14" fill="#fff" stroke="#d5dbe3"/><rect x="10" y="10" width="68" height="74" rx="10" fill="{color}"/>'
               f'{icon(key, 28, 18, 32, "#fff")}{text(label, 44, 71, size, "#fff", "bold", "middle")}</g>', label=label, fixed=True)


def keycap(key, theme):
    label = LINKS[key]
    w = round(text_width(label, 17, "bold") + 58)
    face, side, ink = ("#f2efe8", "#b8b2a4", "#16203a") if theme == "dark" else ("#1f2945", "#0c1226", "#ffffff")
    return svg(w, 50, f'<rect width="{w}" height="46" rx="9" fill="{side}"/><rect width="{w}" height="40" rx="9" fill="{face}"/>'
               f'{icon(key, 14, 10, 20, ink)}{text(label, 43, 26, 17, ink, "bold")}', label=label, fixed=True)


def main():
    for folder in ("projects", "tools", "links"):
        (ASSETS / folder).mkdir(parents=True, exist_ok=True)
    for theme, colors in THEMES.items():
        for key in PROJECTS:
            (ASSETS / f"projects/{key}-{theme}.svg").write_text(card(colors, key))
        for key in LINKS:
            (ASSETS / f"links/{key}-{theme}.svg").write_text(keycap(key, theme))
    for key, tilt in zip(TOOLS, [-4, 3, -2, 4, -3, 2, -4, 3, -2]):
        (ASSETS / f"tools/{key}.svg").write_text(sticker(key, tilt))


if __name__ == "__main__":
    main()
