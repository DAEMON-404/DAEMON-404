#!/usr/bin/env python3
"""Draws the pictures in the README, each for a dark and a light page: python3 scripts/draw.py. Needs only Python."""
import json
import math
import random
import struct
from collections import defaultdict
from datetime import date
from pathlib import Path

from subset import glyph_numbers, subset

HERE = Path(__file__).parent
PICTURES = HERE.parent / "pictures"

# Gruvpine: Gruvbox for the ground and the ink, Rosé Pine for the six colours. The same values as on daemon-sec.xyz.
NIGHT = dict(name="night", base="#1d2021", surface="#282828", overlay="#3c3836", line="#504945",
             ink="#ebdbb2", subtle="#d5c4a1", muted="#afa08b",
             gold="#f6c177", pine="#5aaccd", foam="#9ccfd8", iris="#c4a7e7", rose="#ebbcba", love="#f77a9d")
DAWN = dict(name="dawn", base="#fbf1c7", surface="#f9f5d7", overlay="#f2e5bc", line="#d5c4a1",
            ink="#3c3836", subtle="#504945", muted="#665c54",
            gold="#9b5800", pine="#017194", foam="#00747b", iris="#795aa2", rose="#b4423d", love="#af416c")
SIX = ("gold", "pine", "foam", "iris", "rose", "love")
WIDE, PHONE = 846, 320          # the README column on a desktop, and a picture drawn again for a phone


class Face:
    def __init__(self, file):
        self.path = HERE / "fonts" / file
        self.data = self.path.read_bytes()
        count = self.number("H", 4)
        tables = {self.data[12 + 16 * i:16 + 16 * i].decode(): self.number("L", 20 + 16 * i) for i in range(count)}
        self.unit = self.number("H", tables["head"] + 18)
        self.metrics, self.cmap = tables["hmtx"], tables["cmap"]
        self.long = self.number("H", tables["hhea"] + 34)

    def number(self, kind, at):
        size = {"H": 2, "L": 4}[kind]
        return int.from_bytes(self.data[at:at + size], "big")

    def read(self, kind, at):
        return struct.unpack_from(">" + kind, self.data, at)

    def width(self, text, size):
        glyphs = glyph_numbers(self.read, self.cmap, text)
        return sum(self.number("H", self.metrics + 4 * min(glyphs[ord(c)], self.long - 1)) for c in text) * size / self.unit


FACES = {"mono": Face("DMMono-Regular.ttf"), "medium": Face("DMMono-Medium.ttf"), "display": Face("NotoSansDisplay-ExtraBold85.ttf")}


class Picture:
    """An SVG that carries the letters it uses, because a picture on a web page cannot load a font."""

    def __init__(self, width, height, tone, label):
        self.width, self.height, self.tone, self.label = width, height, tone, label
        self.parts, self.rules, self.letters = [], [], defaultdict(set)

    def add(self, *parts):
        self.parts += parts

    def text(self, x, y, words, size, ink="ink", face="mono", anchor="start"):
        self.letters[face] |= set(words)
        words = words.replace("&", "&amp;").replace("<", "&lt;")
        end = "" if anchor == "start" else f' text-anchor="{anchor}"'
        self.add(f'<text class="{face}" x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{self.tone[ink]}"{end}>{words}</text>')

    def save(self, name):
        fonts = "".join(f"@font-face{{font-family:{face};src:url(data:font/woff;base64,{subset(FACES[face].path, letters)})}}"
                        f".{face}{{font-family:{face},{'sans-serif' if face == 'display' else 'ui-monospace,Menlo,Consolas,monospace'}}}"
                        for face, letters in sorted(self.letters.items()))
        style = f"<style>{fonts}{''.join(self.rules)}</style>" if fonts or self.rules else ""
        PICTURES.mkdir(exist_ok=True)
        (PICTURES / f"{name}-{self.tone['name']}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width:g} {self.height:g}" width="{self.width:g}" '
            f'height="{self.height:g}" role="img" aria-label="{self.label}">{style}{"".join(self.parts)}</svg>\n')


def mix(a, b, share):
    """share of b, the rest a"""
    pairs = ((int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in pairs)


def notched(x, y, width, height, cut):
    """The frame round the logo on the site: a box with its first and last corner cut off."""
    return f"M{x + cut:g} {y:g}H{x + width:g}V{y + height - cut:g}L{x + width - cut:g} {y + height:g}H{x:g}V{y + cut:g}Z"


def plate(picture, cut=14):
    tone = picture.tone
    shape = notched(.5, .5, picture.width - 1, picture.height - 1, cut)
    picture.add(f'<clipPath id="plate"><path d="{shape}"/></clipPath>', f'<path d="{shape}" fill="{tone["base"]}" stroke="{tone["line"]}"/>')


# ---- contour lines

def level_lines(height, box, step, level):
    """The lines where height(x, y) equals level, by marching squares."""
    left, top, right, bottom = box
    columns, rows = round((right - left) / step), round((bottom - top) / step)
    grid = [[height(left + i * step, top + j * step) - level for i in range(columns + 1)] for j in range(rows + 1)]
    points, links = {}, defaultdict(list)

    def crossing(i, j, down):
        a, b = grid[j][i], grid[j + 1][i] if down else grid[j][i + 1]
        if (a > 0) == (b > 0):
            return None
        part = a / (a - b)
        points[i, j, down] = (left + (i + (0 if down else part)) * step, top + (j + (part if down else 0)) * step)
        return i, j, down

    for j in range(rows):
        for i in range(columns):
            edges = [e for e in (crossing(i, j, False), crossing(i + 1, j, True), crossing(i, j + 1, False), crossing(i, j, True)) if e]
            if len(edges) == 4 and (grid[j][i] > 0) == (sum((grid[j][i], grid[j][i + 1], grid[j + 1][i], grid[j + 1][i + 1])) > 0):
                edges = edges[1:] + edges[:1]
            for a, b in zip(edges[::2], edges[1::2]):
                links[a].append(b)
                links[b].append(a)
    lines, seen = [], set()
    for start in sorted(links, key=lambda edge: (len(links[edge]), edge)):      # lines that end at the box first, then rings
        if start in seen:
            continue
        line, here = [start], start
        seen.add(start)
        while ahead := next((edge for edge in links[here] if edge not in seen), None):
            line.append(ahead)
            seen.add(ahead)
            here = ahead
        lines.append(([points[edge] for edge in line], len(line) > 2 and start in links[here]))
    return lines


def curve(points, ring, apart=7):
    """A smooth path through some of the points."""
    kept = [points[0]]
    for point in points[1:]:
        if math.dist(point, kept[-1]) >= apart:
            kept.append(point)
    if ring and math.dist(kept[0], kept[-1]) < apart / 2 and len(kept) > 3:
        kept.pop()
    if len(kept) < 3:
        return ""
    count = len(kept)
    at = (lambda i: kept[i % count]) if ring else (lambda i: kept[min(max(i, 0), count - 1)])
    path = [f"M{kept[0][0]:.1f} {kept[0][1]:.1f}"]
    for i in range(count if ring else count - 1):
        before, start, end, after = at(i - 1), at(i), at(i + 1), at(i + 2)
        path.append("C" + " ".join(f"{value:.1f}" for value in (
            start[0] + (end[0] - before[0]) / 6, start[1] + (end[1] - before[1]) / 6,
            end[0] - (after[0] - start[0]) / 6, end[1] - (after[1] - start[1]) / 6, *end)))
    return "".join(path) + ("Z" if ring else "")


def hill(seed, top, size):
    """A hill with a shoulder, never the same twice."""
    dice = random.Random(seed)
    x, y = top
    turn = dice.uniform(0, math.tau)
    humps = [(x, y, size, 1)] + [(x + math.cos(turn + k * 2.3) * size * dice.uniform(.7, 1.05), y + math.sin(turn + k * 2.3) * size * .8,
                                  size * dice.uniform(.45, .7), dice.uniform(.3, .55)) for k in range(3)]
    waves = [(dice.uniform(.02, .07), dice.uniform(0, math.tau), dice.uniform(0, math.tau)) for _ in range(6)]

    def height(px, py):
        rise = sum(tall * math.exp(-((px - hx) ** 2 + 1.35 * (py - hy) ** 2) / (wide * wide)) for hx, hy, wide, tall in humps)
        return rise + .045 * sum(math.sin(k * (px * math.cos(way) + py * math.sin(way)) + shift) for k, way, shift in waves)
    return height


def contours(picture, seed, top, size, box, colour, levels=9):
    height = hill(seed, top, size)
    tone = picture.tone
    for i in range(levels):
        level = .3 + i * .95 / levels
        path = "".join(curve(*line) for line in level_lines(height, box, 4, level))
        if path:
            picture.add(f'<path d="{path}" fill="none" stroke="{mix(tone["base"], tone[colour], .3 + .7 * (i + 1) / levels)}" stroke-width="1.5" stroke-linejoin="round"/>')


# ---- the six pieces of the logo

LAMBDA = "M-304-304.841-176-526.543 384 443.405H128L0 221.703-128 443.405H-256L-320 332.554-128 0Z"
TURNS = dict(love=0, rose=60, gold=120, pine=180, foam=240, iris=300)


def logo(tone, x, y, size):
    return f'<g transform="translate({x:g} {y:g}) scale({size / 2250:.5f})">' + "".join(
        f'<path d="{LAMBDA}" transform="translate(-320 554.256)rotate({turn} 320 -554.256)" fill="{tone[colour]}"/>' for colour, turn in TURNS.items()) + "</g>"


# ---- the pictures

HEADINGS = (("daemonbins", "DÆMONBins", "gold"), ("nixdaemon", "NixDaemon", "pine"), ("writeups", "Writeups", "foam"),
            ("background", "Background", "iris"), ("toolkit", "Toolkit", "rose"), ("github", "On GitHub", "love"))


def headings(tone):
    for name, words, colour in HEADINGS:
        words, size = words.upper(), 30
        width = 30 + FACES["display"].width(words, size)
        picture = Picture(math.ceil(width) + 2, 30, tone, words.title())
        picture.add(f'<path d="{LAMBDA}" transform="translate(10 15.9)scale(.0222)" fill="{tone[colour]}"/>')
        picture.text(30, 26, words, size, face="display")
        picture.save(f"heading-{name}")


GLYPHS = {
    "logo": None,
    "sheets": '<path d="M12 1.500 22.500 7 12 12.500 1.500 7Z"/><path d="M4.300 10.600 12 14.700l7.700-4.100 2.800 1.500L12 17.600 1.500 12.100Z"/><path d="M4.300 15.700 12 19.800l7.700-4.100 2.800 1.500L12 22.700 1.500 17.200Z"/>',
    "envelope": '<path d="M1.500 4h21L12 12.700Z"/><path d="M1 6.200 12 15.300 23 6.200V20H1Z"/>',
    "key": '<path fill-rule="evenodd" d="M7.500 5a7 7 0 1 0 6.700 9H16v3h3.500v-3H23v-4h-8.800A7 7 0 0 0 7.500 5Zm0 4.600a2.400 2.400 0 1 1 0 4.800 2.400 2.400 0 0 1 0-4.800Z"/>',
    "eye": '<path fill-rule="evenodd" d="M12 4.300C6.700 4.300 2.700 7.700.6 12c2.100 4.300 6.100 7.700 11.400 7.700S21.300 16.300 23.400 12C21.300 7.700 17.300 4.300 12 4.300Zm0 2.400c3.900 0 6.900 2.200 8.700 5.300-1.800 3.100-4.800 5.300-8.700 5.300S5.100 15.100 3.300 12C5.100 8.900 8.100 6.700 12 6.700Z"/><path fill-rule="evenodd" d="M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Zm1.500 1.300a1.300 1.300 0 1 1 0 2.600 1.300 1.300 0 0 1 0-2.600Z"/>',
    "graph": '<path d="M5 5.500 12 12l7.500-7M12 12l7 7M12 12l-6.500 7.500" fill="none" stroke="INK" stroke-width="1.800"/><circle cx="4.700" cy="5.200" r="3"/><circle cx="19.600" cy="4.700" r="2.600"/><circle cx="12" cy="12" r="3.700"/><circle cx="19.200" cy="19.300" r="3.200"/><circle cx="5.400" cy="19.700" r="2.600"/>',
    "flipper": '<path fill-rule="evenodd" d="M3 5.500h14.800L23 9.800v6.400l-2.500 2.300H3a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2Zm.8 2.600v5.800h8.400V8.100Zm13 .5a3.300 3.300 0 1 0 0 6.600 3.300 3.300 0 0 0 0-6.600Z"/><circle cx="16.800" cy="11.900" r="1.300"/>',
    "pineapple": '<path d="M12 8.600C10.300 7 9.700 4.300 10.600.8c.7.700 1.100 1.400 1.400 2.300.3-.9.700-1.600 1.400-2.300.9 3.500.3 6.200-1.400 7.800ZM10.600 8.600C8.300 8.300 6.500 6.700 5.700 4c2.300.4 4.100 1.900 4.900 4.600ZM13.400 8.600c2.300-.3 4.100-1.900 4.900-4.600-2.300.4-4.100 1.900-4.900 4.600Z"/><path d="M12 9c3.700 0 6.100 3 6.100 7.100 0 4.200-2.400 7.200-6.100 7.200s-6.100-3-6.100-7.200C5.900 12 8.300 9 12 9Z"/><path d="m7.300 11 9.700 9.700M6 15.500l7.500 7.500M10.800 9l7.300 7.300M16.700 11 7 20.700M18 15.500 10.500 23M13.200 9l-7.300 7.300" fill="none" stroke="CUT" stroke-width="1"/>',
    "duck": '<path fill-rule="evenodd" d="M14.300 1.800a5 5 0 0 1 4.900 4h3.300c.8 0 1.100.8.6 1.400-.9 1-2.300 1.600-3.900 1.700a5 5 0 0 1-1.300 2.300c2.100 1.200 3.300 3.100 3.300 5.300 0 3.900-3.500 6-8.700 6C5.700 22.500 1 18.700.8 11.600c1.700 1.300 3.700 1.700 5.700 1.200 1.700-.4 2.900-1.300 3.700-2.600a5 5 0 0 1 4.100-8.400Zm1.500 3a1.100 1.100 0 1 0 0 2.200 1.100 1.100 0 0 0 0-2.200Z"/><path d="M8.200 15.800c1.300 1.800 3.600 2.500 6.700 1.700" fill="none" stroke="CUT" stroke-width="1.300" stroke-linecap="round"/>',
    "cable": '<path fill-rule="evenodd" d="M3 1h7.500v6.500H3Zm1.700 2v2h1.400V3Zm2.700 0v2h1.400V3Z"/><path d="M1.700 8.300h10.100v5.200L10 16.500H3.500l-1.800-3Z"/><path d="M6.750 16v2.200a3.800 3.800 0 0 0 7.600 0V9.500a3.300 3.300 0 0 1 2.500-3.200" fill="none" stroke="INK" stroke-width="1.900"/><path d="M16.500 11.500h5.800v6h-5.800ZM17.600 18.300h3.600V23h-3.600Z"/><path d="M14.350 10V8a5 5 0 0 1 5.050-5 0 0 1 0 0V11.500" fill="none"/><path d="M19.400 12V9.300a2.900 2.900 0 0 0-2.900-3" fill="none" stroke="INK" stroke-width="1.900"/>',
    "face": '<path fill-rule="evenodd" d="M3 3.500h18a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2Zm.2 2.200v12.600h17.600V5.700Z"/><circle cx="8" cy="10.300" r="1.700"/><circle cx="16" cy="10.300" r="1.700"/><path d="M8.400 14c1 1.200 2.200 1.800 3.600 1.800s2.600-.6 3.600-1.800" fill="none" stroke="INK" stroke-width="1.700" stroke-linecap="round"/>',
    "console": '<path fill-rule="evenodd" d="M2.500 4h19A1.500 1.500 0 0 1 23 5.500v13a1.500 1.500 0 0 1-1.500 1.500h-19A1.500 1.500 0 0 1 1 18.500v-13A1.500 1.500 0 0 1 2.500 4Zm2.700 2v6h13.600V6Z"/><path d="M4 14.600h16M4 17.300h16" fill="none" stroke="CUT" stroke-width="1.500" stroke-dasharray="1.500 1.400"/>',
}
ICONS = json.loads((HERE / "icons.json").read_text())


def icon(tone, name, x, y, size, ink, ground):
    """One of the drawn icons or a logo from Simple Icons, in one colour."""
    if name == "logo":
        return logo(tone, x + size / 2, y + size / 2, size * 1.06)
    shape = GLYPHS[name].replace("INK", ink).replace("CUT", ground) if name in GLYPHS else f'<path d="{ICONS[name]}"/>'
    return f'<g transform="translate({x:g} {y:g})scale({size / 24:.4f})" fill="{ink}">{shape}</g>'


BUTTONS = (("website", "Website", "logo"), ("writeups", "Writeups", "sheets"), ("hackthebox", "Hack The Box", "hackthebox"),
           ("email", "Email", "envelope"), ("pgp", "PGP key", "key"))


def buttons(tone):
    for (name, words, sign), colour in zip(BUTTONS, ("gold", "foam", "gold", "iris", "rose")):
        width = round(16 + 18 + 10 + FACES["medium"].width(words, 14) + 18)
        picture = Picture(width + 6, 40, tone, words)                                # with the gap to the next one
        picture.add(f'<path d="{notched(.5, .5, width - 1, 39, 8)}" fill="{tone["base"]}" stroke="{tone["line"]}"/>',
                    icon(tone, sign, 16, 11, 18, tone[colour], tone["base"]))
        picture.text(44, 25, words, 14, face="medium")
        picture.save(f"button-{name}")


DEGREES = (("BSc (Hons) Ethical Hacking", "Abertay University, 2:1", "Graduated July 2026", "gold", 4, (-78, -36, 50)),
           ("NixOS as a Kali Linux Alternative", "Honours project", "Abertay University, 2026", "pine", 11, (-80, -34, 50)),
           ("Dante", "Hack The Box Pro Lab, 2026", "Enterprise network", "foam", 23, (-72, -66, 62)),
           ("Zephyr", "Hack The Box Pro Lab, 2026", "Active Directory", "iris", 31, (-74, -64, 62)))


def background(tone, phone=False):
    wide, tall, edge, large = (PHONE, 126, 20, 19) if phone else (WIDE / 2, 150, 26, 23)
    picture = Picture(PHONE if phone else WIDE, tall * (4 if phone else 2), tone,
                      "; ".join(". ".join(entry[:3]) for entry in DEGREES))
    plate(picture)
    for i, (title, where, what, colour, seed, (across, down, size)) in enumerate(DEGREES):
        x, y = (0, i * tall) if phone else (i % 2 * wide, i // 2 * tall)
        picture.add(f'<clipPath id="c{i}"><path d="M{x:g} {y:g}h{wide:g}v{tall:g}h-{wide:g}Z"/></clipPath><g clip-path="url(#plate)"><g clip-path="url(#c{i})">')
        if phone:
            across, down, size = across * .55, down * .55, size * .62
        contours(picture, seed, (x + wide + across, y + tall + down), size, (x + wide * .5, y - 8, x + wide + 8, y + tall + 8), colour)
        picture.add("</g></g>")
        base = y + (40 if phone else 44)
        picture.text(x + edge, base, title, large, face="display")
        picture.text(x + edge, base + 28, where, 14, "subtle")
        picture.text(x + edge, base + 50, what, 14, "muted")
    lines = "".join(f"M0 {tall * k:g}H{PHONE}" for k in (1, 2, 3)) if phone else f"M0 {tall:g}H{WIDE}M{wide:g} 0V{tall * 2:g}"
    picture.add(f'<path d="{lines}" stroke="{tone["line"]}" clip-path="url(#plate)"/>')
    picture.save("background-phone" if phone else "background")


SOFTWARE = (("Burp Suite", "burpsuite"), ("Nmap", "eye"), ("Wireshark", "wireshark"), ("Metasploit", "metasploit"),
            ("BloodHound", "graph"), ("NixOS", "nixos"), ("Kali Linux", "kalilinux"), ("Arch Linux", "archlinux"),
            ("Python", "python"), ("Bash", "gnubash"), ("JavaScript", "javascript"), ("Neovim", "neovim"))
HARDWARE = (("Flipper Zero", "flipper"), ("WiFi Pineapple", "pineapple"), ("Rubber Ducky", "duck"), ("O.MG cable", "cable"),
            ("Pwnagotchi", "face"), ("uConsole", "console"))


def toolkit(tone, phone=False):
    width, cell, tall = (PHONE, (PHONE - 30) / 2, 40) if phone else (WIDE, WIDE / 6, 86)
    height = 9 * tall + 44 if phone else 3 * tall + 18
    picture = Picture(width, height, tone,
                      "Software: " + ", ".join(name for name, _ in SOFTWARE) + ". Hardware: " + ", ".join(name for name, _ in HARDWARE))
    plate(picture)
    fold = 6 * tall + 22
    picture.add(f'<path d="{f"M0 {fold:g}H{width}" if phone else f"M{4 * cell:g} 0V{height:g}"}" stroke="{tone["line"]}"/>')
    for hardware, tools in enumerate((SOFTWARE, HARDWARE)):
        for i, (name, sign) in enumerate(tools):
            if phone:                                                           # two columns, each name beside its icon
                column, row = i % 2, i // 2
                x, y = 18 + column * cell, 11 + row * tall + hardware * (fold)
                picture.add(icon(tone, sign, x, y + 9, 22, tone[SIX[(i + 4 * hardware) % 6]], tone["base"]))
                picture.text(x + 32, y + 25, name, 13, "subtle")
            else:                                                               # four columns and two, each name under its icon
                columns = 2 if hardware else 4
                column, row = i % columns + 4 * hardware, i // columns
                x, y = (column + .5) * cell, row * tall + 6
                picture.add(icon(tone, sign, x - 14, y + 17, 28, tone[SIX[column]], tone["base"]))
                picture.text(x, y + 68, name, 13, "subtle", anchor="middle")
    picture.save("toolkit-phone" if phone else "toolkit")


def calendar(tone, phone=False):
    """A year of contributions, and a snake in the six colours that eats its way from January to December."""
    year = json.loads((HERE / "2026.json").read_text())
    counts, first = year["counts"], date.fromisoformat(year["first"])
    offset = (first.weekday() + 1) % 7                                          # weeks start on Sunday, as on GitHub
    days = {divmod(offset + i, 7): count for i, count in enumerate(counts)}
    weeks = max(week for week, _ in days) + 1
    step, size = (10.6, 8.6) if phone else (15, 12)
    bands = 2 if phone else 1
    split = math.ceil(weeks / bands)
    width = PHONE if phone else WIDE
    left = (width - (split * step - (step - size))) / 2
    top, gap = (54, 16) if phone else (62, 0)
    height = top + bands * 7 * step + (bands - 1) * gap + (18 if phone else 22)
    total = f"{sum(counts):,} contributions in {first.year}"
    picture = Picture(width, round(height), tone, total)
    plate(picture)
    picture.text(left, 32 if phone else 36, total, 14, "subtle")

    def place(week, day):
        band, column = divmod(week, split)
        return left + column * step, top + band * (7 * step + gap) + day * step

    strong = tone["gold"] if tone is NIGHT else "#a86400"
    shades = [mix(tone["base"], strong, share) for share in (.3, .52, .76, 1)]
    bounds = (3, 7, 15)                                                         # a quarter of the active days in each shade, about
    empty = "".join("M{:.1f} {:.1f}h{s}v{s}h-{s}z".format(*place(*day), s=size) for day in days)
    picture.add(f'<path d="{empty}" fill="{tone["overlay"] if tone is DAWN else tone["surface"]}"/>')

    route = []
    for week in range(weeks):
        column = [(week, day) for day in range(7) if (week, day) in days]
        route += column if week % 2 == 0 else column[::-1]
    pace, lead, tail = .1, 8, 12                                                # seconds a step, steps before the first day and after the last
    rest = 9
    loop = (lead + len(route) + tail) * pace + rest
    for number, day in enumerate(route):
        if days[day]:
            x, y = place(*day)
            shade = sum(days[day] > bound for bound in bounds)
            picture.add(f'<rect class="d" x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" fill="{shades[shade]}" '
                        f'style="animation-delay:{(lead + number) * pace - loop:.1f}s"/>')
    points = [(place(*route[0])[0] - lead * step, place(*route[0])[1])] + [place(*day) for day in route]
    points.append((points[-1][0] + tail * step, points[-1][1]))
    times = [0] + [(lead + i) * pace for i in range(len(route))] + [(lead + len(route) + tail - 1) * pace]
    frames = []
    for i, (point, moment) in enumerate(zip(points, times)):
        before, after = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        if 0 < i < len(points) - 1 and (before[0] == point[0] == after[0]):
            continue                                                            # only the corners matter
        frames.append(f"{moment / loop * 100:.3f}%{{transform:translate({point[0]:.1f}px,{point[1]:.1f}px)}}")
    frames.append(f"100%{{transform:translate({points[-1][0]:.1f}px,{points[-1][1]:.1f}px)}}")
    picture.rules += [".s{visibility:hidden}@media(prefers-reduced-motion:no-preference){",
                      f".d{{transform-box:fill-box;transform-origin:center;animation:grow {loop:.1f}s infinite}}",
                      f".s{{visibility:visible;animation:crawl {loop:.1f}s linear infinite}}",
                      f"@keyframes grow{{0%,{6 / loop * 100:.1f}%{{transform:scale(0)}}{6.6 / loop * 100:.1f}%,100%{{transform:none}}}}",
                      "@keyframes crawl{" + "".join(frames) + "}}"]
    picture.add('<g clip-path="url(#plate)">')
    body = ("love", "rose", "iris", "foam", "pine", "gold")
    for i in range(len(body) - 1, -1, -1):
        picture.add(f'<rect class="s" width="{size}" height="{size}" rx="{size / 4:g}" fill="{tone[body[i]]}" style="animation-delay:{i * pace - loop:.1f}s"/>')
    picture.add("</g>")
    picture.save("2026-phone" if phone else "2026")


if __name__ == "__main__":
    from banner import banners
    from stairs import stairs
    banners()
    stairs()
    for tone in (NIGHT, DAWN):
        headings(tone)
        buttons(tone)
        for phone in (False, True):
            background(tone, phone)
            toolkit(tone, phone)
            calendar(tone, phone)
