"""Solves the maps, to show each can be finished and how hard it is to see how.

The rules are the game's for a level without foes or a clock, as the bot's
model has them (src/botmodel/nav.cpp, bombmodel.h): what a step leads to, what
a bomb opens, what a switch moves, which slabs are gone for good.  Bot policy
"moves:" (src/bot/replaymoves.h) plays a solution in the game itself, which is
the proof; tools/check_puzzles.py runs both.

A state is where the roo can wander freely (a strongly connected part of the
map, its crystals and pickups all taken) with what has been changed for good.
From there the moves that matter are those that cannot be walked back: a drop,
a slide, a switch, a bomb, a slab that falls.  solve() searches those.
"""
import collections
import heapq

EMPTY, FLOOR, GLUE, START, EXIT, LIFT, PLAT_U, PLAT_V, FALLING, PAD, TELE, SLIDE, SWITCH, BRIDGE_U, BRIDGE_V, ICE, WALL, BLOCK = \
    0, 1, 2, 3, 4, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23
CRYSTAL, GLIDER, BOMBS = 1, 5, 9
DIRS = {1: (0, -1), 2: (1, 0), 3: (0, 1), 4: (-1, 0)}
GLIDE_SPARE = 2                   # cells a glide must have in hand, for a turn on the way
FUSE_MOVES = 7                    # steps and turns in a fuse, with a little to spare

Config = collections.namedtuple("Config", "spent gone decks")    # blocks blown, slabs fallen, bridges out
Move = collections.namedtuple("Move", "kind dir to cells")       # kind: step, ride, bomb, wait


def opposite(d):
    return (d + 1) % 4 + 1


class Level:
    def __init__(self, cells, gems, guarded=False):
        """guarded: a foe stands on the exit, which takes a bomb to clear, just
        as a block does."""
        self.cells, self.need = cells, gems
        self.rows, self.cols = len(cells), len(cells[0])
        self.start = self.exit = None
        teles, self.decks, self.switch, self.tracks = collections.defaultdict(list), {}, {}, {}
        for v, row in enumerate(cells):
            for u, (h, kind, param, _) in enumerate(row):
                if kind == START:
                    self.start, self.facing = (u, v), param
                elif kind == EXIT:
                    self.exit = (u, v)
                elif kind == TELE:
                    teles[param].append((u, v))
                elif kind == SWITCH:
                    self.switch[u, v] = param
        self.tele = {}
        for a, b in teles.values():
            self.tele[a], self.tele[b] = b, a
        for v, row in enumerate(cells):
            for u, (h, kind, param, _) in enumerate(row):
                if kind in (BRIDGE_U, BRIDGE_V):
                    self.decks[param] = self._deck(u, v, h, kind == BRIDGE_U)
                elif kind in (PLAT_U, PLAT_V):
                    du, dv = (1, 0) if kind == PLAT_U else (0, 1)
                    run, a, b = [(u, v)], u + du, v + dv
                    while self.at(a, b)[1] == EMPTY and self.at(a, b)[0] == 0 and 0 < a < self.cols - 1 and 0 < b < self.rows - 1:
                        run.append((a, b))
                        a, b = a + du, b + dv
                    assert not any(c in self.tracks for c in run), "two shuttles cross"
                    for c in run:
                        self.tracks[c] = (tuple(run), h)
        self.items = {(u, v): c[3] for v, row in enumerate(cells) for u, c in enumerate(row) if c[3] in (CRYSTAL, GLIDER, BOMBS)}
        self._graphs = {}
        if guarded:
            u, v = self.exit
            self.cells = [list(row) for row in cells]
            self.cells[v][u] = (cells[v][u][0], BLOCK, 0, 0)

    def at(self, u, v):
        return self.cells[v][u] if 0 <= v < self.rows and 0 <= u < self.cols else (0, EMPTY, 0, 0)

    def _deck(self, u, v, h, along_u):
        """The holes a bridge crosses: from its anchor, whichever way they are."""
        for s in (1, -1):
            du, dv = (s, 0) if along_u else (0, s)
            run, a, b = [], u + du, v + dv
            while 0 < a < self.cols - 1 and 0 < b < self.rows - 1 and self.at(a, b)[1] == EMPTY:
                run.append((a, b))
                a, b = a + du, b + dv
            if run and self.at(a, b)[1] != EMPTY:
                return {c: h for c in run}
        raise AssertionError("the bridge at (%d,%d) spans nothing" % (u, v))

    def cell(self, c, cfg):
        """(height, kind, param) as things stand."""
        h, kind, param, _ = self.at(*c)
        if c in cfg.gone:
            return 0, EMPTY, 0
        if kind == BLOCK and c in cfg.spent:
            return h, FLOOR, 0
        if kind == EMPTY:
            for n in cfg.decks:
                if c in self.decks[n]:
                    return self.decks[n][c], FLOOR, 0
        if kind in (BRIDGE_U, BRIDGE_V, START, EXIT):
            kind = FLOOR if kind != EXIT else EXIT
        return h, kind, param

    # ─── One step ────────────────────────────────────────────────────────────

    def step(self, c, d, cfg, heights=None):
        """Where a step from c towards d comes to rest: (cell, cells passed),
        None if refused, or "dead"."""
        h, kind, param = self.cell(c, cfg) if c not in cfg.gone else (self.at(*c)[0], FLOOR, 0)
        if c in self.tracks:
            h, kind = self.tracks[c][1], FLOOR
        results = [self._run(c, d, x, kind, param, cfg) for x in ((h, param) if kind == LIFT else (h,))]
        good = [r for r in results if r and r != "dead"]
        return good[0] if good else results[0]

    def _run(self, c, d, h, kind, param, cfg):
        passed, first = [], True
        while True:
            n = (c[0] + DIRS[d][0], c[1] + DIRS[d][1])
            bh, bk, bp = self.cell(n, cfg)
            if n in self.tracks and first:
                run, th = self.tracks[n]
                if n not in (run[0], run[-1]) or th != h or c in run:
                    bk = EMPTY
                else:
                    bh, bk = th, FLOOR
            if bk == LIFT:
                if not first or h not in (bh, bp):
                    return (c, passed) if not first else None
                return n, passed + [n]
            if kind == SLIDE and bk != EMPTY and bh > h:
                return "dead"             # the foot is under the floor
            refused = bk in (WALL, BLOCK) or (bk != EMPTY and bh == h + 1 and not self._climbs(kind, param, bk, d))
            if first and kind in (5, 6, 7, 8) and (kind - 4) not in (d, opposite(d)):
                return None               # off a stair's side: allowed, but nothing shows it, so never planned
            if refused:
                if first:
                    return None
                return c, passed          # a forced move stops against it
            if bk == EMPTY:
                return "dead"
            if bk in (5, 6, 7, 8):
                if (bk - 4) not in (d, opposite(d)):
                    return "dead" if bh > h - 1 or first is False else None      # onto a stair's side: the same
                if bh > h:
                    return "dead"
                drop = h - 1 - bh if bh < h else 0
            elif bh > h + 1:
                return "dead"
            else:
                drop = h - bh
            if drop >= 3 and bk != PAD:
                return "dead"
            passed.append(n)
            c, h, kind, param, first = n, bh, bk, bp, False
            if bk == SLIDE:
                d, h = bp, bh - 1         # and off its foot, a height down
            elif bk == TELE:
                c = self.tele[n]
                h = self.cell(c, cfg)[0]
                passed.append(c)
            elif bk == PAD:
                h = bp
            elif bk != ICE:
                return c, passed
            if len(passed) > 200:
                return "dead"

    def _climbs(self, kind, param, bk, d):
        """Off a stair's top, along its run, up a height."""
        return kind in (5, 6, 7, 8) and (kind - 4) in (d, opposite(d))

    # ─── What can be walked back ─────────────────────────────────────────────

    def graph(self, cfg):
        """{cell: [(dir, to, passed)]} of steps that change nothing, and the
        changing ones apart."""
        if cfg in self._graphs:
            return self._graphs[cfg]
        free, change = {}, {}
        for v in range(self.rows):
            for u in range(self.cols):
                c = (u, v)
                k = self.cell(c, cfg)[1]
                if (k == EMPTY and c not in self.tracks) or k in (WALL, BLOCK):
                    continue
                self._out(c, cfg, free, change)
        self._graphs[cfg] = free, change, self._parts(free)
        return self._graphs[cfg]

    def _out(self, c, cfg, free, change):
        free[c], change[c] = [], []
        for d in DIRS:
            r = self.step(c, d, cfg)
            if not r or r == "dead":
                continue
            to, passed = r
            gone = frozenset(x for x in passed if self.at(*x)[1] == FALLING and self.at(*x)[2] == 1)
            if gone or to in self.switch:
                decks = cfg.decks
                if to in self.switch and to not in cfg.gone:
                    decks = decks ^ {self.switch[to]}
                change[c].append((d, to, passed, Config(cfg.spent, cfg.gone | gone, decks)))
            else:
                free[c].append((d, to, passed))
        if c in self.tracks:
            run = self.tracks[c][0]
            for end in (run[0], run[-1]):
                if end != c:
                    free[c].append((0, end, [end]))

    def _parts(self, free):
        """{cell: the number of its strongly connected part}."""
        order, seen = [], set()
        for root in free:
            if root in seen:
                continue
            stack = [(root, iter(free[root]))]
            seen.add(root)
            while stack:
                c, it = stack[-1]
                for _, to, _ in it:
                    if to not in seen and to in free:
                        seen.add(to)
                        stack.append((to, iter(free[to])))
                        break
                else:
                    order.append(c)
                    stack.pop()
        back = collections.defaultdict(list)
        for c, outs in free.items():
            for _, to, _ in outs:
                back[to].append(c)
        part = {}
        for root in reversed(order):
            if root in part:
                continue
            todo = [root]
            part[root] = root
            while todo:
                for p in back[todo.pop()]:
                    if p not in part:
                        part[p] = root
                        todo.append(p)
        return part

    # ─── Bombs and gliders ───────────────────────────────────────────────────

    def bomb(self, c, d, cfg):
        """The blocks a bomb dropped on c facing d spends, and where it lies."""
        h, kind, _ = self.cell(c, cfg)
        n = (c[0] + DIRS[d][0], c[1] + DIRS[d][1])
        bh, bk, _ = self.cell(n, cfg)
        if bk in (WALL, BLOCK) or (bk != EMPTY and bh > h):
            n, bh = c, h
        elif bk not in (FLOOR, EXIT, GLUE):
            return frozenset(), n          # rolled off, or carried on: not planned on
        return frozenset((a, b) for a in range(n[0] - 1, n[0] + 2) for b in range(n[1] - 1, n[1] + 2)
                         if self.cell((a, b), cfg)[:2] == (bh, BLOCK)), n

    def flee(self, c, facing, bomb, cfg):
        """The quickest walk out of a blast: the cells, or None if too slow."""
        free, _, part = self.graph(cfg)
        heap, best = [(0, c, facing, ())], {}
        while heap:
            cost, at, f, path = heapq.heappop(heap)
            if max(abs(at[0] - bomb[0]), abs(at[1] - bomb[1])) >= 2:
                return path
            if best.get((at, f), 99) <= cost:
                continue
            best[at, f] = cost
            for d, to, passed in free.get(at, ()):
                if d and len(passed) == 1 and self.cell(to, cfg)[1] in (FLOOR, EXIT, 5, 6, 7, 8) and self.cell(to, cfg)[0] <= self.cell(at, cfg)[0]:
                    turn = 0 if d in (f, opposite(f)) else 1
                    if cost + 1 + turn <= FUSE_MOVES:
                        heapq.heappush(heap, (cost + 1 + turn, to, f if d != f and not turn else d, path + (Move("step", d, to, (to,)),)))
        return None

    def glides(self, c, cfg):
        """Cells a glide off an edge beside c can reach: (dir, cell, steps)."""
        h = self.cell(c, cfg)[0]
        out = {}
        for d, (du, dv) in DIRS.items():
            first = (c[0] + du, c[1] + dv)
            if self.cell(first, cfg)[1] != EMPTY and self.cell(first, cfg)[0] > h - 3:
                continue
            seen, ring = {first: (first,)}, [first]
            for n in range(1, 24):
                for at in ring:
                    bh, bk, _ = self.cell(at, cfg)
                    if bk in (FLOOR, EXIT) and 1.05 * (n + 1 + GLIDE_SPARE) <= (h - 3 - bh) / 0.87:
                        out.setdefault(at, (d, at, seen[at]))
                wider = []
                for at in ring:
                    for a, b in DIRS.values():
                        to = (at[0] + a, at[1] + b)
                        bh, bk, _ = self.cell(to, cfg)
                        if to in seen or not (0 < to[0] < self.cols - 1 and 0 < to[1] < self.rows - 1) or bk == WALL or bh > h - 4 - n * 0.9:
                            continue
                        seen[to] = seen[at] + (to,)
                        wider.append(to)
                ring = wider
        return list(out.values())

    # ─── The search ──────────────────────────────────────────────────────────

    def settle(self, cfg, at, took, bombs, gliders):
        """What wandering gains: every item in the part of the map at is in."""
        part = self.graph(cfg)[2]
        if at not in part:              # stood on a slab already falling
            return (cfg, at, took, bombs, gliders)
        root = part[at]
        return self._take(cfg, root, [c for c, p in part.items() if p == root], took, bombs, gliders)

    def _take(self, cfg, at, cells, took, bombs, gliders):
        new = [c for c in cells if c in self.items and c not in took and (self.at(*c)[1] != BLOCK or c in cfg.spent)]
        for c in new:
            bombs += 3 * (self.items[c] == BOMBS)
            gliders += self.items[c] == GLIDER
        return (cfg, at, took | frozenset(new), bombs, gliders)

    def choices(self, state):
        """The moves that cannot be walked back: [(state, from cell, what)]."""
        cfg, at, took, bombs, gliders = state
        free, change, part = self.graph(cfg)
        if at in part:
            members = [c for c in free if part[c] == at]
        else:
            free, change = {}, {}
            self._out(at, cfg, free, change)
            members = [at]
        out = {}

        def add(cfg2, to, passed, b, g, how):
            s = self._take(cfg2, to, passed, took, b, g)
            s = self.settle(cfg2, to, s[2], s[3], s[4])
            if s != state and s not in out:
                out[s] = how
        for c in members:
            for d, to, passed in free[c]:
                if part.get(to) != part.get(c, c):
                    add(cfg, to, passed, bombs, gliders, (c, Move("step" if d else "ride", d, to, tuple(passed))))
            for d, to, passed, cfg2 in change[c]:
                # A bridge must not go from under it, nor a deck be where a slab was.
                add(cfg2, to, passed, bombs, gliders, (c, Move("step", d, to, tuple(passed))))
            if bombs and self.cell(c, cfg)[1] == FLOOR and c not in self.switch and c in part:
                for d in DIRS:
                    spent, lies = self.bomb(c, d, cfg)
                    if spent and self.flee(c, d, lies, cfg) is not None:
                        add(cfg._replace(spent=cfg.spent | spent), c, [], bombs - 1, gliders, (c, Move("bomb", d, c, lies)))
            if gliders and self.cell(c, cfg)[1] == FLOOR:
                for d, to, path in self.glides(c, cfg):
                    add(cfg, to, list(path[-1:]), bombs, gliders - 1, (c, Move("glide", d, to, path)))
        return out

    def everywhere(self, most=250):
        """Every cell the player can come to, whatever is thrown, blown up or
        crossed; from the first `most` states there are."""
        none = frozenset()
        first = self.settle(Config(none, none, none), self.start, none, 0, 0)
        seen, order, out = {first}, [first], set()
        for s in order:
            out |= {c for c, p in self.graph(s[0])[2].items() if p == s[1]}
            for t in self.choices(s):
                if t not in seen and len(seen) < most:
                    seen.add(t)
                    order.append(t)
        return out

    def won(self, state):
        cfg, at, took, _, _ = state
        gems = sum(self.items[c] == CRYSTAL for c in took)
        part = self.graph(cfg)[2]
        return gems >= self.need and part.get(self.exit, 0) == at

    def solve(self, most=60000):
        """The states there are, and those that lead to the exit.  Returns a
        Result."""
        none = frozenset()
        first = self.settle(Config(none, none, none), self.start, none, 0, 0)
        came, order, wins, back = {first: None}, [first], [], collections.defaultdict(list)
        i = 0
        while i < len(order) and len(order) < most:
            s = order[i]
            i += 1
            if self.won(s):
                wins.append(s)
                continue
            for t, how in self.choices(s).items():
                back[t].append(s)
                if t not in came:
                    came[t] = (s, how)
                    order.append(t)
        alive, todo = set(wins), list(wins)
        while todo:
            for p in back[todo.pop()]:
                if p not in alive:
                    alive.add(p)
                    todo.append(p)
        path = []
        if wins:
            s = wins[0]
            while came[s]:
                path.append((s, came[s][1]))
                s = came[s][0]
            path.reverse()
        # How often someone taking any choice at each step gets through.
        luck = 0.0
        spread = {first: 1.0}
        for _ in range(60):
            nxt = collections.defaultdict(float)
            for s, p in spread.items():
                if self.won(s):
                    luck += p
                elif s in alive:
                    outs = list(self.choices(s)) if len(order) < 4000 else [t for t in alive if s in back[t]]
                    for t in outs:
                        nxt[t] += p / len(outs)
            spread = {s: p for s, p in nxt.items() if p > 1e-4 and s in alive}
            if not spread or len(order) >= 4000:
                break
        return Result(self, first, path, len(order), len(order) - len(alive), luck, i >= len(order))


class Result:
    def __init__(self, level, first, path, states, dead, luck, whole):
        self.level, self.first, self.path = level, first, path
        self.states, self.dead, self.luck, self.whole = states, dead, luck, whole
        self.solved = bool(path) or level.won(first)

    def moves(self):
        """The solution cell by cell, for the game: a list of Move."""
        lv, at, f, took, out = self.level, self.level.start, self.level.facing, set(), []

        def walk(cfg, to, facing=None, pick=()):
            """The quickest way within cfg to one of the cells."""
            nonlocal at, f
            free = lv.graph(cfg)[0]
            heap, seen, n = [(0, 0, at, f, None)], {}, 0
            while heap:
                cost, _, c, g, link = heapq.heappop(heap)
                if (c, g) in seen:
                    continue
                seen[c, g] = True
                if c in to:
                    chain = []
                    while link:
                        chain.append(link[0])
                        link = link[1]
                    chain.reverse()
                    at, f = c, g
                    for m in chain:
                        took.update(m.cells)
                    out.extend(chain)
                    return True
                for d, t, passed in free.get(c, ()):
                    turn = 0 if d == 0 or d in (g, opposite(g)) else 1
                    g2 = g if d == 0 or (d == opposite(g)) else d
                    for x in passed:                # a slide turns it
                        if lv.cell(x, cfg)[1] == SLIDE:
                            g2 = lv.cell(x, cfg)[2]
                    n += 1
                    wait = 8 if d == 0 or lv.cell(t, cfg)[1] == LIFT else 0
                    heapq.heappush(heap, (cost + len(passed) + turn + wait, n, t, g2, (Move("ride" if d == 0 else "step", d, t, tuple(passed)), link)))
            return False

        def gather(cfg, state_took):
            """Everything the search says was taken before moving on."""
            left = {c for c in state_took if c not in took}
            while left:
                if not walk(cfg, left):
                    raise AssertionError("cannot gather %s" % left)
                left -= took
                left.discard(at)
                took.add(at)
        cfg, before = self.first[0], self.first
        for state, (c, move) in self.path:
            gather(cfg, before[2])
            assert walk(cfg, {c}), "no way to %s" % (c,)
            out.append(move)
            if move.kind == "bomb":
                out.extend(lv.flee(c, move.dir, move.cells, cfg))
                if out[-1].kind == "step":
                    at, f = out[-1].to, 0
                    f = self._facing(out, move.dir)
                out.append(Move("wait", 0, at, ()))
            else:
                turned = f if move.dir in (0, opposite(f)) else move.dir
                for x in move.cells:
                    if lv.cell(x, cfg)[1] == SLIDE:
                        turned = lv.cell(x, cfg)[2]
                at, f = move.to, turned
                took.update(move.cells)
            cfg, before = state[0], state
        gather(cfg, before[2])
        assert walk(cfg, {lv.exit}), "no way to the exit"
        return out

    @staticmethod
    def _facing(out, f):
        i = len(out) - 1
        while out[i].kind != "bomb":
            i -= 1
        for m in out[i + 1:]:
            f = f if m.dir == opposite(f) else m.dir
        return f

    def script(self):
        """moves() as the policy reads them: kind letter, dir, cell."""
        return ";".join("%s%d,%d,%d" % ({"step": "s", "ride": "r", "bomb": "b", "wait": "w", "glide": "g"}[m.kind], m.dir, *m.to) for m in self.moves())
