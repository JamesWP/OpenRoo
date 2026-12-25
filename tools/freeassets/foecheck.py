"""Whether each foe on a map can do what its type does.

A foe looks for its way with a short search (src/entities/foepath.cpp): best
first by the square of the distance, so it runs at what it is after and gives
up after a set number of cells, standing still.  A wood of dead ends, a wall
the wrong way round or a target it cannot stand on stops it for good.  This is
that search, from every place the player might be.

    chaser   50 cells: open ground, stairs both ways between storeys
    thief    crystals within 5, 150 cells; else the player, 100
    runner   the farthest cell from the player, 150 cells.  It picks solid
             blocks and cells it cannot get to as readily as floor, and then
             stands still: a map's far ends must be floor it can walk to
    guard    the exit, 400 cells
    switches (the switch runner) a thrown switch within 7; else the player, 100
    follower the last catcher on the map, which must not be itself.  The game
             lists them column by column, so that is the one furthest right
None of them ever crosses unspent glue, and none can climb without stairs.
"""
import bisect
import random

EMPTY, LIFT, PAD, GLUE, SLIDE, WALL, BLOCK, FALLING = 0, 9, 14, 2, 16, 0x16, 0x17, 13
STAIRS = (5, 6, 7, 8)
STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))
GUARD, SWITCHES, THIEF, RETURNER, FOLLOWER, RUNNER = 1, 2, 3, 4, 5, 7


def _code(a, b):
    """Sim_GetCellStepDirectionCode."""
    return 1 if a[1] < b[1] else 4 if a[0] < b[0] else 3 if a[1] > b[1] else 2


def _turned(d):
    return (d + 1) % 4 + 1


class Map:
    def __init__(self, cells):
        self.cells, self.rows, self.cols = cells, len(cells), len(cells[0])

    def at(self, c):
        u, v = c
        return self.cells[v][u] if 0 < u < self.cols - 1 and 0 < v < self.rows - 1 else (0, 0, 0, 0)

    def passable(self, c):
        return self.at(c)[1] not in (EMPTY, WALL, BLOCK)

    def legal(self, a, b):
        """Sim_CheckCellStepIsLegal: the search runs back from the target, so
        a is nearer to it and b is where the foe would step from."""
        (ah, ak, ap, _), (bh, bk, bp, _) = self.at(a), self.at(b)
        ok, code = False, _code(a, b)
        along = bk in STAIRS and (bk - 4 == code or _turned(bk - 4) == code)
        if along or (ak != SLIDE and ah == bh) or (bk == LIFT and ah in (bh, bp)) or (ak == LIFT and bh in (ah, ap)):
            ok = True
        if bk in STAIRS:
            if along and not (ak in STAIRS and code != ak) and bh == ah - 1:
                ok = True
        elif ak != SLIDE and 0 < bh - ah < 3:
            ok = True
        if ak == SLIDE and ah == bh:
            ok = {1: a[1] < b[1], 4: a[0] < b[0], 3: a[1] > b[1], 2: a[0] > b[0]}[ap]
        if bk == SLIDE:
            ok = True
        if ak == PAD:
            ok = self.at((2 * a[0] - b[0], 2 * a[1] - b[1]))[0] == ap
        if bk == PAD:
            ok = True
        return ok and ak != GLUE

    def step(self, foe, target, most):
        """The cell a foe goes to next, or None where it stands still."""
        if foe == target or not self.passable(target) or not self.passable(foe):
            return None
        far = lambda c: (c[0] - foe[0]) ** 2 + (c[1] - foe[1]) ** 2
        best, came, queue = {target: 0}, {}, [(far(target), 0, target)]
        for n in range(most):
            if not queue:
                return None
            _, _, c = queue.pop(0)
            if c == foe:
                return came[c] if n < most else None
            for du, dv in STEPS:
                b = (c[0] + du, c[1] + dv)
                if self.passable(b) and self.legal(c, b) and best[c] + 1 < best.get(b, 1 << 30):
                    best[b], came[b] = best[c] + 1, c
                    bisect.insort(queue, (far(b) + best[b], -n, b))
        return None

    def goes(self, foe, target, most, steps=40):
        """Where it ends up going for target, and whether it got there."""
        for _ in range(steps):
            if abs(foe[0] - target[0]) + abs(foe[1] - target[1]) <= 1:
                return foe, True
            to = self.step(foe, target, most)
            if to is None:
                return foe, False
            foe = to
        return foe, True

    def chase(self, foe, targets, most):
        """The share of targets it gets to, one after another, each from where
        the last left it: a foe that hops down where no stairs lead back up
        misses all the rest."""
        got = 0
        for t in targets:
            foe, there = self.goes(foe, t, most)
            got += there
        return got / len(targets)


def report(cells, places, exit_):
    """[(where, what it is, the share of the player's places from which it has
    something to do and can)] for every foe.  places: the player's cells."""
    m = Map(cells)
    foes = sorted(((u, v), c[2], c[3]) for v, row in enumerate(cells) for u, c in enumerate(row) if c[3] in (2, 3, 0x64))
    catchers = [f for f in foes if f[2] == 2]
    solid = [(u, v) for v, row in enumerate(cells) for u, c in enumerate(row) if c[1] and 0 < u < m.cols - 1 and 0 < v < m.rows - 1]
    # The player, anywhere: in an order that has it cross the map again and again.
    places = random.Random(1).sample(sorted(places), min(len(places), 30))
    out = []
    for at, kind, contents in foes:
        if contents == 2 and kind == GUARD:
            out.append((at, "guard", m.chase(at, [exit_], 400)))
        elif contents == 2 and kind == FOLLOWER:
            out.append((at, "follower", m.chase(at, [catchers[-1][0]], 150) if catchers[-1][0] != at else 0.0))
        elif contents == 2 and kind == RUNNER:
            far = [max(solid, key=lambda c: ((c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2, -c[1], -c[0])) for p in places]
            out.append((at, "runner", m.chase(at, far, 150)))
        else:
            most = 100 if contents == 2 and kind in (THIEF, SWITCHES) else 50
            name = {SWITCHES: "switches", THIEF: "thief", RETURNER: "returner"}.get(kind, "chaser")
            out.append((at, name if contents == 2 else "thrower" if contents == 3 else "spawner", m.chase(at, places, most)))
    return out
