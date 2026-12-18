"""Draw one floor of the profile README tower as an SVG.

Floors are listed in scripts/floors.json. Running this script redraws every
floor in that file into assets/<file>. Floors 1-7 were drawn before this script
existed and are not in floors.json.

    pip install fonttools
    python scripts/floor.py

To add a floor, add an entry to floors.json, run the script, then add the
<img> line to the top of the tower in README.md and a line to "Text version".

Entry fields:
    floor     floor number. Even floors get the lighter background.
    name      name used in the aria-label, e.g. "Ree"
    title     big pixel title, uppercase letters from TITLE below
    subtitle  one short line, about 50 characters at most
    badge     right-hand badge text (language or stack), letters from BADGE.
              Ignored when private is true: private floors show LOCKED.
    private   true for repos without a public link
    color     sprite color, a hex value no other floor uses
    sprite    8 rows of 8 characters, '#' is a filled pixel
    file      output file name in assets/

A letter missing from TITLE, BADGE or DIGIT raises an error. Add it as rows of
'#' and '.', 5 rows tall, in the style of its neighbours.
"""
import json
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONT = Path(__file__).resolve().parent / "fonts" / "JetBrainsMono-Regular.ttf"

# Pixel glyphs, extracted from the floors drawn before this script.
TITLE = {
    '-': ['...', '...', '###', '...', '...'],
    'A': ['.##.', '#..#', '####', '#..#', '#..#'],
    'B': ['###.', '#..#', '####', '#..#', '###.'],
    'C': ['.##.', '#..#', '#...', '#..#', '.##.'],
    'D': ['###.', '#..#', '#..#', '#..#', '###.'],
    'E': ['###', '#..', '###', '#..', '###'],
    'F': ['###', '#..', '###', '#..', '#..'],
    'G': ['.###', '#...', '#.##', '#..#', '.##.'],
    'H': ['#..#', '#..#', '####', '#..#', '#..#'],
    'I': ['#', '#', '#', '#', '#'],
    'K': ['#..#', '#.#.', '##..', '#.#.', '#..#'],
    'L': ['#..', '#..', '#..', '#..', '###'],
    'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'],
    'N': ['#...#', '##..#', '#.#.#', '#..##', '#...#'],
    'O': ['.##.', '#..#', '#..#', '#..#', '.##.'],
    'P': ['###.', '#..#', '###.', '#...', '#...'],
    'R': ['###.', '#..#', '###.', '#.#.', '#..#'],
    'S': ['.###', '#...', '.##.', '...#', '###.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#..#', '#..#', '#..#', '#..#', '.##.'],
    'W': ['#...#', '#.#.#', '#.#.#', '#.#.#', '.#.#.'],
}

BADGE = {
    '#': ['.#.#.', '#####', '.#.#.', '#####', '.#.#.'],
    'A': ['.##.', '#..#', '####', '#..#', '#..#'],
    'C': ['.##.', '#..#', '#...', '#..#', '.##.'],
    'D': ['###.', '#..#', '#..#', '#..#', '###.'],
    'E': ['###', '#..', '###', '#..', '###'],
    'I': ['#', '#', '#', '#', '#'],
    'J': ['...#', '...#', '...#', '#..#', '.##.'],
    'K': ['#..#', '#.#.', '##..', '#.#.', '#..#'],
    'L': ['#..', '#..', '#..', '#..', '###'],
    'O': ['.##.', '#..#', '#..#', '#..#', '.##.'],
    'P': ['###.', '#..#', '###.', '#...', '#...'],
    'R': ['###.', '#..#', '###.', '#.#.', '#..#'],
    'S': ['.###', '#...', '.##.', '...#', '###.'],
    'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#..#', '#..#', '#..#', '#..#', '.##.'],
    'Y': ['#...#', '.#.#.', '..#..', '..#..', '..#..'],
}

DIGIT = {
    '1': ['###.', '.##.', '.##.', '.##.', '####'],
    '2': ['####.', '...##', '.###.', '##...', '#####'],
    '3': ['####.', '...##', '.###.', '...##', '####.'],
    '4': ['####.', '####.', '#####', '..##.', '..##.'],
    '5': ['#####', '##...', '####.', '...##', '####.'],
    '6': ['.###.', '##...', '####.', '##.##', '.###.'],
    '7': ['#####', '...##', '..##.', '.##..', '.##..'],
    '8': ['.###.', '##.##', '.###.', '##.##', '.###.'],
    '9': ['.###.', '##.##', '.####', '...##', '.###.'],
    'F': ['####', '##..', '####', '##..', '##..'],
}

BG_EVEN, BG_ODD, WALL = "#21414c", "#1b3640", "#13262e"
AMBER, CREAM, MUTED = "#f6b94a", "#f2eadb", "#a9c0bf"
SUB_X, SUB_Y, SUB_SIZE, SUB_ADVANCE = 196, 82, 17.5, 10.5

_font = TTFont(FONT)
_glyphs, _cmap = _font.getGlyphSet(), _font.getBestCmap()
_upm = _font["head"].unitsPerEm


def num(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def text_path(text, x, y, size=SUB_SIZE):
    """Subtitle text as outlines, so it looks the same without the font installed."""
    scale = size / _upm
    out = []
    for ch in text:
        name = _cmap[ord(ch)]
        pen = SVGPathPen(_glyphs, ntos=num)
        _glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        out.append(pen.getCommands())
        x += _font["hmtx"][name][0] * scale
    return "".join(out)


def pixels(rows, x0, y0, cell):
    d = ""
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            if row[i] != "#":
                i += 1
                continue
            k = i
            while k < len(row) and row[k] == "#":
                k += 1
            d += f"M{x0 + i * cell:g} {y0 + j * cell:g}H{x0 + k * cell:g}V{y0 + (j + 1) * cell:g}H{x0 + i * cell:g}Z"
            i = k
    return d


def word(text, font, x0, y0, cell, gap=2):
    """Returns the path and the drawn width."""
    d, x = "", x0
    for ch in text:
        if ch not in font:
            raise SystemExit(f"No pixel glyph for {ch!r}. Add it to the glyph table in {Path(__file__).name}.")
        d += pixels(font[ch], x, y0, cell)
        x += (len(font[ch][0]) + gap) * cell
    return d, x - gap * cell - x0


def sprite(rows):
    assert len(rows) == 8 and all(len(r) == 8 for r in rows), "sprite must be 8 rows of 8"
    return "".join(f"M{i} {j}h1v1h-1z" for j, r in enumerate(rows) for i, c in enumerate(r) if c == "#")


def floor_svg(f):
    n = f["floor"]
    label = f'Floor {n}: {f["name"]}. {f["subtitle"]}'
    badge = "LOCKED" if f.get("private") else f["badge"]

    digits, _ = word(f"{n}F", DIGIT, 38, 46, 4)
    title, _ = word(f["title"], TITLE, 199.5, 32.5, 3.5)
    _, text_w = word(badge, BADGE, 0, 36, 2)
    bw = text_w + 24
    bx = 796 - bw
    badge_d, _ = word(badge, BADGE, bx + 12, 36, 2)
    if SUB_X + len(f["subtitle"]) * SUB_ADVANCE > bx - 12:
        raise SystemExit(f'Subtitle for floor {n} runs into the badge. Shorten it.')

    if f.get("private"):
        badge_svg = (f'<rect x="{bx:.1f}" y="26" width="{bw:.1f}" height="28" fill="none" stroke="{MUTED}" stroke-width="2"/>'
                     f'<path fill="{MUTED}" d="{badge_d}"/>')
    else:
        badge_svg = (f'<rect x="{bx:.1f}" y="26" width="{bw:.1f}" height="28" fill="{AMBER}"/>'
                     f'<path fill="{WALL}" d="{badge_d}"/>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="830" height="108" viewBox="0 0 830 108" role="img" aria-label="{label}">'
        f"<title>{label}</title>"
        f'<rect width="830" height="108" fill="{BG_EVEN if n % 2 == 0 else BG_ODD}"/>'
        f'<rect width="12" height="108" fill="{WALL}"/><rect x="818" width="12" height="108" fill="{WALL}"/>'
        f'<path fill="{AMBER}" d="{digits}"/>'
        # Each floor's sprite hops 0.2 s after the one below it.
        f"<style>@keyframes b{{50%{{transform:translateY(-4px)}}}}.s{{animation:b 1.4s steps(1) {n * 0.2:.1f}s infinite}}"
        f"@media (prefers-reduced-motion:reduce){{.s{{animation:none}}}}</style>"
        f'<g class="s"><g transform="translate(106 22) scale(8)" shape-rendering="crispEdges">'
        f'<path fill="{f["color"]}" d="{sprite(f["sprite"])}"/></g></g>'
        f'<path fill="{CREAM}" d="{title}"/>'
        f'<path fill="{MUTED}" d="{text_path(f["subtitle"], SUB_X, SUB_Y)}"/>'
        f"{badge_svg}</svg>"
    )


def main():
    floors = json.loads((Path(__file__).resolve().parent / "floors.json").read_text(encoding="utf-8"))
    for f in floors:
        out = ROOT / "assets" / f["file"]
        out.write_text(floor_svg(f), encoding="utf-8", newline="")
        print(f'floor {f["floor"]}: {out.relative_to(ROOT)}')


if __name__ == "__main__":
    main()
