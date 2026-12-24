"""Letters at any size: the 5x7 glyphs (font5x7.py) smoothed, rounded and held
as distance fields, so one drawing gives the face, an outline and a glow."""
import functools

from .font5x7 import glyph

FINE = 8            # samples to a glyph pixel
MARGIN = 2          # glyph pixels of room round the 5x8


def _smooth(bits):
    """A bitmap doubled with its diagonals filled in (the Scale2x rule)."""
    h, w = len(bits), len(bits[0])

    def at(x, y):
        return 0 <= x < w and 0 <= y < h and bits[y][x]
    out = [[False] * (w * 2) for _ in range(h * 2)]
    for y in range(h):
        for x in range(w):
            a, b, c, d, p = at(x, y - 1), at(x + 1, y), at(x - 1, y), at(x, y + 1), at(x, y)
            out[2 * y][2 * x] = a if c == a and c != d and a != b else p
            out[2 * y][2 * x + 1] = b if a == b and a != c and b != d else p
            out[2 * y + 1][2 * x] = c if d == c and d != b and c != a else p
            out[2 * y + 1][2 * x + 1] = d if b == d and b != a and d != c else p
    return out


def _blur(rows, r):
    """A box blur along the rows, then turned on its side: twice is both ways."""
    out = []
    for row in rows:
        total, line = sum(row[:r]), []
        for x in range(len(row)):
            total += (row[x + r] if x + r < len(row) else 0) - (row[x - r - 1] if x > r else 0)
            line.append(total / (2 * r + 1))
        out.append(line)
    return [list(c) for c in zip(*out)]


def _reach(inside):
    """Each sample's distance to the nearest true one, by two sweeps."""
    h, w = len(inside), len(inside[0])
    far = 1e6
    d = [[0.0 if v else far for v in row] for row in inside]
    for ys, xs, dy, dx in ((range(h), range(w), -1, -1), (range(h - 1, -1, -1), range(w - 1, -1, -1), 1, 1)):
        for y in ys:
            row = d[y]
            above = d[y + dy] if 0 <= y + dy < h else None
            for x in xs:
                best = row[x]
                if 0 <= x + dx < w:
                    best = min(best, row[x + dx] + 1.0)
                if above:
                    best = min(best, above[x] + 1.0)
                    if x > 0:
                        best = min(best, above[x - 1] + 1.4142)
                    if x < w - 1:
                        best = min(best, above[x + 1] + 1.4142)
                row[x] = best
    return d


@functools.lru_cache(maxsize=None)
def _field(ch):
    """ch's signed distance, negative inside, in glyph pixels; None if the
    font lacks it."""
    rows = glyph(ch)
    if rows is None:
        return None
    width = 5 + 2 * MARGIN
    bits = [[False] * width for _ in range(8 + 2 * MARGIN)]
    for y, r in enumerate(rows):
        for x in range(5):
            bits[MARGIN + y][MARGIN + x] = bool(r & (0x10 >> x))
    for _ in range(3):
        bits = _smooth(bits)
    soft = [[float(v) for v in row] for row in bits]
    for _ in range(2):
        soft = _blur(_blur(soft, 2), 2)
    solid = [[v > 0.46 for v in row] for row in soft]
    out, into = _reach(solid), _reach([[not v for v in row] for row in solid])
    return [[((a - 0.5) if a else (0.5 - b)) / FINE for a, b in zip(p, q)] for p, q in zip(out, into)]


def distance(ch, x, y):
    """How far (x, y) is outside ch, in glyph pixels from its top left."""
    field = _field(ch)
    if field is None:
        return 1e6
    fx, fy = (x + MARGIN) * FINE - 0.5, (y + MARGIN) * FINE - 0.5
    i, j = int(fx), int(fy)
    if fx < 0 or fy < 0 or j >= len(field) - 1 or i >= len(field[0]) - 1:
        return 1e6
    s, t = fx - i, fy - j
    a, b = field[j], field[j + 1]
    top = a[i] + (a[i + 1] - a[i]) * s
    return top + (b[i] + (b[i + 1] - b[i]) * s - top) * t


def line(text, left, top, scale):
    """A line of text as a canvas shape, scale pixels to a glyph pixel."""
    def d(x, y):
        gx, gy = (x - left) / scale, (y - top) / scale
        k = int(gx // 6)
        return min((distance(text[i], gx - 6 * i, gy) for i in (k - 1, k, k + 1) if 0 <= i < len(text)),
                   default=1e6) * scale
    return d
