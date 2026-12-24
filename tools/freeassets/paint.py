"""Textures painted by layering tileable noise, cells and relief.

A field is a list of rows of floats (0..1, tileable); a picture is a list of
rows of (r, g, b, a), 0..255.  shade() is what gives a flat pattern its depth:
it lights a colour picture by the slope of a height field.
"""
import functools
import math
import random

from . import formats as F


def rgb(c):
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


def mix(a, b, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def ramp(stops, t):
    """The colour at t along stops, [(position, 0xRRGGBB)] in order."""
    if t <= stops[0][0]:
        return rgb(stops[0][1])
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            return mix(rgb(c0), rgb(c1), (t - p0) / (p1 - p0))
    return rgb(stops[-1][1])


def step(lo, hi, x):
    t = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


# ─── Fields ──────────────────────────────────────────────────────────────────

def field(size, fn):
    return [[fn((x + 0.5) / size, (y + 0.5) / size) for x in range(size)] for y in range(size)]


@functools.lru_cache(maxsize=None)
def noise(size, cells, seed, cells_y=None):
    """Smooth value noise repeating every size pixels, cells lumps across."""
    cy = cells_y or cells
    rnd = random.Random(seed * 7919 + cells * 31 + cy)
    grid = [[rnd.random() for _ in range(cells)] for _ in range(cy)]
    cols = []
    for x in range(size):
        p = (x + 0.5) / size * cells
        i = int(p)
        t = p - i
        cols.append((i % cells, (i + 1) % cells, t * t * (3 - 2 * t)))
    out = []
    for y in range(size):
        p = (y + 0.5) / size * cy
        j = int(p)
        t = p - j
        t = t * t * (3 - 2 * t)
        a, b = grid[j % cy], grid[(j + 1) % cy]
        row = [p + (q - p) * t for p, q in zip(a, b)]
        out.append([row[i] + (row[k] - row[i]) * s for i, k, s in cols])
    return out


@functools.lru_cache(maxsize=None)
def fbm(size, cells, octaves, seed, cells_y=None):
    """Noise summed over octaves, about 0..1."""
    total = [[0.0] * size for _ in range(size)]
    amp, norm = 1.0, 0.0
    cy = cells_y or cells
    for o in range(octaves):
        n = noise(size, cells << o, seed + o, cy << o)
        for row, add in zip(total, n):
            row[:] = [r + amp * a for r, a in zip(row, add)]
        norm += amp
        amp *= 0.5
    return [[v / norm for v in row] for row in total]


@functools.lru_cache(maxsize=None)
def cells(size, n, seed, jitter=0.8):
    """Voronoi cells, n x n a tile: each pixel's (distance to the nearest
    point, distance to the cell's edge, the cell's random number)."""
    rnd = random.Random(seed)
    pts = [[(i + 0.5 + (rnd.random() - 0.5) * jitter, j + 0.5 + (rnd.random() - 0.5) * jitter,
             rnd.random()) for i in range(n)] for j in range(n)]
    out = []
    for y in range(size):
        py = (y + 0.5) / size * n
        row = []
        for x in range(size):
            px = (x + 0.5) / size * n
            ci, cj = int(px), int(py)
            d1 = d2 = 9.0
            who = 0.0
            for j in (cj - 1, cj, cj + 1):
                for i in (ci - 1, ci, ci + 1):
                    qx, qy, r = pts[j % n][i % n]
                    dx, dy = qx + i - i % n - px, qy + j - j % n - py
                    d = dx * dx + dy * dy
                    if d < d1:
                        d1, d2, who = d, d1, r
                    elif d < d2:
                        d2 = d
            a, b = math.sqrt(d1), math.sqrt(d2)
            row.append((a, b - a, who))
        out.append(row)
    return out


def bevel(size, width, radius=0.0):
    """1 inside a tile, falling to 0 at its border over width (of the tile)."""
    def f(u, v):
        x, y = min(u, 1 - u), min(v, 1 - v)
        d = min(x, y)
        if radius and x < radius and y < radius:
            d = radius - math.hypot(radius - x, radius - y)
        return step(0, width, d)
    return field(size, f)


# ─── Pictures ────────────────────────────────────────────────────────────────

def picture(size, fn):
    """fn(x, y) in pixels -> (r, g, b) or (r, g, b, a)."""
    return [[fn(x, y) for x in range(size)] for y in range(size)]


def shade(height, colour, strength=3.0, wrap=True):
    """colour lit from the top left by the slope of height."""
    n = len(height)
    out = []
    for y in range(n):
        up = height[y - 1] if wrap or y else height[y]
        here = height[y]
        row = []
        for x in range(n):
            left = here[x - 1] if wrap or x else here[x]
            s = 1.0 + (here[x] - left + here[x] - up[x]) * strength
            s = 0.35 if s < 0.35 else 1.7 if s > 1.7 else s
            c = colour[y][x]
            row.append((c[0] * s, c[1] * s, c[2] * s) + tuple(c[3:]))
        out.append(row)
    return out


def tga(pic):
    def clean(c):
        return tuple(0 if v < 0 else 255 if v > 255 else int(v) for v in (c if len(c) == 4 else c + (255,)))
    return F.tga(len(pic[0]), len(pic), [[clean(c) for c in row] for row in pic])


# ─── Glows, for additive blending (which ignores alpha) ──────────────────────

def glow(size, colour, power=2.0, rays=0):
    r, g, b = rgb(colour)

    def px(x, y):
        dx, dy = (x + 0.5) / size * 2 - 1, (y + 0.5) / size * 2 - 1
        d = math.hypot(dx, dy)
        k = max(0.0, 1 - d) ** power
        if rays:
            k *= 0.55 + 0.45 * math.cos(math.atan2(dy, dx) * rays) ** 2
        w = k * k * 0.6          # a white-hot middle
        return tuple(c * k + 255 * w for c in (r, g, b)) + (255 * k,)
    return tga(picture(size, px))
