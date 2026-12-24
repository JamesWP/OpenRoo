"""What stands and moves round each level: its .leo file.

Everything here is only looked at (or heard); none of it touches play.

    blocks      something on each impassable cell, a torch or lamp on some
    islets      floating rocks out in the void, with trees, a windmill, crystals
                or station parts on them
    creatures   butterflies, bats or satellites along looping splines
    trims       flowers, shards or lamps at the floor's outer corners
    emitters    pollen, mist or sparks drifting; ambient sound

Coordinates are (u, v, height), as the map's cells are; angles are radians,
the third of the three the turn about the vertical.  The choices come from a
random generator seeded by the level's name, so a level always looks the same.
"""
import math
import random
import zlib


class Leo:
    """The lines of a .leo file (src/level/extraobjects.cpp reads it)."""

    def __init__(self, world):
        self.dir = world.name.lower()
        self.lines = []

    def _at(self, p, yaw=0.0):
        return "%.2f,%.2f,%.2f\t0,0,%.3f" % (p[0], p[1], p[2], yaw)

    def _spline(self, loop):
        if not loop:
            return ""
        ms, points = loop
        return "\tSPLINE_DYNAMIC\t%d\t%s" % (ms, "\t".join("%.2f,%.2f,%.2f" % p for p in points))

    def model(self, name, p, yaw=0.0, ani=False, glow=False, loop=None, texture="atlas"):
        """glow: added to what is behind it, unlit, rather than lit."""
        d = self.dir
        self.lines.append("Model\tmodels\\%s\\%s.mdl\t%s\t%s%s\t%s\ttextures\\%s\\%s.tga\tWRAP%s;" % (
            d, name, self._at(p, yaw), "ANI\tmodels\\%s\\%s.ani\t" % (d, name) if ani else "",
            "ONE\tONE" if glow else "NONE\tNONE", "LIT" if glow else "UNLIT", d, texture, self._spline(loop)))

    def particle(self, name, p, loop=None):
        d = self.dir
        self.lines.append("Particle\tmodels\\%s\\%s.par\t%s\tONE\tONE\ttextures\\%s\\spark.tga%s;" % (
            d, name, self._at(p), d, self._spline(loop)))

    def billboard(self, texture, p, size, loop=None):
        self.lines.append("Billboard\t%.2f,%.2f,%.2f\t%g\tONE\tONE\ttextures\\%s\\%s.tga%s;" % (
            p + (size, self.dir, texture, self._spline(loop))))

    def sound(self, name, p):
        self.lines.append("Sound\twaves\\%s\\%s.wav\t%.2f,%.2f,%.2f;" % ((self.dir, name) + p))

    def data(self):
        return ("\r\n".join(self.lines) + "\r\n").encode("ascii")


def _loop(rnd, cu, cv, h, ru, rv, wobble):
    """A closed path round (cu, cv).  It is one Bezier, which stays well
    inside its points, so they are set out wider than the path wanted."""
    turn, start = rnd.choice((1, -1)), rnd.uniform(0, 2 * math.pi)
    pts = []
    for i in range(9):
        a = start + turn * 2 * math.pi * i / 9
        k = rnd.uniform(1.3, 1.9)
        pts.append((cu + ru * k * math.cos(a), cv + rv * k * math.sin(a), h + rnd.uniform(-wobble, wobble)))
    return pts + [pts[0]]


def build(w, name, cells, blocks):
    """The .leo for a compiled map.  blocks is how many block models the world
    has (props.blocks)."""
    rnd = random.Random(zlib.crc32(("%s/%s" % (w.name, name)).encode()))
    leo = Leo(w)
    rows, cols = len(cells), len(cells[0])
    ground = {(u, v): c[0] for v, row in enumerate(cells) for u, c in enumerate(row) if c[1]}
    lo, hi = min(ground.values()), max(ground.values())
    cu, cv = (cols - 1) / 2, (rows - 1) / 2

    lamps = 0
    for (u, v), h in ground.items():
        if cells[v][u][1] != 0x16:
            continue
        kind = rnd.randrange(blocks)
        # The game leaves the floor out under an impassable cell.
        leo.model("slab", (u, v, h), texture="plate")
        leo.model("block%d" % kind, (u, v, h), rnd.randrange(4) * math.pi / 2, texture="bush" if w.name == "Meadow" and kind == 1 else "atlas")
        if lamps < 6 and w.name != "Meadow" and kind == 0:
            lamps += 1
            top = h + 0.80
            if w.name == "Cavern":
                leo.model("torch", (u, v, top))
                leo.particle("fire", (u, v, top + 0.95))
            leo.billboard("lamp", (u, v, top + (1.05 if w.name == "Cavern" else 0.2)), 0.9 if w.name == "Cavern" else 0.5)

    # The floor's outer corners, trimmed.
    corners = [(u, v, du, dv) for (u, v) in ground for du in (1, -1) for dv in (1, -1)
               if cells[v][u][1] == 0x01 and not cells[v][u][3]
               and (u + du, v) not in ground and (u, v + dv) not in ground]
    rnd.shuffle(corners)
    for u, v, du, dv in corners[:14]:
        at = (u + 0.38 * du, v + 0.38 * dv, float(ground[u, v]))
        leo.model("trim", at, rnd.uniform(0, 6.28))
        if w.name == "Orbit":
            leo.billboard("lamp", (at[0], at[1], at[2] + 0.30), 0.22)

    # Islets, well clear of the floor and of each other, below its level so
    # they never hide it.
    placed = []
    for _ in range(400):
        if len(placed) >= 9:
            break
        u, v = rnd.uniform(-7, cols + 6), rnd.uniform(-7, rows + 6)
        if any(math.hypot(u - a, v - b) < 3.3 for a, b in ground) or any(math.hypot(u - a, v - b) < 4.5 for a, b in placed):
            continue
        h = lo - rnd.uniform(1.0, 4.5)
        yaw = rnd.uniform(0, 6.28)
        i = len(placed)
        placed.append((u, v))
        if w.name == "Meadow":
            leo.model("islet", (u, v, h), yaw, texture="islet")
            if i == 0:
                leo.model("windmill", (u, v, h), yaw, ani=True, texture="windmill")
            else:
                tree = rnd.choice(("oak", "oak", "fir"))
                leo.model(tree, (u, v, h + 0.02), yaw, ani=True, texture=tree)
        elif w.name == "Cavern":
            if i % 3 == 2:
                leo.model("crag", (u, v, h), yaw, texture="crag")
                leo.model("mushrooms", (u, v, h), yaw, texture="mushrooms")
            else:
                leo.model("islet", (u, v, h), yaw)
            if i % 3 == 0:
                leo.model("shards", (u, v, h + 0.15), yaw)
                leo.billboard("lamp", (u, v, h + 1.0), 1.6)
            elif i == 1:
                leo.particle("fall", (u, v, h + 0.3))
        elif i < 2:
            leo.model("dish", (u, v, h))
            leo.model("dish_head", (u, v, h), 0.0, ani=True)
            leo.model("module", (u, v, h - 0.55), yaw)
        elif i % 3 == 2:
            leo.model("module", (u, v, h), yaw)
        else:
            leo.model("islet", (u, v, h), yaw, texture="asteroid")

    ru, rv = cols / 2, rows / 2
    if w.name == "Meadow":
        for i in range(5):
            leo.model("flyer", (0, 0, 0), ani=True, loop=(rnd.randrange(15000, 26000), _loop(rnd, cu, cv, hi + 1.0, ru, rv, 1.2)))
        leo.particle("motes", (cu, cv, lo - 0.5))
        leo.sound("ambient", (cu, cv, hi + 1.0))
    elif w.name == "Cavern":
        for i in range(4):
            leo.model("flyer", (0, 0, 0), ani=True, loop=(rnd.randrange(9000, 16000), _loop(rnd, cu, cv, hi + 2.0, ru, rv, 1.5)))
        leo.particle("motes", (cu, cv, lo - 1.5))
        leo.sound("ambient", (cu, cv, lo - 1.0))
    else:
        leo.model("flyer", (0, 0, 0), loop=(60000, _loop(rnd, cu, cv, hi + 4.0, ru + 4, rv + 4, 1.0)))
        loop = (14000, _loop(rnd, cu, cv, lo - 3.0, ru + 3, rv + 3, 2.0))
        leo.particle("comet", (0, 0, 0), loop=loop)
        leo.billboard("lamp", (0, 0, 0), 0.8, loop=loop)
        leo.sound("ambient", (cu, cv, lo - 1.0))
    return leo.data()
