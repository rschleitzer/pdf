#!/usr/bin/env python3
"""tinyfont.py -- write the fonts the tests embed: the two TrueType fonts
tests/data/tiny.ttf and tests/data/tiny-bold.ttf, and an OpenType font with
PostScript outlines, tests/data/tiny-ps.otf (family Tiny PS), which is also
made for formulas: it has plus, equals and the minus sign, and its MATH
table holds constants only, the k-th value
k * 10, the scale-downs 70 and 50 percent, the degree's raise 60 percent.
And tests/data/tiny-kern.ttf (family Tiny Kern), the regular one with a
GPOS table that kerns (see `gpos`) and a `kern` table beside it that must
not count, and tests/data/tiny-kern-old.ttf (family Tiny Kern Old) with a
`kern` table alone (see `old_kern`).
And three fonts with an OS/2 table, which says how high a line of the font
is (see `os2`): tests/data/tiny-typo.ttf (family Tiny Typo), which asks for
its typographic values; tests/data/tiny-win.ttf (family Tiny Win), whose
Windows ascent and descent are more than its `hhea` table gives the line;
and tests/data/tiny-low.ttf (family Tiny Low), where they are less.
And, in a directory of its own so that the other tests' count of the fonts
of tests/data stays, tests/data/names/tiny-name.ttf: the bold font again
under a family name with letters beyond ASCII and one beyond the basic
plane, to be found by that name.

They are fonts only in form: every character is a rectangle, as wide and as
high as its code makes it, and e-acute is composed of the e and the full
stop. That is enough to test what the package does with a font -- finding a
glyph in either kind of character map, measuring, subsetting with the parts
of a composed glyph, embedding -- with files of a few kilobytes that belong
to nobody else. The regular font has a character beyond the basic plane and
so a map of format 12; the bold one has format 4 only. The OpenType font
has the regular one's rectangles as Type 2 charstrings in a CFF table.
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "tests", "data")

LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,-:()"
OTHER = [0x00E9, 0x03A9, 0x0416, 0x20AC, 0x4E2D]
BEYOND = [0x1F600]
# what a formula needs beyond the letters: plus, equals and the minus sign
FORMULA = [0x2B, 0x3D, 0x2212]


def rectangle(x0, y0, x1, y1):
    flags = bytes([1, 1, 1, 1])
    xs = struct.pack(">4h", x0, 0, x1 - x0, 0)
    ys = struct.pack(">4h", y0, y1 - y0, 0, y0 - y1)
    body = struct.pack(">hhhhh", 1, x0, y0, x1, y1) + struct.pack(">HH", 3, 0) + flags + xs + ys
    return body + b"\0" * (len(body) % 2)


def composed(first, second, dx, dy, box):
    body = struct.pack(">hhhhh", -1, *box)
    body += struct.pack(">HHhh", 0x0023, first, 0, 0)
    body += struct.pack(">HHhh", 0x0003, second, dx, dy)
    return body + b"\0" * (len(body) % 2)


def index(items):
    """A CFF INDEX of byte strings, its offsets four bytes each."""
    if not items:
        return b"\0\0"
    out = struct.pack(">HB", len(items), 4)
    at = 1
    for item in items:
        out += struct.pack(">I", at)
        at += len(item)
    out += struct.pack(">I", at)
    return out + b"".join(items)


def number(v):
    """An integer of a Type 2 charstring."""
    if -107 <= v <= 107:
        return bytes([v + 139])
    if 108 <= v <= 1131:
        v -= 108
        return bytes([(v >> 8) + 247, v & 255])
    if -1131 <= v <= -108:
        v = -v - 108
        return bytes([(v >> 8) + 251, v & 255])
    return bytes([28]) + struct.pack(">h", v)


def outline(width, boxes):
    """A charstring: its width, then each rectangle drawn round from its
    lower left corner."""
    out = number(width)
    x, y = 0, 0
    for x0, y0, x1, y1 in boxes:
        out += number(x0 - x) + number(y0 - y) + bytes([21])
        out += number(x1 - x0) + number(y1 - y0) + number(x0 - x1) + bytes([6])
        x, y = x0, y1
    return out + bytes([14])


def cff(name, outlines):
    """A CFF table: one font, its glyph names the ISOAdobe charset's, its
    widths the charstrings' own (nominal width 0)."""
    def dict_int(v):
        return bytes([29]) + struct.pack(">i", v)
    private = dict_int(0) + bytes([20]) + dict_int(0) + bytes([21])
    names = index([name.encode("ascii")])
    strings = index([])
    subrs = index([])
    charstrings = index(outlines)
    # the top dict's offsets, its length fixed by five-byte integers
    top_length = len(dict_int(0) + bytes([17]) + dict_int(0) + dict_int(0) + bytes([18]))
    top_index_length = len(index([b"\0" * top_length]))
    at = 4 + len(names) + top_index_length + len(strings) + len(subrs)
    top = dict_int(at) + bytes([17]) + dict_int(len(private)) + dict_int(at + len(charstrings)) + bytes([18])
    return bytes([1, 0, 4, 4]) + names + index([top]) + strings + subrs + charstrings + private


def gpos(glyph_of):
    """A GPOS table. Its feature `kern` of the script `latn` kerns A V -80,
    T o -60 and V A -70 by pairs (a subtable of format 1, its values with
    a placement before the advance), and L before T or Y -50 by classes (of
    format 2, behind an extension). The feature `kern` of the script DFLT
    alone and the feature `mark` kern A V too, -999 and -555: a reader that
    takes them is wrong."""
    g = lambda c: glyph_of[ord(c)]

    def coverage(glyphs):
        return struct.pack(">HH", 1, len(glyphs)) + b"".join(struct.pack(">H", x) for x in glyphs)

    def pairs(table, value_format):
        # format 1: the first glyphs, each with its second glyphs and values
        firsts = sorted(table)
        size = 2 + (4 if value_format == 5 else 2)
        cov = coverage(firsts)
        head_length = 10 + 2 * len(firsts)
        sets, offsets = b"", []
        for first in firsts:
            offsets.append(head_length + len(cov) + len(sets))
            seconds = sorted(table[first].items())
            sets += struct.pack(">H", len(seconds))
            for second, value in seconds:
                sets += struct.pack(">H", second)
                sets += struct.pack(">hh", 0, value) if value_format == 5 else struct.pack(">h", value)
        out = struct.pack(">HHHHH", 1, head_length, value_format, 0, len(firsts))
        out += b"".join(struct.pack(">H", o) for o in offsets)
        assert len(out) == head_length
        return out + cov + sets

    def classes(first, seconds, value):
        # format 2: the first glyph alone in class 1, the second glyphs in class 1
        cov = struct.pack(">HHHHH", 2, 1, first, first, 0)
        class1 = struct.pack(">HHHH", 1, first, 1, 1)
        ranges = sorted(seconds)
        class2 = struct.pack(">HH", 2, len(ranges)) + b"".join(struct.pack(">HHH", x, x, 1) for x in ranges)
        records = struct.pack(">hhhh", 0, 0, 0, value)
        head_length = 16 + len(records)
        out = struct.pack(">HHHHHHHH", 2, head_length, 4, 0, head_length + len(cov),
                          head_length + len(cov) + len(class1), 2, 2)
        return out + records + cov + class1 + class2

    def lookup(kind, subtables):
        out = struct.pack(">HHH", kind, 0, len(subtables))
        at = 6 + 2 * len(subtables)
        body = b""
        for sub in subtables:
            out += struct.pack(">H", at + len(body))
            body += sub
        return out + body

    def extension(kind, sub):
        return struct.pack(">HHI", 1, kind, 8) + sub

    lookups = [
        lookup(2, [pairs({g("A"): {g("V"): -80}, g("T"): {g("o"): -60}, g("V"): {g("A"): -70}}, 5)]),
        lookup(9, [extension(2, classes(g("L"), [g("T"), g("Y")], -50))]),
        lookup(2, [pairs({g("A"): {g("V"): -999}}, 4)]),
        lookup(2, [pairs({g("A"): {g("V"): -555}}, 4)]),
    ]
    lookup_list = struct.pack(">H", len(lookups))
    at = 2 + 2 * len(lookups)
    body = b""
    for item in lookups:
        lookup_list += struct.pack(">H", at + len(body))
        body += item
    lookup_list += body

    features = [(b"kern", [2]), (b"kern", [0, 1]), (b"mark", [3])]
    feature_list = struct.pack(">H", len(features))
    at = 2 + 6 * len(features)
    body = b""
    for tag, indices in features:
        feature_list += struct.pack(">4sH", tag, at + len(body))
        body += struct.pack(">HH", 0, len(indices)) + b"".join(struct.pack(">H", i) for i in indices)
    feature_list += body

    def script(feature_indices):
        langsys = struct.pack(">HHH", 0, 0xFFFF, len(feature_indices))
        langsys += b"".join(struct.pack(">H", i) for i in feature_indices)
        return struct.pack(">HH", 4, 0) + langsys

    scripts = [(b"DFLT", script([0])), (b"latn", script([2, 1]))]
    script_list = struct.pack(">H", len(scripts))
    at = 2 + 6 * len(scripts)
    body = b""
    for tag, table in scripts:
        script_list += struct.pack(">4sH", tag, at + len(body))
        body += table
    script_list += body

    start = 10
    return (struct.pack(">IHHH", 0x00010000, start, start + len(script_list),
                        start + len(script_list) + len(feature_list))
            + script_list + feature_list + lookup_list)


def old_kern(subtables):
    """A `kern` table of version 0: subtables of format 0, each its coverage
    and its pairs (first character, second character, value)."""
    out = struct.pack(">HH", 0, len(subtables))
    for coverage, pairs in subtables:
        pairs = sorted(pairs)
        power = 1
        while power * 2 <= len(pairs):
            power *= 2
        body = struct.pack(">HHHH", len(pairs), power * 6, power.bit_length() - 1, len(pairs) * 6 - power * 6)
        body += b"".join(struct.pack(">HHh", a, b, v) for a, b, v in pairs)
        out += struct.pack(">HHH", 0, 6 + len(body), coverage) + body
    return out


def os2(selection, typo, win):
    """An OS/2 table of version 0 that says nothing but the line: fsSelection
    (bit 7: the typographic values are to be used), the typographic ascender,
    descender and line gap, and the Windows ascent and descent."""
    table = struct.pack(">HhHHH", 0, 500, 400, 5, 0) + b"\0" * 20 + struct.pack(">h", 0)
    table += b"\0" * 10 + b"\0" * 16 + b"tiny" + struct.pack(">HHH", selection, 0x20, 0xFFFF)
    return table + struct.pack(">hhhHH", typo[0], typo[1], typo[2], win[0], win[1])


def table_sum(data):
    data += b"\0" * (-len(data) % 4)
    return sum(struct.unpack(">%dI" % (len(data) // 4), data)) & 0xFFFFFFFF


def build(family, style_name, mac_style, weight, beyond, postscript=False, kern=False, old=False, line=None):
    codes = [ord(c) for c in LATIN] + OTHER + (FORMULA if postscript else []) + (BEYOND if beyond else [])
    glyph_of = {0x20: 1}
    glyphs = [rectangle(50, 0, 450, 700), b""]
    outlines = [outline(500, [(50, 0, 450, 700)]), outline(250, [])]
    advances = [500, 250]
    for code in codes:
        if code == 0xE9:
            continue
        width = 300 + (code * 37) % 400 + weight
        height = 400 + (code * 53) % 350
        glyph_of[code] = len(glyphs)
        glyphs.append(rectangle(40, 0, width - 40, height))
        outlines.append(outline(width, [(40, 0, width - 40, height)]))
        advances.append(width)
    # e-acute: the e with the full stop above it
    e, stop = glyph_of[ord("e")], glyph_of[ord(".")]
    glyph_of[0xE9] = len(glyphs)
    glyphs.append(composed(e, stop, 0, 760, (40, 0, advances[e] - 40, 1500)))
    e_height = 400 + (ord("e") * 53) % 350
    stop_height = 400 + (ord(".") * 53) % 350
    outlines.append(outline(advances[e], [(40, 0, advances[e] - 40, e_height),
                                          (40, 760, advances[stop] - 40, 760 + stop_height)]))
    advances.append(advances[e])
    count = len(glyphs)

    loca, glyf = [], b""
    for g in glyphs:
        loca.append(len(glyf) // 2)
        glyf += g
    loca.append(len(glyf) // 2)
    x_max = max(advances)

    head = struct.pack(">IIIIHH", 0x00010000, 0x00010000, 0, 0x5F0F3CF5, 0x000B, 1000)
    head += b"\0" * 16 + struct.pack(">hhhhHHhhh", 0, 0, x_max, 1500, mac_style, 8, 2, 0, 0)
    hhea = struct.pack(">IhhhHhhhhhh", 0x00010000, 800, -200, 0, x_max, 0, 0, x_max, 1, 0, 0)
    hhea += b"\0" * 8 + struct.pack(">hH", 0, count)
    maxp = struct.pack(">IH13H", 0x00010000, count, 4, 1, 8, 2, 2, 0, 0, 0, 0, 0, 0, 2, 1)
    if postscript:
        maxp = struct.pack(">IH", 0x00005000, count)
    hmtx = b"".join(struct.pack(">Hh", a, 40) for a in advances)
    loca_table = struct.pack(">%dH" % len(loca), *loca)
    post = struct.pack(">IIhhI", 0x00030000, 0, -100, 50, 0) + b"\0" * 16

    # the character maps: format 4 over the basic plane, format 12 over all
    basic = sorted(c for c in glyph_of if c < 0x10000)
    runs = []
    for code in basic:
        if runs and code == runs[-1][1] + 1 and glyph_of[code] == glyph_of[runs[-1][1]] + 1:
            runs[-1][1] = code
        else:
            runs.append([code, code])
    ends = [r[1] for r in runs] + [0xFFFF]
    starts = [r[0] for r in runs] + [0xFFFF]
    deltas = [(glyph_of[r[0]] - r[0]) & 0xFFFF for r in runs] + [1]
    n = len(ends)
    power = 1
    while power * 2 <= n:
        power *= 2
    four = struct.pack(">HHHHHH", 4, 16 + 8 * n, 0, n * 2, power * 2, power.bit_length() - 1)
    four += struct.pack(">H", n * 2 - power * 2)
    four += struct.pack(">%dH" % n, *ends) + b"\0\0" + struct.pack(">%dH" % n, *starts)
    four += struct.pack(">%dH" % n, *deltas) + struct.pack(">%dH" % n, *([0] * n))
    subtables = [(3, 1, four)]
    if beyond:
        every = sorted(glyph_of)
        groups = b"".join(struct.pack(">III", c, c, glyph_of[c]) for c in every)
        twelve = struct.pack(">HHIII", 12, 0, 16 + len(groups), 0, len(every)) + groups
        subtables.append((3, 10, twelve))
    cmap = struct.pack(">HH", 0, len(subtables))
    offset = 4 + 8 * len(subtables)
    for platform, encoding, sub in subtables:
        cmap += struct.pack(">HHI", platform, encoding, offset)
        offset += len(sub)
    for _, _, sub in subtables:
        cmap += sub

    names = [(1, family), (2, style_name), (4, family + " " + style_name),
             (6, family.replace(" ", "") + "-" + style_name.replace(" ", ""))]
    strings = b""
    records = b""
    for name_id, text in names:
        encoded = text.encode("utf-16-be")
        records += struct.pack(">HHHHHH", 3, 1, 0x409, name_id, len(encoded), len(strings))
        strings += encoded
    name = struct.pack(">HHH", 0, len(names), 6 + 12 * len(names)) + records + strings

    if postscript:
        post = struct.pack(">IIhhI", 0x00030000, 0, -100, 50, 0) + b"\0" * 16
        constants = struct.pack(">hhHH", 70, 50, 1300, 1300)
        constants += b"".join(struct.pack(">hH", k * 10, 0) for k in range(51))
        constants += struct.pack(">h", 60)
        math = struct.pack(">IHHH", 0x00010000, 10, 0, 0) + constants
        outlines_table = [(b"CFF ", cff(family.replace(" ", "") + "-" + style_name, outlines)),
                          (b"MATH", math)]
    else:
        outlines_table = [(b"glyf", glyf), (b"loca", loca_table)]
    g = lambda c: glyph_of[ord(c)]
    if kern:
        outlines_table.append((b"GPOS", gpos(glyph_of)))
        # beside the GPOS table's kerning, this must not count
        outlines_table.append((b"kern", old_kern([(1, [(g("A"), g("V"), -333)])])))
    if old:
        # A V -40, T o -30 and -5 more in a second subtable; a subtable
        # across the line (coverage 5) does not count
        outlines_table.append((b"kern", old_kern([(1, [(g("A"), g("V"), -40), (g("T"), g("o"), -30)]),
                                                  (5, [(g("A"), g("V"), -999)]),
                                                  (1, [(g("T"), g("o"), -5)])])))
    if line:
        outlines_table.append((b"OS/2", os2(*line)))
    tables = sorted([(b"cmap", cmap), (b"head", head), (b"hhea", hhea),
                     (b"hmtx", hmtx), (b"maxp", maxp),
                     (b"name", name), (b"post", post)] + outlines_table)
    count_tables = len(tables)
    power = 1
    while power * 2 <= count_tables:
        power *= 2
    font = struct.pack(">IHHHH", 0x4F54544F if postscript else 0x00010000, count_tables, power * 16,
                       power.bit_length() - 1, count_tables * 16 - power * 16)
    offset = 12 + 16 * count_tables
    body = b""
    for tag, data in tables:
        font += struct.pack(">4sIII", tag, table_sum(data), offset, len(data))
        padded = data + b"\0" * (-len(data) % 4)
        body += padded
        offset += len(padded)
    font += body
    # the checksum adjustment in the head table
    at = font.index(struct.pack(">I", 0x5F0F3CF5)) - 4
    adjustment = (0xB1B0AFBA - table_sum(font)) & 0xFFFFFFFF
    return font[:at] + struct.pack(">I", adjustment) + font[at + 4:]


def main():
    with open(os.path.join(DATA, "tiny.ttf"), "wb") as f:
        f.write(build("Tiny", "Regular", 0, 0, True))
    with open(os.path.join(DATA, "tiny-bold.ttf"), "wb") as f:
        f.write(build("Tiny", "Bold", 1, 120, False))
    with open(os.path.join(DATA, "tiny-ps.otf"), "wb") as f:
        f.write(build("Tiny PS", "Regular", 0, 0, True, True))
    with open(os.path.join(DATA, "tiny-kern.ttf"), "wb") as f:
        f.write(build("Tiny Kern", "Regular", 0, 0, True, kern=True))
    with open(os.path.join(DATA, "tiny-kern-old.ttf"), "wb") as f:
        f.write(build("Tiny Kern Old", "Regular", 0, 0, True, old=True))
    # the line of each: `hhea` says 800 above, 200 below and no gap
    with open(os.path.join(DATA, "tiny-typo.ttf"), "wb") as f:
        f.write(build("Tiny Typo", "Regular", 0, 0, False, line=(0x80, (700, -150, 250), (900, 300))))
    with open(os.path.join(DATA, "tiny-win.ttf"), "wb") as f:
        f.write(build("Tiny Win", "Regular", 0, 0, False, line=(0, (700, -150, 250), (900, 300))))
    with open(os.path.join(DATA, "tiny-low.ttf"), "wb") as f:
        f.write(build("Tiny Low", "Regular", 0, 0, False, line=(0, (700, -150, 250), (650, 250))))
    os.makedirs(os.path.join(DATA, "names"), exist_ok=True)
    with open(os.path.join(DATA, "names", "tiny-name.ttf"), "wb") as f:
        f.write(build("Tiny Gr\u00f6\u00dfe \u4e2d \U0001f600", "Bold", 1, 120, False))


if __name__ == "__main__":
    main()
