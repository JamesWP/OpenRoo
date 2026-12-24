"""The animated models: the player and the foes.

Each is a function of a pose that returns a mesh, and a list of animations,
(keyword, frames, fps, pose at t in 0..1).  build() runs them into one model's
frames and the .ani table that names them (src/gfx/ani.h).  Frame 0 is the
standing pose, drawn when nothing plays.

A pose's end is kept as an extra frame: the game plays a range by a phase that
can touch 1 (AnimSlot::frameAtPhase).
"""
import math

from .materials import (BELLY, CLOTH, DARK, ENERGY, FUR, GLOW, GOLD, METAL, ROCK, SHELL, SKIN, WHITE)
from .mesh import ball, block, facet, lathe, limb, mirrored, move, size, skin, torus, turn

TAU = 2 * math.pi


def wave(t, at=0.0):
    return math.sin(TAU * (t + at))


def build(shape, clips):
    """(frames, .ani bytes) of shape(**pose) over clips."""
    frames, seen, lines = [shape()], {}, []
    for word, count, fps, pose in clips:
        if pose not in seen:
            seen[pose] = (len(frames), count)
            frames += [shape(**pose(i / count)) for i in range(count + 1)]
        first, count = seen[pose]
        lines.append("%s\t%d\t%d\t%d" % (word, first, count, fps))
    return frames, ("// name first count fps\r\n" + "\r\n".join(lines) + "\r\n").encode("ascii")


STAIRS = ("FIELD_STAIR_UP", "FIELD_STAIR_DOWN", "STAIR_STAIR_UP", "STAIR_STAIR_DOWN",
          "STAIR_FIELD_UP", "STAIR_FIELD_DOWN")


# ─── The player: a kangaroo ──────────────────────────────────────────────────

HEAD = (0.0, -0.10, 0.60)     # the neck, which the head and what it wears turn about


def _roo_place(mesh, hop, lean, squash, roll, spin, neck=None):
    """A part from the standing body into the pose; neck is the head's own
    (nod, look), or None for the body."""
    if neck:
        mesh = turn(turn(mesh, "x", neck[0], HEAD), "z", neck[1], HEAD)
    mesh = turn(mesh, "x", lean, (0, 0.05, 0.25))
    if squash != 1.0:
        mesh = size(mesh, 1 / math.sqrt(squash), 1 / math.sqrt(squash), squash)
    return move(turn(turn(mesh, "y", roll), "z", spin), z=hop)


def roo(hop=0.0, lean=0.0, squash=1.0, roll=0.0, spin=0.0, nod=0.0, look=0.0, leg=0.0, arm=20.0,
        out=0.0, tail=0.0, ear=0.0, sit=0.0):
    """leg swings both legs (a kangaroo's go together), arm raises the arms
    forward and out sideways, tail lifts, ear folds, sit draws the legs in."""
    fur, belly = lambda m: skin(m, FUR), lambda m: skin(m, BELLY)
    body = fur(move(turn(ball(0.150, 0.155, 0.23, 9, 6), "x", 14), 0, 0.03, 0.36))
    body += belly(move(turn(ball(0.115, 0.10, 0.175, 8, 5), "x", 14), 0, -0.055, 0.34))
    body += skin(move(turn(torus(0.10, 0.028, 12, 5), "x", 12), 0, -0.07, 0.535), CLOTH)   # a scarf
    lift = 0.10 + 0.30 * tail
    body += fur(limb([(0, 0.13, 0.26), (0, 0.27, 0.14 + lift * 0.4), (0, 0.42, 0.06 + lift * 0.8),
                      (0, 0.56, 0.05 + lift * 1.3)], [0.085, 0.062, 0.042, 0.024]))
    hip = (0.12, 0.05, 0.26)
    thigh = fur(move(ball(0.075, 0.12, 0.125, 7, 4), hip[0], hip[1] - 0.02, hip[2] - 0.03))
    shin = fur(limb([(0.13, 0.08, 0.17), (0.13, 0.11 - 0.05 * sit, 0.06)], [0.045, 0.035], 5))
    foot = fur(limb([(0.13, 0.12, 0.035), (0.135, -0.04, 0.035), (0.14, -0.17, 0.03)], [0.034, 0.042, 0.032], 5))
    one = turn(thigh + turn(shin + foot, "x", -leg * 0.6, (0.13, 0.08, 0.17)), "x", leg, hip)
    if sit:
        one = move(turn(one, "x", 70 * sit, hip), z=-0.06 * sit)
    body += mirrored(one)
    shoulder = (0.105, -0.04, 0.47)
    arm_ = fur(limb([shoulder, (0.15, -0.09, 0.40), (0.135, -0.16, 0.36)], [0.036, 0.030, 0.026], 5))
    arm_ += skin(move(ball(0.034, seg=5, rings=3), 0.132, -0.175, 0.355), DARK)
    body += mirrored(turn(turn(arm_, "x", -arm + 20, shoulder), "y", -out, shoulder))

    head = fur(move(ball(0.105, 0.115, 0.105, 9, 6), 0, -0.12, 0.68))
    head += fur(limb([(0, -0.17, 0.665), (0, -0.265, 0.635)], [0.072, 0.047], 8))
    head += skin(move(ball(0.030, 0.022, 0.022, 6, 4), 0, -0.312, 0.648), DARK)
    head += belly(limb([(0, -0.18, 0.625), (0, -0.26, 0.61)], [0.050, 0.032], 6))
    eye = skin(move(ball(0.030, 0.024, 0.036, 6, 4), 0.062, -0.198, 0.715), WHITE)
    eye += skin(move(ball(0.017, 0.014, 0.023, 5, 3), 0.066, -0.216, 0.715), DARK)
    ear_ = fur(move(turn(ball(0.036, 0.020, 0.105, 6, 4), "y", 14), 0.075, -0.075, 0.845))
    ear_ += belly(move(turn(ball(0.022, 0.012, 0.080, 5, 4), "y", 14), 0.076, -0.088, 0.845))
    head += mirrored(eye + turn(ear_, "x", -ear, (0.06, -0.07, 0.76)))
    return _roo_place(body, hop, lean, squash, roll, spin) + \
        _roo_place(head, hop, lean, squash, roll, spin, (nod, look))


def _worn(parts):
    """Something on the player's head, moving as the head does."""
    def shape(hop=0.0, lean=0.0, squash=1.0, roll=0.0, spin=0.0, nod=0.0, look=0.0, **_):
        return _roo_place(parts, hop, lean, squash, roll, spin, (nod, look))
    return shape


def straw_hat():
    m = skin(lathe([(0.23, 0.0), (0.225, 0.012), (0.11, 0.025), (0.10, 0.10), (0.06, 0.13), (0.0, 0.135)], 14), GOLD)
    m += skin(move(torus(0.105, 0.014, 14, 5), z=0.04), CLOTH)
    return _worn(turn(move(m, 0, -0.115, 0.752), "x", 8, HEAD))


def miner_hat():
    m = skin(lathe([(0.135, 0.0), (0.125, 0.02), (0.112, 0.03), (0.10, 0.075), (0.06, 0.11), (0.0, 0.12)], 14), GOLD)
    m += skin(move(turn(lathe([(0.0, 0), (0.035, 0), (0.042, 0.03), (0.0, 0.032)], 10), "x", 90), 0, -0.095, 0.05), GLOW)
    return _worn(move(m, 0, -0.115, 0.748))


def space_helmet():
    """The collar; the glass is its own sphere, drawn blended."""
    return _worn(skin(move(torus(0.15, 0.03, 16, 6), 0, -0.14, 0.545), METAL)
                 + skin(move(limb([(0.17, -0.12, 0.72), (0.19, -0.12, 0.92)], [0.012, 0.012], 5), 0), METAL)
                 + skin(move(ball(0.025, seg=6, rings=4), 0.19, -0.12, 0.95), ENERGY))


def space_glass():
    return _worn(move(ball(0.215, 0.235, 0.205, 14, 9), 0, -0.165, 0.70))


def backpack():
    """The folded paraglider on its back, while it carries one."""
    m = skin(move(block(0.20, 0.10, 0.24, 0.03), 0, 0.20, 0.36), CLOTH) \
        + skin(move(turn(limb([(-0.13, 0, 0), (0.13, 0, 0)], [0.045, 0.045], 6), "z", 0), 0, 0.21, 0.63), GOLD)

    def shape(hop=0.0, lean=0.0, squash=1.0, roll=0.0, spin=0.0, **_):
        return _roo_place(m, hop, lean, squash, roll, spin)
    return shape


def _hop(t):
    up = max(0.0, math.sin(math.pi * min(1.0, t * 1.15)))
    return dict(hop=0.20 * up, lean=10 * math.sin(math.pi * t), leg=-38 * wave(t, 0.0) * 0.9, arm=20 + 25 * up,
                tail=0.5 * up, ear=26 * up - 8, squash=1 - 0.13 * max(0.0, wave(t, 0.6)) * (1 - up), nod=-6 * up)


def _shuffle(t):
    return dict(hop=0.09 * abs(wave(t * 0.5)), lean=-8, leg=22 * wave(t), arm=45, tail=0.2, ear=-10, nod=10)


ROO_CLIPS = [("WALK_FORWARD", 8, 16, _hop), ("WALK_BACKWARD", 8, 16, _shuffle)] \
    + [(s, 8, 16, _hop) for s in STAIRS] + [
    ("TURN_LEFT", 6, 15, turning := lambda t: dict(hop=0.10 * math.sin(math.pi * t), leg=-18 * math.sin(math.pi * t),
                                                   ear=12 * math.sin(math.pi * t), arm=35)),
    ("TURN_RIGHT", 6, 15, turning),
    ("IDLE1", 14, 14, lambda t: dict(look=38 * wave(t), nod=6 * wave(2 * t), ear=10 * wave(3 * t), tail=0.08 + 0.08 * wave(t),
                                     squash=1 + 0.012 * wave(2 * t))),
    ("IDLE2", 14, 14, lambda t: dict(arm=20 + 85 * math.sin(math.pi * t) + 8 * wave(4 * t), nod=-14 * math.sin(math.pi * t),
                                     hop=0.05 * abs(wave(2 * t)), ear=14 * wave(4 * t))),
    ("JUMP", 6, 15, lambda t: dict(squash=1.0 + 0.16 * math.sin(math.pi * t), arm=150, leg=-30, tail=-0.2, ear=34, nod=-18)),
    ("FALL", 6, 15, lambda t: dict(arm=130 + 30 * wave(t), out=50 + 20 * wave(t, 0.25), leg=24 * wave(t), roll=9 * wave(t),
                                   tail=0.9, ear=-38, nod=14)),
    ("GLUE", 8, 13, lambda t: dict(squash=0.94 + 0.12 * abs(wave(t)), lean=9 * wave(t), arm=70 + 30 * wave(t, 0.25), roll=5 * wave(t, 0.5))),
    ("ICE", 6, 12, lambda t: dict(out=62 + 14 * wave(t), arm=30, roll=7 * wave(t), lean=-7, tail=0.4, sit=0.12)),
    ("SLIDE", 6, 12, lambda t: dict(sit=0.8, hop=-0.10, lean=-14, arm=120 + 14 * wave(t), tail=0.6, ear=-28)),
    ("PARAGLIDE", 8, 10, lambda t: dict(arm=168, out=12, leg=14 * wave(t) - 14, roll=5 * wave(t), tail=0.1, ear=-22 + 5 * wave(2 * t))),
    ("GHOST", 8, 8, lambda t: dict(hop=0.12 + 0.05 * wave(t), out=30 + 14 * wave(t), arm=40, sit=0.25, nod=8, ear=-20)),
]


# ─── Foes ────────────────────────────────────────────────────────────────────

def beetle(t=0.0, walk=0.0, bite=0.0):
    """Meadow's catcher: a ground beetle, legs in two alternating threes."""
    m = skin(move(size(ball(0.25, 0.30, 0.21, 12, 7), 1), 0, 0.08, 0.27), SHELL)
    m += skin(move(ball(0.018, 0.30, 0.215, 4, 7), 0, 0.08, 0.275), DARK)       # the wing-case seam
    m += skin(move(ball(0.17, 0.13, 0.13), 0, -0.21, 0.24), DARK)
    eye = skin(move(ball(0.05, seg=8, rings=5), 0.085, -0.29, 0.31), WHITE) \
        + skin(move(ball(0.026, seg=6, rings=4), 0.092, -0.332, 0.315), DARK)
    jaw = turn(skin(limb([(0.05, -0.30, 0.20), (0.10, -0.39, 0.19), (0.03, -0.47, 0.18)], [0.028, 0.024, 0.010], 5), DARK),
               "z", -14 * bite, (0.05, -0.30, 0.2))
    m += mirrored(eye + jaw + skin(limb([(0.05, -0.28, 0.34), (0.13, -0.38, 0.47)], [0.010, 0.008], 4), DARK))
    for side in (1, -1):
        for i in range(3):
            phase = wave(t, 0.5 * ((i + (side < 0)) % 2)) * walk
            y = -0.10 + 0.17 * i
            leg = limb([(0.16, y, 0.20), (0.33, y, 0.27 + 0.05 * max(0, phase)), (0.40, y - 0.02, 0.015 + 0.08 * max(0, phase))],
                       [0.026, 0.022, 0.012], 5)
            leg = turn(leg, "z", 20 * wave(t, 0.25 + 0.5 * ((i + (side < 0)) % 2)) * walk, (0.16, y, 0.2))
            m += skin(leg if side > 0 else mirrored(leg)[len(leg):], DARK)
    return move(m, z=0.015 * abs(wave(t)) * walk)


def crawler(t=0.0, walk=0.0, bite=0.0):
    """Cavern's catcher: a crystal-backed spider."""
    m = skin(move(ball(0.19, 0.23, 0.17, 10, 6), 0, 0.17, 0.33), SHELL) + skin(move(ball(0.14, 0.14, 0.11), 0, -0.10, 0.27), DARK)
    for x, y, a, h in ((0, 0.16, 0, 0.24), (0.09, 0.10, 24, 0.17), (-0.09, 0.12, -24, 0.18), (0.04, 0.27, 14, 0.15)):
        m += skin(move(turn(lathe([(0.05, 0), (0.045, h * 0.6), (0.0, h)], 5, True), "y", a), x, y, 0.44), GLOW)
    for x, z, r in ((0.05, 0.33, 0.034), (0.10, 0.29, 0.022), (0.035, 0.27, 0.018)):
        m += skin(mirrored(move(ball(r, seg=6, rings=4), x, -0.21, z)), ENERGY)
    m += skin(mirrored(turn(limb([(0.04, -0.22, 0.21), (0.05, -0.29, 0.10)], [0.024, 0.008], 5), "x", 16 * bite, (0, -0.2, 0.2))), WHITE)
    for side in (1, -1):
        for i in range(4):
            on = 0.5 * ((i + (side < 0)) % 2)
            up = max(0.0, wave(t, on)) * walk
            leg = limb([(0.10, -0.12 + 0.05 * i, 0.27), (0.27, -0.12 + 0.05 * i, 0.46 + 0.05 * up), (0.41, -0.12 + 0.05 * i, 0.01 + 0.10 * up)],
                       [0.022, 0.020, 0.008], 5)
            leg = turn(leg, "z", -38 + 27 * i + 15 * wave(t, on + 0.25) * walk, (0.1, -0.12 + 0.05 * i, 0))
            m += skin(leg if side > 0 else mirrored(leg)[len(leg):], DARK)
    return move(m, z=0.02 * abs(wave(t)) * walk)


def rover(t=0.0, walk=0.0, bite=0.0):
    """Orbit's catcher: a two-legged security robot."""
    bob = 0.025 * abs(wave(t)) * walk
    m = skin(move(block(0.34, 0.26, 0.30, 0.05), 0, 0, 0.34 + bob), SHELL)
    m += skin(move(block(0.26, 0.05, 0.10, 0.02), 0, -0.14, 0.42 + bob), DARK)
    look = 0.07 * wave(t) * (1 - walk)
    m += skin(move(ball(0.034, 0.02, 0.034, 8, 5), look, -0.165, 0.47 + bob), ENERGY)
    m += skin(move(lathe([(0.06, 0), (0.06, 0.05), (0.03, 0.08), (0.0, 0.08)], 8), 0, 0.02, 0.64 + bob), METAL)
    m += skin(move(limb([(0, 0.04, 0.70), (0, 0.06, 0.84)], [0.010, 0.008], 4), z=bob), DARK)
    m += skin(move(ball(0.028, seg=6, rings=4), 0, 0.06, 0.87 + bob), GLOW)
    for side in (1, -1):
        s = side * wave(t) * walk
        leg = limb([(0.10, 0.02, 0.34), (0.12, 0.05, 0.20), (0.12, 0.0, 0.08)], [0.040, 0.034, 0.034], 5)
        leg += move(block(0.12, 0.20, 0.07, 0.02), 0.12, -0.03, 0.0)
        leg = move(turn(leg, "x", 26 * s, (0.1, 0.02, 0.34)), z=0.07 * max(0.0, wave(t, 0.25 if side > 0 else 0.75)) * walk)
        arm = limb([(0.20, 0, 0.56), (0.25, -0.03, 0.44), (0.24, -0.16, 0.40)], [0.038, 0.030, 0.028], 6)
        claw = limb([(0.21, -0.17, 0.40), (0.19, -0.27, 0.40)], [0.018, 0.010], 4) + limb([(0.27, -0.17, 0.40), (0.29, -0.27, 0.40)], [0.018, 0.010], 4)
        arm = move(turn(arm + claw, "x", -20 * s - 25 * bite, (0.2, 0, 0.56)), z=bob)
        part = leg + arm
        m += skin(part if side > 0 else mirrored(part)[len(part):], METAL)
    return m


def toad(t=0.0, walk=0.0, bite=0.0):
    """Meadow's thrower: a toad with a bomb-sized mouth."""
    up = max(0.0, math.sin(math.pi * t)) * walk
    puff = 1 + 0.10 * wave(t) * (1 - walk)
    m = skin(move(size(ball(0.27, 0.29, 0.20, 12, 7), 1, 1, 1 + 0.08 * up), 0, 0.05, 0.23), SKIN)
    m += skin(move(ball(0.21 * puff, 0.16 * puff, 0.13 * puff), 0, -0.13, 0.17), BELLY)
    m += skin(move(ball(0.20, 0.10, 0.018 + 0.05 * bite, 10, 4), 0, -0.21, 0.25), DARK)
    eye = skin(move(ball(0.075, seg=8, rings=5), 0.13, -0.12, 0.41), SKIN) \
        + skin(move(ball(0.055, 0.03, 0.055, 8, 5), 0.135, -0.175, 0.42), GOLD) \
        + skin(move(ball(0.035, 0.018, 0.016, 6, 4), 0.137, -0.20, 0.42), DARK)
    hind = limb([(0.20, 0.18, 0.18), (0.33, 0.08 + 0.20 * up, 0.16), (0.27, 0.25 + 0.25 * up, 0.03), (0.33, 0.02 + 0.36 * up, 0.025)],
                [0.08, 0.055, 0.035, 0.03], 6)
    fore = limb([(0.17, -0.12, 0.17), (0.25, -0.20, 0.10), (0.24, -0.29, 0.025)], [0.045, 0.035, 0.035], 6)
    wart = move(ball(0.035, seg=5, rings=3), 0.12, 0.10, 0.42) + move(ball(0.028, seg=5, rings=3), 0.18, 0.22, 0.35)
    m += mirrored(eye + skin(hind + fore + wart, SKIN))
    return move(turn(m, "x", -10 * up), z=0.16 * up)


def golem(t=0.0, walk=0.0, bite=0.0):
    """Cavern's thrower: a boulder of a thing with a furnace inside."""
    rough = lambda r, s: facet(ball(r, r * 0.92, r * s, 7, 4))
    sway = 7 * wave(t) * walk
    m = skin(move(rough(0.27, 1.0), 0, 0.03, 0.40), ROCK) + skin(move(rough(0.15, 0.8), 0, -0.10, 0.68), ROCK)
    m += skin(move(ball(0.13, 0.08, 0.10, 8, 5), 0, -0.20, 0.42), ENERGY)
    m += skin(mirrored(move(ball(0.028, 0.02, 0.018, 6, 4), 0.06, -0.225, 0.70)), ENERGY)
    for side in (1, -1):
        s = side * wave(t) * walk
        arm = move(rough(0.10, 1), 0.31, 0.02, 0.50) + move(rough(0.085, 1.2), 0.36, -0.04, 0.33) + move(rough(0.11, 0.9), 0.36, -0.08, 0.17)
        arm = turn(turn(arm, "x", -26 * s - 100 * bite * (side > 0), (0.3, 0, 0.5)), "y", 0)
        leg = move(turn(move(rough(0.11, 0.9), 0.13, 0.0, 0.10), "x", 24 * s, (0.13, 0, 0.4)), z=0.04 * max(0.0, s))
        m += skin(arm + leg if side > 0 else mirrored(arm + leg)[len(arm + leg):], ROCK)
    return turn(m, "y", sway)


def turret(t=0.0, walk=0.0, bite=0.0):
    """Orbit's thrower: a hovering launcher."""
    z = 0.30 + 0.03 * wave(t)
    tilt = -9 * walk
    m = skin(lathe([(0.0, 0.0), (0.12, 0.02), (0.25, 0.12), (0.27, 0.17), (0.20, 0.25), (0.0, 0.31)], 14), SKIN)
    m += skin(move(torus(0.265, 0.026, 16, 6), z=0.155), METAL)
    m += skin(move(lathe([(0.10, -0.03), (0.12, 0.0), (0.10, 0.03)], 10), z=0.0), ENERGY)
    m += skin(turn(move(lathe([(0.075, 0), (0.075, 0.18), (0.095, 0.19), (0.095, 0.24), (0.06, 0.24), (0.05, 0.10), (0.0, 0.10)], 10),
                        0, 0, 0.12 - 0.05 * bite), "x", 62, (0, 0, 0.20)), DARK)
    m += skin(mirrored(move(ball(0.032, 0.02, 0.032, 6, 4), 0.13, -0.225, 0.19)), GLOW)
    for i in range(3):
        m += skin(turn(limb([(0.17, 0, 0.05), (0.27, 0, -0.10 - 0.02 * wave(t, i / 3))], [0.026, 0.014], 5), "z", 120 * i + 30), METAL)
    return move(turn(m, "x", tilt, (0, 0, 0.15)), z=z - 0.12)


def foe_clips(frames=10):
    step = lambda t: dict(t=t, walk=1.0)
    return [("WALK_FORWARD", frames, 24, step), ("WALK_BACKWARD", frames, 24, step)] + [(s, frames, 24, step) for s in STAIRS] + [
        ("TURN_LEFT", frames, 24, step), ("TURN_RIGHT", frames, 24, step),
        ("IDLE1", 12, 12, lambda t: dict(t=t, bite=max(0.0, wave(t)))),
        ("ICE", 1, 10, lambda t: dict(bite=0.5)), ("SLIDE", 1, 10, lambda t: dict(bite=0.5)),
        ("FALL", 6, 20, lambda t: dict(t=t, walk=1.0, bite=1.0)), ("JUMP", 1, 10, lambda t: dict(t=0.25, walk=1.0))]


FOES = {"Meadow": (beetle, toad), "Cavern": (crawler, golem), "Orbit": (rover, turret)}
HATS = {"Meadow": straw_hat, "Cavern": miner_hat, "Orbit": space_helmet}
