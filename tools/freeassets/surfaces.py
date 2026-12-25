"""The tiles, walls and skies of each world, as textures.

A tile kind keeps one colour and emblem in every world, so a level reads at a
glance wherever it is; the ground they sit in is the world's.
"""
import math
import random

from . import paint as P

SIZE = 128


# ─── The ground ──────────────────────────────────────────────────────────────

VARIATIONS = 2         # the floor's looks: this many squared, in one picture
_GROUNDS = {}


def _ground(w, look=0):
    """(height, colour) of a world's floor, made once.  Look 0 is the plain
    one: half the floor has it, and the special tiles' rims are cut from it."""
    if (w.name, look) not in _GROUNDS:
        _GROUNDS[w.name, look] = {"Meadow": _turf, "Cavern": _flagstone, "Orbit": _deck}[w.kind](w, look)
    return _GROUNDS[w.name, look]


def _near(u, v, points):
    """The distance to the nearest of points (u, v, ...), and that point."""
    return min((math.hypot(u - p[0], v - p[1]), p) for p in points)


def _turf(w, look):
    """Mown turf, a worn rim round each square: plain, with daisies, with
    clover, with a bare patch and pebbles."""
    n, blades = P.fbm(SIZE, 4, 5, 31), P.fbm(SIZE, 32, 2, 32, 14)
    edge = P.bevel(SIZE, 0.07, 0.10)
    a, b, joint = P.rgb(w.ground), P.rgb(w.ground2), P.rgb(w.joint)
    rnd = random.Random(40 + look)
    spots = [(rnd.uniform(0.14, 0.86), rnd.uniform(0.14, 0.86), rnd.random()) for _ in range((1, 11, 20, 9)[look])]
    bare = P.fbm(SIZE, 5, 4, 36)
    height = [[0.55 * p + 0.5 * q for p, q in zip(r, s)] for r, s in zip(blades, edge)]

    def colour(x, y):
        u, v = (x + 0.5) / SIZE, (y + 0.5) / SIZE
        c = P.mix(joint, P.mix(a, b, blades[y][x] * 1.4 + n[y][x] - 0.75), 0.25 + 0.75 * edge[y][x])
        d, (pu, pv, r) = _near(u, v, spots)
        turn = math.atan2(v - pv, u - pu) + 6 * r
        if look == 1:                                   # daisies and buttercups
            if d < 0.016:
                return (255, 200, 60)
            if d < 0.034 + 0.012 * math.cos(turn * 7):
                height[y][x] += 0.35
                return P.rgb((0xffffff, 0xffe070, 0xffb0d0)[int(r * 3)])
        elif look == 2:                                 # clover, three leaves each
            leaf = 0.034 * abs(math.cos(turn * 1.5)) ** 0.5 + 0.012
            if d < leaf:
                height[y][x] += 0.30
                return P.mix((58, 122, 48), (150, 205, 110), 0.75 if abs(d - leaf * 0.55) < 0.005 else 0.25 + 0.3 * r)
        elif look == 3:                                 # worn to the earth, pebbles in it
            k = P.step(0.30, 0.18, math.hypot(u - 0.5, v - 0.5) + 0.5 * (bare[y][x] - 0.5))
            size = 0.020 + 0.022 * r
            if d < size and k > 0.4:
                height[y][x] = 0.9 + math.sqrt(1 - (d / size) ** 2)
                return P.mix((128, 122, 110), (196, 190, 176), r)
            height[y][x] -= 0.25 * k
            c = P.mix(c, P.mix((112, 82, 50), (166, 128, 82), n[y][x] * 1.4 - 0.2), k)
        return c
    pic = P.picture(SIZE, colour)
    return height, pic


def _flagstone(w, look):
    """Worn flagstones: one slab, four laid square, one mossed over, one cut
    with a faintly lit knot."""
    n = P.fbm(SIZE, 4, 5, 31 + 7 * look)
    edge = P.bevel(SIZE, 0.07, 0.10)
    a, b, joint = P.rgb(w.ground), P.rgb(w.ground2), P.rgb(w.joint)
    cracks = [[P.step(0.0, (0.03, 0.03, 0.05, 0.02)[look], q[1]) for q in row] for row in P.cells(SIZE, (2, 2, 3, 2)[look], 33 + look)]
    moss = P.fbm(SIZE, 5, 4, 38)

    def seams(u, v):
        if look != 1:
            return 1.0
        return P.step(0.0, 0.03, min(abs(u - 0.42), abs(v - (0.60 if u < 0.42 else 0.36))) - 0.008)

    def knot(u, v):
        if look != 3:
            return 0.0
        x, y = abs(u - 0.5), abs(v - 0.5)
        r = math.hypot(x, y)
        line = min(abs(r - 0.27), abs(x + y - 0.27), abs(abs(x - y) - 0.0) if r < 0.19 else 1.0)
        return P.step(0.020, 0.010, line)
    joints, cut = P.field(SIZE, seams), P.field(SIZE, knot)
    height = [[0.5 * n[y][x] + 0.8 * edge[y][x] * joints[y][x] + 0.35 * cracks[y][x] - 0.45 * cut[y][x] for x in range(SIZE)] for y in range(SIZE)]

    def colour(x, y):
        tint = 0.0
        if look == 1:
            u, v = (x + 0.5) / SIZE, (y + 0.5) / SIZE
            tint = (0.0, 0.30, -0.25, 0.12)[2 * (u < 0.42) + (v < (0.60 if u < 0.42 else 0.36))]
        c = P.mix(joint, P.mix(a, b, n[y][x] * 2 - 0.5 + tint), edge[y][x] * joints[y][x] * (0.5 + 0.5 * cracks[y][x]))
        if look == 2:
            k = P.step(0.46, 0.62, moss[y][x] + 0.18 * (1 - cracks[y][x]))
            if w.name == "Dust":
                return P.mix(c, P.rgb(0xe8cc94), 0.7 * k)       # drifted sand, not moss
            height[y][x] += 0.3 * k
            c = P.mix(c, P.mix((38, 84, 74), (84, 146, 116), n[y][x] * 1.6 - 0.3), 0.85 * k)
        return P.mix(c, P.mix(P.rgb(w.glow), c, 0.55), cut[y][x])
    pic = P.picture(SIZE, colour)
    return height, pic


def _deck(w, look):
    """Deck plates, bolted: treaded, a smooth two-part one, a grating, a hatch."""
    n = P.fbm(SIZE, 4, 5, 31 + 5 * look)
    a, b, joint = P.rgb(w.ground), P.rgb(w.ground2), P.rgb(w.joint)

    def relief(u, v):
        x, y = min(u, 1 - u), min(v, 1 - v)
        h = P.step(0.0, 0.05, min(x, y)) + 0.5 * max(0.0, 1 - math.hypot(x - 0.12, y - 0.12) / 0.03)
        if look == 0 and x > 0.2 and y > 0.2:
            p, q = (u + v) * 8 % 1, (u - v) * 8 % 1
            k = (int((u + v) * 8) + int((u - v) * 8 + 16)) % 2
            h += 0.35 * P.step(0.30, 0.42, 0.5 - abs((p if k else q) - 0.5) + 0.12)
        if look == 1:
            h -= 0.6 * (abs(u - 0.5) < 0.012)
            h += 0.5 * max(0.0, 1 - math.hypot(abs(u - 0.5) - 0.06, (v * 4 % 1 - 0.5) / 4) / 0.018)
        if look == 2 and x > 0.18 and y > 0.18:
            h -= 0.9 * (v * 14 % 1 < 0.45) * (abs(u - 0.5) > 0.02)
        if look == 3:
            r = math.hypot(u - 0.5, v - 0.5)
            h -= 0.55 * (abs(r - 0.33) < 0.014) + 0.45 * (abs(max(abs(u - 0.5) * 2.4, abs(v - 0.5) * 5) - 0.42) < 0.05)
        else:
            h -= 0.35 * (abs(max(0.5 - x, 0.5 - y) - 0.32) < 0.012) * (look != 1)
        return h
    height = P.field(SIZE, relief)
    orange = P.rgb(w.accent)

    def colour(x, y):
        u, v = (x + 0.5) / SIZE, (y + 0.5) / SIZE
        c = P.mix(joint, P.mix(a, b, n[y][x] * 1.6 - 0.3), min(1.0, max(0.12, height[y][x])))
        if look == 1 and u > 0.52 and 0.72 < v < 0.80 and u < 0.88:
            c = P.mix(c, orange if int((u * 1.0 + v) * 22) % 2 else (40, 44, 50), 0.75)
        if look == 3 and 0.345 < math.hypot(u - 0.5, v - 0.5) < 0.375:
            c = P.mix(c, orange, 0.7 * P.step(0.25, 0.45, n[y][x]))
        return c
    return height, P.picture(SIZE, colour)


def plate(w, look=0):
    h, c = _ground(w, look)
    return P.shade(h, c, 1.0 if w.kind != "Cavern" else 2.0)


def plates(w):
    """The floor's looks, VARIATIONS across and down (LevelPlacements::addFloor
    deals them out)."""
    n = VARIATIONS
    looks = [plate(w, i) for i in range(n * n)]
    return P.tga([[px for i in range(n) for px in looks[j * n + i][y]] for j in range(n) for y in range(SIZE)])


def _inset(w, fill, relief, strength=2.0, inner=0.13, glowing=None):
    """A special tile: the ground's rim round a panel.  fill(x, y) colours the
    panel, relief[y][x] shapes it, glowing(u, v) in 0..1 is lit whatever the
    relief."""
    gh, gc = _ground(w)
    mask = P.field(SIZE, lambda u, v: P.step(inner - 0.03, inner + 0.01, min(u, v, 1 - u, 1 - v)))
    h = [[gh[y][x] * (1 - mask[y][x]) * 0.6 + mask[y][x] * relief[y][x] * 0.6 for x in range(SIZE)] for y in range(SIZE)]
    lip = P.field(SIZE, lambda u, v: abs(min(u, v, 1 - u, 1 - v) - inner) < 0.018)
    pic = P.picture(SIZE, lambda x, y: tuple(c * 0.4 for c in gc[y][x]) if lip[y][x] else P.mix(gc[y][x], fill(x, y), mask[y][x]))
    pic = P.shade(h, pic, strength)
    if glowing:
        for y in range(SIZE):
            for x in range(SIZE):
                k = glowing((x + 0.5) / SIZE, (y + 0.5) / SIZE) * mask[y][x]
                if k > 0:
                    pic[y][x] = P.mix(pic[y][x][:3], fill.lit, k)
    return P.tga(pic)


def _colouring(low, high, by, lit=0xffffff):
    a, b = P.rgb(low), P.rgb(high)

    def fill(x, y):
        return P.mix(a, b, by[y][x])
    fill.lit = P.rgb(lit)
    return fill


def side(w):
    """The walls hanging from the floor's edge, transparent where the ragged
    bottom ends.  v 0 is the edge."""
    n = P.fbm(SIZE, 6, 4, 41)
    drip = P.fbm(SIZE, 7, 3, 42)[0]
    a, b, top = P.rgb(w.earth), P.rgb(w.earth2), P.rgb(w.ground2)
    if w.kind == "Orbit":
        def h(u, v):
            return P.step(0, 0.04, min(u, 1 - u)) + 0.4 * P.step(0.0, 0.03, abs(v - 0.30)) + 0.2 * (v > 0.55 and int(u * 12) % 2)
        height = P.field(SIZE, h)

        def colour(x, y):
            u, v = (x + 0.5) / SIZE, (y + 0.5) / SIZE
            if 0.12 < v < 0.20:
                return P.rgb(w.accent if int((u + v) * 8) % 2 else 0x202428) + (255,)
            if 0.40 < v < 0.48 and 0.2 < u < 0.8:
                return P.rgb(w.glow) + (255,)
            return P.mix(b, a, n[y][x] * 1.2 + 0.3 * height[y][x] - 0.5 * v) + (255 if v < 0.72 else 0,)
        return P.tga(P.shade(height, P.picture(SIZE, colour), 0.5))
    stones = P.cells(SIZE, 5, 43)
    height = [[0.6 * n[y][x] + 0.5 * min(1.0, 2.2 * stones[y][x][1]) for x in range(SIZE)] for y in range(SIZE)]

    def colour(x, y):
        v = (y + 0.5) / SIZE
        end = 0.42 + 0.55 * drip[x] + 0.12 * (n[y][x] - 0.5)
        alpha = 255 * P.step(0.0, 0.05, end - v)
        fringe = 0.08 + 0.26 * drip[(x * 3 + 17) % SIZE]
        if w.kind == "Meadow" and v < fringe:
            return P.mix(P.rgb(w.joint), top, 1.25 - v / fringe) + (alpha,)
        c = P.mix(b, a, height[y][x] * 1.3 - 0.5 * v)
        if w.kind == "Cavern" and stones[y][x][1] < 0.05 and stones[y][x][2] > 0.6:
            c = P.mix(c, P.rgb(w.glow), 0.7)
        return c + (alpha,)
    return P.tga(P.shade(height, P.picture(SIZE, colour), 2.5))


# ─── The special tiles ───────────────────────────────────────────────────────

def tiles(w):
    flat = P.field(SIZE, lambda u, v: 1.0)
    n = P.fbm(SIZE, 5, 4, 51)
    big = P.fbm(SIZE, 3, 3, 52)
    polar = lambda u, v: (math.hypot(u - 0.5, v - 0.5), math.atan2(v - 0.5, u - 0.5))
    out = {}

    def ring(r, wide):
        return lambda u, v: P.step(wide, wide * 0.4, abs(math.hypot(u - 0.5, v - 0.5) - r))

    def star(u, v):
        r, a = polar(u, v)
        return max(ring(0.30, 0.025)(u, v), P.step(0.02, -0.01, r - 0.13 - 0.08 * math.cos(a * 4)))
    out["exit"] = _inset(w, _colouring(0x0c3a18, 0x1c7a34, n, 0xa0ffb0), flat, glowing=star)

    goo = [[0.35 + 0.65 * math.sqrt(max(0.0, 1 - (v[0] / 0.75) ** 2)) if v[0] < 0.75 else 0.35 for v in row] for row in P.cells(SIZE, 5, 53)]
    out["glue"] = _inset(w, _colouring(0x5a2a10, 0xe89028, [[g * 0.8 + 0.3 * (k - 0.5) for g, k in zip(r, s)] for r, s in zip(goo, n)]), goo, 4.0)
    dry = P.cells(SIZE, 5, 54)
    crust = [[P.step(0.0, 0.10, v[1]) for v in row] for row in dry]
    out["glue_spent"] = _inset(w, _colouring(0x3a3028, 0x8a7a68, [[c * (0.5 + 0.5 * k) for c, k in zip(r, s)] for r, s in zip(crust, n)]), crust, 1.5)

    veins = P.cells(SIZE, 3, 55)
    frost = [[0.45 + 0.7 * (b - 0.5) + 0.5 * P.step(0.05, 0.0, v[1]) for b, v in zip(r, s)] for r, s in zip(big, veins)]
    out["ice"] = _inset(w, _colouring(0x68b8e8, 0xf4fcff, frost), big, 1.5, 0.06,
                        glowing=lambda u, v: 0.5 * P.step(0.05, 0.0, abs((u + v) % 0.5 - 0.22)))

    swirl = lambda u, v: 0.5 + 0.5 * math.sin(polar(u, v)[1] * 3 + polar(u, v)[0] * 26)
    out["teleporter"] = _inset(w, _colouring(0x28084a, 0x8a2ad0, P.field(SIZE, swirl), 0xffc0ff), flat, glowing=ring(0.36, 0.03))
    out["switch"] = _inset(w, _colouring(0x3a3e46, 0x70767e, n, 0xff4038),
                           P.field(SIZE, lambda u, v: P.step(0.31, 0.27, polar(u, v)[0]) + 0.6 * P.step(0.18, 0.21, polar(u, v)[0])),
                           1.2, glowing=lambda u, v: P.step(0.20, 0.17, polar(u, v)[0]))
    if w.kind == "Meadow":                          # a daisy, its heart the button
        petals = lambda u, v: polar(u, v)[0] - 0.25 - 0.055 * math.cos(polar(u, v)[1] * 12)

        def fill(x, y):
            petal = petals((x + 0.5) / SIZE, (y + 0.5) / SIZE) < 0
            return P.mix((250, 248, 236), (214, 206, 190), n[y][x]) if petal else P.mix((52, 92, 34), (96, 140, 52), n[y][x])
        fill.lit = P.rgb(0xffc020)
        out["switch"] = _inset(w, fill, P.field(SIZE, lambda u, v: P.step(0.02, -0.03, petals(u, v)) * (0.7 + 0.3 * math.cos(polar(u, v)[1] * 12)) + 0.8 * P.step(0.15, 0.10, polar(u, v)[0])),
                               1.2, glowing=lambda u, v: P.step(0.145, 0.125, polar(u, v)[0]))
    return out


def swirl():
    """The teleporter's spinning overlay, additive: three arms."""
    def px(x, y):
        dx, dy = (x + 0.5) / 128 * 2 - 1, (y + 0.5) / 128 * 2 - 1
        r = math.hypot(dx, dy)
        k = max(0.0, 1 - r) * (0.5 + 0.5 * math.sin(math.atan2(dy, dx) * 3 + r * 9)) ** 3 * 1.5
        return (220 * k, 110 * k, 255 * k, 255 * min(1, k))
    return P.tga(P.picture(128, px))


def chute(w):
    """What a slide is made of, u across it and v down it; it runs on from one
    height to the next."""
    n = P.fbm(SIZE, 4, 4, 71)
    if w.kind == "Meadow":            # half a log, its inside polished by use
        long = P.fbm(SIZE, 22, 3, 72, 2)
        worn = lambda u: math.exp(-((u - 0.5) / 0.16) ** 2)

        def colour(x, y):
            u = (x + 0.5) / SIZE
            c = P.mix((116, 74, 38), (206, 158, 98), long[y][x] * 1.7 - 0.35)
            c = P.mix(c, (236, 200, 142), 0.45 * worn(u))
            return P.mix(c, (88, 62, 42), 1.0 - P.step(0.05, 0.12, min(u, 1 - u) + 0.05 * (n[y][x] - 0.5)))
        return P.tga(P.shade(long, P.picture(SIZE, colour), 1.6))
    if w.kind == "Cavern":            # a stone gutter, water-worn, crystal in the cracks
        veins = P.cells(SIZE, 3, 73)
        height = [[0.7 * n[y][x] + 0.3 * P.step(0.0, 0.05, veins[y][x][1]) for x in range(SIZE)] for y in range(SIZE)]

        def colour(x, y):
            u = (x + 0.5) / SIZE
            smooth = math.exp(-((u - 0.5) / 0.20) ** 2)
            c = P.mix(P.mix((62, 56, 72), (132, 122, 146), n[y][x] * 1.8 - 0.4), (158, 168, 190), 0.45 * smooth)
            return P.mix(c, P.rgb(w.glow), 0.55 * P.step(0.030, 0.010, veins[y][x][1]) * (veins[y][x][2] > 0.55))
        return P.tga(P.shade(height, P.picture(SIZE, colour), 2.0))

    def panel(u, v):                  # brushed steel, arrows painted on it
        return P.step(0.0, 0.03, min(v, 1 - v)) + 0.5 * max(0.0, 1 - math.hypot(min(u, 1 - u) - 0.20, abs(v - 0.5) - 0.40) / 0.022)
    brushed = P.fbm(SIZE, 30, 2, 74, 2)

    def colour(x, y):
        u, v = (x + 0.5) / SIZE, (y + 0.5) / SIZE
        c = P.mix((112, 122, 134), (184, 194, 206), brushed[y][x] * 1.3 - 0.15)
        arrow = v + abs(u - 0.5) * 0.9 - 0.62
        if abs(u - 0.5) < 0.17 and abs(arrow) < 0.075:
            c = P.mix(c, P.rgb(w.accent), 0.85 * P.step(0.20, 0.36, n[y][x]))
        return c
    return P.tga(P.shade(P.field(SIZE, panel), P.picture(SIZE, colour), 0.8))


TAU = 2 * math.pi


def sand():
    """Wind-blown sand, rippled; tiles."""
    n = 128

    def px(x, y):
        a, b = TAU * x / n, TAU * y / n
        warp = 0.9 * math.sin(a + 0.8 * math.sin(b)) + 0.5 * math.sin(2 * b + math.sin(a))
        k = 0.5 + 0.35 * math.sin(9 * b + 2.2 * warp) + 0.15 * math.sin(3 * a + b)
        grain = 0.10 * (_LATTICE[(x * 71 + y * 977) & 4095] - 0.5)
        return P.mix(P.rgb(0xc89c60), P.rgb(0xe8c88c), max(0.0, min(1.0, k + grain)))
    return P.tga(P.picture(n, px))


def reflection(w):
    """A sphere map: sky over ground, a horizon and one bright window."""
    hi, lo = {"Meadow": (0xc8e8ff, 0x406030), "Cavern": (0x5040a0, 0x103040), "Orbit": (0x101830, 0x3070b0)}[w.kind]

    def px(x, y):
        u, v = (x + 0.5) / 64, (y + 0.5) / 64
        c = P.mix(P.rgb(hi), P.rgb(lo), P.step(0.35, 0.65, v))
        k = max(0.0, 1 - math.hypot(u - 0.36, v - 0.28) / 0.16) + 0.4 * max(0.0, 1 - abs(v - 0.5) / 0.05)
        return tuple(q * 0.38 for q in P.mix(c, (255, 255, 255), k))
    return P.tga(P.picture(64, px))


def gem_picture(w):
    """The crystal's facets: each a gradient from deep to pale."""
    k = P.rgb(w.gem)
    return P.picture(64, lambda x, y: P.mix(P.mix(k, (0, 0, 0), 0.35), P.mix(k, (255, 255, 255), 0.55),
                                                  0.5 + 0.5 * math.sin((x / 64 * 8 + y / 64 * 2) * math.pi)))


def gem(w):
    return P.tga(gem_picture(w))


# ─── Skies ───────────────────────────────────────────────────────────────────
#
# A sky is a function of direction (x, y up, z), so the cube's faces meet.

_RND = random.Random(99)
_LATTICE = [_RND.random() for _ in range(4096)]


def _noise3(x, y, z):
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    x, y, z = x - i, y - j, z - k
    x, y, z = x * x * (3 - 2 * x), y * y * (3 - 2 * y), z * z * (3 - 2 * z)
    L = _LATTICE
    a = i * 1619 + j * 31337 + k * 6971
    p, q, r, s = L[a & 4095], L[(a + 1619) & 4095], L[(a + 31337) & 4095], L[(a + 32956) & 4095]
    a += 6971
    t, u, v, w = L[a & 4095], L[(a + 1619) & 4095], L[(a + 31337) & 4095], L[(a + 32956) & 4095]
    p += (q - p) * x
    r += (s - r) * x
    t += (u - t) * x
    v += (w - v) * x
    p += (r - p) * y
    t += (v - t) * y
    return p + (t - p) * z


def _fbm3(x, y, z, octaves):
    s, amp, norm = 0.0, 1.0, 0.0
    for _ in range(octaves):
        s += amp * _noise3(x, y, z)
        norm += amp
        amp *= 0.5
        x, y, z = x * 2.03 + 11.3, y * 2.03 + 5.1, z * 2.03 + 7.7
    return s / norm


def _meadow_sky(x, y, z):
    haze = P.rgb(0xd8ecf4)
    if y >= 0:
        c = P.mix(haze, P.rgb(0x3f8ede), min(1.0, y * 1.5) ** 0.7)
        q = 1 / (y + 0.25)
        cloud = P.step(0.50, 0.72, _fbm3(x * q * 1.6, 3.0, z * q * 1.6, 5))
        c = P.mix(c, (255, 255, 255), 0.9 * cloud * P.step(0.0, 0.15, y))
        sun = x * 0.55 + y * 0.62 + z * 0.56
        return P.mix(c, (255, 250, 220), P.step(0.96, 0.995, sun) + 0.35 * max(0.0, sun) ** 12)
    # Below: fields, woods and a river far down, under a few low clouds.
    q = 1 / (0.12 - y)
    gx, gz = x * q * 2.6, z * q * 2.6
    wx, wz = gx + 0.5 * _noise3(gx, 1.0, gz), gz + 0.5 * _noise3(gx, 9.0, gz)
    lot = _LATTICE[(math.floor(wx * 1.5) * 71 + math.floor(wz * 1.1) * 977) & 4095]
    c = P.ramp([(0.0, 0x4e8a38), (0.35, 0x7aa844), (0.6, 0xb8b45a), (0.8, 0x8fbc58), (1.0, 0x5a9a48)], lot)
    hedge = min(wx * 1.5 % 1, wz * 1.1 % 1)
    if hedge < 0.05:
        c = P.rgb(0x35602a)
    wood = _fbm3(gx * 0.9, 20.0, gz * 0.9, 4)
    c = P.mix(c, P.rgb(0x2c5a2c), P.step(0.55, 0.60, wood))
    river = abs(_fbm3(gx * 0.45, 40.0, gz * 0.45, 2) - 0.5)
    c = P.mix(c, P.rgb(0x5aa8d8), P.step(0.025, 0.015, river))
    low = P.step(0.58, 0.78, _fbm3(gx * 0.8 + 5, 60.0, gz * 0.8, 4))
    c = P.mix(c, (250, 252, 255), 0.75 * low)
    return P.mix(haze, c, P.step(0.0, 0.55, -y))


def _cavern_sky(x, y, z):
    rock = _fbm3(x * 3.2, y * 3.2, z * 3.2, 5)
    c = P.mix(P.rgb(0x0c0a18), P.rgb(0x3c3450), P.step(0.3, 0.75, rock))
    vein = abs(_fbm3(x * 2.4 + 9, y * 2.4, z * 2.4, 3) - 0.5)
    c = P.mix(c, P.rgb(0x7050e0), 0.55 * P.step(0.018, 0.0, vein) * P.step(0.4, 0.6, rock))
    if y >= 0:
        return P.mix(P.rgb(0x1a2440), c, P.step(0.0, 0.5, y))
    q = 1 / (0.10 - y)                       # the lake, lit from within
    gx, gz = x * q * 1.5, z * q * 1.5
    shore = _fbm3(gx, 30.0, gz, 5)
    ripple = 0.5 + 0.5 * math.sin(_fbm3(gx * 2, 50.0, gz * 2, 3) * 40)
    lake = P.mix(P.mix(P.rgb(0x083a50), P.rgb(0x20b8b0), P.step(0.42, 0.18, shore)), P.rgb(0x90fff0), 0.16 * ripple)
    c = P.mix(lake, P.mix(P.rgb(0x100c1c), P.rgb(0x383048), rock), P.step(0.46, 0.50, shore))
    c = P.mix(c, P.rgb(0x60ffe0), 0.6 * P.step(0.025, 0.0, abs(shore - 0.47)))
    return P.mix(P.rgb(0x1a2440), c, P.step(0.0, 0.5, -y))


def _orbit_sky(x, y, z):
    c = P.mix(P.rgb(0x04050e), P.rgb(0x0a0c1c), 0.5 + 0.5 * y)
    band = _fbm3(x * 2.2, y * 2.2 + z, z * 2.2, 5)
    c = P.mix(c, P.rgb(0x6a2a80), 0.75 * P.step(0.48, 0.82, band))
    c = P.mix(c, P.rgb(0x2060a0), 0.6 * P.step(0.50, 0.85, _fbm3(x * 1.8 + 7, y * 1.8, z * 1.8, 4)))
    s = 70
    i, j, k = math.floor(x * s), math.floor(y * s), math.floor(z * s)
    r = _LATTICE[(i * 1619 + j * 31337 + k * 6971) & 4095]
    if r > 0.985:
        d = math.sqrt((x * s - i - 0.5) ** 2 + (y * s - j - 0.5) ** 2 + (z * s - k - 0.5) ** 2)
        c = P.mix(c, P.mix((160, 200, 255), (255, 240, 220), (r - 0.985) * 66), P.step(0.7, 0.1, d))
    # The planet fills most of the view below: a sphere seen from close by.
    px, py, pz = 0.22, -0.95, 0.22
    b = x * px + y * py + z * pz
    far, rad = 1.0, 0.80
    disc = b * b - far + rad * rad
    if b > 0 and disc > 0:
        t = b - math.sqrt(disc)
        nx, ny, nz = (x * t - px) / rad, (y * t - py) / rad, (z * t - pz) / rad
        land = _fbm3(nx * 3 + 2, ny * 3, nz * 3, 6)
        g = P.ramp([(0.0, 0x0c2a66), (0.46, 0x2468b0), (0.50, 0xd8c890), (0.53, 0x5a9040), (0.64, 0x7a7040), (0.74, 0xf0f0f0)], land)
        g = P.mix(g, (255, 255, 255), 0.85 * P.step(0.52, 0.70, _fbm3(nx * 4 + 20, ny * 6, nz * 4, 5)))
        light = max(0.10, min(1.0, 0.35 + nx * 0.7 + ny * 0.65 - nz * 0.25))
        rim = 1 - max(0.0, -(nx * x + ny * y + nz * z))
        return P.mix(tuple(v * light for v in g), P.rgb(0x80c8ff), rim ** 3 * 0.9)
    edge = math.sqrt(max(0.0, far - b * b)) - rad if b > 0 else 1.0
    return P.mix(c, P.rgb(0x60b0ff), 0.8 * max(0.0, 1 - edge / 0.06) ** 2)


def _dust_sky(x, y, z):
    haze = P.rgb(0xf0dcb4)
    if y >= 0:
        c = P.mix(haze, P.rgb(0x5a9cd8), min(1.0, y * 1.6) ** 0.8)
        q = 1 / (y + 0.2)
        c = P.mix(c, (255, 250, 238), 0.5 * P.step(0.54, 0.80, _fbm3(x * q, 3.0, z * q * 2.4, 5)) * P.step(0.05, 0.25, y))
        sun = x * 0.55 + y * 0.62 + z * 0.56
        return P.mix(c, (255, 248, 214), P.step(0.965, 0.995, sun) + 0.4 * max(0.0, sun) ** 14)
    # Below: dunes, their crests lit, and a few dry scrubs.
    q = 1 / (0.12 - y)
    gx, gz = x * q * 2.2, z * q * 2.2
    dune = (gx * 1.3 + 1.6 * _fbm3(gx * 0.6, 7.0, gz * 0.6, 3) + 0.3 * gz) % 1
    c = P.mix(P.rgb(0xb88c50), P.rgb(0xecca8c), P.step(0.0, 0.80, dune) * P.step(1.0, 0.86, dune))
    c = P.mix(c, P.rgb(0xd8b070), 0.4 * _fbm3(gx * 6, 11.0, gz * 6, 2))
    c = P.mix(c, P.rgb(0x7c7c40), 0.8 * P.step(0.66, 0.70, _fbm3(gx * 2.4, 31.0, gz * 2.4, 4)))
    return P.mix(haze, c, P.step(0.0, 0.5, -y))


SKIES = {"Meadow": _meadow_sky, "Cavern": _cavern_sky, "Orbit": _orbit_sky, "Dust": _dust_sky}

# Each face's corners at uv (1,0), (1,1), (0,0), (0,1): src/gfx/sky.cpp.
FACES = {
    "UP": ((-1, 1, -1), (1, 1, -1), (-1, 1, 1), (1, 1, 1)), "DN": ((1, -1, -1), (-1, -1, -1), (1, -1, 1), (-1, -1, 1)),
    "FR": ((-1, 1, -1), (-1, -1, -1), (1, 1, -1), (1, -1, -1)), "BK": ((1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, 1)),
    "LF": ((-1, 1, 1), (-1, -1, 1), (-1, 1, -1), (-1, -1, -1)), "RT": ((1, 1, -1), (1, -1, -1), (1, 1, 1), (1, -1, 1)),
}


def sky_face(w, face, size=256):
    fn = SKIES[w.name]
    c10, c11, c00, c01 = FACES[face]

    def px(x, y):
        # Edge to edge: the outermost pixels lie on the cube's edges.
        u, v = x / (size - 1), y / (size - 1)
        p = [c00[k] * (1 - u) * (1 - v) + c10[k] * u * (1 - v) + c01[k] * (1 - u) * v + c11[k] * u * v for k in range(3)]
        n = math.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2)
        return fn(p[0] / n, p[1] / n, p[2] / n)
    return P.tga(P.picture(size, px))
