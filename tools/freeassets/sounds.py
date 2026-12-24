"""The sound effects, synthesised: layers of decaying partials and filtered
noise.  Each world has its own footsteps, foes and ambience."""
import math
import random

from . import formats as F

RATE = F.RATE
TAU = 2 * math.pi


def tone(freq, seconds, volume=0.4, to=None, partials=((1, 1.0),), decay=4.0, attack=0.004, vibrato=0.0):
    """A pitch, gliding to `to`, with partials [(ratio, level)]; the higher
    ones die away faster."""
    n = int(RATE * seconds)
    out = [0.0] * n
    to = freq if to is None else to
    for ratio, level in partials:
        phase = 0.0
        for i in range(n):
            t = i / n
            f = freq * (to / freq) ** t * ratio * (1 + vibrato * math.sin(TAU * 6 * i / RATE))
            phase += TAU * f / RATE
            env = min(1.0, i / (RATE * attack)) * math.exp(-decay * t * ratio ** 0.5) * min(1.0, (n - i) / (RATE * 0.01))
            out[i] += volume * level * env * math.sin(phase)
    return out


def hiss(seconds, volume, low=6000.0, to=None, high=20.0, decay=4.0, attack=0.002, seed=1):
    """Noise under a low-pass gliding from low to `to` Hz and over high Hz."""
    rnd = random.Random(seed)
    n = int(RATE * seconds)
    to = low if to is None else to
    a = b = c = 0.0
    k2 = 1 - math.exp(-TAU * high / RATE)
    out = []
    for i in range(n):
        t = i / n
        k = 1 - math.exp(-TAU * low * (to / low) ** t / RATE)
        a += (rnd.uniform(-1, 1) - a) * k
        b += (a - b) * k
        c += (b - c) * k2
        out.append((b - c) * volume * min(1.0, i / (RATE * attack)) * math.exp(-decay * t) * min(1.0, (n - i) / (RATE * 0.01)))
    return out


def mix(*layers):
    """Layers, each samples or (seconds late, samples)."""
    layers = [l if isinstance(l, tuple) else (0.0, l) for l in layers]
    n = max(int(RATE * at) + len(s) for at, s in layers)
    out = [0.0] * n
    for at, s in layers:
        k = int(RATE * at)
        for i, v in enumerate(s):
            out[k + i] += v
    return out


def looped(samples, fade=0.25):
    """samples made seamless: the tail faded into the head."""
    k = int(RATE * fade)
    head, tail = samples[:k], samples[-k:]
    return [a * i / k + b * (k - i) / k for i, (a, b) in enumerate(zip(head, tail))] + samples[k:-k]


BELL = ((1, 1.0), (2.0, 0.5), (3.01, 0.3), (4.2, 0.2), (5.4, 0.12))
BRASS = ((1, 1.0), (2, 0.6), (3, 0.4), (4, 0.2))


def _effects(w):
    s = {
        "ice": looped(hiss(0.9, 0.35, 5200, high=1800, decay=0.0, attack=0.02, seed=2)),
        "slide": looped(mix(hiss(0.9, 0.4, 1500, high=200, decay=0.0, attack=0.02, seed=3))),
        "glide": looped(hiss(1.2, 0.5, 800, high=150, decay=0.0, attack=0.05, seed=4)),
        "open": mix(hiss(0.25, 0.9, 3000, 700, seed=5), (0.1, tone(170, 0.15, 0.3, 110))),
        "spring": mix(tone(150, 0.45, 0.5, 520, ((1, 1), (2, 0.4), (3, 0.3)), 3.0, vibrato=0.06), hiss(0.05, 0.4, 2500, seed=6)),
        "teleport": mix(tone(240, 0.5, 0.3, 1500, ((1, 1), (1.5, 0.6), (2.02, 0.4)), 1.5, 0.05), hiss(0.5, 0.25, 800, 7000, 400, 2.0, 0.1, 7)),
        "lift": looped(mix(tone(82, 0.8, 0.22, None, BRASS, 0.0), hiss(0.8, 0.12, 900, decay=0.0, seed=8))),
        "platform": looped(mix(tone(110, 0.8, 0.18, None, BRASS, 0.0, vibrato=0.03), hiss(0.8, 0.12, 1400, decay=0.0, seed=9))),
        "bridge": looped(mix(tone(196, 0.8, 0.16, None, ((1, 1), (1.5, 0.7), (2, 0.4)), 0.0), hiss(0.8, 0.1, 3000, decay=0.0, seed=10))),
        "switch": mix(tone(1400, 0.05, 0.4, 700), (0.06, tone(620, 0.12, 0.4, None, BELL, 6.0))),
        "glue": mix(tone(190, 0.35, 0.4, 70, ((1, 1), (2.3, 0.5)), 2.0, vibrato=0.2), hiss(0.3, 0.5, 700, 250, seed=11)),
        "crack": mix(*((0.05 * i, hiss(0.16, 0.8 - 0.12 * i, 3600 - 600 * i, 500, 100, 7.0, seed=12 + i)) for i in range(4))),
        "regen": mix(*((0.07 * i, tone(260 * 2 ** (i * 4 / 12), 0.25, 0.22, None, BELL)) for i in range(4))),
        "crystal": mix(tone(1047, 0.7, 0.25, None, BELL, 5.0), (0.06, tone(1568, 0.7, 0.22, None, BELL, 5.0)), (0.12, tone(2093, 0.6, 0.15, None, BELL, 5.0))),
        "splat": mix(hiss(0.25, 1.4, 1200, 300, seed=17), tone(130, 0.2, 0.5, 60)),
        "fall": tone(900, 1.0, 0.35, 160, ((1, 1), (2, 0.25)), 0.8, 0.02, 0.03),
        "foefall": tone(520, 0.8, 0.3, 90, BRASS, 1.0, 0.02, 0.08),
        "tick": mix(tone(1900, 0.03, 0.35, None, ((1, 1), (2.7, 0.6)), 6.0), hiss(0.02, 0.3, 6000, seed=18)),
        "boom": mix(hiss(1.2, 3.0, 1800, 120, 20, 4.5, seed=19), tone(95, 0.9, 0.8, 32, decay=4.0), hiss(0.08, 1.0, 9000, 2000, seed=20)),
    }
    if w.name == "Meadow":
        s["step"] = mix(hiss(0.09, 0.8, 1700, 500, 150, seed=30), tone(120, 0.07, 0.25, 70))
        s["catcher"] = mix(*((0.03 * i, tone(880, 0.02, 0.18, 640)) for i in range(4)))
        s["thrower"] = tone(120, 0.22, 0.4, 85, BRASS, 2.0, vibrato=0.25)
        rnd, song = random.Random(31), [hiss(8.0, 0.10, 500, high=80, decay=0.0, attack=0.5, seed=31)]
        for _ in range(9):               # birds: runs of quick upward chirps
            at, f = rnd.uniform(0.3, 6.8), rnd.uniform(2100, 3800)
            song += [(at + 0.11 * i, tone(f * rnd.uniform(0.94, 1.06), 0.09, 0.06, f * rnd.uniform(1.1, 1.35), decay=1.5, attack=0.02))
                     for i in range(rnd.randint(2, 6))]
        s["ambient"] = looped(mix(*song)[:int(RATE * 8)], 0.5)
    elif w.name == "Cavern":
        s["step"] = mix(hiss(0.06, 0.8, 3000, 900, 300, seed=32), tone(210, 0.05, 0.25, 130), (0.13, hiss(0.06, 0.15, 1500, 700, 300, seed=33)))
        s["catcher"] = mix(*((0.035 * i, hiss(0.02, 0.6, 7000, high=2500, seed=34 + i)) for i in range(5)))
        s["thrower"] = mix(tone(62, 0.25, 0.6, 45), hiss(0.2, 0.9, 500, 200, seed=40))
        rnd, drips = random.Random(41), [hiss(9.0, 0.35, 220, high=40, decay=0.0, attack=0.5, seed=41), tone(55, 9.0, 0.05, None, ((1, 1), (1.505, 0.6)), 0.0, 0.5)]
        for _ in range(8):               # drips, each with its echoes
            at, f = rnd.uniform(0.3, 7.6), rnd.uniform(900, 1700)
            drips += [(at + 0.21 * i, tone(f, 0.12, 0.16 * 0.45 ** i, f * 1.6, decay=5.0)) for i in range(4)]
        s["ambient"] = looped(mix(*drips)[:int(RATE * 9)], 0.5)
    else:
        s["step"] = mix(tone(340, 0.08, 0.25, 300, ((1, 1), (2.76, 0.6), (5.4, 0.3)), 6.0), hiss(0.04, 0.5, 4000, 1500, 300, seed=42))
        s["catcher"] = mix(tone(500, 0.05, 0.18, 620, BRASS), (0.07, tone(380, 0.05, 0.15, 340, BRASS)))
        s["thrower"] = tone(170, 0.3, 0.2, 200, BRASS, 1.0, 0.05, 0.04)
        rnd, hum = random.Random(43), [tone(60, 8.0, 0.10, None, ((1, 1), (2, 0.5), (3.01, 0.25)), 0.0, 0.5), hiss(8.0, 0.10, 900, high=200, decay=0.0, attack=0.5, seed=43)]
        for _ in range(4):               # telemetry
            at, f = rnd.uniform(0.4, 6.8), rnd.choice((1320, 1760, 1980))
            hum += [(at + 0.09 * i, tone(f * rnd.choice((1, 1.5)), 0.06, 0.035, decay=0.5)) for i in range(rnd.randint(3, 7))]
        s["ambient"] = looped(mix(*hum)[:int(RATE * 8)], 0.5)
    return s


def world(w):
    return {"waves/%s/%s.wav" % (w.name.lower(), k): F.wav(v) for k, v in _effects(w).items()}


def common():
    """The sounds the code opens by name (sim/fixedsounds.cpp, app/launcherdialogs.cpp)."""
    out = {}
    for i in range(1, 11):               # the tally's rising scale, in three voices
        for b, bank in enumerate("ABC"):
            scale = (0, 2, 4, 7, 9, 12, 14, 16, 19, 21)[i - 1]
            out["add%02d%s" % (i, bank)] = tone(392 * 2 ** ((scale + b * 5) / 12), 0.28, 0.35, None, (BELL, BRASS, ((1, 1), (3, 0.3)))[b])
    out["TimeOut"] = mix(tone(330, 0.35, 0.4, None, BRASS, 2.0), (0.3, tone(247, 0.35, 0.4, None, BRASS, 2.0)), (0.6, tone(165, 0.8, 0.4, None, BRASS, 2.0)))
    out["LastSeconds"] = tone(1320, 0.12, 0.4, None, BELL)
    out["Count"] = tone(880, 0.08, 0.35, None, BELL)
    out["MenuUpDown"] = tone(620, 0.05, 0.3, 740)
    out["Switch"] = mix(tone(740, 0.06, 0.3), (0.05, tone(1110, 0.12, 0.3, None, BELL)))
    out["LevelCompleted"] = mix(*((at, tone(523 * 2 ** (k / 12), 0.7 if k == 12 else 0.3, 0.28, None, BRASS, 2.5))
                                  for at, k in ((0, 0), (0.13, 4), (0.26, 7), (0.40, 12), (0.40, 7), (0.40, 4))))
    out["splat"] = mix(hiss(0.25, 1.4, 1200, 300, seed=17), tone(130, 0.2, 0.5, 60))
    out["mineimpact"] = mix(hiss(0.4, 2.0, 2500, 200, seed=21), tone(110, 0.3, 0.6, 45))
    out["ugh"] = tone(210, 0.3, 0.4, 130, ((1, 1), (2, 0.7), (3, 0.5), (4, 0.2)), 1.5, 0.03, 0.05)
    return {"waves/%s.wav" % k: F.wav(v) for k, v in out.items()}
