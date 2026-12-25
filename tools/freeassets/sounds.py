"""The sound effects, synthesised: struck things (modes ringing and dying
away), blown and scraped things (noise through resonances), and a little room.
Each world has its own footsteps, foes and ambience.

Every sound is brought to the loudness of its role (LOUD), measured as the ear
would, so that a footstep is heard, just under the rest, and no two worlds differ.
"""
import math
import random

from . import formats as F

RATE = F.RATE
TAU = 2 * math.pi

# How loud each role is, dB: the loudest twentieth of a second, bass discounted.
LOUD = {"blast": -11.0, "event": -16.0, "pickup": -17.0, "ui": -21.0, "foe": -21.0, "step": -17.5, "loop": -23.0, "voice": -20.0, "ambient": -33.0}


# ─── Making ──────────────────────────────────────────────────────────────────

def ring(modes, seconds, attack=0.0015, bend=0.0):
    """Struck: modes [(Hz, level, seconds to die away)].  bend: how far it
    starts sharp, as a drum does."""
    n = int(RATE * seconds)
    out = [0.0] * n
    for k, (f, level, life) in enumerate(modes):
        if f > RATE * 0.45:
            continue
        phase, fall, env = 0.7 * k, math.exp(-1 / (RATE * life / 3)), level
        for i in range(n):
            phase += TAU * f * (1 + bend * math.exp(-i / (RATE * 0.02))) / RATE
            out[i] += env * math.sin(phase)
            env *= fall
    rise = max(1, int(RATE * attack))
    for i in range(min(rise, n)):
        out[i] *= i / rise
    return tail(out)


def tail(out, seconds=0.012):
    k = min(len(out), int(RATE * seconds))
    for i in range(k):
        out[-1 - i] *= i / k
    return out


def air(seconds, shape, bands, seed=1):
    """Noise through resonances: bands [(Hz from, Hz to, width as a share of
    the pitch, level)], under shape, points (0..1, level) joined by curves."""
    rnd = random.Random(seed)
    n = int(RATE * seconds)
    src = [rnd.uniform(-1, 1) for _ in range(n)]
    out = [0.0] * n
    for lo, hi, width, level in bands:
        a = b = 0.0
        g = level * math.sqrt(1.0 / max(0.05, width))
        for i in range(0, n, 32):                      # a state-variable filter, retuned as it goes
            f = lo * (hi / lo) ** (i / n)
            k = 2 * math.sin(math.pi * min(f, RATE * 0.16) / RATE)
            for j in range(i, min(n, i + 32)):
                a += k * b
                b += k * (src[j] - a - width * b)
                out[j] += g * width * b
    return envelope(out, shape)


def envelope(s, shape):
    n = len(s)
    for (t0, a), (t1, b) in zip(shape, shape[1:]):
        i0, i1 = int(t0 * n), int(t1 * n)
        for i in range(i0, i1):
            k = (i - i0) / (i1 - i0)
            s[i] *= a + (b - a) * k * k * (3 - 2 * k)
    return s


def voice(points, seconds, harmonics, formants=(), shape=((0, 0), (0.06, 1), (0.7, 0.8), (1, 0)), wobble=0.0, rough=0.0, seed=1):
    """Sung or growled: a pitch through points (0..1, Hz), harmonics' levels,
    stronger near formants [(Hz, width, gain)]."""
    rnd = random.Random(seed)
    n = int(RATE * seconds)
    out, phase, jitter = [0.0] * n, 0.0, 0.0
    levels = list(harmonics)
    for i in range(n):
        if i % 64 == 0:
            t = i / n
            for (t0, a), (t1, b) in zip(points, points[1:]):
                if t0 <= t <= t1:
                    f = a * (b / a) ** ((t - t0) / (t1 - t0))
            jitter += (rnd.uniform(-1, 1) - jitter) * 0.4
            f *= 1 + wobble * math.sin(TAU * 5.5 * i / RATE) + rough * jitter
            levels = [h * (1 + sum(g * math.exp(-((f * (k + 1) - c) / w) ** 2) for c, w, g in formants)) if f * (k + 1) < RATE * 0.45 else 0.0
                      for k, h in enumerate(harmonics)]
        phase += TAU * f / RATE
        out[i] = sum(l * math.sin(phase * (k + 1)) for k, l in enumerate(levels) if l)
    return envelope(out, shape)


def mix(*layers):
    """Layers, each samples, or (seconds late, samples) or (seconds late, samples, level)."""
    layers = [l if isinstance(l, tuple) else (0.0, l) for l in layers]
    out = [0.0] * max(int(RATE * l[0]) + len(l[1]) for l in layers)
    for at, s, *level in layers:
        k, g = int(RATE * at), level[0] if level else 1.0
        for i, v in enumerate(s):
            out[k + i] += v * g
    return out


def room(s, size=0.5, wet=0.25):
    """s in a room: four combs into two all-passes."""
    out = [0.0] * (len(s) + int(RATE * size * 0.8))
    dry = s + [0.0] * (len(out) - len(s))
    for ms, fb in ((29.7, 0.70), (37.1, 0.67), (41.1, 0.65), (43.7, 0.63)):
        d = int(RATE * ms * (0.5 + size) / 1000)
        line, low, g = [0.0] * d, 0.0, fb * (0.75 + 0.3 * size)
        for i, v in enumerate(dry):
            q = line[i % d]
            low += (q - low) * 0.55
            line[i % d] = v + low * g
            out[i] += q * 0.25
    for ms in (5.0, 1.7):
        d = int(RATE * ms / 1000)
        line = [0.0] * d
        for i, v in enumerate(out):
            q = line[i % d]
            line[i % d] = v + q * 0.6
            out[i] = q - line[i % d] * 0.6
    return tail([a + wet * b for a, b in zip(dry, out)], 0.05)


def looped(samples, fade=0.25):
    """samples made seamless: the tail faded into the head."""
    k = int(RATE * fade)
    head, end = samples[:k], samples[-k:]
    return [a * math.sqrt(i / k) + b * math.sqrt((k - i) / k) for i, (a, b) in enumerate(zip(head, end))] + samples[k:-k]


def loudness(s):
    """The loudest twentieth of a second, dB, bass counted for less."""
    k, low, win = 1 - math.exp(-TAU * 250 / RATE), 0.0, int(RATE * 0.05)
    total, best, heard = 0.0, 1e-9, []
    for v in s:
        low += (v - low) * k
        heard.append((v - 0.75 * low) ** 2)
    for i, v in enumerate(heard):
        total += v - (heard[i - win] if i >= win else 0.0)
        best = max(best, total)
    return 10 * math.log10(best / win)


def master(s, role):
    """s at its role's loudness, peaks rounded off rather than cut.  Rounding
    costs loudness, so it is made up for."""
    want, gain = LOUD[role], 1.0
    for _ in range(3):
        out = [math.tanh(v * gain * 1.05) * 0.95 for v in s] if gain != 1.0 else s
        gain *= 10 ** ((want - loudness(out)) / 20)
    return [math.tanh(v * gain * 1.05) * 0.95 for v in s]


# ─── The effects ─────────────────────────────────────────────────────────────

def bell(f, life=0.9, level=1.0):                 # a small glass one
    return [(f, level, life), (f * 2.004, 0.45 * level, life * 0.7), (f * 3.01, 0.22 * level, life * 0.45), (f * 4.17, 0.16 * level, life * 0.3), (f * 5.43, 0.10 * level, life * 0.2)]


def wood(f, life=0.12, level=1.0):
    return [(f, level, life), (f * 2.57, 0.5 * level, life * 0.6), (f * 4.95, 0.25 * level, life * 0.35)]


def metal(f, life=0.5, level=1.0):
    return [(f * r, level * a, life * d) for r, a, d in ((1, 1, 1), (1.52, 0.7, 0.8), (2.31, 0.6, 0.7), (3.17, 0.4, 0.5), (4.63, 0.3, 0.35), (6.21, 0.2, 0.2))]


HUM = (1.0, 0.55, 0.30, 0.22, 0.12, 0.08)
BUZZ = (1.0, 0.8, 0.65, 0.5, 0.4, 0.32, 0.25, 0.2, 0.15, 0.12, 0.1, 0.08)
HIT = ((0, 1), (0.25, 0.35), (1, 0))
SWELL = ((0, 0), (0.35, 1), (1, 0))
STEADY = ((0, 1), (1, 1))


def _splat(seed):
    return mix(air(0.22, HIT, [(900, 260, 0.6, 1.0), (2600, 900, 0.7, 0.5)], seed), (0, ring([(140, 1.0, 0.12), (92, 0.8, 0.16)], 0.2, bend=0.6), 0.9),
               (0.07, air(0.12, HIT, [(1500, 500, 0.4, 0.5)], seed + 1)))


def _boom(seed):
    return room(mix(air(1.3, ((0, 1), (0.08, 0.7), (0.3, 0.3), (1, 0)), [(900, 90, 1.0, 1.6), (320, 60, 0.8, 1.6)], seed), (0, ring([(58, 1.6, 0.8), (43, 1.2, 1.0), (97, 0.7, 0.35)], 1.1, bend=1.2)),
                    air(0.07, HIT, [(5200, 1800, 1.0, 1.4)], seed + 1),
                    *((0.18 + 0.09 * i, air(0.10, HIT, [(1900 - 180 * i, 900, 0.5, 0.35 - 0.05 * i)], seed + 2 + i)) for i in range(5))), 0.9, 0.35)


def _effects(w):
    """{name: (role, samples)}."""
    s = {
        "ice": ("loop", looped(air(1.4, STEADY, [(3800, 4300, 0.35, 0.6), (6100, 5600, 0.3, 0.4), (900, 1000, 0.6, 0.25)], 2))),
        "slide": ("loop", looped(air(1.4, STEADY, [(620, 700, 0.5, 1.0), (1700, 1500, 0.6, 0.45)], 3))),
        "glide": ("loop", looped(mix(air(2.0, STEADY, [(360, 420, 0.35, 1.0), (900, 760, 0.3, 0.5)], 4)))),
        "open": ("event", mix(air(0.32, ((0, 0), (0.12, 1), (0.3, 0.3), (1, 0)), [(500, 1700, 0.8, 1.0)], 5), (0.05, ring([(120, 1, 0.15), (205, 0.5, 0.1)], 0.22, bend=0.4), 0.8))),
        "spring": ("event", mix(voice(((0, 130), (0.12, 330), (1, 520)), 0.5, (1.0, 0.0, 0.5, 0.0, 0.25, 0, 0.12), shape=((0, 0), (0.02, 1), (0.4, 0.45), (1, 0)), wobble=0.05),
                                (0, ring(metal(410, 0.25, 0.35), 0.4)), (0, ring(wood(170, 0.1, 0.8), 0.2, bend=0.4)))),
        "teleport": ("event", room(mix(*((0.045 * i, ring(bell(520 * 2 ** (k / 12), 0.35, 0.5), 0.5)) for i, k in enumerate((0, 5, 7, 12, 17, 19, 24))),
                                       air(0.6, SWELL, [(700, 5200, 0.4, 0.5)], 7)), 0.8, 0.4)),
        "lift": ("loop", looped(mix(voice(((0, 84), (1, 84)), 1.6, HUM, shape=STEADY), (0, air(1.6, STEADY, [(520, 520, 0.4, 0.35)], 8)),
                                    *((0.2 * i, ring(wood(330, 0.05, 0.35), 0.1)) for i in range(8))))),
        "platform": ("loop", looped(mix(voice(((0, 112), (1, 112)), 1.6, HUM, shape=STEADY, wobble=0.01), (0, air(1.6, STEADY, [(980, 980, 0.5, 0.4)], 9))))),
        "switch": ("event", mix(ring(wood(780, 0.05), 0.1), (0.055, ring(wood(520, 0.06) + bell(1040, 0.35, 0.35), 0.4)))),
        "glue": ("event", mix(voice(((0, 240), (0.4, 95), (1, 170)), 0.34, (1, 0.6, 0.4, 0.2), ((500, 200, 2.0),), rough=0.05), (0.02, air(0.3, SWELL, [(300, 1100, 0.25, 0.9)], 11)),
                              (0.25, ring([(420, 1, 0.05), (260, 0.7, 0.06)], 0.1, bend=-0.5), 0.8))),
        "crack": ("event", mix(*((t, mix(air(0.13, HIT, [(f, f * 0.4, 0.6, 1.0)], 12 + i), ring(wood(f * 0.28, 0.06, 0.7), 0.13)), g)
                                 for i, (t, f, g) in enumerate(((0, 1900, 1.0), (0.05, 1300, 0.6), (0.11, 1600, 0.75), (0.19, 900, 0.5), (0.26, 1200, 0.3)))))),
        "regen": ("event", room(mix(*((0.08 * i, ring(wood(392 * 2 ** (k / 12), 0.16) + bell(392 * 2 ** (k / 12), 0.5, 0.35), 0.5)) for i, k in enumerate((0, 4, 7)))), 0.4, 0.2)),
        "crystal": ("pickup", room(mix((0, ring(bell(1319, 0.8), 0.8)), (0.07, ring(bell(1760, 0.9), 0.9)), (0.14, ring(bell(2217, 1.0), 1.0), 0.8)), 0.6, 0.3)),
        "splat": ("event", _splat(17)),
        "fall": ("event", voice(((0, 1250), (0.08, 1350), (1, 210)), 1.0, (1.0, 0.12, 0.04), shape=((0, 0), (0.05, 1), (0.8, 0.6), (1, 0)), wobble=0.012)),
        "foefall": ("foe", voice(((0, 620), (1, 110)), 0.8, (1.0, 0.5, 0.3, 0.15), ((900, 300, 1.5),), wobble=0.03)),
        "tick": ("foe", mix(ring(wood(1850, 0.03), 0.05), (0, ring(metal(2900, 0.05, 0.3), 0.05)))),
        "boom": ("blast", _boom(19)),
    }
    if w.kind == "Meadow":
        s["step"] = ("step", mix(air(0.10, HIT, [(1400, 700, 0.8, 0.8), (3200, 2200, 0.8, 0.25)], 30), (0, ring([(105, 1, 0.06)], 0.09, bend=0.5), 0.9), (0.035, air(0.07, SWELL, [(2400, 1800, 0.7, 0.3)], 29))))
        s["bridge"] = ("loop", looped(mix(*((0.045 * i, air(0.10, SWELL, [(700 + 130 * (i * 7 % 5), 1300, 0.5, 0.8)], 60 + i)) for i in range(22)),       # leaves unrolling, and a creak
                                          *((0.24 * i, voice(((0, 170), (1, 215 + 12 * (i % 3))), 0.2, BUZZ, ((700, 250, 2.0),), rough=0.04), 0.10) for i in range(4))), 0.2))
        s["catcher"] = ("foe", mix(*((0.032 * i, ring(wood(1500 + 190 * (i % 2), 0.018), 0.03)) for i in range(5)), voice(((0, 190), (1, 230)), 0.18, BUZZ, ((1500, 500, 2.0),), rough=0.05), ))
        s["thrower"] = ("foe", mix(*((at, voice(((0, 105), (0.5, 135), (1, 90)), 0.13, BUZZ, ((620, 160, 5.0), (1350, 250, 2.5)), rough=0.08, seed=3)) for at in (0, 0.15))))
        rnd, song = random.Random(31), [air(12.0, STEADY, [(300, 340, 0.6, 0.55), (1300, 1100, 0.8, 0.12)], 31)]
        for bird in range(3):            # three birds, each with its phrase, answering
            f = (2300, 3100, 3900)[bird]
            phrase = [(0.13 * i + rnd.uniform(0, 0.02), rnd.uniform(0.85, 1.2), rnd.uniform(0.9, 1.35), rnd.uniform(0.05, 0.11)) for i in range(rnd.randint(3, 6))]
            for turn in range(3):
                at = 0.5 + bird * 1.2 + turn * 3.7 + rnd.uniform(-0.3, 0.3)
                song += [(at + t, voice(((0, f * a), (0.4, f * a * b), (1, f * a * (0.9 + 0.1 * b))), d, (1.0, 0.08), shape=((0, 0), (0.25, 1), (1, 0))), (0.30, 0.2, 0.13)[bird]) for t, a, b, d in phrase]
        s["ambient"] = ("ambient", looped(room(mix(*song)[:int(RATE * 11.5)], 0.9, 0.3)[:int(RATE * 11.5)], 0.6))
    elif w.kind == "Cavern":
        s["step"] = ("step", room(mix(air(0.05, HIT, [(2300, 1200, 0.6, 0.9)], 32), (0, ring(wood(240, 0.05), 0.08, bend=0.3), 0.9)), 0.7, 0.35))
        s["bridge"] = ("loop", looped(mix(air(1.3, STEADY, [(240, 260, 0.5, 1.0), (760, 700, 0.5, 0.4)], 61), *((0.13 * i, ring(metal(620 + 90 * (i * 5 % 4), 0.10, 0.4), 0.16)) for i in range(9))), 0.2))      # stone and chain
        s["catcher"] = ("foe", room(mix(*((0.03 * i, ring(wood(2300 + 260 * (i % 3), 0.014), 0.025)) for i in range(7)), (0.02, air(0.22, SWELL, [(3600, 4800, 0.25, 0.35)], 34))), 0.7, 0.3))
        s["thrower"] = ("foe", room(mix(ring([(74, 1, 0.16), (118, 0.7, 0.12)], 0.25, bend=0.7), air(0.24, HIT, [(480, 170, 0.6, 1.0)], 40), (0.05, voice(((0, 62), (1, 54)), 0.25, BUZZ, ((330, 120, 4.0),), rough=0.1), 0.35)), 0.8, 0.3))
        rnd, drips = random.Random(41), [air(13.0, STEADY, [(110, 120, 0.5, 1.0), (260, 230, 0.5, 0.4)], 41)]
        for _ in range(9):               # drips into the lake, round and hollow
            at, f = rnd.uniform(0.3, 11.0), rnd.uniform(620, 1250)
            drips.append((at, voice(((0, f), (1, f * 1.9)), 0.075, (1.0, 0.1), shape=((0, 0), (0.05, 1), (1, 0))), rnd.uniform(0.25, 0.7)))
        for at, f in ((1.0, 55), (6.5, 49)):     # the deep, breathing
            drips.append((at, voice(((0, f), (1, f * 1.01)), 5.5, (1.0, 0.6, 0.5, 0.2, 0.2), shape=SWELL), 0.35))
        s["ambient"] = ("ambient", looped(room(mix(*drips)[:int(RATE * 12.5)], 1.0, 0.7)[:int(RATE * 12.5)], 0.6))
    else:
        s["step"] = ("step", mix(ring(metal(310, 0.07, 0.8), 0.12), (0, ring([(120, 1, 0.05)], 0.08, bend=0.4), 0.8), air(0.03, HIT, [(3400, 2000, 0.7, 0.5)], 42)))
        s["bridge"] = ("loop", looped(mix(voice(((0, 138), (1, 138)), 1.3, BUZZ, ((800, 300, 1.5),), shape=STEADY), (0, air(1.3, STEADY, [(2200, 2200, 0.4, 0.3)], 62)), *((0.217 * i, ring(metal(880, 0.06, 0.5), 0.1)) for i in range(6))), 0.2))
        s["catcher"] = ("foe", mix(voice(((0, 210), (1, 300)), 0.09, BUZZ, shape=((0, 0), (0.1, 1), (0.9, 1), (1, 0))), (0.10, voice(((0, 300), (1, 190)), 0.10, BUZZ, shape=((0, 0), (0.1, 1), (0.9, 1), (1, 0)))), (0, ring(metal(700, 0.06, 0.4), 0.1))))
        s["thrower"] = ("foe", voice(((0, 180), (0.5, 196), (1, 180)), 0.36, HUM, ((1100, 300, 1.2),), wobble=0.03))
        rnd, hum = random.Random(43), [voice(((0, 58), (1, 58)), 12.0, (1.0, 0.6, 0.35, 0.25, 0.1), shape=STEADY, wobble=0.002), (0, air(12.0, STEADY, [(420, 420, 0.5, 0.45), (1500, 1500, 0.4, 0.1)], 43))]
        for _ in range(4):               # telemetry, far off
            at, f = rnd.uniform(0.5, 10.0), rnd.choice((880, 990, 1320))
            hum += [(at + 0.12 * i, ring(bell(f * rnd.choice((1, 1.5, 2)), 0.10), 0.14), 0.10) for i in range(rnd.randint(3, 6))]
        s["ambient"] = ("ambient", looped(room(mix(*hum)[:int(RATE * 11.5)], 0.8, 0.3)[:int(RATE * 11.5)], 0.6))
    return s


def _wind(seed):
    """A dry wind that comes and goes."""
    gusts = [air(12.0, STEADY, [(380, 460, 0.5, 0.6), (900, 800, 0.6, 0.15)], seed)]
    for i, at in enumerate((0.4, 4.2, 7.6)):
        gusts.append((at, air(3.8, SWELL, [(520, 760, 0.25, 0.9), (1500, 1900, 0.4, 0.2)], seed + 1 + i), 0.8))
    return ("ambient", looped(room(mix(*gusts)[:int(RATE * 11.5)], 0.8, 0.2)[:int(RATE * 11.5)], 0.6))


def world(w):
    made = _effects(w)
    if w.name == "Dust":
        made["ambient"] = _wind(51)
    return {"waves/%s/%s.wav" % (w.name.lower(), k): F.wav(master(v, role)) for k, (role, v) in made.items()}


def common():
    """The sounds the code opens by name (sim/fixedsounds.cpp, app/launcherdialogs.cpp)."""
    out = {}
    for i in range(1, 11):               # the tally's rising scale, in three voices
        f = 392 * 2 ** ((0, 2, 4, 7, 9, 12, 14, 16, 19, 21)[i - 1] / 12)
        out["add%02dA" % i] = ("ui", ring(bell(f, 0.45), 0.4))
        out["add%02dB" % i] = ("ui", ring(wood(f, 0.22) + [(f * 2, 0.3, 0.2)], 0.3))
        out["add%02dC" % i] = ("ui", ring([(f, 1, 0.35), (f * 3, 0.3, 0.15), (f * 5, 0.1, 0.08)], 0.35))
    brass = lambda f, d, soft=0.8: voice(((0, f * 0.97), (0.08, f), (1, f)), d, (1.0, 0.75, 0.55, 0.36, 0.22, 0.12), ((1200, 500, soft),), shape=((0, 0), (0.05, 1), (0.3, 0.75), (0.8, 0.6), (1, 0)), wobble=0.004)
    out["TimeOut"] = ("event", room(mix((0, brass(330, 0.32)), (0.32, brass(294, 0.32)), (0.64, brass(220, 0.9)), (0.64, ring([(82, 1, 0.7)], 0.8, bend=0.4), 0.8)), 0.7, 0.3))
    out["LastSeconds"] = ("event", ring(wood(1175, 0.08) + bell(1175, 0.25, 0.4), 0.25))
    out["Count"] = ("ui", ring(wood(880, 0.06), 0.09))
    out["MenuUpDown"] = ("ui", ring(wood(660, 0.05), 0.08))
    out["Switch"] = ("ui", mix(ring(wood(660, 0.05), 0.08), (0.06, ring(wood(990, 0.09) + bell(990, 0.3, 0.3), 0.3))))
    fanfare = ((0, 392, 0.16), (0.15, 392, 0.10), (0.25, 523, 0.18), (0.42, 659, 0.18), (0.60, 784, 0.95), (0.60, 523, 0.95), (0.60, 659, 0.95))
    out["LevelCompleted"] = ("event", room(mix(*((at, brass(f, d)) for at, f, d in fanfare), (0.60, ring(bell(1568, 1.0), 1.0), 0.5), (0.68, ring(bell(2093, 1.0), 1.0), 0.4)), 0.8, 0.35))
    out["splat"] = ("event", _splat(17))
    out["mineimpact"] = ("event", mix(ring([(95, 1, 0.2), (150, 0.6, 0.12)], 0.3, bend=0.8), air(0.35, HIT, [(1500, 300, 0.7, 1.1)], 21)))
    out["ugh"] = ("event", voice(((0, 235), (0.25, 260), (1, 130)), 0.34, BUZZ, ((620, 130, 5.0), (1050, 160, 3.0), (2500, 300, 1.0)), rough=0.02))
    return {"waves/%s.wav" % k: F.wav(master(v, role)) for k, (role, v) in out.items()}
