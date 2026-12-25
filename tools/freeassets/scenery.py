"""What stands and moves round each level: its .leo file.

Everything here is only looked at (or heard); none of it touches play.

    scene       what stands on the impassable cells, by level (SCENES): a wood's
                trees, a mine's props; and the level's landmarks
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

from . import formats as F
from . import props, rig, surfaces
from .mesh import move


# What can stand on an impassable cell: {name: [(model, texture, moves)]}, all
# in the one place.  Names not here are a model with a texture of its own.
THINGS = {
    "box": [("crate", "crate", False)],
    "crate": [("block0", "atlas", False)], "stump": [("block2", "atlas", False)],
    "oak": [("oak", "oak", True)], "fir": [("fir", "fir", True)], "windmill": [("windmill", "windmill", True)],
    "apple": [("oak", "oak", True), ("apples", "atlas", False)],
    "pillar": [("block0", "atlas", False)], "spikes": [("block1", "atlas", False)], "boulder": [("boulder", "atlas", False)], "barrel": [("block2", "atlas", False)],
    "shards": [("shards", "atlas", False)], "tank": [("block1", "atlas", False)], "console": [("block2", "atlas", False)],
    "dish": [("dish", "atlas", False), ("dish_head", "atlas", True)], "crane": [("crane", "crane", True)],
}

# Each level's scene: what its '#' cells have, dealt out at random, and what
# stands on each group of '@' cells, in reading order: (thing, quarter turns).
# What stands about a level but not on a cell of its own: (thing, u, v, quarter turns).
STANDING = {
    "Dust2": [("doors", 15, 9, 0), ("doors", 27, 17.5, 1), ("signa", 24.6, 7.45, 0), ("signb", 9.4, 8.45, 0),
              ("tower", -4, 12, 1), ("tower", 38, 27, 3), ("tower", 18, -4, 0), ("tower", -3, 28, 0), ("tower", 37, 0, 2),
              ("palm", 1, 17, 0), ("palm", 27, 27, 1), ("palm", 11, 11, 2), ("palm", 33.5, 11, 3), ("palm", 22.5, 1, 1), ("palm", 8.5, 21, 0), ("palm", 10.5, 23, 2)],
}

SCENES = {
    "First": (("bush", "stump"), ()),
    "Climb": (("fir", "bush", "oak"), ()),
    "Ledges": (("menhir", "bush"), (("menhir", 0),)),
    "Whee": (("oak", "bush"), (("fallen", 0), )),
    "BonusSlides": (("bush", "apple"), ()),
    "Pads": (("menhir", "bush"), (("windmill", 0),)),
    "Switch": (("fir", "bush", "stump"), ()),
    "Clocks": (("bush", "stump", "oak"), ()),
    "Forest": (("oak", "fir", "oak", "fir", "fir", "bush"), ()),
    "Orchard": (("apple",), ()),
    "Rubble": (("boulder", "spikes", "barrel", "boulder"), (("cart", 0),)),
    "Floors": (("spire",), ()),
    "Crumble": (("column", "shards"), ()),
    "Spring": (("spikes", "mushrooms", "boulder"), ()),
    "Lifts": (("barrel", "pillar", "cart"), (("cart", 1),)),
    "Collapse": (("spikes", "boulder"), ()),
    "Carriers": (("column", "column", "pillar"), (("idol", 0),)),
    "Hidden": (("boulder", "spikes", "boulder", "barrel"), (("cart", 1),)),
    "Guard": (("column", "pillar"), (("idol", 1),)),
    "BonusRush": (("mushrooms", "shards"), ()),
    "Dust2": (("barrel", "box", "box"), (("car", 0), ("car", 2))),
    "Ferry": (("crate", "asteroid", "tank"), (("buggy", 1),)),
    "Air": (("tank", "crate"), (("rocket", 0),)),
    "Barrage": (("crate", "tank"), ()),
    "Circuit": (("console", "tank"), (("dish", 0),)),
    "Dash": (("tank", "crate", "asteroid"), ()),
    "Thieves": (("tank", "console"), ()),
    "Factory": (("crane", "crate"), ()),
    "Runner": (("asteroid", "crate", "tank"), ()),
    "Everything": (("crate", "tank", "crane"), (("rocket", 0),)),
}
SCENE = {"Meadow": (("oak", "bush", "stump"), ()), "Cavern": (("spikes",), ()), "Dust": (("wall",), ()), "Orbit": (("crate", "tank"), ())}      # any other map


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


def _groups(text):
    """The middle of each group of touching '@' cells, in reading order."""
    left = [(u, v) for v, row in enumerate(text.strip("\n").split("\n")) for u, c in enumerate(row) if c == "@"]
    while left:
        group, todo = [], [left[0]]
        while todo:
            u, v = todo.pop()
            if (u, v) in left:
                left.remove((u, v))
                group.append((u, v))
                todo += [(u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)]
        us, vs = zip(*group)
        yield group[0], ((min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2)


def _runs(cells):
    """{(u, v): like} as straight runs of cells alike: [(cells, like)], the
    longest first."""
    left, out = dict(cells), []
    while left:
        best = []
        for (u, v), like in left.items():
            for du, dv in ((1, 0), (0, 1)):
                run = [(u, v)]
                while left.get((run[-1][0] + du, run[-1][1] + dv)) == like:
                    run.append((run[-1][0] + du, run[-1][1] + dv))
                if len(run) > len(best):
                    best = run
        out.append((best, left[best[0]]))
        for c in best:
            del left[c]
    return out


def _town(leo, name, walls, lo):
    """The walls, {(u, v): (thing, height)}, from the sand up: {path: model}.
    A model to each straight run: the camera takes a model's box for what is in
    its way (Scene::segmentHitsModel), so one model of the whole town would
    always be, and the game takes only 255 objects a level."""
    shapes, out = {k: rig.load(k).mesh({}) for k in ("wall", "window")}, {}
    for run, (thing, h) in _runs(walls):
        courses = max(0, math.ceil(h - lo + 0.3))
        cu, cv = (run[0][0] + run[-1][0]) / 2, (run[0][1] + run[-1][1]) / 2
        along = "u" if run[0][1] == run[-1][1] else "v"
        model = "%s_%s_%s%d_%d" % (name.lower(), thing, along, len(run), courses)
        path = "models/%s/%s.mdl" % (leo.dir, model)
        if path not in out:
            out[path] = F.mdl([[p for u, v in run for k in range(courses + 1)
                                for p in move(shapes[thing], u - cu, v - cv, -k)]])
        leo.model(model, (cu, cv, h), texture=thing)
    return out


def build(w, name, cells, text):
    """{path: data}: the .leo for a compiled map and the text it came from, and
    the models made for it alone (_town)."""
    rnd = random.Random(zlib.crc32(("%s/%s" % (w.name, name)).encode()))
    leo, out = Leo(w), {}
    rows, cols = len(cells), len(cells[0])
    ground = {(u, v): c[0] for v, row in enumerate(cells) for u, c in enumerate(row) if c[1]}
    lo, hi = min(ground.values()), max(ground.values())
    cu, cv = (cols - 1) / 2, (rows - 1) / 2
    things, landmarks = SCENES.get(name.split("/")[-1], SCENE[w.kind])

    def stand(thing, p, yaw):
        for model, texture, moves in THINGS.get(thing, [(thing, thing, False)]):
            leo.model(model, p, yaw, ani=moves, texture=texture)

    walls = {}
    marks = list(_groups(text))
    assert len(marks) == len(landmarks), "%s: %d places for %d landmarks" % (name, len(marks), len(landmarks))
    for ((u, v), at), (thing, turns) in zip(marks, landmarks):
        stand(thing, at + (ground[u, v],), turns * math.pi / 2)
    for thing, u, v, turns in STANDING.get(name.split("/")[-1], ()):
        h = ground[min(ground, key=lambda c: (c[0] - u) ** 2 + (c[1] - v) ** 2)]
        if thing == "palm":             # on a planter, level with the street beside it
            for k in range(1, max(1, math.ceil(h - lo + 0.3)) + 1):
                leo.model("wall", (u, v, h - k), texture="wall")
        stand(thing, (u, v, lo - 0.3 if thing == "tower" else h), turns * math.pi / 2)
    if w.name == "Dust":
        leo.model("sand", (cu, cv, lo - 0.3), texture="sand")
    lamps = 0
    glyphs = text.strip("\n").split("\n")
    for (u, v), h in ground.items():
        if cells[v][u][1] != 0x16:
            continue
        # The game leaves the floor out under an impassable cell.
        streets = sum(cells[b][a][1] not in (0, 0x16) for a, b in ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)))
        if w.name == "Dust" and glyphs[v][u] != "@" and streets < 3:
            # A town's walls are round its streets; what stands in them is not.
            walls[u, v] = ("window" if rnd.random() < 0.18 else "wall", h)
            continue
        leo.model("slab%d" % (rnd.randrange(4) if rnd.random() < 0.5 else 0), (u, v, h), rnd.randrange(4) * math.pi / 2, texture="plates")
        if glyphs[v][u] == "@":
            continue
        thing = rnd.choice(things)
        # What grows stands any way round; what was built, square.
        stand(thing, (u, v, h), rnd.uniform(0, 6.28) if thing not in ("crate", "console", "column", "pillar", "cart", "buggy", "wall", "window") else rnd.randrange(4) * math.pi / 2)
        if lamps < 6 and thing in ("pillar", "crate"):
            lamps += 1
            top = h + 0.80
            if w.kind == "Cavern":
                leo.model("torch", (u, v, top))
                leo.particle("fire", (u, v, top + 0.95))
            if w.kind != "Meadow":
                leo.billboard("lamp", (u, v, top + (1.05 if w.kind == "Cavern" else 0.2)), 0.9 if w.kind == "Cavern" else 0.5)

    # The floor's outer corners, trimmed.
    corners = [(u, v, du, dv) for (u, v) in ground for du in (1, -1) for dv in (1, -1)
               if cells[v][u][1] == 0x01 and not cells[v][u][3]
               and (u + du, v) not in ground and (u, v + dv) not in ground]
    rnd.shuffle(corners)
    for u, v, du, dv in corners[:14]:
        at = (u + 0.38 * du, v + 0.38 * dv, float(ground[u, v]))
        leo.model("trim", at, rnd.uniform(0, 6.28))
        if w.kind == "Orbit":
            leo.billboard("lamp", (at[0], at[1], at[2] + 0.30), 0.22)

    # Islets, well clear of the floor and of each other, below its level so
    # they never hide it.
    placed = []
    for _ in range(400):
        if w.name == "Dust" or len(placed) >= (18 if name.endswith("/Forest") else 9):
            break
        u, v = rnd.uniform(-7, cols + 6), rnd.uniform(-7, rows + 6)
        if any(math.hypot(u - a, v - b) < 3.3 for a, b in ground) or any(math.hypot(u - a, v - b) < 4.5 for a, b in placed):
            continue
        h = lo - rnd.uniform(1.0, 4.5)
        yaw = rnd.uniform(0, 6.28)
        i = len(placed)
        placed.append((u, v))
        if w.kind == "Meadow":
            leo.model("islet", (u, v, h), yaw, texture="islet")
            if i == 0:
                leo.model("windmill", (u, v, h), yaw, ani=True, texture="windmill")
            else:
                tree = rnd.choice(("oak", "oak", "fir") if not name.endswith("/Forest") else ("fir", "fir", "oak"))
                leo.model(tree, (u, v, h + 0.02), yaw, ani=True, texture=tree)
        elif w.kind == "Cavern":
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
            leo.model("asteroid", (u, v, h), yaw, texture="asteroid")

    ru, rv = cols / 2, rows / 2
    if w.name == "Dust":
        leo.particle("motes", (cu, cv, lo + 0.5))
        leo.sound("ambient", (cu, cv, hi + 1.0))
        out.update(_town(leo, name.split("/")[-1], walls, lo))
    elif w.kind == "Meadow":
        for i in range(5):
            leo.model("flyer", (0, 0, 0), ani=True, loop=(rnd.randrange(15000, 26000), _loop(rnd, cu, cv, hi + 1.0, ru, rv, 1.2)))
        leo.particle("motes", (cu, cv, lo - 0.5))
        leo.sound("ambient", (cu, cv, hi + 1.0))
    elif w.kind == "Cavern":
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
    out["Level3DExtraObjects/%s.leo" % name] = leo.data()
    return out
