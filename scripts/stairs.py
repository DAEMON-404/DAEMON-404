"""The stairs in the README: DΛΣMӨП climbs six of them to an open door.

They are the way through TombWatcher, a Hack The Box machine: one account a stair, and under its name what led there. The
edge of every stair has the colour that its letter has in the banner.
"""
import html
from itertools import groupby
from math import hypot

import draw
from draw import PHONE, PICTURES, SIX, WIDE, mix, notched
from subset import subset

WHERE = ("TombWatcher", "Hack The Box")
WAY = [("henry", ""), ("alfred", "WriteSPN"), ("ansible_dev$", "ReadGMSAPassword"), ("sam", "ForceChangePassword"),
       ("john", "WriteOwner"), ("cert_admin", "AD Recycle Bin"), ("Administrator", "ADCS ESC15")]
ABOUT = "TombWatcher, a Hack The Box machine, as six stairs up to an open door: " + ", ".join(
    f"{who} by {how}" if how else who for who, how in WAY)

# Of two colours the first is far from the door, the second near it.
NIGHT = dict(draw.NIGHT, sun="", front="#282828",
             tread=("#262523", "#6b5236"), riser=("#131516", "#231f1b"), shadow="#111314",
             face=("#a8986f", "#f7e9c4"), side="#34302b", top=("#4d4033", "#8d683c"),
             room="#151718", door="#f6c177", jamb="#a87840")
DAWN = dict(draw.DAWN, sun="#fae3a0", front="#f2e5bc",
            tread=("#e6d29b", "#e3cc92"), riser=("#fffbe6", "#f8ecc2"), shadow="#c4ac72",
            face=("#3c3836", "#3c3836"), side="#9a8a72", top=("#6f6357", "#6f6357"),
            room="#b59b62", door="#ea9d34", jamb="#c27a1c")

# The line climbs the stairs in the dark, the door opens, and its light runs down over the letters. It stays on for a
# while, then the door closes and it starts again. Where less motion is asked for, the light is simply on.
LOOP = 15
MOTION = (".way{{stroke-dasharray:1 2}}@media (prefers-reduced-motion:no-preference){{"
          ".way,.open,.spill,.dusk{{animation:way {loop}s infinite both}}.open{{transform-origin:{hinge:.1f}px 0;animation-name:open}}"
          ".spill{{animation-name:spill}}.dusk{{animation-name:dusk}}"
          "@keyframes way{{0%,{t[0]}{{stroke-dashoffset:1;animation-timing-function:cubic-bezier(.5,.05,.4,1)}}"
          "{t[1]},{t[6]}{{stroke-dashoffset:0;animation-timing-function:cubic-bezier(.6,0,.6,1)}}to{{stroke-dashoffset:-1}}}}"
          "@keyframes open{{0%,{t[1]}{{transform:scaleX(0);animation-timing-function:cubic-bezier(.3,0,.2,1)}}"
          "{t[2]},{t[4]}{{transform:none;animation-timing-function:cubic-bezier(.7,0,.8,1)}}{t[5]},to{{transform:scaleX(0)}}}}"
          "@keyframes spill{{0%,{t[1]},{t[5]},to{{opacity:0}}{t[2]},{t[4]}{{opacity:.9}}}}"
          "@keyframes dusk{{0%,{t[1]}{{transform:translateX({all:.0f}px);animation-timing-function:cubic-bezier(.3,.1,.5,1)}}"
          "{t[3]},{t[4]}{{transform:none;animation-timing-function:cubic-bezier(.5,0,.6,1)}}{t[5]},to{{transform:translateX({all:.0f}px)}}}}}}")
TIMES = .5, 2.7, 3.2, 4.1, 13, 13.8, 13.9                   # climb, open, wide open, all lit, close, dark, and the line goes


# The letters: outlines in percent of a capital's height, x to the right and y up. A hole comes after its outline.

def bend(a, b, c, d, steps=24):
    """The points of a Bézier curve, without its first one."""
    return [tuple((1 - t) ** 3 * a[i] + 3 * t * (1 - t) ** 2 * b[i] + 3 * t * t * (1 - t) * c[i] + t ** 3 * d[i]
                  for i in (0, 1)) for t in (step / steps for step in range(1, steps + 1))]


def oval(x, y, across, up, full=.66):
    """An oval round x, y. The fuller it is, the closer it comes to a box."""
    points = [(x + across, y)]
    for (ax, ay), (bx, by) in (((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1)), ((0, -1), (1, 0))):
        b, c, d = ((x + across * (ax * u + bx * v), y + up * (ay * u + by * v)) for u, v in ((1, full), (full, 1), (0, 1)))
        points += bend(points[-1], b, c, d)
    return points[1:]


def part(ring, y, side):
    """What a ring has above the height y (side 1) or below it (side -1)."""
    points = []
    for a, b in zip(ring[-1:] + ring, ring):
        if ((a[1] - y) * side > 0) != ((b[1] - y) * side > 0):
            t = (y - a[1]) / (b[1] - a[1])
            points.append((a[0] + t * (b[0] - a[0]), y))
        if (b[1] - y) * side > 0:
            points.append(b)
    return points


EYE = oval(45.5, 50, 20.5, 32.5)
LETTERS = [
    [[(0, 0), (0, 100), (33, 100), *bend((33, 100), (66, 100), (80.5, 84), (80.5, 50)),
      *bend((80.5, 50), (80.5, 16), (66, 0), (33, 0))],
     [(24.6, 20.4), (24.6, 79.6), (32, 79.6), *bend((32, 79.6), (48, 79.6), (55, 71), (55, 50)),
      *bend((55, 50), (55, 29), (48, 20.4), (32, 20.4))]],
    [[(0, 0), (31, 100), (62, 100), (93, 0), (67, 0), (48.3, 75), (44.7, 75), (26, 0)]],
    [[(0, 0), (76, 0), (76, 20.4), (33, 20.4), (54.5, 50.4), (33.5, 79.6), (74.5, 79.6), (74.5, 100), (0, 100),
      (0, 83.5), (26, 50.4), (0, 16.5)]],
    [[(0, 0), (0, 100), (34, 100), (51, 37), (68, 100), (102, 100), (102, 0), (77.4, 0), (77.4, 60), (61, 0), (41, 0),
      (24.6, 60), (24.6, 0)]],
    [oval(45.5, 50, 45.5, 51.5), part(EYE, 58, 1), part(EYE, 42, -1)],
    [[(0, 0), (0, 100), (84, 100), (84, 0), (59.4, 0), (59.4, 79.6), (24.6, 79.6), (24.6, 0)]]]
DOOR = (24.6, 59.4, 79.6)               # the opening in the last letter: from, to and how high
FRONT, REAR = .42, .74                  # where the letters stand on their stairs. 0 is a stair's front edge, 1 its back


def width(letter):
    return max(x for x, _ in letter[0])


def path(*rings):
    return "".join("M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in ring) + "Z" for ring in rings)


def turn(ring):
    """Positive or negative, depending on which way round a ring runs."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring[-1:] + ring, ring))


class Stairs:
    def __init__(self, colours, phone):
        self.colours, self.phone, self.parts = colours, phone, []
        if phone:
            self.width, self.capital, self.rise, self.gap, left, above, below = PHONE, 47, 15, 2.8, 30, 20, 190
            self.back, self.start, self.stroke, self.sun = (14, 10.5), 13, 2.6, (52, 50)
        else:
            self.width, self.capital, self.rise, self.gap, left, above, below = WIDE, 126, 31, 7.5, 79, 24, 58
            self.back, self.start, self.stroke, self.sun = (39, 29), 22, 3.4, (120, 141)
        self.unit = self.capital / 100
        self.floor = above + self.back[1] * REAR + self.capital + 6 * self.rise
        self.height = round(self.floor + below)
        self.ys = [self.floor - self.rise * i for i in range(7)]
        self.xs = [-60, left]                                   # stair i goes from xs[i] to xs[i + 1], at the height ys[i]
        for letter in LETTERS:
            self.xs.append(self.xs[-1] + width(letter) * self.unit + 2 * self.gap)
        self.xs[-1] = self.width + 60

    def put(self, part):
        self.parts.append(part)

    def at(self, x, y, depth=0):
        return x - self.back[0] * depth, y - self.back[1] * depth

    def light(self, x):
        """How near the door a place is: 0 at the foot of the stairs, 1 at the right edge."""
        return min(1, max(0, (x - self.xs[1]) / (self.width - self.xs[1])))

    def draw(self):
        c, w, h = self.colours, self.width, self.height
        frame = notched(.5, .5, w - 1, h - 1, 14)
        self.put(f'<clipPath id="plate"><path d="{frame}"/></clipPath><g clip-path="url(#plate)">'
                 f'<path d="M0 0H{w}V{h}H0Z" fill="{c["base"]}"/>')
        if c["sun"]:
            up, radius = self.sun
            self.put(f'<circle cx="{w * .218:.0f}" cy="{self.floor - up:.0f}" r="{radius}" fill="{c["sun"]}"/>')
        for i in range(6, 0, -1):                               # from the far end, so that what is nearer covers the rest
            tread = self.stair(i)
            letter = [[(self.xs[i] + self.gap + x * self.unit, self.ys[i] - y * self.unit) for x, y in ring]
                      for ring in LETTERS[i - 1]]
            self.shadow(i, letter, tread)
            self.sides(i, letter)
            if i == 6:
                self.doorway()
            face = path(*[[self.at(*p, FRONT) for p in ring] for ring in letter])
            self.put(f'<path d="{face}" fill="{mix(*c["face"], self.light(self.xs[i]))}" fill-rule="evenodd"/>')
        self.stair(0)
        self.put(f'<linearGradient id="dusk"><stop offset=".6" stop-color="{c["base"]}" stop-opacity=".68"/>'
                 f'<stop offset="1" stop-color="{c["base"]}" stop-opacity="0"/></linearGradient>'
                 f'<rect x="{-1.7 * w:.0f}" width="{1.7 * w:.0f}" height="{h}" fill="url(#dusk)" class="dusk"/>')
        self.way()
        if self.phone:
            self.legend()
        else:
            self.labels()
        self.put(f'</g><path d="{frame}" fill="none" stroke="{c["line"]}"/>')

    def stair(self, i):
        c, a, b, y = self.colours, self.xs[i], self.xs[i + 1], self.ys[i]
        tread = path([self.at(a, y), self.at(b, y), self.at(b, y, 1), self.at(a, y, 1)])
        self.put(f'<path d="{tread}" fill="{mix(*c["tread"], self.light(a) ** 2)}"/>')
        if i:
            low = y + self.rise
            riser = path([self.at(a, y), self.at(a, y, 1), self.at(a, low, 1), self.at(a, low)])
            self.put(f'<path d="{riser}" fill="{mix(*c["riser"], self.light(a))}"/>')
        return tread

    def shadow(self, i, letter, tread):
        y = self.ys[i]
        shadow = path(*[[self.at(u - (y - v) * .5, y, FRONT - (y - v) / self.capital * 2) for u, v in ring]
                        for ring in letter])
        self.put(f'<clipPath id="s{i}"><path d="{tread}"/></clipPath>'
                 f'<path clip-path="url(#s{i})" d="{shadow}" fill="{self.colours["shadow"]}" opacity=".8"/>')

    def sides(self, i, letter):
        """The sides that can be seen: every stretch of the outline that looks up or to the left."""
        c, runs = self.colours, []
        for ring in letter:
            way = 1 if (turn(ring) > 0) == (ring is letter[0]) else -1

            def seen(edge):
                (x, y), (x2, y2) = edge
                return (y2 - y) * way * self.back[0] + (x - x2) * way * self.back[1] < -1e-6

            edges = list(zip(ring[-1:] + ring, ring))
            hidden = next(n for n, edge in enumerate(edges) if not seen(edge))
            runs += [(list(run), way) for visible, run in groupby(edges[hidden:] + edges[:hidden], seen) if visible]
        runs.sort(key=lambda run: -sum(x + y * .7 for (x, y), _ in run[0]) / len(run[0]))
        top = mix(*c["top"], self.light(self.xs[i]) ** 1.5)
        inside = self.xs[i] + self.gap + DOOR[0] * self.unit
        for n, (run, way) in enumerate(runs):
            jamb = i == 6 and run[0][0][0] > inside
            self.side(f"g{i}{n}", run, way, lambda up: c["jamb"] if jamb else mix(c["side"], top, up ** 1.5))

    def side(self, name, run, way, colour):
        """One stretch, drawn back into the depth. Its light depends on how far it looks up, and that changes along one
        line only. So a gradient with a stop at every corner is exact, on the flat parts and on the round ones."""
        ups = [max(0, (x2 - x) * way / hypot(x2 - x, y2 - y)) for (x, y), (x2, y2) in run]
        corners = [run[0][0]] + [end for _, end in run]
        front = [self.at(*p, FRONT) for p in corners]
        rear = [self.at(*p, REAR) for p in corners]
        depth = hypot(*self.back)
        ax, ay = self.back[1] / depth, -self.back[0] / depth    # across the depth: the line along which the light changes
        far = [ax * x + ay * y for x, y in front]
        long = far[-1] - far[0]
        stops = [(0, ups[0])]
        for before, after, place in zip(ups, ups[1:], far[1:]):
            offset = (place - far[0]) / long
            if abs(after - before) < .3:                        # a bend
                stops.append((offset, (after + before) / 2))
            else:                                               # a corner
                stops += [(offset, before), (offset, after)]
        stops = [(offset, colour(up)) for offset, up in stops + [(1, ups[-1])]]
        shape = path(front + rear[::-1])
        if len({ink for _, ink in stops}) == 1:
            self.put(f'<path d="{shape}" fill="{stops[0][1]}"/>')
            return
        x, y = front[0]
        self.put(f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" '
                 f'x1="{x:.1f}" y1="{y:.1f}" x2="{x + ax * long:.1f}" y2="{y + ay * long:.1f}">'
                 + "".join(f'<stop offset="{offset:.3f}" stop-color="{ink}"/>' for offset, ink in stops)
                 + f'</linearGradient><path d="{shape}" fill="url(#{name})"/>')

    def doorway(self):
        c, unit, y = self.colours, self.unit, self.ys[6]
        x = self.xs[6] + self.gap
        left, right, top = x + DOOR[0] * unit, x + DOOR[1] * unit, y - DOOR[2] * unit
        corners = [self.at(*p, REAR) for p in ((left, y), (right, y), (right, top), (left, top))]
        self.hinge = corners[0][0]
        self.put(f'<path d="{path(corners)}" fill="{c["room"]}"/>'
                 f'<path d="{path(corners)}" fill="{c["door"]}" class="open"/>')
        light = path([*corners[:2], self.at(right + 6 * unit, y), self.at(left - 14 * unit, y)])
        self.put(f'<path d="{light}" fill="{c["door"]}" opacity=".9" class="spill"/>')

    def way(self):
        """The front of the stairs, and on its edge the line from the first account to the light at the door."""
        c, xs, ys, start, half = self.colours, self.xs, self.ys, self.start, self.stroke / 2
        ends = [*xs[1:7], xs[6] + self.gap + (DOOR[0] - 13) * self.unit]
        stairs = "".join(f"H{xs[i]:.1f}V{ys[i]:.1f}" for i in range(1, 7))
        self.put(f'<path d="M-9 {ys[0]:.1f}{stairs}H{xs[7]:.1f}V{self.height + 9}H-9Z" fill="{c["front"]}"/>')
        edges = f'<path d="M{start} {ys[0]:.1f}H{ends[0]:.1f}" stroke="{c["ink"]}"/>' + "".join(
            f'<path d="M{xs[i]:.1f} {ys[i - 1] + half:.1f}V{ys[i]:.1f}H{ends[i] + (half if i == 6 else 0):.1f}" stroke="{c[SIX[i - 1]]}"/>'
            for i in range(1, 7))
        self.put(f'<mask id="way" maskUnits="userSpaceOnUse" x="0" y="0" width="{self.width}" height="{self.height}"><path '
                 f'd="M{start} {ys[0]:.1f}{stairs}H{ends[6] + half:.1f}" pathLength="1" class="way" fill="none" stroke="#fff" stroke-width="{2 * self.stroke:g}"/></mask>'
                 f'<g mask="url(#way)" fill="none" stroke-width="{self.stroke:g}" stroke-linejoin="round">{edges}</g>'
                 f'<circle cx="{start}" cy="{ys[0]:.1f}" r="{2 * self.stroke:.1f}" fill="{c["ink"]}"/>')

    def say(self, x, y, words, size, ink, more=""):
        self.put(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{self.colours[ink]}"{more}>{html.escape(words)}</text>')

    def labels(self):
        self.say(self.width - 26, self.height - 22, ", ".join(WHERE), 14, "muted", ' text-anchor="end"')
        self.say(17, self.ys[0] + 24, WAY[0][0], 14, "ink")
        for i in range(1, 7):
            self.say(self.xs[i] + 9, self.ys[i] + 20, WAY[i][0], 14, "ink")
            self.say(self.xs[i] + 9, self.ys[i] + 36, WAY[i][1], 12.5, "muted")

    def legend(self):
        """On a phone the names don't fit under the stairs, so they come below, each with its letter."""
        for i, words in enumerate(WHERE):
            self.say(20, 36 + 18 * i, words, 13, ("subtle", "muted")[i])
        for i, (who, how) in enumerate(WAY):
            y = self.floor + 34 + 23 * i
            self.say(42, y, who, 13, "ink")
            self.say(158, y, how, 12.5, "muted")
            if i:
                letter = path(*[[(u * .105, -v * .105) for u, v in ring] for ring in LETTERS[i - 1]])
                self.put(f'<path transform="translate({25 - width(LETTERS[i - 1]) * .0525:.1f} {y:.1f})" d="{letter}" '
                         f'fill="{self.colours[SIX[i - 1]]}" fill-rule="evenodd"/>')
            else:
                self.put(f'<circle cx="25" cy="{y - 4.5:.1f}" r="4.2" fill="{self.colours["ink"]}"/>')

    def svg(self):
        self.draw()
        letters = "".join(who + how for who, how in WAY) + ", ".join(WHERE)
        style = (f"@font-face{{font-family:mono;src:url(data:font/woff;base64,{subset(draw.FACES['mono'].path, letters)})}}"
                 "text{font-family:mono,ui-monospace,Menlo,Consolas,monospace}"
                 + MOTION.format(loop=LOOP, hinge=self.hinge, all=1.7 * self.width, t=[f"{100 * time / LOOP:.2f}%" for time in TIMES]))
        w, h = self.width, self.height
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                f'aria-label="{html.escape(ABOUT)}"><style>{style}</style>{"".join(self.parts)}</svg>\n')


def stairs():
    for colours in (NIGHT, DAWN):
        for phone in (False, True):
            (PICTURES / f"tombwatcher-{'phone-' if phone else ''}{colours['name']}.svg").write_text(Stairs(colours, phone).svg(), "utf-8")
