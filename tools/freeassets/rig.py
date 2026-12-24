"""The sculpted models (sculpted/, made by tools/sculpt) and their skeletons.

A Rig is one: its skin, each vertex tied to up to four bones, and its texture.
A pose is a dict: a bone's name to its turn about its own joint, (x, y, z)
degrees or just x, and "move" to an (x, y, z) shift of the whole.  Models face
-y, so a turn of +x nods forward, carries what hangs below a joint back and
what stands above it on; +z turns to the model's own right.  A name both sides
have ("ear" for earL and earR) turns both, mirrored.
"""
import functools
import math
import os
import struct
import zlib

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sculpted")
STILL = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0, 0.0))    # three rows and a shift


def png(path):
    """An 8-bit RGB .png's rows of (r, g, b)."""
    data, pos, body = open(path, "rb").read(), 8, b""
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"IHDR":
            w, h, depth, colour = struct.unpack(">IIBB", data[pos + 8:pos + 18])
            assert (depth, colour) == (8, 2), path
        elif kind == b"IDAT":
            body += data[pos + 8:pos + 8 + n]
        pos += 12 + n
    raw, rows, above = zlib.decompress(body), [], bytearray(w * 3)
    for y in range(h):
        line = bytearray(raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)])
        kind = raw[y * (w * 3 + 1)]
        assert kind in (0, 1, 2), "filter %d" % kind
        if kind == 1:
            for x in range(3, w * 3):
                line[x] = (line[x] + line[x - 3]) & 255
        elif kind == 2:
            line = bytearray((a + b) & 255 for a, b in zip(line, above))
        rows.append([tuple(line[x:x + 3]) for x in range(0, w * 3, 3)])
        above = line
    return rows


def _turn(rx, ry, rz):
    (sx, cx), (sy, cy), (sz, cz) = ((math.sin(math.radians(a)), math.cos(math.radians(a))) for a in (rx, ry, rz))
    # x first, then y, then z.
    return ((cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
            (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
            (-sy, cy * sx, cy * cx))


def _apply(m, p):
    x, y, z = p
    return tuple(m[i][0] * x + m[i][1] * y + m[i][2] * z + m[3][i] for i in range(3))


def _then(m, turn, about):
    """m after a turn about a point."""
    rows = tuple(tuple(sum(m[i][k] * turn[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    a = _apply(m, about)
    return rows + (tuple(a[i] - sum(rows[i][j] * about[j] for j in range(3)) for i in range(3)),)


class Rig:
    def __init__(self, name):
        self.name, self.bones, self.skin, self.tris = name, [], [], []
        for line in open(os.path.join(HERE, name + ".txt")):
            w = line.split()
            if w[0] == "bone":
                self.bones.append((w[1], int(w[2]), tuple(map(float, w[3:6]))))
            elif w[0] == "v":
                f = tuple(map(float, w[1:7]))
                on = [(int(b), float(k)) for b, k in (x.split(":") for x in w[7:])]
                total = sum(k for _, k in on)
                self.skin.append((f[:3], f[3:], [(b, k / total) for b, k in on]))
            else:
                self.tris.append(tuple((int(w[k]), (float(w[k + 1]), float(w[k + 2]))) for k in (1, 4, 7)))
        self.at = {n: at for n, _, at in self.bones}

    def texture(self):
        return png(os.path.join(HERE, self.name + ".png"))

    def matrices(self, pose):
        """{bone: where it carries a point of the standing model}."""
        moved = [None] * len(self.bones)
        base = STILL[:3] + (tuple(pose.get("move", (0, 0, 0))),)
        for i, (name, parent, at) in enumerate(self.bones):
            m = moved[parent] if parent >= 0 else base
            for key, side in ((name, 1), (name[:-1], -1 if name[-1] == "R" else 1) if name[-1] in "LR" else (None, 1)):
                a = pose.get(key)
                if a:
                    x, y, z = a if isinstance(a, tuple) else (a, 0, 0)
                    m = _then(m, _turn(x, y * side, z * side), at)
            moved[i] = m
        return {b[0]: m for b, m in zip(self.bones, moved)}

    def mesh(self, pose):
        """The posed model as a mesh.py mesh."""
        by = list(self.matrices(pose).values())
        out = []
        for p, n, on in self.skin:
            if len(on) == 1:
                m = by[on[0][0]]
            else:
                m = tuple(tuple(sum(by[b][i][j] * k for b, k in on) for j in range(3)) for i in range(4))
            q = _apply(m, p)
            r = [m[i][0] * n[0] + m[i][1] * n[1] + m[i][2] * n[2] for i in range(3)]
            size = math.sqrt(r[0] * r[0] + r[1] * r[1] + r[2] * r[2]) or 1.0
            out.append((q, (r[0] / size, r[1] / size, r[2] / size)))
        return [(out[i][0], out[i][1], uv) for tri in self.tris for i, uv in tri]

    def leg(self, pose, side, foot, pitch, bones=("thigh", "shin", "foot"), forward=True):
        """Bends a leg so that its foot stands moved by foot (x, y, z) from
        its place and pitched toes-down by pitch degrees, whatever the hips
        do.  The knee bends forward, or back if not."""
        (_, hip), (_, knee), (_, ankle) = ((b, self.at[b + side]) for b in bones)
        parent = next(self.bones[p][0] for n, p, _ in self.bones if n == bones[0] + side)
        m = self.matrices({k: v for k, v in pose.items()})[parent]
        want = [ankle[i] + foot[i] - m[3][i] for i in range(3)]
        local = [sum(m[i][j] * want[i] for i in range(3)) for j in range(3)]     # into the hips' own frame
        ang = lambda a, b: math.atan2(b[2] - a[2], b[1] - a[1])
        dist = lambda a, b: math.hypot(b[2] - a[2], b[1] - a[1])
        l1, l2 = dist(hip, knee), dist(knee, ankle)
        d = max(abs(l1 - l2) * 1.02, min((l1 + l2) * 0.998, dist(hip, local)))
        bend = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
        toward = ang(hip, local)
        up1 = min((toward - bend, toward + bend), key=lambda a: math.cos(a) if forward else -math.cos(a))      # forward is -y
        k2 = (0, hip[1] + l1 * math.cos(up1), hip[2] + l1 * math.sin(up1))
        end = (0, hip[1] + d * math.cos(toward), hip[2] + d * math.sin(toward))
        a1 = up1 - ang(hip, knee)
        a2 = ang(k2, end) - ang(knee, ankle) - a1
        lean = math.degrees(math.atan2(m[2][1], m[1][1]))
        wrap = lambda a: (math.degrees(a) + 180) % 360 - 180
        thigh, shin = wrap(a1), wrap(a2)
        pose[bones[0] + side], pose[bones[1] + side] = thigh, shin
        pose[bones[2] + side] = (pitch - lean - thigh - shin + 180) % 360 - 180


@functools.lru_cache(maxsize=None)
def load(name):
    return Rig(name)


# ─── Keying ──────────────────────────────────────────────────────────────────

def keys(t, *points, loop=False):
    """The value at t of a curve through (time, value) points, eased through
    each; loop carries it round from 1 to 0."""
    pts = sorted(points)
    if loop:
        t %= 1.0
        pts = [(a - 1, v) for a, v in pts] + pts + [(a + 1, v) for a, v in pts]
    if t <= pts[0][0]:
        return pts[0][1]
    for i in range(len(pts) - 1):
        (t0, a), (t1, b) = pts[i], pts[i + 1]
        if t <= t1:
            s = (t - t0) / (t1 - t0) if t1 > t0 else 1.0

            def slope(j):               # zero where the curve turns: no overshoot
                if not 0 < j < len(pts) - 1:
                    return 0.0
                l, r = (pts[j][1] - pts[j - 1][1]) / (pts[j][0] - pts[j - 1][0]), (pts[j + 1][1] - pts[j][1]) / (pts[j + 1][0] - pts[j][0])
                return 0.0 if l * r <= 0 else 2 * l * r / (l + r)
            m0, m1 = slope(i) * (t1 - t0), slope(i + 1) * (t1 - t0)
            s2, s3 = s * s, s * s * s
            return (2 * s3 - 3 * s2 + 1) * a + (s3 - 2 * s2 + s) * m0 + (3 * s2 - 2 * s3) * b + (s3 - s2) * m1
    return pts[-1][1]
