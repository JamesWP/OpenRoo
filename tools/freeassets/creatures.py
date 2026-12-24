"""The animated models: building them, and what the player wears.

Each is a function of a pose that returns a mesh, and a list of animations,
(keyword, frames, fps, pose at t in 0..1, and "c" for one run on the clock).
build() runs them into one model's frames and the .ani table that names them
(src/gfx/ani.h).  Frame 0 is the
standing pose, drawn when nothing plays.

A pose's end is kept as an extra frame: the game plays a range by a phase that
can touch 1 (AnimSlot::frameAtPhase).
"""
from . import roo
from .materials import CLOTH, DARK, ENERGY, GLOW, GOLD, METAL
from .mesh import ball, block, lathe, limb, mirrored, move, skin, torus, turn


def build(shape, clips):
    """(frames, .ani bytes) of shape(**pose) over clips."""
    frames, seen, lines = [shape()], {}, []
    for word, count, fps, pose, *flag in clips:
        if pose not in seen:
            seen[pose] = (len(frames), count)
            frames += [shape(**pose(i / count)) for i in range(count + (not flag))]
        first, count = seen[pose]
        lines.append("\t".join([word, str(first), str(count), str(fps)] + flag))
    return frames, ("// name first count fps\r\n" + "\r\n".join(lines) + "\r\n").encode("ascii")


# ─── What the roo wears ──────────────────────────────────────────────────────

# The roo itself is sculpted, and moves by roo.py.

HEAD = (0.0, -0.08, 0.635)     # the neck, about which a hat is tipped


def straw_hat():
    m = skin(lathe([(0.235, 0.012), (0.232, -0.002), (0.20, -0.004), (0.15, 0.006), (0.112, 0.016), (0.110, 0.050), (0.102, 0.090),
                    (0.082, 0.112), (0.045, 0.120), (0.0, 0.112)], 16), GOLD)
    m += skin(move(torus(0.111, 0.014, 16, 5), z=0.030), CLOTH)
    return roo.worn(turn(move(m, 0, -0.082, 0.776), "x", -7, HEAD))


def miner_hat():
    m = skin(lathe([(0.150, 0.0), (0.146, 0.012), (0.122, 0.018), (0.119, 0.045), (0.104, 0.083), (0.070, 0.110), (0.030, 0.120), (0.0, 0.122)], 16), GOLD)
    m += skin(move(limb([(0, -0.115, 0.04), (0, -0.06, 0.112), (0, 0.02, 0.127), (0, 0.10, 0.075)], [0.012, 0.014, 0.014, 0.012], 6), 0), GOLD)
    lamp = lathe([(0.0, 0), (0.030, 0.0), (0.040, 0.022), (0.043, 0.034), (0.036, 0.034)], 14)
    m += skin(move(turn(lamp, "x", 90), 0, -0.106, 0.058), METAL)
    m += skin(move(turn(lathe([(0.036, 0.0), (0.022, 0.008), (0.0, 0.010)], 14), "x", 90), 0, -0.136, 0.058), GLOW)
    return roo.worn(turn(move(m, 0, -0.084, 0.772), "x", -6, HEAD))


def space_helmet():
    """The collar; the glass is its own sphere, drawn blended."""
    m = skin(move(turn(torus(0.145, 0.026, 18, 6), "x", 8), 0, -0.075, 0.555), METAL)
    m += skin(move(turn(torus(0.150, 0.010, 18, 4), "x", 8), 0, -0.077, 0.585), GOLD)
    m += skin(limb([(0.150, -0.05, 0.56), (0.215, -0.03, 0.64), (0.222, -0.02, 0.86)], [0.012, 0.009, 0.006], 6), METAL)
    return roo.worn(m + skin(move(ball(0.022, seg=10, rings=6), 0.222, -0.02, 0.875), ENERGY), "neck")


def space_glass():
    return roo.worn(move(ball(0.205, 0.240, 0.275, 16, 10), 0, -0.120, 0.775), "neck")


def backpack():
    """The folded paraglider on its back, while it carries one."""
    m = skin(move(block(0.17, 0.09, 0.20, 0.03), 0, 0.0, 0.0), CLOTH)
    m += skin(move(block(0.12, 0.03, 0.09, 0.012), 0, 0.055, 0.025), CLOTH)
    m += skin(limb([(-0.125, 0, 0.222), (-0.11, 0, 0.222), (0.11, 0, 0.222), (0.125, 0, 0.222)], [0.020, 0.042, 0.042, 0.020], 10), GOLD)
    m += skin(mirrored(move(turn(torus(0.044, 0.007, 12, 5), "y", 90), 0.06, 0, 0.222)), DARK)
    return roo.worn(turn(move(m, 0, 0.145, 0.36), "x", 16, (0, 0.12, 0.40)), "chest")


FOES = {"Meadow": ("beetle", "toad"), "Cavern": ("crawler", "golem"), "Orbit": ("rover", "turret")}     # catcher, thrower
HATS = {"Meadow": straw_hat, "Cavern": miner_hat, "Orbit": space_helmet}
