"""The player's animations: poses of the sculpted roo (rig.py, tools/sculpt).

A step crosses a cell while its clip plays once, so a planted foot slides back
through the clip exactly as fast as the roo moves on: feet() is given places on
the ground, and the legs are bent to reach them.
"""
import math

from . import rig
from .rig import keys

TAU = 2 * math.pi


def wave(t, at=0.0):
    return math.sin(TAU * (t + at))


def body():
    return rig.load("roo")


def _feet(pose, left, right=None):
    """Each foot as (x, y, z, pitch): moved from its standing place."""
    for side, f in (("L", left), ("R", right or left)):
        body().leg(pose, side, (f[0], f[1], f[2]), f[3])
    return pose


def _nod(pose, bone):
    a = pose.get(bone, 0)
    return a[0] if isinstance(a, tuple) else a


def _tail(pose, lift, wag=0.0, curl=0.0):
    """lift raises it at the root, whatever the hips do; the tip follows."""
    for i, k in enumerate((1.0, 0.7, 0.8, 1.0)):
        pose["tail%d" % (i + 1)] = ((lift - _nod(pose, "hips")) if i == 0 else curl * k, 0, wag * k)
    return pose


def _look(pose, nod=0.0, yaw=0.0, tilt=0.0):
    """The head held level against the body's lean, then turned."""
    lean = sum(_nod(pose, b) for b in ("hips", "spine", "chest"))
    pose["neck"] = (-lean * 0.45 + nod * 0.4, tilt * 0.4, yaw * 0.4)
    pose["head"] = (-lean * 0.45 + nod * 0.6, tilt * 0.6, yaw * 0.6)
    return pose


def stand(t):
    """Breathing, the tail stirring, an ear, a blink."""
    b = wave(t)
    p = dict(move=(0, 0, 0.004 * b), chest=-1.6 * b, spine=0.8 * b, arm=2.5 * b, fore=-2 * b,
             earL=(0, 5 * keys(t, (0.30, 0), (0.36, 1), (0.42, 0)), 0), lid=0)
    p["lid"] = 52 * keys(t, (0.62, 0), (0.67, 1), (0.74, 0))
    _tail(p, 0, 5 * wave(t, 0.2))
    return _feet(_look(p, 1.2 * wave(t, 0.1)), (0, 0, 0, 0))


def _bound(t, high=0.20, lean=0.0, reach=0.18, way=1.0):
    """One hop of a stride: down on both feet, thrown up and on, and down."""
    up = keys(t, (0, -0.040), (0.10, -0.050), (0.24, 0.03), (0.52, high), (0.84, 0.01), (1, -0.040))
    air = keys(t, (0.16, 0), (0.45, 1), (0.70, 0.7), (0.90, 0))
    p = dict(move=(0, 0, up),
             hips=lean + keys(t, (0, 14), (0.10, 20), (0.28, 27), (0.58, 12), (0.84, 3), (1, 14)),
             spine=keys(t, (0, 7), (0.10, 10), (0.30, -6), (0.60, 2), (0.86, 5), (1, 7)),
             chest=keys(t, (0, 3), (0.10, 5), (0.30, -5), (0.70, 0), (1, 3)),
             arm=keys(t, (0, 6), (0.14, 16), (0.42, -34), (0.74, -20), (1, 6)),
             fore=keys(t, (0, 0), (0.14, 8), (0.46, -28), (0.80, -8), (1, 0)),
             hand=keys(t, (0, 0), (0.36, 22), (0.66, -14), (1, 0)),
             ear=keys(t, (0, 6), (0.08, 12), (0.28, -34), (0.55, -14), (0.86, 16), (1, 6)),
             eartip=keys(t, (0, 14), (0.12, 10), (0.34, -30), (0.62, -10), (0.94, 22), (1, 14)),
             lid=-10 * air)
    # The tail counters the legs, a beat behind.
    _tail(p, keys(t, (0, 6), (0.14, 14), (0.36, -12), (0.66, 4), (0.90, 20), (1, 6)), 0,
          keys(t, (0, 4), (0.20, 10), (0.46, -9), (0.76, 2), (0.96, 12), (1, 4)))
    # Planted to 0.2, then drawn up under it and thrown forward to land.
    y = way * keys(t, (0, 0.0), (0.20, 0.20), (0.42, 0.24), (0.62, 0.02), (0.84, -reach + 0.02), (1, 0.0))
    z = keys(t, (0, 0.0), (0.10, 0.005), (0.20, 0.075), (0.42, high + 0.02), (0.64, high * 0.95), (0.84, 0.018), (0.90, 0), (1, 0.0))
    pitch = keys(t, (0, 0), (0.08, 2), (0.20, 34), (0.40, 66), (0.64, 8), (0.82, -14), (0.91, 0), (1, 0))
    toes = keys(t, (0, 0), (0.08, 0), (0.18, -32), (0.32, 12), (0.6, 0), (1, 0))
    p["toes"] = toes
    return _feet(_look(p, keys(t, (0, 4), (0.12, 8), (0.36, -8), (0.70, 2), (1, 4))), (0, y, z, pitch))


def hop(t):
    return _bound(t)


def hop_up(t):
    """Up a stair: a bigger spring, the nose up."""
    p = _bound(t, 0.27, 5, 0.20)
    return _look(p, -10 * math.sin(math.pi * t))


def hop_down(t):
    """Down a stair: a drop, the arms out for it and the eyes on the step."""
    p = _bound(t, 0.13, -6, 0.16)
    a = math.sin(math.pi * t)
    p["arm"] = (p["arm"], -34 * a, 0)
    return _look(p, 13 * a)


def back(t):
    """Backwards: two short shuffles, up on the tail, a look over the shoulder."""
    p = dict(move=(0, 0, 0.045 * abs(wave(t))), hips=-7 + 3 * wave(2 * t), spine=-3, arm=(-22 + 6 * wave(2 * t), 0, 0),
             fore=-14, ear=-10 + 6 * wave(2 * t, 0.2), eartip=8 * wave(2 * t, 0.1))
    _tail(p, 1, 3 * wave(t), 2)

    def foot(s):                                # down, back it goes with the ground, lifted and set behind
        s %= 1.0
        return (0, keys(s, (0, 0.11), (0.5, -0.11), (1, 0.11)), keys(s, (0.5, 0), (0.75, 0.075), (1, 0)), keys(s, (0.5, 0), (0.7, 24), (1, 0)))
    _look(p, 2, 26 * math.sin(math.pi * t))
    return _feet(p, foot(t), foot(t + 0.5))


def _spin(way):
    def clip(t):
        a = math.sin(math.pi * t)
        p = dict(move=(0, 0, 0.09 * a - 0.02 * (1 - a) * 4 * t * (1 - t)), hips=9 * a, spine=(4 * a, 0, way * 9 * a), chest=(0, 0, way * 9 * a),
                 arm=(-22 * a, -30 * a, 0), fore=-14 * a, ear=(-14 * wave(t), 0, 0), eartip=-20 * wave(t, -0.1))
        _tail(p, 10 * a, -way * 17 * a, 4 * a)
        _look(p, 0, way * 16 * a)               # the head leads
        z = 0.09 * max(0.0, math.sin(math.pi * min(1, max(0, (t - 0.12) / 0.76))))
        return _feet(p, (0, 0.03 * a, z, 26 * a))
    return clip


def idle(t):
    """Waiting: looks about, scratches its chest, taps a foot, sighs."""
    yaw = keys(t, (0, 0), (0.08, 34), (0.20, 34), (0.30, -32), (0.40, -32), (0.48, 0), (1, 0))
    scratch = keys(t, (0.46, 0), (0.54, 1), (0.70, 1), (0.78, 0))
    tap = keys(t, (0.76, 0), (0.80, 1), (0.94, 1), (0.98, 0))
    rub = scratch * wave(t * 22)
    p = dict(move=(0, 0, 0.004 * wave(2 * t)), hips=(-3 * scratch, 0, 0), spine=(0, 0, yaw * 0.12), chest=(-4 * scratch, 0, yaw * 0.15),
             armR=(-6 * scratch, 30 * scratch, 0), foreR=(-52 * scratch + 13 * rub, 0, 34 * scratch), handR=(16 * rub, 0, 0),
             earL=(keys(t, (0.10, 0), (0.14, 24), (0.18, 0)), 0, 0), earR=(keys(t, (0.31, 0), (0.35, 24), (0.39, 0)), 0, 0),
             eartip=8 * wave(3 * t), lid=52 * max(keys(t, (0.04, 0), (0.06, 1), (0.09, 0)), keys(t, (0.24, 0), (0.26, 1), (0.29, 0)),
                                                  keys(t, (0.48, 0), (0.56, 0.62), (0.70, 0.62), (0.76, 0))))
    _tail(p, 1, 9 * wave(2 * t))
    _look(p, 7 * scratch - 3 * tap, yaw, 9 * scratch)
    toe = tap * max(0.0, wave(t * 24))
    return _feet(p, (0, 0, 0.012 * toe, -13 * toe), (0, 0, 0, 0))


def leap(t):
    """Off a spring: stretched long, reaching up, the ears streaming."""
    f = wave(t)
    p = dict(move=(0, 0, 0.05), hips=-20, spine=-7, chest=-9 + 2 * f, arm=(-128 + 5 * f, 0, 10), fore=48 - 6 * f, hand=8,
             ear=-34 + 5 * f, eartip=-24 + 13 * wave(t, 0.25), lid=-12)
    _tail(p, -26, 3 * f, -5 + 3 * wave(t, 0.3))
    return _feet(_look(p, -22), (0, 0.10, 0.02 + 0.012 * f, 62 + 6 * f), (0, 0.06, 0.05 - 0.012 * f, 56 - 6 * f))


def fall(t):
    """Paddling at the air."""
    p = dict(move=(0, 0, 0.10), hips=(12, 5 * wave(t), 0), spine=6, armL=(-60 + 50 * wave(t), -40, 34), armR=(-60 - 50 * wave(t), -40, 34),
             fore=26 + 18 * wave(2 * t), ear=20 + 5 * wave(2 * t), eartip=26 + 14 * wave(2 * t, 0.25), lid=-14)
    _tail(p, 48, 14 * wave(t, 0.2), 9)
    return _feet(_look(p, 12), (0.02, 0.11 * wave(t), 0.13 + 0.05 * wave(t, 0.25), 20 + 26 * wave(t)),
                 (-0.02, -0.11 * wave(t), 0.13 - 0.05 * wave(t, 0.25), 20 - 26 * wave(t)))


def glue(t):
    """Stuck: heaves upward and is pulled back, feet fast to the floor."""
    pull = keys(t, (0, 0), (0.12, -0.5), (0.42, 1), (0.62, 0.92), (0.70, -0.3), (0.80, 0.14), (0.90, 0), (1, 0))
    p = dict(move=(0, 0, 0.052 * pull), hips=10 - 13 * pull, spine=-7 * pull, chest=(-5 * pull, 0, 5 * wave(4 * t) * max(0, pull)),
             arm=(20 - 62 * pull, -24 * abs(pull), 12 * abs(pull)), fore=-8 + 22 * pull, ear=-14 * pull, eartip=-22 * pull, lid=34 * max(0, pull))
    _tail(p, 5 + 12 * max(0, pull), 5 * wave(2 * t))
    return _feet(_look(p, -10 * pull, 0, 5 * wave(t)), (0, 0, 0, 0))


def ice(t):
    """Both feet sliding, the arms out and wheeling, the tail for balance."""
    s = wave(t)
    p = dict(move=(0.012 * s, 0.02, -0.035), hips=(-7 + 5 * wave(t, 0.25), 6 * s, 0), spine=(5, -4 * s, 0),
             armL=(-8 + 20 * wave(t), -66 + 16 * s, 0), armR=(-8 + 20 * wave(t, 0.5), -66 - 16 * s, 0), fore=38, ear=-12 + 8 * s,
             eartip=-10 + 12 * wave(t, 0.2), lid=-14)
    _tail(p, 22, -13 * s, 5)
    return _feet(_look(p, 3, 5 * s, -5 * s), (0.02, -0.05 + 0.035 * s, 0, -4), (-0.02, -0.05 - 0.035 * s, 0, -4))


def slide(t):
    """Sat back on its tail, feet up in front and arms in the air."""
    s = wave(t)
    p = dict(move=(0, 0.03, -0.165), hips=-20 + 2 * s, spine=9, chest=6, armL=(-138 + 12 * s, 0, 24), armR=(-138 - 12 * s, 0, 24),
             fore=46, hand=12 * s, ear=-30 + 5 * s, eartip=-24 + 12 * wave(t, 0.25), lid=-8)
    _tail(p, 30, 4 * s, -3)
    return _feet(_look(p, -5, 0, 5 * s), (0.01, -0.17, 0.085 + 0.012 * s, -34), (-0.01, -0.17, 0.085 - 0.012 * s, -34))


def glide(t):
    """Hung from the glider by both hands, the legs trailing."""
    s = wave(t)
    p = dict(move=(0, 0, 0.09), hips=(11 + 3 * wave(t, 0.3), 5 * s, 0), spine=-5, chest=-9, arm=(-150, 0, 14), fore=48, hand=12,
             ear=-18 + 4 * s, eartip=-14 + 9 * wave(2 * t))
    _tail(p, 14 + 4 * wave(t, 0.4), 7 * wave(t, 0.2), 3)
    return _feet(_look(p, 9, 13 * wave(t, 0.15)), (0, 0.13 + 0.03 * s, 0.09, 44 + 9 * s), (0, 0.15 - 0.03 * s, 0.07, 52 - 9 * s))


def ghost(t):
    """Drifting up, hands together, eyes shut."""
    s = wave(t)
    p = dict(move=(0, 0, 0.13 + 0.03 * s), hips=(4, 3 * wave(t, 0.25), 0), arm=(-34, 16, 0), fore=(-30, 0, 24), ear=-12 + 5 * s, eartip=-14 + 8 * wave(t, 0.7), lid=54)
    _tail(p, -8, 10 * wave(t, 0.1), 7 * wave(t, 0.3))
    return _feet(_look(p, 9), (0, 0.05, 0.10 + 0.02 * s, 48), (0, 0.08, 0.08 + 0.02 * s, 56))


# Those the game holds at one phase run on the clock ("c", src/gfx/ani.h).
CLIPS = [("STAND", 24, 9, stand, "c"), ("WALK_FORWARD", 14, 60, hop), ("WALK_BACKWARD", 12, 60, back)] \
    + [(s, 14, 60, hop_up) for s in ("FIELD_STAIR_UP", "STAIR_STAIR_UP", "STAIR_FIELD_UP")] \
    + [(s, 14, 60, hop_down) for s in ("FIELD_STAIR_DOWN", "STAIR_STAIR_DOWN", "STAIR_FIELD_DOWN")] + [
    ("TURN_LEFT", 8, 60, _spin(1)), ("TURN_RIGHT", 8, 60, _spin(-1)),
    ("IDLE1", 48, 8, idle, "c"), ("JUMP", 6, 14, leap, "c"), ("FALL", 10, 16, fall, "c"), ("GLUE", 14, 12, glue, "c"),
    ("ICE", 10, 14, ice, "c"), ("SLIDE", 8, 14, slide, "c"), ("PARAGLIDE", 12, 9, glide, "c"), ("GHOST", 12, 8, ghost, "c")]


def worn(mesh, bone="head"):
    """A thing fixed to a bone, as a shape that follows the roo's poses."""
    def shape(**pose):
        m = body().matrices(pose)[bone]
        return [(rig._apply(m, p), tuple(sum(m[i][j] * n[j] for j in range(3)) for i in range(3)), uv) for p, n, uv in mesh]
    return shape


def shape(**pose):
    return body().mesh(pose)
