"""The levels' instruction scripts (.jjs) and their voices.

A level's script, InstructionScripts/<theme>/<level>.jjs, plays before the
level starts (script/scriptplayer.cpp).  It is a series of shots, each the
camera flying a spline while it looks at one thing: round the whole level from
far out and down into it, then a swoop past each object a caption describes,
every one from a new side, with a voice; then it settles on the start.
Enter skips it.

The script language, as the game reads it: entries end with ';' and a
newline (so a caption holds no ';', and a newline inside one breaks the
line on screen).

    initwave <wav> <id>        prepare a streamed sound under id
    playwave <id> [WAIT]       start it; WAIT holds the script until it ends
    observe 1 | 2              1: the camera rides the spline; 2: it looks at
                               the gotoxyz point from distance away
    setcamposxyz / setcamtargetxyz u,v,h
                               the spline's start and what it looks at
    splinexyz <seconds> u,v,h ...   the camera's path, one Bezier curve: it
                               starts and ends on the first and last points
                               and is drawn towards the others
    distance <d>   gotoxyz u,v,h   movetoxyz u,v,h,<speed>
    text <caption>   wait <seconds>   break (the end: play begins)

Coordinates are a cell's (u, v) and a height, as the map's cells are.

There is no recorded voice: each caption plays a babble, a run of short
pitched syllables about as long as the caption takes to read, seeded by
its text so it is the same every run.
"""
import math
import random
import zlib

from . import formats as F
from . import levels

# Each level's captions, in order, each with the map glyph the camera moves
# over while it shows (the first such cell; None stays where it is, "S" is
# the start).  Keep them short: about 48 characters to a line.
INTROS = {
    "First":    [("Welcome to Open Roo.", "S"),
                 ("Collect every crystal...", "*"),
                 ("...then reach the green exit\nbefore time runs out.", "E")],
    "Gaps":     [("Holes everywhere.", None),
                 ("Step off the edge and you fall:\nwatch where you hop.", "S")],
    "Climb":    [("Stairs take you up one step at a time.", ">"),
                 ("The lift at the end carries you\nto the top.", "=")],
    "Company":  [("You are not alone here.", None),
                 ("The catcher hunts you down.\nKeep moving.", "C"),
                 ("Blocks stand in everyone's way.", "#")],
    "Pads":     [("Teleporters carry you across the gaps.", "a"),
                 ("Each pad sends you to its partner.", "b")],
    "Switch":   [("No way across... yet.", "-"),
                 ("Stand on the switch to raise the bridge.", "s")],
    "Whee":     [("Slides only go one way: down.", "→"),
                 ("Look before you leap.", "↓")],
    "Bonus":    [("Help yourself.", "S"),
                 ("Bombs, lives, freeze and time.", "L"),
                 ("Protection keeps the catcher off.", "o"),
                 ("Speed... and surprises.", "?"),
                 ("Here comes the catcher.", "C")],
    "Rubble":   [("Pick up the bombs.", "B"),
                 ("Blow the blocks apart to reach the exit.", "x")],
    "Hidden":   [("Some crystals are buried.", "X"),
                 ("Bombs will dig them out.", "B")],
    "Spring":   [("Too high to climb.", "6"),
                 ("Hop on the spring, and steer\nfor the ledge at the top.", "j")],
    "Crumble":  [("Cracked slabs drop behind you.", "D"),
                 ("Some come back. Most do not.\nPlan your route.", "d")],
    "Floors":   [("Ice slides you along.", "i"),
                 ("Glue holds you, but only once.", "g"),
                 ("Cracked slabs fall away\nafter you step off.", "d"),
                 ("The snowflake freezes your foes.", "F")],
    "Carriers": [("One of these has a crystal.\nIt will not hand it over.", "G"),
                 ("Bombs are very persuasive.", "B")],
    "Guard":    [("This one does not chase you.\nIt waits by the exit.", "U"),
                 ("A snowflake buys five seconds.", "F")],
    "Lifts":    [("Going up!", "="),
                 ("They do not wait for you.", None)],
    "Air":      [("Ride the shuttle across.", "P"),
                 ("Beware the thrower.", "T"),
                 ("The lift takes you up.", "="),
                 ("Take the paraglider\nand step off the edge.", "p")],
    "Ferry":    [("Shuttles run both ways.", "P"),
                 ("Change here for the exit.", "Q")],
    "Circuit":  [("Two switches, two pairs of decks.", "s"),
                 ("Each raises its own.", "t")],
    "Thieves":  [("This one wants your crystals too.", "H"),
                 ("Get to them first.", "*")],
    "Barrage":  [("Heads down!", "T"),
                 ("The shield will see you across.", "o")],
    "Factory":  [("They are making more of them.", "O"),
                 ("Do not hang about.", None)],
    "Runner":   [("It has a crystal, and it is\nrunning away with it.", "R"),
                 ("Leave a bomb in its way.", "B")],
    "Everything": [("Everything you have learned,\nall in one place.", None),
                 ("Good luck.", "E")],
}

SPEED = 14.0     # characters a second a caption is read at
SYLLABLE = 0.11  # seconds


def babble(text):
    """A voice for text: syllables at random pitches, falling at the end."""
    rnd = random.Random(zlib.crc32(text.encode()))
    count = max(3, int(len(text) / SPEED / SYLLABLE))
    out = []
    base = rnd.uniform(240, 320)
    for i in range(count):
        f = base * rnd.choice((1.0, 1.125, 1.25, 1.5)) * (0.8 if i == count - 1 else 1.0)
        n = int(F.RATE * SYLLABLE * rnd.uniform(0.6, 1.0))
        for k in range(n):
            t = k / n
            env = math.sin(math.pi * t) ** 0.5
            out.append(0.3 * env * (math.sin(2 * math.pi * f * k / F.RATE)
                                    + 0.3 * math.sin(4 * math.pi * f * k / F.RATE)))
        out += [0.0] * int(F.RATE * SYLLABLE * rnd.uniform(0.1, 0.4))
    return F.wav(out)


def find(text, glyph):
    """The (u, v) of the first glyph in a map's text."""
    for v, row in enumerate(text.strip("\n").split("\n")):
        if glyph in row:
            return row.index(glyph), v
    raise ValueError("no %r on the map" % glyph)


def orbit(centre, start, sweep, radius, height, points):
    """Points round centre from the angle start through sweep (radians): the
    distance and the height above it go evenly from their first to their
    second value.  The inner points are pushed out, as a Bezier cuts corners."""
    out = []
    for i in range(points):
        t = i / (points - 1)
        a = start + sweep * t
        r = radius[0] + (radius[1] - radius[0]) * t
        if 0 < i < points - 1:
            r *= 1 + 0.045 * sweep * sweep / (points - 1)
        out.append((centre[0] + r * math.cos(a), centre[1] + r * math.sin(a),
                    centre[2] + height[0] + (height[1] - height[0]) * t))
    return out


def shot(path, target, seconds):
    """The camera along path for that long, looking at target.  The spline is
    given longer than the shot: when one ends the game mirrors the target's v
    (ScriptPlayer::updateSpline), so the next command must come first."""
    at = lambda p: "%.2f,%.2f,%.2f" % p
    return ["setcamposxyz " + at(path[0]), "setcamtargetxyz " + at(target),
            "splinexyz %d\n%s" % (int(seconds) + 1, "\n".join(at(p) for p in path)), "wait %g" % seconds]


def script(theme, name, text, captions):
    """The script for one level."""
    rnd = random.Random(zlib.crc32(name.encode()))
    cells, _ = levels.compile_map(text)
    rows, cols = len(cells), len(cells[0])
    tops = [c[0] for row in cells for c in row if c[0]]
    hi = max(tops)
    middle = ((cols - 1) / 2, (rows - 1) / 2, sum(tops) / len(tops))
    reach = math.hypot(cols, rows) / 2

    lines = ["initwave waves\\%s\\Voice\\%s_%02d.wav %d" % (theme, name, i + 1, i) for i in range(len(captions))]
    lines += ["observe 1", "text\n"]
    # In from far out, most of the way round, down to skim the near side.
    side, way = rnd.uniform(0, 2 * math.pi), rnd.choice((1, -1))
    lines += shot(orbit(middle, side, way * 4.6, (reach + 9, reach * 0.55 + 3), (hi - middle[2] + 11, hi - middle[2] + 3), 9),
                  middle, 7.5)
    side += way * 4.6
    for i, (caption, glyph) in enumerate(captions):
        seconds = max(3.0, round(len(caption) / SPEED + 1.4, 1))
        way = -way
        side += rnd.uniform(1.4, 2.4)
        if glyph:
            u, v = find(text, glyph)
            target = (float(u), float(v), cells[v][u][0] + 0.4)
            # Down past it, close, and up a little on the way out.
            path = orbit(target, side, way * 2.1, (8.0, 3.4), (6.0, 2.0), 6)
            path[-1] = path[-1][:2] + (path[-1][2] + 0.8,)
        else:
            target = middle              # over the level, from one end to the other
            a, b = (math.cos(side), math.sin(side)), (math.cos(side + 2.7), math.sin(side + 2.7))
            far = reach + 4
            path = [(middle[0] + a[0] * far, middle[1] + a[1] * far, hi + 3.0),
                    (middle[0] + a[0] * far * 0.4, middle[1] + a[1] * far * 0.4, hi + 9.0),
                    (middle[0] + b[0] * far * 0.4, middle[1] + b[1] * far * 0.4, hi + 9.0),
                    (middle[0] + b[0] * far, middle[1] + b[1] * far, hi + 4.0)]
        moves = shot(path, target, seconds)
        lines += moves[:-1] + ["text\n" + caption, "playwave %d" % i, moves[-1]]
    u, v = find(text, "S")
    lines += ["text\n", "observe 2", "distance 3", "gotoxyz %d,%d,%d" % (u, v, cells[v][u][0]), "wait 0.5", "break"]
    return ("".join(l + ";\n" for l in lines)).replace("\n", "\r\n").encode("ascii")


def files(worlds):
    out = {}
    for theme, name, text in ((w.name, name, text) for w in worlds for name, _, _, text in levels.LEVELS[w.name]):
        captions = INTROS.get(name)
        if not captions:
            continue
        out["InstructionScripts/%s/%s.jjs" % (theme, name)] = script(theme, name, text, captions)
        for i, (caption, _glyph) in enumerate(captions):
            out["waves/%s/Voice/%s_%02d.wav" % (theme, name, i + 1)] = babble(caption)
    return out
