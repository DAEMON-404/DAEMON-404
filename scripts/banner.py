"""The banner at the top of the README.

Six letters stand on six lengths of bar, and next to them a daemon looks out of six lines in the same six colours. On load
its eyes come on, and its teeth light up together with the bar. Then the prompt types "ping", and the answer spreads out
from its head, one line after the other. From then on a quiet ping goes out every ten seconds, and the daemon blinks.
Whoever asks for less motion gets the finished picture.

To change who looks out, put another word into FACE and run draw.py.
"""
import json
import math
import re
from pathlib import Path

import daemon
from draw import DAWN, NIGHT, PHONE, PICTURES, SIX, TURNS, WIDE, mix
from subset import subset

HERE = Path(__file__).parent
FACE = "flat"                                               # flat, cream or colour, or logo for the six lambdas
SOFT = dict(gold="#ea9d34", pine="#286983", foam="#56949f", iris="#907aa9", rose="#d7827e", love="#b4637a")
TONES = NIGHT, dict(DAWN, **SOFT)                           # large shapes may be lighter than letters on a light page

# ---- the wordmark

LETTERS = json.loads((HERE / "wordmark.json").read_text("utf-8"))                       # a capital is 1000 high
SHIFT = [x - LETTERS[0]["left"] for x in (0, 6, 24, 24, 24, 24)]                        # a little air on both sides of the Λ
FEET = [(letter["left"] + x, letter["right"] + x) for letter, x in zip(LETTERS, SHIFT)]
SPAN = FEET[-1][1] / 1000                                                               # its width, in heights of a capital

# ---- the logo

LAMBDA = [(-624, 249.415), (-496, 27.713), (64, 997.661), (-192, 997.661), (-320, 775.959), (-448, 997.661),
          (-576, 997.661), (-640, 886.81), (-448, 554.256)]                             # the lower left one, seen from the middle
TALL, BROAD = 1995.322, 2304
STEPS = 20                                                                              # points in a sixth of a line round it

# ---- the clock, in seconds

PIECE = dict(wait=.25, apart=.08, lasts=.7)
FILL = dict(wait=.65, apart=.08, lasts=.4)
TYPE = [1] + [.06] * 3 + [.055, .17] + [.038] * 13                                      # before each letter of the command
REPLY = dict(wait=1.93, apart=.08, lasts=.65)
AGAIN = dict(wait=12, apart=.16, lasts=10)

COMMAND = "$ ping ", "daemon-sec.xyz"
LABEL = "DΛΣMӨП: ethical hacking graduate, open to offensive security roles. daemon-sec.xyz"


def n(value):
    return f"{value:.2f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(value) < .005 else f"{value:.2f}".rstrip("0").rstrip(".")


def turned(x, y, degrees):
    way = math.radians(degrees)
    return x * math.cos(way) - y * math.sin(way), x * math.sin(way) + y * math.cos(way)


def delay(times, i):
    return f"{n(times['wait'] + i * times['apart'])}s"


def plate(wide, tall, cut):
    """The frame round the logo on the site: a box with its first and last corner cut off."""
    return f"M{cut} .5H{wide - .5}V{tall - cut}L{wide - cut} {tall - .5}H.5V{cut}Z"


def wordmark(tone, x, base, cap):
    shapes = "".join(f'<path transform="translate({n(shift)})" d="{letter["d"]}"/>' for letter, shift in zip(LETTERS, SHIFT))
    return f'<g transform="translate({x} {n(base)}) scale({cap / 1000:.5f})" fill="{tone["ink"]}">{shapes}</g>'


def bar(tone, x, y, cap, high, slit):
    """Under each letter a length of its own; the slits are in the middle of the white between two letters."""
    cuts = [-slit / 2] + [(a[1] + b[0]) / 2 * cap / 1000 for a, b in zip(FEET, FEET[1:])] + [SPAN * cap + slit / 2]
    return "".join(f'<rect class="fill" style="animation-delay:{delay(FILL, i)}" x="{n(x + start + slit / 2)}" y="{n(y)}" '
                   f'width="{n(end - start - slit)}" height="{high}" fill="{tone[SIX[i]]}"/>'
                   for i, (start, end) in enumerate(zip(cuts, cuts[1:])))


def logo(tone, x, y, scale, away):
    """Each lambda is darker where it goes under the next one. It comes in along its own leg, so it never touches another."""
    shades, shapes = "", ""
    for i, name in enumerate(SIX):
        place = lambda px, py: " ".join(n(a + b * scale) for a, b in zip((x, y), turned(px, py, TURNS[name])))
        (x1, y1), (x2, y2) = (place(*end).split() for end in ((-640, 0), (-192, 775.959)))
        dark = tone["base"] if tone["name"] == "night" else tone["ink"]
        stops = "".join(f'<stop offset="{at}" stop-color="{mix(tone[name], dark, share)}"/>' for at, share in ((0, .2), (.3, .1), (1, 0)))
        shades += f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops}</linearGradient>'
        dx, dy = turned(away * .5, away * math.sqrt(.75), TURNS[name])
        shapes += (f'<path class="piece" style="--x:{n(dx)}px;--y:{n(dy)}px;animation-delay:{delay(PIECE, i)}" '
                   f'd="M{" ".join(place(*point) for point in LAMBDA)}Z" fill="url(#{name})"/>')
    return f"<defs>{shades}</defs>{shapes}"


def distance(x, y):
    """How far a point is from the nearest side of the nearest lambda, all in the units of the logo."""
    nearest = math.inf
    for turn in TURNS.values():
        px, py = turned(x, y, -turn)
        for (ax, ay), (bx, by) in zip(LAMBDA, LAMBDA[1:] + LAMBDA[:1]):
            along = ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)
            along = min(max(along, 0), 1)
            nearest = min(nearest, math.hypot(ax + along * (bx - ax) - px, ay + along * (by - ay) - py))
    return nearest


def ring(x, y, scale, radius):
    """The line that keeps this distance from the logo, its inner corners a little rounded. A sixth of it is measured, from
    outside inwards, and turned five times."""
    sixth = []
    for i in range(STEPS):
        out, near = BROAD / 2 + radius, 0
        way = math.pi / 3 * i / STEPS
        while distance(out * math.cos(way), out * math.sin(way)) > radius:
            out -= 24
        near, out = out, out + 24
        for _ in range(12):
            middle = (near + out) / 2
            if distance(middle * math.cos(way), middle * math.sin(way)) > radius:
                out = middle
            else:
                near = middle
        sixth.append(out)
    sixth = [(sixth[i - 1] + 2 * sixth[i] + sixth[(i + 1) % STEPS]) / 4 for i in range(STEPS)]
    points = [(x + far * scale * math.cos(way), y + far * scale * math.sin(way))
              for i in range(6 * STEPS) for far, way in [(sixth[i % STEPS], math.pi / 3 * i / STEPS)]]
    middles = [((ax + bx) / 2, (ay + by) / 2) for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1])]
    return f"M{middles[-1][0]:.1f} {middles[-1][1]:.1f}" + "".join(
        f"Q{px:.1f} {py:.1f} {mx:.1f} {my:.1f}" for (px, py), (mx, my) in zip(points, middles)) + "Z"


def rings(tone, paths, filled, behind, shape, size, fades):
    ground = tone["base"]
    lines = "".join(f'<path class="ring" style="animation-delay:{delay(REPLY, i)},{delay(AGAIN, i)}" d="{path}" {"fill" if filled else "stroke"}="{tone[SIX[i]]}"/>'
                    for i, path in enumerate(paths))
    veils = "".join(f'<linearGradient id="veil{i}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop stop-color="{ground}"/>'
                    f'<stop offset="1" stop-color="{ground}" stop-opacity="0"/></linearGradient>' for i, (x1, y1, x2, y2) in enumerate(fades))
    veiled = "".join(f'<path d="{shape}" fill="url(#veil{i})"/>' for i in range(len(fades)))
    return (f'<defs><clipPath id="plate"><path d="{shape}"/></clipPath>{veils}</defs><g clip-path="url(#plate)">'
            f'{behind}<g{"" if filled else ' fill="none" stroke-width="1.25"'}>{lines}</g>{veiled}</g>')


def prompt(tone, x, base, size):
    """The last line, a cover that draws back from it letter by letter, and the block that writes it."""
    cell, count = .6 * size, len(COMMAND[1]) + len(COMMAND[0]) - 2
    start, end = x - .046 * size + 2 * cell, x - .046 * size + (2 + count) * cell
    words = f'<tspan fill="{tone["muted"]}">{COMMAND[0]}</tspan><tspan fill="{tone["ink"]}">{COMMAND[1]}</tspan>'
    shapes = (f'<text class="regular" x="{n(x - .046 * size)}" y="{n(base)}" font-size="{n(size)}">{words}</text>'
              f'<rect class="cover" x="{n(start)}" y="{n(base - size)}" width="{n(end - start)}" height="{n(1.4 * size)}" fill="{tone["base"]}"/>'
              f'<rect class="caret" x="{n(end + .14 * size)}" y="{n(base - .7 * size)}" width="{n(.5 * size)}" height="{n(.7 * size)}" fill="{tone["gold"]}"/>')
    lasts, now, cover, caret = sum(TYPE[1:]) + .05, 0, "", ""
    for typed, pause in enumerate([0] + TYPE[1:]):
        now += pause
        cover += f"{n(100 * now / lasts)}%{{transform:scaleX({n(1 - typed / count)})}}"
        caret += f"{n(100 * now / lasts)}%{{transform:translateX({n((typed - count) * cell)}px)}}"
    return shapes, (f".cover{{animation:cover {n(lasts)}s {TYPE[0]}s steps(1,end) backwards}}@keyframes cover{{{cover}}}"
                    f".caret{{animation:caret {n(lasts)}s {TYPE[0]}s steps(1,end) backwards}}@keyframes caret{{{caret}}}")


def banner(tone, phone, who=FACE):
    if phone:
        wide, edge, cut = PHONE, 20, 14
        cap = (wide - 2 * edge) / SPAN                                                  # from edge to edge
        under, high, slit = edge + cap + 11, 4, 2
        words, size, lead, small = ("Ethical hacking", "graduate, open", "to offensive", "security roles"), 14.5, 22.5, 12
        top, height = under + high + 24, 118
        radii, away = (10, 18, 27, 37, 48, 60), 15
        fades = (160, 0, 206, 0), (0, under + high, 0, top)
    else:
        wide, edge, cut = WIDE, 45, 24
        cap = 94
        under, high, slit = edge + cap + 18, 6, 3
        words = "Ethical hacking graduate, open to offensive security roles",
        size = SPAN * cap / (.6 * len(words[0]) - .168)                                 # exactly as long as the wordmark
        lead, small = 0, size
        top, height = edge, 2 * cap                                                     # the baseline runs through the middle
        radii, away = (17, 27, 38, 51, 66, 83), 28
        fades = (545, 0, 650, 0),
    foot = top + height
    tall, scale = round(foot + edge), height / TALL
    x, y = wide - edge - BROAD / 2 * scale, top + height / 2
    first = (under + high + 28 if not phone else top) + .7 * size
    shape = plate(wide, tall, cut)
    if who == "logo":
        paths, behind, front = [ring(x, y, scale, radius / scale) for radius in radii], "", logo(tone, x, y, scale, away)
        entrance = (f".piece{{animation:slide {PIECE['lasts']}s cubic-bezier(.6,0,.1,1) backwards}}"
                    "@keyframes slide{from{transform:translate(var(--x),var(--y))}}")
    else:                                                                               # a head stands a little taller than the logo
        stands, x, y = (128, 238, top + height / 2 - 1) if phone else (210, 702, tall / 2)
        box = (x - 110, under + high - 4, wide + 12, tall + 12) if phone else (x - 190, -12, wide + 12, tall + 12)
        paths, behind, front, off = getattr(daemon, who)(tone, x, y, stands / (690 if who == "flat" else 720), box, radii)
        front = re.sub(r"DELAY(\d)", lambda found: delay(FILL, int(found[1])), front)
        entrance = (".arrow{animation:wake .01s .3s backwards}@keyframes wake{from{opacity:0}}"
                    ".line{animation:wake .01s .5s backwards,blink 10s 12s step-end infinite}@keyframes blink{0%,5%{opacity:0}2.5%,7.5%,to{opacity:1}}"
                    f".tooth{{animation:bite {FILL['lasts']}s backwards}}@keyframes bite{{from{{fill:{off}}}}}")
    night = tone["name"] == "night"
    rest, bright, again = (.22, .85, .5) if night else (.34, 1, .7)
    line, typing = prompt(tone, edge, foot, small)
    style = (
        f"@font-face{{font-family:medium;src:url(data:font/woff;base64,{subset(HERE / 'fonts/DMMono-Medium.ttf', ''.join(words))})}}"
        f"@font-face{{font-family:regular;src:url(data:font/woff;base64,{subset(HERE / 'fonts/DMMono-Regular.ttf', ''.join(COMMAND))})}}"
        ".medium{font-family:medium,ui-monospace,Menlo,Consolas,monospace}.regular{font-family:regular,ui-monospace,Menlo,Consolas,monospace}"
        ".fill,.cover{transform-box:fill-box;transform-origin:100% 50%}.cover{transform:scaleX(0)}"
        f".ring{{opacity:{rest}}}"
        "@media (prefers-reduced-motion:no-preference){"
        f"{entrance}"
        f".fill{{animation:fill {FILL['lasts']}s cubic-bezier(.3,.7,.2,1) backwards}}@keyframes fill{{from{{transform:scaleY(.33)}}}}"
        f"{typing}"
        f".ring{{animation:reply {REPLY['lasts']}s ease-out backwards,again {AGAIN['lasts']}s ease-in-out infinite}}"
        f"@keyframes reply{{from{{opacity:0}}35%{{opacity:{bright}}}}}@keyframes again{{0%,18%,to{{opacity:{rest}}}6%{{opacity:{again}}}}}"
        "}")
    sentence = "".join(f'<text class="medium" x="{n(edge - .08 * size)}" y="{n(first + i * lead)}" font-size="{n(size)}" fill="{tone["ink"]}">{part}</text>'
                       for i, part in enumerate(words))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {tall}" width="{wide}" height="{tall}" role="img" aria-label="{LABEL}">'
            f'<style>{style}</style><path d="{shape}" fill="{tone["base"]}"/>{rings(tone, paths, who in ('cream', 'colour'), behind, shape, (wide, tall), fades)}'
            f'<path d="{shape}" fill="none" stroke="{tone["overlay"] if night else tone["line"]}"/>'
            f'{wordmark(tone, edge, edge + cap, cap)}{bar(tone, edge, under, cap, high, slit)}{sentence}{line}{front}</svg>\n')


def banners():
    for tone in TONES:
        for phone in (False, True):
            (PICTURES / f"banner-{'phone-' if phone else ''}{tone['name']}.svg").write_text(banner(tone, phone), "utf-8")
