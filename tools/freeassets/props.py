"""The models that are not creatures: tiles, pickups, hazards, and the
scenery the .leo files place (scenery.py).  Each function returns a mesh, or a
list of them for a model whose frames loop."""
import math
import random

from .materials import (BARK, BELLY, CLOTH, DARK, ENERGY, GLOW, GOLD, LEAF, METAL, PETAL, ROCK, SHELL, WHITE, WOOD)
from .mesh import (ball, block, facet, grid, lathe, limb, mirrored, move, sheet, size, skin, torus, turn)

TAU = 2 * math.pi


def rough(r, seed, squash=0.8, seg=8, rings=5):
    """A boulder: a faceted ball knocked about."""
    rnd = random.Random(seed)
    bump = {}

    def knock(p):
        key = tuple(round(k, 4) for k in p)
        k = bump.setdefault(key, rnd.uniform(0.80, 1.14))
        return (p[0] * k * r, p[1] * k * r, p[2] * k * r * squash)
    return facet([(knock(p), n, uv) for p, n, uv in ball(1.0, seg=seg, rings=rings)])


def spike(r, h, seg=6, lean=0.0):
    return turn(lathe([(r, 0.0), (r * 0.82, h * 0.62), (0.0, h)], seg, True), "y", lean)


# ─── Pickups, floating about 0.35 up ─────────────────────────────────────────

def crystal():
    """The game's goal: a cut gem.  Its own texture and a reflection."""
    return move(lathe([(0.0, -0.24), (0.17, 0.02), (0.13, 0.13), (0.0, 0.16)], 8, True), z=0.36)


def ammo():
    one = skin(move(ball(0.085, seg=8, rings=5), 0.0, 0.0, 0.085), DARK) + \
        skin(move(lathe([(0.030, 0), (0.030, 0.03), (0, 0.03)], 7), z=0.16), METAL) + \
        skin(limb([(0, 0, 0.19), (0.02, 0, 0.22), (0.05, 0, 0.235)], [0.008, 0.008, 0.008], 4), CLOTH)
    m = []
    for i in range(3):
        m += turn(move(one, 0.10, 0, 0.16), "z", 120 * i)
    return m + move(one, 0, 0, 0.29)


def freeze():
    m = []
    for i in range(3):
        arm = limb([(-0.22, 0, 0), (0.22, 0, 0)], [0.018, 0.018], 5)
        for x in (0.13, -0.13):
            for s in (1, -1):
                arm += limb([(x, 0, 0), (x * 1.55, 0, 0.075 * s)], [0.013, 0.010], 4)
        m += turn(arm, "y", 60 * i)
    return move(skin(m + ball(0.05, seg=6, rings=4), GLOW), z=0.36)


def speed():
    """A winged boot's worth of speed: a lightning bolt."""
    pts = [(-0.02, 0.24), (0.12, 0.24), (0.045, 0.06), (0.14, 0.06), (-0.08, -0.24), (-0.01, -0.02), (-0.11, -0.02)]
    return move(skin(_plate(pts, 0.07), GOLD), z=0.36)


def _plate(points, thick):
    """A flat shape cut out of a sheet, star-shaped about its middle."""
    cx, cz = sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
    out = []
    for (ax, az), (bx, bz) in zip(points, points[1:] + points[:1]):
        for y in (-thick / 2, thick / 2):
            n = (0, -1 if y < 0 else 1, 0)
            tri = [((x, y, z), n, (0.5 + x * 1.6, 0.5 - z * 1.6)) for x, z in ((cx, cz), (ax, az), (bx, bz))]
            a, b, c = tri
            cross = (b[0][2] - a[0][2]) * (c[0][0] - a[0][0]) - (b[0][0] - a[0][0]) * (c[0][2] - a[0][2])
            out += tri if cross * n[1] > 0 else [a, c, b]
        ex, ez = bx - ax, bz - az
        ln = math.hypot(ex, ez)
        n = (ez / ln, 0, -ex / ln)
        if n[0] * (ax - cx) + n[2] * (az - cz) < 0:
            n = (-n[0], 0, -n[2])
        out += grid([[((ax, -thick / 2, az), n, (0, 0)), ((ax, thick / 2, az), n, (1, 0))],
                     [((bx, -thick / 2, bz), n, (0, 1)), ((bx, thick / 2, bz), n, (1, 1))]])
    return out


def life():
    """A heart."""
    m = mirrored(move(turn(ball(0.115, 0.075, 0.15, 9, 6), "y", 32), 0.065, 0, 0.03))
    return move(skin(m, PETAL), z=0.36)


def time():
    m = skin(lathe([(0.13, 0.12), (0.14, 0.14), (0.14, 0.165), (0.12, 0.175)], 10), WOOD)
    m += skin(lathe([(0.12, 0.545), (0.14, 0.555), (0.14, 0.58), (0.0, 0.59)], 10), WOOD)
    m += skin(lathe([(0.105, 0.17), (0.105, 0.24), (0.02, 0.36), (0.105, 0.48), (0.105, 0.55)], 10), GLOW)
    for i in range(3):
        m += skin(turn(limb([(0.125, 0, 0.16), (0.125, 0, 0.56)], [0.012, 0.012], 4), "z", 120 * i), GOLD)
    return m


def protection():
    rim = [(0.0, 0.24), (0.17, 0.18), (0.19, 0.0), (0.12, -0.15), (0.0, -0.24), (-0.12, -0.15), (-0.19, 0.0), (-0.17, 0.18)]
    m = skin(_plate(rim, 0.05), GOLD) + skin(_plate([(x * 0.78, z * 0.78) for x, z in rim], 0.08), CLOTH)
    return move(m + skin(ball(0.055, 0.07, 0.055, 8, 5), GOLD), z=0.36)


def wing(span, chord, rise):
    """A paraglider's canopy: an arched, ribbed sheet, seen from both sides."""
    rows = []
    for i in range(11):
        a = (i / 10 - 0.5) * 2.0
        r = span / math.sin(1.0)
        x, z = r * math.sin(a), r * (math.cos(a) - 1) * (rise / (r * (1 - math.cos(1.0))))
        c = chord * (1 - 0.45 * abs(a) ** 3)
        rows.append([((x, c * (v - 0.5), z + 0.07 * math.sin(math.pi * v)), (math.sin(a), 0, math.cos(a)), (i / 10, v))
                     for v in (0, 0.25, 0.5, 0.75, 1.0)])
    top = grid(rows)
    return top + [(p, tuple(-k for k in n), uv) for i in range(0, len(top), 3)
                  for p, n, uv in (top[i], top[i + 2], top[i + 1])]


def paraglide():
    m = skin(size(wing(0.30, 0.22, 0.13), 1), PETAL)
    lines = [limb([(x, y, -0.08), (x * 0.15, 0, -0.32)], [0.006, 0.006], 3) for x in (0.24, -0.24, 0.1, -0.1) for y in (0.06,)]
    return move(m + skin(sum(lines, []) + move(ball(0.045, 0.045, 0.06, 7, 4), 0, 0, -0.32), DARK), z=0.56)


def glider():
    """The open canopy over the player: its hands are about 0.75 up."""
    m = skin(wing(0.80, 0.52, 0.34), PETAL)
    lines = []
    for x in (0.72, 0.40, -0.40, -0.72):
        z = -0.34 * (abs(x) / 0.8) ** 2 + 0.03
        lines += limb([(x, 0.10, z), (0.13 * (1 if x > 0 else -1), -0.05, -0.62)], [0.007, 0.007], 3)
    return move(m + skin(lines, DARK), z=1.38)


def surprise():
    m = skin(move(block(0.30, 0.30, 0.24, 0.02), z=0.18), PETAL) + skin(move(block(0.34, 0.34, 0.07, 0.015), z=0.42), PETAL)
    m += skin(move(block(0.35, 0.06, 0.08), z=0.418), GOLD) + skin(move(block(0.06, 0.35, 0.08), z=0.418), GOLD)
    m += skin(move(block(0.31, 0.06, 0.245), z=0.178), GOLD) + skin(move(block(0.06, 0.31, 0.245), z=0.178), GOLD)
    bow = turn(torus(0.055, 0.016, 8, 5), "x", 90)
    return m + skin(mirrored(move(turn(bow, "y", 24), 0.055, 0, 0.55)), GOLD)


def bomb():
    m = skin(move(ball(0.20, seg=12, rings=8), z=0.21), DARK)
    m += skin(move(torus(0.200, 0.012, 14, 5), z=0.21), CLOTH)
    m += skin(move(lathe([(0.065, 0.0), (0.065, 0.05), (0.0, 0.055)], 9), z=0.39), METAL)
    return m + skin(limb([(0, 0, 0.44), (0.02, 0, 0.50), (0.07, 0, 0.53)], [0.014, 0.012, 0.010], 5), WOOD)


# ─── Tiles with a shape ──────────────────────────────────────────────────────

def stair(w):
    """Five steps up toward +x, from the cell's height to one above."""
    m = []
    n = 5
    for i in range(n):
        x = -0.5 + (i + 0.5) / n
        m += move(skin(block(1 / n + 0.03, 0.80, 0.06, 0.012), WOOD), x, 0, (i + 1) / n - 0.06)
        m += move(skin(block(1 / n, 0.72, (i + 1) / n - 0.05 + 0.18), ROCK), x, 0, -0.18)
    slope = lambda y, z: limb([(-0.5, y, z), (0.5, y, z + 1.0)], [0.035, 0.035], 6)
    side = skin(slope(0.44, 0.10), BARK if w.name == "Meadow" else METAL)
    if w.name == "Orbit":
        side += skin(limb([(-0.5, 0.44, 0.16), (0.5, 0.44, 1.16)], [0.012, 0.012], 4), GLOW)
    else:
        for x in (-0.4, 0.4):
            side += skin(limb([(x, 0.44, x + 0.40), (x, 0.44, x + 0.92)], [0.028, 0.024], 5), BARK)
        side += skin(limb([(-0.4, 0.44, 0.48), (0, 0.44, 0.80), (0.4, 0.44, 1.28)], [0.012, 0.012, 0.012], 4), CLOTH)
    return m + side + [((p[0], -p[1], p[2]), (n[0], -n[1], n[2]), uv)
                       for i in range(0, len(side), 3) for p, n, uv in (side[i], side[i + 2], side[i + 1])]


def chute():
    """A slide's trough: down one height from +x to -x, uvs along it so its
    texture can run."""
    rows = []
    section = [(-0.46, 0.16), (-0.40, 0.17), (-0.33, 0.03), (0.0, 0.0), (0.33, 0.03), (0.40, 0.17), (0.46, 0.16)]
    for i in range(5):
        x = 0.5 - i / 4
        z = x - 0.5 + 0.02
        rows.append([((x, y, z + h), (-0.6, -y * 0.8 if abs(y) < 0.4 else 0, 0.8), (j / 6, i / 4)) for j, (y, h) in enumerate(section)])
    return grid(rows)


def chute_frame():
    m = []
    for y in (-0.44, 0.44):
        m += skin(limb([(0.5, y, 0.13), (-0.5, y, -0.87)], [0.045, 0.045], 6), METAL)
    bottom = [((0.5, -0.42, -0.02), (0, 0, -1), (0, 0)), ((0.5, 0.42, -0.02), (0, 0, -1), (1, 0)),
              ((-0.5, -0.42, -1.02), (0, 0, -1), (0, 1)), ((-0.5, 0.42, -1.02), (0, 0, -1), (1, 1))]
    return m + skin(grid([bottom[:2], bottom[2:]]), WOOD)


def lift(w):
    m = skin(move(block(0.98, 0.98, 0.10, 0.03), z=-0.10), METAL) + skin(move(block(0.70, 0.70, 0.10, 0.03), z=-0.18), DARK)
    if w.name == "Orbit":
        return m + skin(move(lathe([(0.10, 0), (0.22, 0.10), (0.24, 0.16)], 10), z=-0.34), ENERGY)
    for x, y in ((0.42, 0.42), (-0.42, 0.42), (0.42, -0.42), (-0.42, -0.42)):
        m += skin(move(ball(0.055, seg=6, rings=4), x, y, 0.02), GOLD)
    return m + skin(move(ball(0.17, 0.17, 0.13, 8, 5), z=-0.24), ENERGY)


def platform(w):
    """A shuttle's hull riding along y; it flaps, burns or glides over ten frames."""
    frames = []
    for f in range(11):
        t = f / 10
        if w.name == "Meadow":       # a leaf borne by two pairs of beating wings
            m = skin(move(block(0.92, 0.96, 0.08, 0.03), z=-0.08), WOOD) + skin(move(block(0.66, 0.98, 0.06, 0.02), z=-0.13), LEAF)
            flap = 30 * math.sin(TAU * t)
            for y in (-0.22, 0.22):
                quad = sheet([(0.46, y - 0.18, -0.06), (0.95, y - 0.24, 0.0), (0.98, y + 0.16, 0.0), (0.46, y + 0.12, -0.06)])
                m += skin(mirrored(turn(quad, "y", -flap, (0.46, 0, -0.06))), WHITE)
        elif w.name == "Cavern":     # an ore cart's bed over a churning rune
            m = skin(move(block(0.94, 0.94, 0.10, 0.03), z=-0.10), WOOD)
            for y in (-0.36, 0.36):
                m += skin(move(block(0.98, 0.10, 0.13, 0.02), 0, y, -0.12), METAL)
            for i in range(6):
                m += skin(turn(move(facet(ball(0.07, seg=5, rings=3)), 0.30, 0, -0.24 - 0.03 * math.sin(TAU * (t + i / 6))),
                               "z", 60 * i + 60 * t), ENERGY)
        else:                        # a hover sled, its thruster ring turning
            m = skin(move(block(0.94, 0.94, 0.09, 0.04), z=-0.09), METAL) + skin(move(torus(0.28, 0.06, 12, 6), z=-0.16), DARK)
            for i in range(3):
                m += skin(turn(move(ball(0.07, 0.07, 0.05, 6, 4), 0.28, 0, -0.19), "z", 120 * (i + t)), GLOW)
        frames.append(m)
    return frames


def jumppad():
    """A cushion on a coil, squashing and springing over twelve frames."""
    frames = []
    for f in range(13):
        k = 0.5 + 0.5 * math.cos(TAU * f / 12)
        top = 0.07 + 0.10 * k
        m = skin(lathe([(0.44, 0.0), (0.44, 0.03), (0.36, 0.045), (0.0, 0.045)], 14), METAL)
        coil = [(0.24 * math.cos(TAU * i / 7), 0.24 * math.sin(TAU * i / 7), 0.04 + (top - 0.05) * i / 14) for i in range(15)]
        m += skin(limb(coil, [0.018] * 15, 4), DARK)
        frames.append(m + skin(move(lathe([(0.0, -0.01), (0.34, 0.0), (0.38, 0.025), (0.32, 0.05), (0.0, 0.065 + 0.03 * k)], 14), z=top), PETAL)
                      + skin(move(torus(0.36, 0.022, 14, 5), z=top + 0.025), GOLD))
    return frames


def falling(w):
    """A slab of broken pieces, for the explode debris too."""
    m = []
    for i, (x, y, sx, sy) in enumerate(((-0.25, -0.27, 0.46, 0.42), (0.24, -0.22, 0.48, 0.52), (-0.22, 0.21, 0.52, 0.50), (0.26, 0.27, 0.44, 0.42))):
        m += move(skin(block(sx, sy, 0.10 + 0.02 * (i % 2), 0.025), (ROCK, WOOD)[w.name == "Meadow"]), x, y, -0.11)
    return m


def obstacle(w):
    """What a bomb clears: a rock pile, a crystal growth, a cargo stack."""
    if w.name == "Meadow":
        parts = ((0, 0, 0.26, 0.34, 1), (0.25, -0.22, 0.14, 0.20, 2), (-0.27, 0.18, 0.15, 0.21, 3), (-0.18, -0.28, 0.12, 0.17, 4), (0.20, 0.27, 0.13, 0.18, 5))
        return sum((skin(move(rough(r, seed), x, y, z), ROCK) for x, y, z, r, seed in parts), [])
    if w.name == "Cavern":
        m = skin(move(rough(0.36, 7, 0.45), z=0.10), ROCK)
        for i, (x, y, a, h) in enumerate(((0, 0, 4, 0.78), (0.17, 0.06, 26, 0.56), (-0.18, 0.02, -24, 0.60), (0.02, 0.2, 10, 0.5), (0.05, -0.2, -8, 0.52))):
            m += skin(move(spike(0.095 - 0.008 * i, h, 6, a), x, y, 0.08), ENERGY if i % 2 else GLOW)
        return m
    m = skin(move(block(0.44, 0.44, 0.40, 0.03), -0.22, -0.2, 0), METAL) + skin(move(block(0.40, 0.44, 0.36, 0.03), 0.24, 0.2, 0), SHELL)
    m += skin(move(turn(block(0.42, 0.40, 0.34, 0.03), "z", 17), -0.02, 0.0, 0.40), WOOD)
    return m + skin(move(lathe([(0.15, 0), (0.15, 0.38), (0.0, 0.38)], 10), 0.26, -0.24, 0), CLOTH) \
        + skin(move(torus(0.152, 0.014, 10, 4), 0.26, -0.24, 0.12), DARK)


# ─── Blocks: what stands on an impassable cell, three to a world ─────────────

def _crate(material=WOOD, frame=BARK):
    m = skin(move(block(0.78, 0.78, 0.78), z=0.02), material)
    for x in (-0.39, 0.39):
        for y in (-0.39, 0.39):
            m += skin(move(block(0.10, 0.10, 0.82, 0.015), x, y, 0), frame)
    for z in (0.0, 0.73):
        for a in (0, 90):
            m += skin(turn(move(mirrored(move(block(0.10, 0.80, 0.09, 0.012), 0.39)), z=z), "z", a), frame)
    return m


def _bush(seed, flowers=True):
    rnd = random.Random(seed)
    m = []
    for i in range(6):
        a = i * 1.1 + rnd.random()
        r = 0.21 if i else 0.0
        m += skin(move(ball(0.21 + 0.07 * rnd.random(), seg=8, rings=5), r * math.cos(a), r * math.sin(a), 0.24 + 0.22 * (i == 0) + 0.08 * rnd.random()), LEAF)
    for i in range(7 if flowers else 0):
        a, z = rnd.uniform(0, TAU), rnd.uniform(0.25, 0.6)
        r = 0.44 - 0.28 * max(0.0, z - 0.35)
        m += skin(move(ball(0.04, seg=5, rings=3), r * math.cos(a), r * math.sin(a), z), PETAL if i % 2 else WHITE)
    return m


def blocks(w):
    if w.name == "Meadow":
        stump = skin(lathe([(0.44, 0), (0.34, 0.10), (0.31, 0.50), (0.33, 0.56), (0.0, 0.57)], 11), BARK) \
            + skin(move(ball(0.13, 0.13, 0.05, 8, 4), 0.33, 0.05, 0.36), PETAL) + skin(move(ball(0.10, 0.10, 0.04, 8, 4), -0.30, -0.16, 0.24), PETAL)
        return [_crate(), _bush(3), stump]
    if w.name == "Cavern":
        pillar = skin(lathe([(0.40, 0), (0.40, 0.10), (0.27, 0.16), (0.24, 0.62), (0.30, 0.70), (0.17, 0.80), (0.0, 0.76)], 9, True), ROCK)
        stal = skin(move(rough(0.38, 5, 0.4), z=0.08), ROCK)
        for x, y, r, h in ((0, 0, 0.20, 0.95), (0.23, 0.08, 0.13, 0.55), (-0.2, 0.14, 0.12, 0.45), (0.0, -0.24, 0.12, 0.5)):
            stal += skin(move(spike(r, h, 7), x, y, 0), ROCK)
        barrel = lathe([(0.27, 0), (0.34, 0.2), (0.35, 0.36), (0.34, 0.52), (0.27, 0.72), (0.24, 0.70), (0.0, 0.70)], 11)
        return [pillar, stal, skin(barrel, WOOD) + skin(move(torus(0.335, 0.022, 11, 4), z=0.18) + move(torus(0.335, 0.022, 11, 4), z=0.54), METAL)]
    tank = skin(lathe([(0.36, 0), (0.38, 0.05), (0.33, 0.08), (0.33, 0.66), (0.25, 0.78), (0.0, 0.82)], 12), METAL) \
        + skin(move(torus(0.335, 0.03, 14, 5), z=0.36), GLOW)
    console = skin(block(0.74, 0.50, 0.46, 0.04), METAL) + skin(move(turn(block(0.70, 0.34, 0.05, 0.015), "x", 32), 0, -0.02, 0.50), DARK)
    for i in range(5):
        console += skin(move(ball(0.028, seg=5, rings=3), -0.26 + 0.13 * i, -0.12, 0.485), (GLOW, ENERGY, CLOTH)[i % 3])
    return [_crate(METAL, DARK), tank, console]


# ─── Scenery ─────────────────────────────────────────────────────────────────

def islet(r=1.3, seed=1, top=LEAF):
    """A floating rock with something growing on top, its top at z 0."""
    rnd = random.Random(seed)
    m = []
    base = facet(lathe([(0.0, -1.5 * r), (0.30 * r, -1.0 * r), (0.72 * r, -0.42 * r), (0.98 * r, -0.10 * r), (r, 0.0)], 10))
    jig = {}

    def shake(p):
        k = jig.setdefault((round(p[0], 3), round(p[1], 3), round(p[2], 3)), (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.16, 0.1)))
        return tuple(a + b * r * (p[2] < -0.05) for a, b in zip(p, k))
    m += skin(facet([(shake(p), n, uv) for p, n, uv in base]), ROCK, 2)
    return m + skin(lathe([(r, -0.12), (r * 1.04, -0.03), (r * 0.96, 0.05), (r * 0.5, 0.11), (0.0, 0.13)], 12), top, 2)


def tree(seed=1):
    rnd = random.Random(seed)
    m = skin(limb([(0, 0, 0), (0.05, 0.03, 0.8), (-0.03, 0.0, 1.6)], [0.17, 0.11, 0.07], 7), BARK)
    m += skin(limb([(0.03, 0, 0.9), (0.4, 0.1, 1.35)], [0.05, 0.03], 5) + limb([(0.0, 0, 1.1), (-0.35, -0.15, 1.5)], [0.05, 0.03], 5), BARK)
    for x, y, z, r in ((0, 0, 2.0, 0.62), (0.45, 0.12, 1.65, 0.42), (-0.42, -0.16, 1.75, 0.42), (0.05, 0.42, 1.75, 0.40), (0.0, -0.42, 1.6, 0.36)):
        m += skin(move(ball(r, r, r * 0.82, 9, 6), x, y, z + rnd.uniform(-0.08, 0.08)), LEAF, 2)
    for _ in range(8):
        a = rnd.uniform(0, TAU)
        m += skin(move(ball(0.06, seg=5, rings=3), 0.66 * math.cos(a), 0.66 * math.sin(a), rnd.uniform(1.35, 2.0)), PETAL)
    return m


def windmill():
    m = skin(lathe([(0.55, 0), (0.42, 1.1), (0.34, 1.9), (0.0, 1.92)], 8, True), BELLY, 2)
    m += skin(move(lathe([(0.46, 0), (0.40, 0.08), (0.0, 0.62)], 8, True), z=1.88), CLOTH)
    m += skin(move(block(0.26, 0.06, 0.46, 0.02), 0, -0.52, 0), WOOD) + skin(move(ball(0.09, 0.03, 0.09, 6, 4), 0, -0.41, 1.15), DARK)
    return m + skin(limb([(0, -0.2, 1.72), (0, -0.62, 1.72)], [0.05, 0.05], 6), WOOD)


def sails():
    """The windmill's sails: a quarter turn over sixteen frames, which loops."""
    one = skin(limb([(0, 0, 0), (0, 0, 1.25)], [0.030, 0.020], 5), WOOD) + skin(sheet([(0.03, 0, 0.25), (0.33, 0.05, 0.25), (0.33, 0.05, 1.2), (0.03, 0, 1.2)]), BELLY)
    four = sum((turn(one, "y", 90 * i) for i in range(4)), []) + skin(ball(0.09, seg=7, rings=4), GOLD)
    return [turn(four, "y", 90 * f / 16) for f in range(16)]


def butterfly():
    frames = []
    for f in range(12):
        a = 62 * math.sin(TAU * f / 12)
        w = turn(sheet([(0.01, -0.12, 0), (0.24, -0.20, 0), (0.22, 0.05, 0), (0.01, 0.03, 0)]) +
                 sheet([(0.01, 0.0, 0), (0.17, 0.05, 0), (0.13, 0.19, 0), (0.01, 0.10, 0)]), "y", -a)
        frames.append(skin(mirrored(w), PETAL) + skin(limb([(0, -0.13, 0), (0, 0.12, 0)], [0.018, 0.012], 5), DARK))
    return frames


def flower():
    m = skin(limb([(0, 0, 0), (0.03, 0, 0.20), (0, 0, 0.42)], [0.018, 0.015, 0.012], 4), LEAF)
    for i in range(6):
        m += skin(turn(move(ball(0.075, 0.04, 0.02, 5, 3), 0.085, 0, 0.43), "z", 60 * i), PETAL)
    return m + skin(move(ball(0.045, seg=6, rings=4), z=0.44), GOLD)


def stalactites(seed=1):
    """An islet of the cavern: a slab with points above and below."""
    rnd = random.Random(seed)
    m = skin(rough(1.0, seed, 0.30, 9, 5), ROCK, 2)
    for i in range(7):
        a, r = rnd.uniform(0, TAU), rnd.uniform(0.1, 0.65)
        h = rnd.uniform(0.7, 2.0) * (1 - 0.6 * r)
        m += skin(move(size(spike(0.20, h, 6), 1, 1, -1), r * math.cos(a), r * math.sin(a), -0.1), ROCK)
    return _wind(m)


def _wind(mesh):
    """mesh with every triangle wound about its normals again, after a mirror."""
    out = []
    for i in range(0, len(mesh), 3):
        a, b, c = mesh[i:i + 3]
        u = [b[0][k] - a[0][k] for k in range(3)]
        v = [c[0][k] - a[0][k] for k in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        out += (a, b, c) if sum(p * q for p, q in zip(n, a[1])) >= 0 else (a, c, b)
    return out


def shards(seed=2):
    rnd = random.Random(seed)
    m = []
    for i in range(6):
        a = i * 1.05
        r = 0.0 if i == 0 else 0.28
        m += skin(move(turn(spike(0.17 - 0.012 * i, rnd.uniform(0.7, 1.7) if i else 2.0, 6, 0 if i == 0 else 24), "z", math.degrees(a)),
                       r * math.cos(a), r * math.sin(a), 0), (GLOW, ENERGY)[i % 2])
    return m


def torch():
    m = skin(lathe([(0.13, 0), (0.05, 0.05), (0.04, 0.75), (0.13, 0.86), (0.15, 0.95), (0.10, 0.93), (0.0, 0.90)], 8), METAL)
    return m + skin(move(facet(ball(0.09, seg=6, rings=3)), z=0.93), ENERGY)


def bat():
    frames = []
    for f in range(12):
        a = 44 * math.sin(TAU * f / 12)
        inner = sheet([(0.04, -0.10, 0), (0.28, -0.15, 0.03), (0.26, 0.12, 0.03), (0.04, 0.10, 0)])
        outer = turn(sheet([(0.28, -0.15, 0.03), (0.55, 0.0, 0.0), (0.42, 0.12, 0.0), (0.26, 0.12, 0.03)]), "y", -a * 0.6, (0.28, 0, 0.03))
        m = skin(mirrored(turn(inner + outer, "y", -a)), SHELL) + skin(ball(0.06, 0.12, 0.06, 6, 4), DARK)
        m += skin(mirrored(turn(spike(0.022, 0.08, 4), "x", 10)), DARK) + skin(mirrored(move(ball(0.014, seg=4, rings=3), 0.025, -0.115, 0.02)), ENERGY)
        frames.append(m)
    return frames


def dish():
    m = skin(lathe([(0.45, 0), (0.40, 0.10), (0.12, 0.16), (0.09, 0.9), (0.0, 0.9)], 10), METAL)
    return m


def dish_head():
    """The antenna's bowl, a whole turn over twenty-four frames."""
    inner = [(0.05, 0.02), (0.35, 0.10), (0.60, 0.26), (0.72, 0.42)]
    bowl = lathe(inner, 14)
    back = [(p, tuple(-k for k in n), uv) for p, n, uv in lathe([(r, z - 0.03) for r, z in inner], 14)]
    m = skin(_wind(bowl) + _wind(back), WHITE) + skin(limb([(0, 0, 0.05), (0, 0, 0.62)], [0.02, 0.02], 5), DARK)
    m += skin(move(ball(0.05, seg=6, rings=4), z=0.64), CLOTH)
    m = move(turn(m, "x", 58), z=1.0)
    return [turn(m, "z", 360 * f / 24) for f in range(24)]


def satellite():
    m = skin(move(block(0.40, 0.70, 0.40, 0.05), z=-0.2), METAL) + skin(move(turn(lathe([(0.02, 0), (0.24, 0.12)], 10), "x", 90), 0, -0.34, 0), WHITE)
    panel = skin(sheet([(0.32, -0.26, 0), (1.35, -0.26, 0), (1.35, 0.26, 0), (0.32, 0.26, 0)]), LEAF, 2)
    return m + mirrored(panel + skin(limb([(0.18, 0, 0), (1.35, 0, 0)], [0.02, 0.02], 4), METAL)) \
        + skin(move(ball(0.05, seg=6, rings=4), 0, 0.2, 0.22), ENERGY)


def asteroid(seed=3):
    return skin(rough(0.8, seed, 0.75, 9, 6), ROCK, 2)


def module():
    """A stretch of station hull adrift, with lit ports."""
    m = skin(turn(lathe([(0.35, -1.3), (0.62, -1.1), (0.62, 1.1), (0.35, 1.3)], 12), "y", 90), METAL, 2)
    for x in (-0.7, 0.0, 0.7):
        m += skin(turn(move(torus(0.63, 0.05, 14, 5), z=x), "y", 90), DARK)
    for x in (-0.35, 0.35):
        for a in (0, 60, 120, 180, 240, 300):
            m += skin(turn(move(ball(0.10, 0.10, 0.03, 7, 4), x, 0, 0.62), "x", a), GLOW)
    return m
