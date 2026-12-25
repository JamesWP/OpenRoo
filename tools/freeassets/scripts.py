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
sung vowels about as long as the caption takes to read, seeded by
its text so it is the same every run.
"""
import math
import random
import zlib

from . import formats as F
from . import levels
from . import sounds

# Each level's captions, in order, each with the map glyph the camera moves
# over while it shows (the first such cell; None stays where it is, "S" is
# the start).  Keep them short: about 48 characters to a line.
INTROS = {
    "First":    [("Welcome to Open Roo.", "S"),
                 ("Collect every crystal...", "*"),
                 ("...then reach the green exit\nbefore time runs out.", "E")],
    "Climb": [("One stair for each storey,\nand never where the last one was.", ">"),
                 ("The exit is at the very top.", "E")],
    "Ledges":   [("You can hop down a ledge...", "S"),
                 ("...but not back up.\nTake the stairs where there are some.", ">"),
                 ("Think before you leave the hill.", "E")],
    "Whee":     [("Slides only go one way: down.", "→"),
                 ("Which one last?", "↓")],
    "Pads": [("Step on a pad and you come out\nof its partner...", "a"),
                 ("...still going the way you went in.", "b")],
    "Switch":   [("Stand on a switch to raise its bridge.", "s"),
                 ("Stand on it again, and down it goes.", "1")],
    "Clocks":   [("Not enough time to reach the exit!", "E"),
                 ("Every clock buys five seconds more.\nPlan your way from one to the next.", "+")],
    "Forest": [("You are not alone in this wood.", None),
                 ("The catchers hunt you down.\nKeep the trees between you.", "C"),
                 ("A snowflake stops them for five seconds.", "F")],
    "Orchard": [("The way out is a long way round.", "E"),
                 ("Every switch, slide and ledge\nchanges what you can go back for.", "s"),
                 ("Plan the end first.", "~")],
    "Rubble":   [("A bomb clears everything\nright around it.", "B"),
                 ("One in the right place\ndoes the work of two.", "x")],
    "Crumble": [("Cracked slabs drop behind you.", "D"),
                 ("Every one is a way you will\nnot have again.", "E")],
    "Floors":   [("On ice you go until something stops you.", "i"),
                 ("Use the rocks.", "#")],
    "Spring": [("Too high to climb.", "E"),
                 ("Run at the spring,\nand it carries you on over.", "j")],
    "Lifts": [("Going up!", "="),
                 ("Coming down is quicker,\nand there is no undoing it.", "D")],
    "Collapse": [("The cave is coming down.\nRun!", "D"),
                 ("Each clock gives you\nfive seconds more.", "+")],
    "Carriers": [("These have the crystals.\nThey will not hand them over.", "G"),
                 ("Bombs are very persuasive.", "B")],
    "Hidden":   [("Some crystals are buried.", "X"),
                 ("So are more bombs.", "Z"),
                 ("You have none to waste.", "B")],
    "Guard": [("This one waits by the exit,\nand it will not move.", "U"),
                 ("Save a bomb for it.", "B")],
    "Ferry": [("Shuttles run both ways.", "S"),
                 ("Nothing else here does.", "E")],
    "Air": [("Step off the edge with a paraglider\nand it opens as you fall.", "p"),
                 ("The higher you start,\nthe further you go.", None)],
    "Barrage": [("Heads down!", "T"),
                 ("The shield will see you\npart of the way up.", "o")],
    "Circuit":  [("Three switches, three bridges.", "s"),
                 ("Every one is in your way.", "r")],
    "Dash":     [("Your tank is nearly empty.", "S"),
                 ("Each clock is five more seconds of air.", "+")],
    "Thieves": [("This one wants your crystals too.", "H"),
                 ("You can spare five.\nGet to the rest first.", "*")],
    "Factory": [("They are making more of them.", "O"),
                 ("And one of them likes switches.", "W")],
    "Runner": [("They have crystals, and they are\nrunning away with them.", "R"),
                 ("Leave a bomb in their way.", "B")],
    "Everything": [("Everything you have learned,\nall in one place.", None),
                 ("Good luck.", "E")],
    "BonusSlides": [("Bonus! There is a life down there.", "L"),
                 ("Slide off the wrong side\nand you will not see it.", "S")],
    "BonusStairs": [("Bonus! All the way in,\nand all the way up.", "S"),
                 ("The life is by the exit.\nRun!", "L")],
    "BonusSlabs": [("Bonus! Every slab holds\njust once.", "D"),
                 ("Know your way before you start.", "L")],
    "BonusRush": [("Bonus! The life is on top.", "L"),
                 ("So is everyone else, soon.", "O")],
    "BonusGlide": [("Bonus! A life for those\nwho look before they leap.", "L"),
                 ("Choose which edge.", "p")],
    "Dust2": [("Rush B? Rush A?\nIt is all in the crates.", "X"),
              ("You have the bomb.", "B"),
              ("They are at the far end of mid.", "E")],
}

SPEED = 14.0     # characters a second a caption is read at
SYLLABLE = 0.11  # seconds


VOWELS = ((730, 1090), (530, 1840), (390, 1990), (570, 840), (440, 1020))      # the first two formants, Hz


def babble(text):
    """A voice for text: a vowel a syllable, some with a breath of a consonant
    before, the pitch wandering and falling at the end."""
    rnd = random.Random(zlib.crc32(text.encode()))
    count = max(3, int(len(text) / SPEED / SYLLABLE))
    out, at, base = [], 0.0, rnd.uniform(215, 275)
    for i in range(count):
        f = base * rnd.choice((1.0, 1.06, 1.125, 1.25)) * (0.84 if i == count - 1 else 1.0)
        long = SYLLABLE * rnd.uniform(0.75, 1.15)
        a, b = rnd.choice(VOWELS)
        if rnd.random() < 0.5:
            out.append((at, sounds.air(0.035, ((0, 0), (0.4, 1), (1, 0)), [(rnd.uniform(1800, 4200), 2500, 0.6, 0.25)], i)))
        out.append((at + 0.015, sounds.voice(((0, f), (0.4, f * 1.05), (1, f * 0.94)), long, (1.0, 0.6, 0.45, 0.35, 0.28, 0.2, 0.15, 0.1),
                                             ((a, 170, 2.5), (b, 220, 1.8)), ((0, 0), (0.2, 1), (0.7, 0.8), (1, 0)), rough=0.01)))
        at += long + SYLLABLE * rnd.uniform(0.0, 0.25)
    return F.wav(sounds.master(sounds.mix(*out), "voice"))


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
