"""The daemon next to the wordmark: horns, a shell prompt for eyes and the six colours for teeth. Three ways to draw it."""
import math
from functools import lru_cache

from draw import SIX, curve, level_lines, mix

# The head as it is in the avatar, which is 1000 wide and high, with its middle at 500, 473.
LEFT = [(500, 372), (404, 372), (318, 262), (306, 128), (222, 262), (222, 408), (300, 520), (300, 690), (398, 818), (500, 818)]
RIGHT = [(1000 - x, y) for x, y in LEFT]
HEAD = LEFT + RIGHT[-2:0:-1]

# And in squares: from which to which column, row by row.
ROWS = [((2, 2), (13, 13)), ((1, 2), (13, 14)), ((1, 2), (13, 14)), ((0, 2), (13, 15)), ((0, 3), (12, 15)), ((0, 3), (12, 15)),
        ((0, 5), (10, 15)), ((0, 15),), ((1, 14),)] + [((2, 13),)] * 9 + [((3, 12),), ((4, 11),)]
SQUARES = {(x, y) for y, runs in enumerate(ROWS) for a, b in runs for x in range(a, b + 1)}
ARROW = {(3, 10), (4, 10), (4, 11), (5, 11), (5, 12), (6, 12), (4, 13), (5, 13), (3, 14), (4, 14)}
LINE = {(9, 14), (10, 14), (11, 14)}
TEETH = [{(x, 16), (x, 17)} for x in range(5, 11)]
MOUTH = {(4, 16), (11, 16), (4, 17), (11, 17)} | {(x, 18) for x in range(5, 11)}


@lru_cache(None)
def far(x, y):
    """How far a point is from the head's outline; below zero inside it."""
    nearest, inside = math.inf, False
    for (ax, ay), (bx, by) in zip(HEAD, HEAD[1:] + HEAD[:1]):
        along = min(max(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0), 1)
        nearest = min(nearest, math.hypot(ax + along * (bx - ax) - x, ay + along * (by - ay) - y))
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    return -nearest if inside else nearest


def shades(tone):
    """the face, its far side, what shows through its holes, and a tooth that is off"""
    hole = "#131516" if tone["name"] == "night" else tone["base"]
    return tone["ink"], mix(tone["ink"], tone["base"], .13), hole, mix(hole, tone["ink"], .12)


def flat(tone, x, y, scale, box, radii):
    """The lines round the head as paths to be stroked, and the head itself."""
    face, far_side, hole, off = shades(tone)
    place = lambda points: "M" + " ".join(f"{x + (px - 500) * scale:.1f} {y + (py - 473) * scale:.1f}" for px, py in points)
    height = lambda px, py: far(round((px - x) / scale + 500, 1), round((py - y) / scale + 473, 1)) * scale
    lines = ["".join(curve(*line, 6) for line in level_lines(height, box, 4, radius)) for radius in radii]
    teeth = "".join(f'<path class="tooth" style="animation-delay:DELAY{i}" d="{place([(l, 682), (l + 32, 682), (l + 32, 732), (l, 732)])}Z" fill="{tone[name]}"/>'
                    for i, name in enumerate(SIX) for l in [386 + i * 38.6])
    return lines, "", (
        f'<path d="{place(HEAD)}Z" fill="{face}"/><path d="{place(RIGHT)}Z" fill="{far_side}"/>'
        f'<g fill="none" stroke="{hole}" stroke-width="{44 * scale:.1f}"><path class="arrow" d="{place([(362, 478), (438, 540), (362, 602)])}"/>'
        f'<path class="line" d="{place([(548, 602), (650, 602)])}"/></g>'
        f'<path d="{place([(372, 668), (628, 668), (628, 732), (604, 760), (396, 760), (372, 732)])}Z" fill="{hole}"/>{teeth}'), off


def squares(tone, x, y, scale, box, radii, colourful=False):
    """The same in the squares of a contribution calendar."""
    face, _, hole, off = shades(tone)
    step, size = 36 * scale, 30 * scale
    left, top = x - 8 * step, y - 10 * step
    draw = lambda cells: "".join(f"M{left + cx * step:.1f} {top + cy * step:.1f}h{size:.1f}v{size:.1f}h-{size:.1f}z" for cx, cy in sorted(cells))
    columns = range(math.ceil((box[0] - left) / step), math.ceil((box[2] - left) / step))
    lines, empty = [set() for _ in radii], set()
    for cell in ((cx, cy) for cx in columns for cy in range(math.floor((box[1] - top) / step), math.ceil((box[3] - top) / step))):
        if cell not in SQUARES:
            band = round(min(math.dist(cell, other) for other in SQUARES)) - 2
            (lines[band // 2] if band >= 0 and band % 2 == 0 and band // 2 < len(lines) else empty).add(cell)
    solid = SQUARES - ARROW - LINE - MOUTH - set().union(*TEETH)
    parts = {}
    for cx, cy in solid | ARROW | LINE:
        colour = tone[SIX[min(5, cy * 6 // 20)]] if colourful else face
        parts.setdefault(colour if cx < 8 else mix(colour, tone["base"], .14), set()).add((cx, cy))
    head = "".join(f'<path d="{draw(cells)}" fill="{colour}"/>' for colour, cells in sorted(parts.items()))
    teeth = "".join(f'<path class="tooth" style="animation-delay:DELAY{i}" d="{draw(cells)}" fill="{face if colourful else tone[SIX[i]]}"/>' for i, cells in enumerate(TEETH))
    quiet = tone["surface"] if tone["name"] == "night" else tone["overlay"]
    return [draw(cells) for cells in lines], f'<path d="{draw(empty | set().union(*lines))}" fill="{quiet}"/>', (
        f'{head}<path class="arrow" d="{draw(ARROW)}" fill="{hole}"/><path class="line" d="{draw(LINE)}" fill="{hole}"/>'
        f'<path d="{draw(MOUTH)}" fill="{hole}"/>{teeth}'), off


def cream(*where):
    return squares(*where)


def colour(*where):
    return squares(*where, colourful=True)
