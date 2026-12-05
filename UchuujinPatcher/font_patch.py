# Improve the English side of the patched font:
#  - respace the letters and digits, so no two glyphs touch
#  - draw the English punctuation glyphs (see english_glyphs.py)
# Runs after adjust_width_font, which sets every glyph width.

try:
    from UchuujinPatcher import console, english_glyphs, font_tools
except ImportError:
    import console
    import english_glyphs
    import font_tools

FONT_PATH = "work/isofiles/lt_patched.bin"
LEVELS = {" ": 0, ".": 1, "+": 2, "#": 3}

# Glyph codes of the digits, capitals and lowercase letters.
LETTER_CODES = range(0x92, 0xD0)
# Smallest gap kept between the ink of a glyph and the edge of its advance.
MARGIN = 1
# Narrow stems (i l I j) look cramped next to round letters with 1 pixel.
WIDE_MARGIN = 2
WIDE_MARGIN_CODES = {0xBE, 0xC1, 0xA4, 0xBF, 0xDAD}  # i l I j !
# Glyphs with an odd ink width and a vertical stem: d q (right), t f (left).
ROUND_UP_CODES = {0xB9, 0xC6, 0xC9, 0xBB}
# r was 5 pixels wide, so it either touched the next letter or left a
# 3 pixel gap ("spir it"), and with the arm cut to 4 pixels it looked too
# small. It is redrawn 6 pixels wide with an arm shaped like the n's
# shoulder, which fills an 8 pixel advance like the other letters.
R_CODE = 0xC7
R_ART = ["#++##+",
         "###++."] + ["##"] * 7
# The digits were 6 to 12 pixels wide with uneven gaps, some touched ("12",
# "23") and 0 was as wide as O. They keep their own shapes but are made
# narrower (DIGIT_INK columns, removing the columns that repeat their
# neighbour) and centred in cells of the same width, like a typewriter.
DIGIT_CODES = range(0x92, 0x9C)
ONE_CODE = 0x93
DIGIT_INK = 10
# 6 (and so 9) looked heavy at 10 columns next to the others
DIGIT_INK_BY_CODE = {0x98: 9}
DIGIT_CELL = 12
ONE_CELL = 8
# Columns to remove by hand, counted from the first column with ink:
# 0 loses its two middle columns, so it stays a symmetric oval. 4 loses the
# first column (the tip of its diagonal) and one of the crossbar end, so its
# diagonal and its 2 pixel stem stay whole and the crossbar reaches past it.
DIGIT_DROP = {0x92: (5, 6), 0x96: (0, 11)}
# The 1 had hard edges next to the other digits; this one has the same soft
# (grey) pixels along its flag and at the foot of its stem.
ONE_ART = [
    "   +#",
    "  +##",
    " +###",
    "+#+##",
    ".  ##",
    "   ##",
    "   ##",
    "   ##",
    "   ##",
    "   ##",
    "   ##",
    "   ##",
    "   +#"]
SIX_CODE = 0x98
NINE_CODE = 0x9B
E_CODE = 0xBA

# Glyph codes that need their rows fixed. Every other lowercase letter has
# its x-height between rows 6 and 14, but these were drawn one row too high.
I_CODE = 0xBE
G_CODE = 0xBC
# rows 15-17 of the g, from the left edge of its bowl
# (rounded like the top of the ?, with grey corners)
G_TAIL_ART = ["      ##",
              "+#+  +#+",
              " +####+ "]
Y_CODE = 0xCE


def glyph_rows(top, art):
    rows = [[0] * font_tools.GLYPH_W for _ in range(font_tools.GLYPH_H)]
    for i, line in enumerate(art):
        for col, ch in enumerate(line):
            rows[top + i][col] = LEVELS[ch]
    return rows


def body_bounds(rows):
    """(first, last) columns of the glyph, ignoring faint-only edge columns.

    A column at either edge that has only a few faint pixels (the tip of an
    antialiased curve or crossbar) is not counted, so it sits in the margin
    instead of making the glyph one pixel wider."""
    first, last = font_tools.ink_bounds(rows)

    def faint(col):
        values = [row[col] for row in rows if row[col]]
        return max(values) <= 1 and len(values) <= 3

    while first < last and faint(first):
        first += 1
    while last > first and faint(last):
        last -= 1
    return first, last


def respace_glyph(data, code, margin=MARGIN):
    """Make sure no glyph touches the next one.

    The ink is placed `margin` pixels from the start of the cell, and the
    advance (a whole number of units, 2 pixels each) is the ink plus the
    margins, rounded down. For an odd ink width that leaves one side with a
    pixel less, which is fine for round letters but makes a stem only 1 pixel
    from its neighbour (du, qu, ra). Glyphs in ROUND_UP_CODES have a stem and
    keep both margins instead."""
    rows = font_tools.decode_glyph(data, code)
    if font_tools.ink_bounds(rows) is None:
        return
    first, last = body_bounds(rows)
    ink = last - first + 1
    units = (ink + 2 * margin) // 2
    if code in ROUND_UP_CODES and units * 2 - ink < 2 * margin:
        units += 1
    shift = margin - first
    shifted = [[0] * font_tools.GLYPH_W for _ in rows]
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if value and 0 <= c + shift < font_tools.GLYPH_W:
                shifted[r][c + shift] = value
    font_tools.write_glyph(data, code, shifted, units)


def remap_rows(data, code, mapping):
    """Rebuild a glyph so that row `dst` is the old row `src`."""
    rows = font_tools.decode_glyph(data, code)
    new = [[0] * font_tools.GLYPH_W for _ in rows]
    for dst, src in mapping.items():
        new[dst] = list(rows[src])
    font_tools.write_glyph(data, code, new, font_tools.advance(data, code))


def fix_glyph_heights(data):
    # g and y: move the part above the descender down one row
    body = {6 + k: 5 + k for k in range(9)}
    remap_rows(data, G_CODE, {**body, 15: 15, 16: 16, 17: 17})
    # moving it down squeezed the g's loop into 2 rows; redraw it on the
    # last 3 rows of the cell, as deep as the p and y descenders
    rows = font_tools.decode_glyph(data, G_CODE)
    left = font_tools.ink_bounds(rows[10:11])[0]
    for i, line in enumerate(G_TAIL_ART):
        rows[15 + i] = [0] * font_tools.GLYPH_W
        for c, ch in enumerate(line):
            rows[15 + i][left + c] = LEVELS[ch]
    font_tools.write_glyph(data, G_CODE, rows, font_tools.advance(data, G_CODE))
    remap_rows(data, Y_CODE, {**body, 15: 14, 16: 15, 17: 16})
    # i: dot on rows 2-3, stem from row 6 like the j
    art = ["##", "##", "", "++"] + ["##"] * 9
    font_tools.write_glyph(data, I_CODE, glyph_rows(2, art), 2)
    font_tools.write_glyph(data, R_CODE, glyph_rows(6, R_ART),
                           font_tools.advance(data, R_CODE))
    font_tools.write_glyph(data, ONE_CODE, glyph_rows(2, ONE_ART),
                           font_tools.advance(data, ONE_CODE))
    for code in DIGIT_CODES:
        rows = font_tools.decode_glyph(data, code)
        font_tools.write_glyph(
            data, code, narrow_glyph(rows, DIGIT_INK_BY_CODE.get(code, DIGIT_INK),
                                     DIGIT_DROP.get(code, ())),
            font_tools.advance(data, code))
    # 9 is drawn as the 6 turned upside down
    rows = font_tools.decode_glyph(data, SIX_CODE)
    font_tools.write_glyph(data, NINE_CODE, rotate_glyph(rows),
                           font_tools.advance(data, SIX_CODE))


def rotate_glyph(rows):
    """The glyph turned by 180 degrees around the middle of its ink."""
    first, last = font_tools.ink_bounds(rows)
    used = [r for r, row in enumerate(rows) if any(row)]
    top, bottom = used[0], used[-1]
    new = [[0] * font_tools.GLYPH_W for _ in rows]
    for r in range(top, bottom + 1):
        for c in range(first, last + 1):
            new[top + bottom - r][first + last - c] = rows[r][c]
    return new


def narrow_glyph(rows, width, drop=()):
    """Remove columns until the ink is `width` columns wide.

    The columns in `drop` (counted from the first column with ink) go first.
    After that, each time the column most like the next one is removed, away
    from the edges, so curves and stroke ends keep their shape."""
    first, last = font_tools.ink_bounds(rows)
    cols = [[row[c] for row in rows] for c in range(first, last + 1)]
    cols = [col for i, col in enumerate(cols) if i not in drop]
    while len(cols) > width:
        def difference(i):
            return sum(abs(a - b) for a, b in zip(cols[i], cols[i + 1]))
        del cols[min(range(2, len(cols) - 3), key=difference)]
    new = [[0] * font_tools.GLYPH_W for _ in rows]
    for c, col in enumerate(cols):
        for r, value in enumerate(col):
            new[r][first + c] = value
    return new


def center_glyph(data, code, cell):
    """Centre the ink in an advance of `cell` pixels."""
    rows = font_tools.decode_glyph(data, code)
    first, last = font_tools.ink_bounds(rows)
    shift = (cell - (last - first + 1)) // 2 - first
    new = [[0] * font_tools.GLYPH_W for _ in rows]
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if value:
                new[r][c + shift] = value
    font_tools.write_glyph(data, code, new, cell // 2)


def draw_accented(data):
    """é and è: the e glyph with an accent on rows 3-4."""
    e_rows = font_tools.decode_glyph(data, E_CODE)
    first, last = font_tools.ink_bounds(e_rows)
    for code, accent in english_glyphs.ACCENTED.values():
        assert code < english_glyphs.GLYPH_LIMIT
        rows = [list(row) for row in e_rows]
        left = (first + last + 1) // 2 - len(accent[0]) // 2
        for r, line in enumerate(accent):
            for c, ch in enumerate(line):
                if LEVELS[ch]:
                    rows[3 + r][left + c] = LEVELS[ch]
        font_tools.write_glyph(data, code, rows, font_tools.advance(data, E_CODE))


def patch_font_data(data):
    fix_glyph_heights(data)
    for code in LETTER_CODES:
        respace_glyph(data, code,
                      WIDE_MARGIN if code in WIDE_MARGIN_CODES else MARGIN)
    for code in DIGIT_CODES:
        center_glyph(data, code, ONE_CELL if code == ONE_CODE else DIGIT_CELL)

    for ch, (code, advance, top, art) in english_glyphs.GLYPHS.items():
        # the game ignores glyph codes above this limit
        assert code < english_glyphs.GLYPH_LIMIT, f"{ch!r} uses slot {code:#x}"
        font_tools.write_glyph(data, code, glyph_rows(top, art), advance)
        respace_glyph(data, code,
                      WIDE_MARGIN if code in WIDE_MARGIN_CODES else MARGIN)
    draw_accented(data)


def patch_font():
    with open(FONT_PATH, "rb") as f:
        data = bytearray(f.read())

    patch_font_data(data)
    console.info(f"Respaced {len(LETTER_CODES)} letter and digit glyphs, "
                 f"redrew {len(english_glyphs.GLYPHS)} punctuation glyphs")

    with open(FONT_PATH, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    patch_font()
