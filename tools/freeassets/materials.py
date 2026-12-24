"""The atlas a world's models are skinned from: sixteen materials, each
painted in its own cell of one texture (mesh.skin picks the cell)."""
import math

from . import paint as P
from .mesh import ATLAS

CELL = 64

FUR, BELLY, DARK, WHITE, LEAF, BARK, ROCK, METAL, \
    WOOD, GLOW, ENERGY, CLOTH, GOLD, SHELL, SKIN, PETAL = range(ATLAS * ATLAS)


def _grain(base, spread, seed, strength=3.0, across=8, along=2, octaves=3):
    """Streaks along v: fur, bark, wood."""
    n = P.fbm(CELL, across, octaves, seed, along)
    b, d = P.rgb(base), P.mix(P.rgb(base), (0, 0, 0), spread)
    return P.shade(n, P.picture(CELL, lambda x, y: P.mix(d, b, n[y][x] * 1.5 - 0.1)), strength)


def _mottled(base, dark, seed, strength=3.0, lumps=4):
    n = P.fbm(CELL, lumps, 4, seed)
    a, b = P.rgb(dark), P.rgb(base)
    return P.shade(n, P.picture(CELL, lambda x, y: P.mix(a, b, n[y][x] * 1.6 - 0.2)), strength)


def _cells(base, dark, n, seed, strength=2.0):
    """Rounded scales: leaves, a shell."""
    c = P.cells(CELL, n, seed)
    h = [[min(1.0, v[1] * 1.6) for v in row] for row in c]
    a, b = P.rgb(dark), P.rgb(base)
    return P.shade(h, P.picture(CELL, lambda x, y: P.mix(a, b, 0.25 + 0.6 * h[y][x] + 0.3 * c[y][x][2])), strength)


def _panel(base):
    """Riveted plate."""
    n = P.fbm(CELL, 4, 3, 5)
    k = P.rgb(base)

    def h(u, v):
        a, b = (u * 2) % 1, (v * 2) % 1
        seam = P.step(0.0, 0.07, min(a, b, 1 - a, 1 - b))
        rivet = max(0.0, 1 - math.hypot(min(a, 1 - a) - 0.16, min(b, 1 - b) - 0.16) / 0.06)
        return seam + 0.6 * rivet
    height = P.field(CELL, h)
    return P.shade(height, P.picture(CELL, lambda x, y: P.mix((0, 0, 0), k, 0.55 + 0.25 * height[y][x] + 0.35 * n[y][x])), 0.7)


def _lit(colour):
    """Something that glows: near white in the middle of each band."""
    k = P.rgb(colour)
    return P.picture(CELL, lambda x, y: P.mix(k, (255, 255, 255), 0.65 * (0.5 + 0.5 * math.cos((y + 0.5) / CELL * 4 * math.pi)) ** 2))


def _weave(base):
    h = P.field(CELL, lambda u, v: 0.5 + 0.25 * math.sin(u * 32 * math.pi) + 0.25 * math.sin(v * 32 * math.pi))
    n = P.fbm(CELL, 3, 3, 9)
    a, b = P.mix(P.rgb(base), (0, 0, 0), 0.35), P.rgb(base)
    return P.shade(h, P.picture(CELL, lambda x, y: P.mix(a, b, 0.3 + n[y][x])), 0.5)


def parts(w):
    """{material: its picture}."""
    dark = lambda c, t=0.5: sum(int(v) << s for v, s in zip(P.mix(P.rgb(c), (0, 0, 0), t), (16, 8, 0)))
    return {
        FUR: _grain(0xc88a50, 0.35, 11), BELLY: _grain(0xf4dcb4, 0.18, 12),
        DARK: _mottled(0x302a2c, 0x14100f, 13, 1.5), WHITE: _mottled(0xf4f4f0, 0xd8d8d4, 14, 0.5),
        LEAF: _cells(w.leaf, dark(w.leaf, 0.55), 5, 15), BARK: _grain(w.wood, 0.6, 16, 5.0, 10, 2, 4),
        ROCK: _mottled(w.rock, dark(w.rock, 0.5), 17, 5.0), METAL: _panel(w.metal),
        WOOD: _grain(w.wood, 0.45, 18, 3.0, 12, 1), GLOW: _lit(w.glow), ENERGY: _lit(w.energy),
        CLOTH: _weave(w.accent), GOLD: _mottled(0xf0c040, 0xb07818, 19, 2.0),
        SHELL: _cells(w.catcher, dark(w.catcher, 0.6), 3, 20, 1.5),
        SKIN: _mottled(w.thrower, dark(w.thrower, 0.4), 21, 3.0),
        PETAL: _grain(w.gem, 0.35, 22, 1.5, 6, 1),
    }


def picture(w):
    """The atlas."""
    made = parts(w)
    return [[px for col in range(ATLAS) for px in made[row * ATLAS + col][y]]
            for row in range(ATLAS) for y in range(CELL)]


def atlas(w):
    return P.tga(picture(w))
