"""A self-playing game of Breakout, simulated once and baked into keyframes."""
import random
from functools import cache
from math import cos, radians, sin

ROWS = ["#e8524e", "#ee7a3b", "#eda233", "#56b865", "#3f9fd8"]
W, H, PADDLE_Y, SPEED, R, HALF = 600, 340, 310, 480, 7, 46
BRICKS = [(16 + i * 57, 44 + j * 20, 52, 15, ROWS[j]) for j in range(5) for i in range(10)]


def play(seed, shortest=7, longest=11):
    """Play until the ball is back where it started, so the loop has no jump."""
    rng = random.Random(seed)
    alive = dict(enumerate(BRICKS))
    start = W / 2 + rng.uniform(-120, 120)
    x, y, t, dt = start, PADDLE_Y, 0, 1 / 150
    a = radians(rng.choice([-1, 1]) * rng.uniform(14, 45))
    vx, vy = SPEED * sin(a), -SPEED * cos(a)
    path, paddle, hits = [(0, x, y)], [(0, x - HALF * .6 * sin(a))], {}
    while t < longest:
        t += dt
        nx, ny, bounced = x + vx * dt, y + vy * dt, False
        if not 6 + R <= nx <= W - 6 - R:
            vx, nx, bounced = -vx, min(max(nx, 6 + R), W - 6 - R), True
        if ny < 6 + R:
            vy, ny, bounced = -vy, 6 + R, True
        for i, (bx, by, bw, bh, _) in alive.items():
            if bx - R < nx < bx + bw + R and by - R < ny < by + bh + R:
                if bx - R < x < bx + bw + R:
                    vy = -vy
                else:
                    vx = -vx
                hits[i] = t
                del alive[i]
                nx, ny, bounced = x, y, True
                break
        if ny >= PADDLE_Y and vy > 0:
            if t > shortest and abs(nx - start) < 9:
                return path + [(t, start, PADDLE_Y)], paddle + [(t, paddle[0][1])], hits, t
            a = radians(rng.choice([-1, 1]) * rng.uniform(12, 52))
            vx, vy, ny = SPEED * sin(a), -SPEED * cos(a), PADDLE_Y
            paddle.append((t, min(max(nx - HALF * .7 * sin(a), 6 + HALF), W - 6 - HALF)))
            path.append((t, nx, ny))
        elif bounced:
            path.append((t, nx, ny))
        x, y = nx, ny
    return None


@cache
def game():
    """Return (svg, css) for a 600 x 340 playfield."""
    path, paddle, hits, loop = max(filter(None, map(play, range(90))), key=lambda g: len(g[2]))

    def frames(name, points):
        body = "".join(f"{100 * t / loop:.3f}%{{transform:translate({x:.1f}px,{y:.1f}px)}}" for t, x, y in points)
        return f"@keyframes {name}{{{body}}}"

    css = (frames("ball", path) + frames("pad", [(t, x, PADDLE_Y + 7) for t, x in paddle]) +
           f".ball{{animation:ball {loop:.2f}s linear infinite}}.pad{{animation:pad {loop:.2f}s ease-in-out infinite}}")
    body = ""
    for i, (x, y, w, h, col) in enumerate(BRICKS):
        cls = ""
        if i in hits:
            p = 100 * hits[i] / loop
            css += (f"@keyframes h{i}{{0%,{p:.2f}%{{opacity:1;fill:{col}}}{p + .05:.2f}%{{opacity:1;fill:#fff}}"
                    f"{min(p + 1.6, 97):.2f}%,97.5%{{opacity:0;fill:{col}}}100%{{opacity:1;fill:{col}}}}}"
                    f".h{i}{{animation:h{i} {loop:.2f}s linear infinite}}")
            cls = f' class="h{i}"'
        body += f'<rect{cls} x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}"/>'
    body += (f'<g class="pad" style="transform:translate({paddle[0][1]:.0f}px,{PADDLE_Y + 7}px)">'
             f'<rect x="{-HALF}" width="{2 * HALF}" height="12" fill="{ROWS[0]}"/></g>'
             f'<g class="ball" style="transform:translate({path[1][1]:.0f}px,{path[1][2]:.0f}px)">'
             f'<rect x="-7" y="-7" width="14" height="14" fill="#f3f3f6"/></g>')
    return body, css
