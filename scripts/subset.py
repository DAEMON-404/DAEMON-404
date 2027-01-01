"""Cuts a TrueType font down to the letters a picture uses, as WOFF in base64, ready for a data: address in its style."""
import base64
import struct
import zlib


def subset(path, letters):
    with open(path, "rb") as file:
        font = file.read()

    def read(kind, at):
        return struct.unpack_from(">" + kind, font, at)

    places = {}
    for i in range(read("H", 4)[0]):
        tag, _, start, length = read("4sLLL", 12 + 16 * i)
        places[tag.decode()] = (start, start + length)
    begin = {tag: start for tag, (start, _) in places.items()}
    glyphs = glyph_numbers(read, begin["cmap"], letters)
    shapes, index = outlines(font, read, begin, set(glyphs.values()))

    tables = {tag: font[slice(*places[tag])] for tag in ("OS/2", "head", "hhea", "hmtx", "maxp", "name", "post")}
    tables["head"] = tables["head"][:50] + struct.pack(">h", 1) + tables["head"][52:]   # the index has four bytes a glyph
    tables["post"] = struct.pack(">L", 0x30000) + tables["post"][4:32]                  # no glyph names
    tables["name"] = struct.pack(">HHH", 0, 0, 6)                                       # and no other ones
    tables["cmap"] = character_map(glyphs)
    tables["glyf"] = shapes
    tables["loca"] = struct.pack(f">{len(index)}L", *index)
    return base64.b64encode(woff(font[:4], tables)).decode()


def glyph_numbers(read, cmap, letters):
    """Which glyph draws which character. Fonts have several such tables; this reads the common one, format 4."""
    subtables = (cmap + read("L", cmap + 8 + 8 * i)[0] for i in range(read("H", cmap + 2)[0]))
    table = next(at for at in subtables if read("H", at)[0] == 4)
    count = read("H", table + 6)[0] // 2
    ends, starts, deltas, offsets = (read(f"{count}H", table + 14 + at)
                                     for at in (0, 2 + 2 * count, 2 + 4 * count, 2 + 6 * count))
    glyphs = {}
    for code in sorted(set(map(ord, letters))):
        i = next(i for i in range(count) if ends[i] >= code)
        if starts[i] > code:
            raise ValueError(f"the font has no {chr(code)}")
        glyph = code
        if offsets[i]:
            glyph = read("H", table + 16 + 6 * count + 2 * i + offsets[i] + 2 * (code - starts[i]))[0]
        glyphs[code] = (glyph + deltas[i]) % 65536
    return glyphs


def outlines(font, read, begin, wanted):
    """The shapes of the wanted glyphs in a row, and where each glyph of the font starts in it. The others are empty."""
    long_index = read("h", begin["head"] + 50)[0]

    def span(glyph):
        if long_index:
            start, end = read("LL", begin["loca"] + 4 * glyph)
        else:
            start, end = (2 * half for half in read("HH", begin["loca"] + 2 * glyph))
        return begin["glyf"] + start, begin["glyf"] + end

    wanted, kept = list(wanted), {}
    for glyph in wanted:
        start, end = span(glyph)
        if glyph in kept or start == end:
            continue
        contours = read("h", start)[0]
        if contours < 0:                                                                # an i, say: a stem and a dot
            kept[glyph], others = composite(font, read, start)
            wanted += others
        else:
            hints = start + 10 + 2 * contours                                           # for old screens, left out here
            kept[glyph] = font[start:hints] + b"\0\0" + font[hints + 2 + read("H", hints)[0]:end]
    shapes, index = b"", [0]
    for glyph in range(read("H", begin["maxp"] + 4)[0]):
        shape = kept.get(glyph, b"")
        shapes += shape + bytes(-len(shape) % 4)
        index.append(len(shapes))
    return shapes, index


def composite(font, read, start):
    """A letter that is put together from others, without its hints, and the numbers of those others."""
    shape, others, at, more = font[start:start + 10], [], start + 10, True
    while more:
        flags, other = read("HH", at)
        size = 4 + (4 if flags & 1 else 2) + (8 if flags & 128 else 4 if flags & 64 else 2 if flags & 8 else 0)
        shape += struct.pack(">H", flags & ~256) + font[at + 2:at + size]
        others.append(other)
        at, more = at + size, flags & 32
    return shape, others


def character_map(glyphs):
    segments = [(code, code, (glyph - code) % 65536) for code, glyph in sorted(glyphs.items())] + [(65535, 65535, 1)]
    count = len(segments)
    power = count.bit_length() - 1
    starts, ends, deltas = (struct.pack(f">{count}H", *column) for column in zip(*segments))
    table = struct.pack(">7H", 4, 16 + 8 * count, 0, 2 * count, 2 << power, power, 2 * count - (2 << power))
    return struct.pack(">4HL", 0, 1, 3, 1, 12) + table + ends + b"\0\0" + starts + deltas + bytes(2 * count)


def woff(flavour, tables):
    index = data = b""
    first = 44 + 20 * len(tables)
    for tag, table in sorted(tables.items()):
        packed = min(table, zlib.compress(table, 9), key=len)
        padded = table + bytes(-len(table) % 4)
        checksum = sum(struct.unpack(f">{len(padded) // 4}L", padded)) % 2 ** 32
        index += struct.pack(">4s4L", tag.encode(), first + len(data), len(packed), len(table), checksum)
        data += packed + bytes(-len(packed) % 4)
    unpacked = 12 + 16 * len(tables) + sum((len(table) + 3) // 4 * 4 for table in tables.values())
    header = struct.pack(">4s4sLHHLHH20x", b"wOFF", flavour, first + len(data), len(tables), 0, unpacked, 1, 0)
    return header + index + data
