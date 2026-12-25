"""The animations of the sculpted foes and bridges, as roo.py has the roo's.

A foe's step crosses a cell while its clip plays once, so its planted feet
slide back through the clip as the ground does.
"""
import functools
import math

from . import rig
from .rig import keys

STAIRS = ("FIELD_STAIR_UP", "FIELD_STAIR_DOWN", "STAIR_STAIR_UP", "STAIR_STAIR_DOWN",
          "STAIR_FIELD_UP", "STAIR_FIELD_DOWN")


def wave(t, at=0.0):
    return math.sin(2 * math.pi * (t + at))


def bump(t, a, b):
    """0 outside a..b, up to 1 between."""
    return math.sin(math.pi * (t - a) / (b - a)) if a < t < b else 0.0


def _gait(p, names, t, phase, stride, lift):
    """Legs spread to the sides: each swung back while down, lifted forward."""
    for i, (leg, shin) in enumerate(names):
        for side in "LR":
            s = (t + phase(i, side)) % 1.0
            sign = 1 if side == "L" else -1
            swing = keys(s, (0, -1), (0.55, 1), (1, -1))
            up = bump(s, 0.55, 1.0)
            p[leg + side] = (0, sign * -lift * up, sign * stride * swing)
            p[shin + side] = (0, sign * 0.5 * lift * up, 0)
    return p


# ─── The beetle ──────────────────────────────────────────────────────────────

LEGS3 = [("leg" + k, "shin" + k) for k in "ABC"]


def beetle_walk(t):
    p = dict(move=(0, 0, 0.012 * wave(2 * t)), body=(1.5 * wave(2 * t, 0.2), 2.5 * wave(t), 2.5 * wave(t, 0.25)),
             head=(2 * wave(2 * t), 0, -4 * wave(t, 0.25)), jaw=(0, 0, 7 + 7 * wave(t)), feeler=(9 * wave(2 * t, 0.3), 0, 7 * wave(t)))
    return _gait(p, LEGS3, t, lambda i, side: 0.5 * ((i + (side == "R")) % 2), 21, 24)


def beetle_idle(t):
    snap = keys(t, (0.55, 0), (0.62, 1), (0.66, -0.3), (0.72, 0.9), (0.78, 0))
    return dict(move=(0, 0, 0.006 * wave(t)), head=(-9 * max(0, snap), 0, 17 * keys(t, (0, 0), (0.12, 1), (0.28, 1), (0.38, -0.8), (0.48, 0), loop=True)),
                jaw=(0, 0, 25 * snap), feelerL=(17 * wave(3 * t), 0, 9 * wave(2 * t)), feelerR=(17 * wave(3 * t, 0.3), 0, 9 * wave(2 * t, 0.4)),
                lid=46 * bump(t, 0.40, 0.47))


def beetle_flail(t):
    p = dict(body=(-6 + 5 * wave(t), 8 * wave(t, 0.25), 0), jaw=(0, 0, 20 + 12 * wave(2 * t)), feeler=(-18, 0, 12 * wave(2 * t)), lid=-12)
    return _gait(p, LEGS3, t, lambda i, side: i / 3 + 0.4 * (side == "R"), 26, 36)


# ─── The spider ──────────────────────────────────────────────────────────────

LEGS4 = [("leg" + k, "shin" + k) for k in "ABCD"]


def crawler_walk(t):
    p = dict(move=(0, 0, 0.014 * wave(2 * t)), body=(2 * wave(2 * t), 0, 2 * wave(t)), rump=(4 * wave(2 * t, 0.25), 0, -5 * wave(t, 0.1)),
             fang=(7 * wave(2 * t), 0, 0))
    return _gait(p, LEGS4, t, lambda i, side: 0.5 * ((i + (side == "R")) % 2) + 0.06 * i, 18, 22)


def crawler_idle(t):
    rear = keys(t, (0.45, 0), (0.55, 1), (0.72, 1), (0.82, 0))
    p = dict(move=(0, 0, 0.010 * wave(2 * t)), body=(-13 * rear, 0, 0), rump=(5 * wave(2 * t, 0.2) - 6 * rear, 0, 3 * wave(t)),
             head=(-6 * rear, 0, 13 * wave(t) * (1 - rear)), fangL=(22 * wave(6 * t) * rear, 0, 10 * rear), fangR=(-22 * wave(6 * t) * rear, 0, 10 * rear))
    for side, sign in (("L", 1), ("R", -1)):            # the front pair raised to threaten
        p["legA" + side] = (0, sign * (-44 * rear + 5 * rear * wave(5 * t)), sign * -24 * rear)
        p["shinA" + side] = (0, sign * -26 * rear, 0)
    return p


def crawler_flail(t):
    p = dict(body=(6 * wave(t), 8 * wave(t, 0.25), 0), fang=(20 * wave(2 * t), 0, 0), rump=(12, 0, 8 * wave(t)))
    return _gait(p, LEGS4, t, lambda i, side: i / 4 + 0.4 * (side == "R"), 22, 38)


# ─── The toad ────────────────────────────────────────────────────────────────

def _toad(p, y=0.0, z=0.0, pitch=0.0):
    for side in "LR":
        rig.load("toad").leg(p, side, (0, y, z), pitch)
    return p


def toad_hop(t):
    up = keys(t, (0, -0.02), (0.14, -0.035), (0.30, 0.05), (0.54, 0.17), (0.82, 0.01), (0.92, -0.03), (1, -0.02))
    y = keys(t, (0, 0), (0.24, 0.24), (0.50, 0.27), (0.76, -0.14), (0.84, -0.16), (1, 0))
    z = keys(t, (0, 0), (0.16, 0.01), (0.28, 0.08), (0.54, 0.17), (0.78, 0.03), (0.84, 0), (1, 0))
    pitch = keys(t, (0, 0), (0.24, 38), (0.46, 58), (0.74, -8), (0.84, 0), (1, 0))
    lean = keys(t, (0, 0), (0.12, 5), (0.30, -20), (0.58, -5), (0.82, 12), (1, 0))
    reach = keys(t, (0, 0), (0.12, 14), (0.30, 34), (0.60, -36), (0.82, -18), (1, 0))
    p = dict(move=(0, 0, up), body=lean, head=-0.5 * lean, arm=(reach, 0, 0), hand=(-0.5 * reach, 0, 0),
             throat=-10 * bump(t, 0.82, 1), lid=50 * bump(t, 0.10, 0.26))
    return _toad(p, y, z, pitch)


def toad_idle(t):
    gulp = keys(t, (0.52, 0), (0.60, 1), (0.74, 1), (0.82, 0))
    puff = 0.5 + 0.5 * wave(3 * t)
    p = dict(move=(0, 0, 0.007 * wave(t)), body=-4 * gulp, head=(-13 * gulp, 0, 9 * wave(t) * (1 - gulp)), jaw=22 * gulp,
             throat=(16 * puff * (1 - gulp), 0, 0), lidL=(56 * max(bump(t, 0.10, 0.18), bump(t, 0.40, 0.47)), 0, 0),
             lidR=(56 * max(bump(t, 0.13, 0.21), bump(t, 0.40, 0.47)), 0, 0))
    return _toad(p)


def toad_flail(t):
    p = dict(body=(-10 + 5 * wave(t), 6 * wave(t, 0.25), 0), jaw=17, armL=(-40 + 36 * wave(t), 0, 25), armR=(-40 - 36 * wave(t), 0, -25), lid=-16, move=(0, 0, 0.08))
    for side, s in (("L", 1), ("R", -1)):
        rig.load("toad").leg(p, side, (0, 0.14 + 0.08 * s * wave(t), 0.06), 48)
    return p


# ─── The golem ───────────────────────────────────────────────────────────────

def golem_walk(t):
    s = wave(t)
    down = abs(wave(t, 0.25))
    p = dict(move=(0.018 * wave(t, 0.25), 0, 0.022 * (1 - down) - 0.006), hips=(4, 5 * wave(t, 0.25), 9 * s), chest=(4 + 3 * wave(2 * t), -7 * wave(t, 0.25), -19 * s),
             head=(-5, 3 * wave(t, 0.25), 10 * s), armL=(33 * s, 0, 0), armR=(-33 * s, 0, 0), fistL=(-18 + 12 * s, 0, 0), fistR=(-18 - 12 * s, 0, 0))
    p["legL"], p["legR"] = (-30 * s, 0, 0), (30 * s, 0, 0)
    return p


def golem_idle(t):
    beat = keys(t, (0.45, 0), (0.52, 1), (0.60, 1), (0.80, 1), (0.88, 0))
    pound = beat * wave(6 * t)
    return dict(move=(0, 0, 0.008 * wave(t)), chest=(-8 * beat + 2 * wave(t), 0, 6 * wave(t) * (1 - beat)), head=(-12 * beat, 0, 17 * wave(t, 0.1) * (1 - beat)),
                jaw=17 * beat, armL=(-46 * beat + 16 * pound, 0, 0), armR=(-46 * beat - 16 * pound, 0, 0),
                fistL=(-64 * beat + 16 * pound, 0, -38 * beat), fistR=(-64 * beat - 16 * pound, 0, 38 * beat))


def golem_flail(t):
    s = wave(t)
    return dict(chest=(-8, 9 * s, 0), head=(-12, 0, 0), jaw=20, armL=(-118 + 32 * s, 0, 0), armR=(-118 - 32 * s, 0, 0), fist=(-24, 0, 0),
                legL=(26 * s, 0, 0), legR=(-26 * s, 0, 0))


# ─── The robot ───────────────────────────────────────────────────────────────

def _rover(p, left, right):
    for side, f in (("L", left), ("R", right)):
        rig.load("rover").leg(p, side, (0,) + f[:2], f[2], bones=("leg", "shin", "foot"), forward=False)
    return p


def rover_walk(t):
    def foot(s):
        s %= 1.0
        return (keys(s, (0, -0.13), (0.5, 0.13), (1, -0.13)), 0.085 * bump(s, 0.5, 1.0), keys(s, (0, 0), (0.42, 0), (0.62, 24), (0.86, -10), (1, 0)))
    s = wave(t, 0.25)
    p = dict(move=(0, 0, -0.022 + 0.014 * wave(2 * t, 0.1)), body=(5, 3 * wave(t), 5 * s), head=(-4 + 3 * wave(2 * t, 0.2), 0, -5 * s), dish=(9 * wave(2 * t), 0, 0),
             armL=(24 * s, 0, 0), armR=(-24 * s, 0, 0), foreL=(9 * s, 0, 0), foreR=(-9 * s, 0, 0))
    return _rover(p, foot(t), foot(t + 0.5))


def rover_idle(t):
    scan = keys(t, (0, 0), (0.10, 42), (0.24, 42), (0.36, -42), (0.50, -42), (0.60, 0), (1, 0))
    grab = keys(t, (0.62, 0), (0.70, 1), (0.88, 1), (0.95, 0))
    p = dict(move=(0, 0, -0.012 + 0.005 * wave(2 * t)), head=(5 * bump(t, 0.6, 1), 0, scan), body=(0, 0, 0.18 * scan), dish=(0, 0, 0),
             arm=(-26 * grab, 0, 0), fore=(-12 * grab, 0, 0), claw=(0, 24 * grab * wave(9 * t), 0))
    return _rover(p, (0, 0, 0), (0, 0, 0))


def rover_flail(t):
    s = wave(t)
    p = dict(move=(0, 0, 0.06), body=(-8, 7 * s, 0), head=(-12, 0, 20 * wave(2 * t)), armL=(-110 + 45 * s, 0, 0), armR=(-110 - 45 * s, 0, 0))
    return _rover(p, (0.09 * s, 0.10, 20), (-0.09 * s, 0.10, 20))


# ─── The launcher ────────────────────────────────────────────────────────────

def turret_hover(t, tilt=11):
    return dict(move=(0, 0, 0.022 * wave(t)), body=(tilt + 2 * wave(t, 0.2), 3 * wave(t, 0.35), 0), gun=(-tilt * 0.6, 0, 0), fin=(0, 13 * wave(t, 0.1) - tilt, 0))


def turret_idle(t):
    aim = keys(t, (0, 0), (0.14, 30), (0.34, 30), (0.50, -30), (0.70, -30), (0.84, 0), (1, 0))
    kick = keys(t, (0.24, 0), (0.26, 1), (0.34, 0)) + keys(t, (0.60, 0), (0.62, 1), (0.70, 0))
    p = turret_hover(2 * t, 0)
    p["gun"] = (-15 * kick, 0, aim)
    p["body"] = (-5 * kick, 0, 0.3 * aim)
    return p


def turret_flail(t):
    return dict(body=(12 * wave(t), 14 * wave(t, 0.25), 0), gun=(0, 0, 40 * wave(t)), fin=(0, 30 * wave(2 * t), 0))


# ─── All of them ─────────────────────────────────────────────────────────────

SHAPES = {"beetle": (beetle_walk, beetle_idle, beetle_flail), "toad": (toad_hop, toad_idle, toad_flail),
          "crawler": (crawler_walk, crawler_idle, crawler_flail), "golem": (golem_walk, golem_idle, golem_flail),
          "rover": (rover_walk, rover_idle, rover_flail), "turret": (turret_hover, turret_idle, turret_flail)}


def clips(name):
    walk, idle, flail = SHAPES[name]
    return [("WALK_FORWARD", 14, 60, walk), ("WALK_BACKWARD", 14, 60, walk)] + [(s, 14, 60, walk) for s in STAIRS] + [
        ("TURN_LEFT", 14, 60, walk), ("TURN_RIGHT", 14, 60, walk),
        ("STAND", 32, 11, idle, "c"), ("IDLE1", 32, 11, idle, "c"),
        ("ICE", 8, 14, flail, "c"), ("SLIDE", 8, 14, flail, "c"), ("FALL", 8, 14, flail, "c"), ("JUMP", 8, 14, flail, "c"), ("GLUE", 8, 14, flail, "c")]


def shape(name):
    r = rig.load(name)
    return lambda **pose: r.mesh(pose)


# ─── Bridges: a cell opening out, t from shut to flat ────────────────────────

def fern(t):
    """Unrolls like a new frond, a link at a time, with a little spring."""
    p = {}
    for i in range(4):
        k = keys(t, (0.16 * i, 0), (0.16 * i + 0.36, 1.10), (0.16 * i + 0.52, 1))
        p["seg%d" % i] = -(98 if i else 74) * (1 - k)
    return p


def slabs(t):
    """Hangs, and is hauled up straight by its chains."""
    p = {}
    for i in range(4):
        k = keys(t, (0.10 * (3 - i), 0), (0.10 * (3 - i) + 0.55, 1.06), (0.10 * (3 - i) + 0.70, 1))
        p["seg%d" % i] = (84 if i == 0 else 10 * (-1) ** i) * (1 - k)
    return p


def deck(t):
    """Unfolds, link over link."""
    p = {}
    for i in range(4):
        k = keys(t, (0.14 * i, 0), (0.14 * i + 0.50, 1))
        p["seg%d" % i] = -(90 if i == 0 else 176 * (-1) ** i) * (1 - k)
    return p


BRIDGES = {"Meadow": ("fern", fern), "Cavern": ("slabs", slabs), "Orbit": ("deck", deck)}


def bridge(w, frames=16):
    name, pose = BRIDGES[w.kind]
    r = rig.load(name)
    return [r.mesh(pose(i / frames)) for i in range(frames + 1)]


# ─── Scenery that moves ──────────────────────────────────────────────────────

def windmill(frames=24):
    """A quarter turn, which the four sails make a loop of."""
    r = rig.load("windmill")
    return [r.mesh({"sails": (0, 90 * i / frames, 0)}) for i in range(frames)]


def swaying(name, bone, frames=20, much=2.2):
    """A tree in the wind."""
    r = rig.load(name)
    return [r.mesh({bone: (much * wave(i / frames), 0.8 * much * wave(i / frames, 0.3), 0)}) for i in range(frames)]


def crane(frames=32):
    """A loading arm at work: round to one side, down, up and back."""
    r = rig.load("crane")

    def pose(t):
        reach = 0.5 - 0.5 * math.cos(4 * math.pi * t)           # down twice a round
        return {"base": (0, 0, 70 * wave(t)), "arm": (14 * reach, 0, 0), "fore": (24 * reach, 0, 0), "grab": (-38 * reach, 0, 0)}
    return [r.mesh(pose(i / frames)) for i in range(frames)]
