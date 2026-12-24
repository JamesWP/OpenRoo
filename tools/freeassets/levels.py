"""The levels, drawn as text and compiled to .jjm.

Each map is rows of one character per cell.  The game clears the outermost
ring of cells after reading it, so every map keeps a border of '.'.

    .  nothing (a hole)
    1..9  floor at height 5..13: a step up of one needs stairs, two or more
          up is a wall the player falls under, three or more down a fatal drop
    B L F +  bombs, a life, freeze, time    o  protection   z  speed   ? surprise
    S  the player's start        E  the exit        *  a crystal
    C  a catcher                 T  a thrower
    a b  teleporter pads, paired by letter: arriving at one carries the
         player on one step past the other, so leave floor beyond each
    G A R H U  other catchers: one carrying a crystal, one carrying a life,
               one carrying a crystal and running away with it, one stealing
               crystals, one guarding the exit
    W K M  more: one that runs for switches, one that goes back when it has
               lost you, one that follows another about
    N  a thrower facing the other way
    O  a spawner: a new catcher every five seconds, three at most
    j  jump pad, up to the highest floor beside it
    g  glue   i  ice   d  falling floor, back after a while   D  gone for good
    x X Y Z  bombable block: empty, hiding a crystal, a life, bombs
    #  impassable block
    → ← ↑ ↓  a slide, each cell of it one height down the way the arrow points
    ^ > v <  stairs, climbing one height toward the side the arrow points
    =  a lift, between the lowest and highest floor beside it
    P Q  a platform, riding along +u or +v over the holes ahead to the ground
         beyond
    p  a paraglider: step off an edge with it and glide down over holes
    - |  a bridge along u or v, over the holes on its open side to the
         ground beyond, worked by the switch s; ~ ! the same, by the switch t

Everything that is not floor or a hole stands at the height of the floor
around it (the commonest digit among its four neighbours; 5 if none).

Kinds and contents are level/tile.h's.  An impassable cell is drawn as
nothing by the map; what stands on it is the level's .leo object there, so
each '#' gets a block in Level3DExtraObjects.
"""
from collections import Counter

from . import formats as F
from . import props
from . import scenery

LOW = 5

# glyph: (kind, param, contents), at the height of the floor around it.
CELLS = {
    "S": (0x03, 3, 0x00),       # param: the facing, 1..4 (tile.h DIR_*)
    "E": (0x04, 0, 0x00),
    "*": (0x01, 0, 0x01),
    "C": (0x01, 0, 0x02),
    "T": (0x01, 0, 0x03),
    "a": (0x0f, 1, 0x00),
    "b": (0x0f, 2, 0x00),
    "j": (0x0e, 0, 0x00),       # param: the height the jump peaks at, filled in
    "g": (0x02, 0, 0x00),
    "i": (0x15, 0, 0x00),
    "d": (0x0d, 0, 0x00),
    "x": (0x17, 0, 0x00),
    "#": (0x16, 0, 0x00),
    "B": (0x01, 0, 0x09),
    "L": (0x01, 0, 0x07),
    "F": (0x01, 0, 0x08),
    "+": (0x01, 0, 0x06),
    "o": (0x01, 0, 0x0d),       # protection
    "z": (0x01, 0, 0x0a),       # speed up
    "?": (0x01, 0, 0xff),       # a surprise: rolls its contents when taken
    "p": (0x01, 0, 0x05),       # a paraglider: one glide, opened 3 below an edge
    "P": (0x0a, 0, 0x00),       # a platform shuttling +u over the holes ahead
    "Q": (0x0b, 0, 0x00),       # the same, +v
    "s": (0x11, 1, 0x00),       # param: the switch's number
    "-": (0x12, 1, 0x00),       # param: the switch that works it
    "|": (0x13, 1, 0x00),
    "t": (0x11, 2, 0x00),
    "~": (0x12, 2, 0x00),
    "!": (0x13, 2, 0x00),
    "D": (0x0d, 1, 0x00),       # param: 1, it never comes back
    "X": (0x17, 0, 0x01),       # a bombable block's contents are what it hides
    "Y": (0x17, 0, 0x07),
    "Z": (0x17, 0, 0x09),
    # A foe's param is what it does (entities/foetype.h).
    "W": (0x01, 0x02, 0x02),
    "K": (0x01, 0x04, 0x02),
    "M": (0x01, 0x05, 0x02),
    "G": (0x01, 0x0b, 0x02),
    "A": (0x01, 0x4d, 0x02),
    "R": (0x01, 0x07, 0x02),
    "H": (0x01, 0x03, 0x02),
    "U": (0x01, 0x01, 0x02),
    "N": (0x01, 0x67, 0x03),    # param: 100 + its facing
    "O": (0x01, 0x67, 0x64),    # param: 100 + the most foes at once
}

# Levels that ask for fewer crystals than they hold: a thief's are gone for good.
SPARE = {"Thieves": 3}

# What counts toward a level's crystals.
CRYSTALS = "*XGR"

# A slide's param (its direction, tile.h DIR_*) and the way it runs.
SLIDES = {"↑": (1, (0, -1)), "→": (2, (1, 0)), "↓": (3, (0, 1)), "←": (4, (-1, 0))}

# A stair's kind and the way (du, dv) to its high side: kind - 4 is its
# direction, but the high side is ahead for 6 and 8 and behind for 5 and 7.
STAIRS = {">": (0x06, (1, 0)), "<": (0x08, (-1, 0)), "v": (0x05, (0, 1)), "^": (0x07, (0, -1))}

# Each world's levels, in play order: (name, title, time limit in seconds, map).
LEVELS = {
    "Meadow": [
        ("First", "First steps", 120, """
..........
.S111111..
.1111*11..
.11*1111..
.1111111..
.1*111E1..
..........
"""),
        ("Gaps", "Mind the gap", 150, """
............
.S11.111*11.
.111.11111..
.11111.1*1..
.....1.111..
.*11111..11.
.111..1111E.
............
"""),
        ("Climb", "Up and up", 150, """
................
.S11>22>33=5555.
.1*1.2*2.3*.5*5.
.111.222.33.555.
.....v.......^..
...4<333....444.
...4*.......4E4.
................
"""),
        ("Company", "Company", 180, """
............
.S111111111.
.11*1111*11.
.111#11#111.
.1111111111.
.111#11#111.
.11*1111*11.
.111111111C.
.E111111111.
............
"""),
        ("Pads", "Elsewhere", 180, """
.............
.S11a...b11*.
.1111...1111.
.1*11...11*1.
.1111...1111.
.............
.a11b........
.1*1E........
.............
"""),
        ("Switch", "Bridge the gap", 150, """
...............
.S111s1........
.1*1111-...1>2.
.111111....1*2.
.1*1111....12E.
...............
"""),
        ("Whee", "Whee!", 180, """
...................
.S5555→→→→1111#....
.55*55....11*1111..
.55555→→→→111111*..
...↓......11#111...
...↓......1111.....
...↓......11.......
...↓......11>22>3E.
.1111.....11.22←33.
.1*11111111*..↑.3..
.1111.....11..3*3..
...................
"""),
        ("Bonus", "Help yourself", 180, """
.............
.S1B1L1F1+1*.
.11111111111.
.1o1z1?1p1*1.
.11111111111.
.1?1?1?1*11C.
.11111111111.
.*1111111111.
.11111E11111.
.............
"""),
    ],
    "Cavern": [
        ("Rubble", "Clear the way", 180, """
...........
.S1111111..
.11B111*1..
.111111x1..
.*1111xxx..
.11111xEx..
...........
"""),
        ("Hidden", "Buried treasure", 240, """
..............
.S11111#11111.
.1B1X111Z1Y11.
.111111#11111.
.#1111##1X1#1.
.11B11111111..
.1X111#111x11.
.11111#11x1Ex.
.#11111111x11.
..............
"""),
        ("Spring", "Spring-heeled", 200, """
..............
.S1111#..6666.
.11*1111j6*66.
.1111#1..6666.
....1....66>7.
.111111...777.
.1#111j6..77*.
.11*11.6>77E7.
.......6*.....
..............
"""),
        ("Crumble", "Don't look back", 200, """
..............
.S1.11*1.111..
.11D11.1dD*1..
.1*D.1.1.111..
.11..1.D..d...
..D..1d11.1...
.11d11.1*d11..
.1*1.....11E..
..............
"""),
        ("Floors", "Slippery", 180, """
............
.S11iiii1*1.
.1111111111.
.1ggg11ddd1.
.1g*g11d*d1.
.1ggg11ddd1.
.F1iiiii11E.
............
"""),
        ("Carriers", "They have it", 260, """
..............
.S1111111111..
.11B11#1111G1.
.111111111111.
.1#1B1111#111.
.111111*11111.
.11111#11111A.
.1B1111111#11.
.1111111E11M1.
..............
"""),
        ("Guard", "On guard", 240, """
...............
.S111111111111.
.11F11*11#11*1.
.1111111111B11.
.1#1111...1111.
.111*11...1U11.
.1111111111111.
.11#11*1111#E1.
.1o11111111111.
...............
"""),
        ("Lifts", "Going up", 220, """
.................
.S11=33=55555....
.11*.3*3.55*5....
.111.33>4#555....
......3.44.5=88..
.....33.4*...88..
.....3*......8>9.
......3......#9E.
.................
"""),
    ],
    "Orbit": [
        ("Air", "Ride and glide", 240, """
.....................
.S11P....1111111.....
.1*1.....1*11111=999.
.111.....11111111999.
.........1111111.9*9.
.........11111T1.9p9.
.................999.
.....................
.................11E.
.................1*1.
.....................
"""),
        ("Ferry", "Shuttle service", 240, """
...............
.S11P....1111..
.1*1.....1*11..
.111.....1K1Q..
...............
...............
...............
...............
.111.....1111..
.1E1P....1*1...
.1*1.....111...
.111...........
...............
"""),
        ("Circuit", "Two switches", 240, """
.................
.S1111s1....1111.
.1111111-..11*11.
.1*111#1...1t111.
.11W1111...11!11.
.................
.................
.11E11#111111111.
.1*111111#1>222..
.1111...111.2*2..
.1#11.....1*222..
.................
"""),
        ("Thieves", "Finders, keepers", 240, """
...............
.S11*11111111..
.111*111#11*1..
.11111F111111..
.1#11111111#1..
.111*11#11111..
.1*1111111H11..
.111*1111111E..
...............
"""),
        ("Barrage", "Incoming!", 240, """
................
.S1111>22>33333.
.1111o.22.33*33.
.11*11.2*.3N333.
.11#11.22.33#33.
.11111....33333.
.1111111....3...
.1T11#11>22>3E..
.11*1111.22.33..
................
"""),
        ("Factory", "Assembly line", 300, """
...............
.S111111#1111..
.1B1*11111O11..
.111111#11111..
.11#111111*11..
.1111B11#1111..
.1*1111111#11..
.111#11111111..
.1111111*11E1..
...............
"""),
        ("Runner", "Catch me", 300, """
...............
.S11111#111111.
.111B111111111.
.11111.1111#11.
.1#111.1111111.
.111111111*1R1.
.1B111#1111111.
.1111111.11E11.
...............
"""),
        ("Everything", "All together now", 420, """
............................
.S222→11#111.....1111.......
.2*22→11x1s1.....1a11.......
.2B22.1x*x1111-..1111ii1*...
.2222→11x111.....1111ii11...
.......111?11...............
............................
.1111dd111j666..9999...111..
.1a*1dD1*1#6*6=999p9...1E1..
.1111..1111666..9999...1*1..
...........6C6P....666......
...........6F6.....6*6......
............................
"""),
    ],
}

# The menu's backdrop and the last level's backdrop: the code opens these by
# name (core/gameboot.cpp, sequencer/playflow.cpp).
BACKDROPS = {
    "DemoLevelForest": """
................
....#111111#....
...11*1111*11...
..1111111111#1..
..#11*11S1111...
..1111111*11>22.
...1111#1111.2*.
....1E111#1..22.
................
""",
}


def compile_map(text):
    """The map's cells, rows (v) of (height, kind, param, contents), and its
    crystal count."""
    rows = text.strip("\n").split("\n")
    width = max(len(r) for r in rows)
    rows = [r.ljust(width, ".") for r in rows]

    def floor(u, v):
        c = rows[v][u] if 0 <= v < len(rows) and 0 <= u < width else "."
        return LOW + int(c) - 1 if c.isdigit() else None

    def around(u, v):
        return [h for h in (floor(u + 1, v), floor(u - 1, v), floor(u, v + 1), floor(u, v - 1))
                if h is not None]

    # A switch moves the first bridge of its number, and only that one.
    for pair in ("-|", "~!"):
        assert sum(text.count(c) for c in pair) <= 1, "two bridges on one switch"
    assert all(text.count(c) in (0, 2) for c in "ab"), "a teleporter without a partner"
    # The game clears the outer ring.
    assert not (rows[0] + rows[-1] + "".join(r[0] + r[-1] for r in rows)).strip("."), "floor on the map's edge"

    cells = []
    for v, row in enumerate(rows):
        out = []
        for u, c in enumerate(row):
            if c == ".":
                out.append((0, 0, 0, 0))
            elif c.isdigit():
                out.append((floor(u, v), 0x01, 0, 0))
            elif c in STAIRS:
                kind, (du, dv) = STAIRS[c]
                low, high = floor(u - du, v - dv), floor(u + du, v + dv)
                assert low is not None and high == low + 1, "stair at (%d,%d) must climb one" % (u, v)
                out.append((low, kind, 0, 0))
            elif c in SLIDES:
                direction, (du, dv) = SLIDES[c]
                n, top = 1, None         # up the run to the floor it starts from
                while top is None:
                    a, b = u - n * du, v - n * dv
                    top = floor(a, b)
                    assert top is not None or rows[b][a] == c, "slide at (%d,%d) must start from floor" % (u, v)
                    n += 1
                out.append((top - (n - 2), 0x10, direction, 0))
            elif c == "=":
                hs = around(u, v)
                assert len(set(hs)) > 1, "lift at (%d,%d) needs floor at two heights" % (u, v)
                out.append((min(hs), 0x09, max(hs), 0))   # param: the top
            else:
                hs = around(u, v)
                h = Counter(hs).most_common(1)[0][0] if hs else LOW
                kind, param, contents = CELLS[c]
                if c == "j":
                    h, param = min(hs), max(hs)
                if c in "PQ":
                    ahead = rows[v][u + 1] if c == "P" else rows[v + 1][u]
                    assert ahead == ".", "platform at (%d,%d) has nowhere to go" % (u, v)
                if c == "j":
                    assert param > h, "jump pad at (%d,%d) needs higher floor beside it" % (u, v)
                out.append((h, kind, param, contents))
        cells.append(out)
    return cells, sum(c in CRYSTALS for row in rows for c in row)


def files(worlds):
    out = {}
    names = []

    def level(path, w, text, limit, title, gems=None):
        cells, count = compile_map(text)
        out["Levels/%s.jjm" % path] = F.jjm(cells, count if gems is None else gems, limit, w.name, title)
        out["Level3DExtraObjects/%s.leo" % path] = scenery.build(w, path, cells, len(props.blocks(w)))
    for w in worlds:
        for name, title, limit, text in LEVELS[w.name]:
            level("%s/%s" % (w.name, name), w, text, limit, title, compile_map(text)[1] - SPARE.get(name, 0))
            names.append("%s\\%s" % (w.name, name))
    for path, text in BACKDROPS.items():
        level(path, worlds[0], text, 120, "", 0)
    level("Final/JJ", worlds[-1], BACKDROPS["DemoLevelForest"], 120, "", 0)   # after the last level: Final\\<game file>
    out["JJ.GAM"] = F.gam(names)
    return out
