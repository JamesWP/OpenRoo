"""Solid shapes as triangle lists, for the .mdl writer.

A mesh is a list of (position, normal, uv) vertices, three a triangle, as
formats.mdl takes it.  Models are Z-up, about one unit to a cell, and face -y.
Every triangle is wound counter-clockwise about its normals as it is made.

Textures are atlases of ATLAS x ATLAS materials (materials.py): skin() moves a
shape's 0..1 uvs into one of them.
"""
import math

ATLAS = 4


def _tri(out, a, b, c):
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = a[0], b[0], c[0]
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    if nx * nx + ny * ny + nz * nz < 1e-14:
        return
    s = sum((a[1][k] + b[1][k] + c[1][k]) * n for k, n in enumerate((nx, ny, nz)))
    out += (a, b, c) if s >= 0 else (a, c, b)


def _unit(x, y, z):
    n = math.sqrt(x * x + y * y + z * z) or 1.0
    return (x / n, y / n, z / n)


def grid(rows):
    """The surface through rows of vertices."""
    out = []
    for r0, r1 in zip(rows, rows[1:]):
        for a, b, c, d in zip(r0, r1, r1[1:], r0[1:]):
            _tri(out, a, b, c)
            _tri(out, a, c, d)
    return out


def lathe(profile, seg=12, flat=False):
    """profile [(radius, z)], bottom first, turned about the z axis.  flat
    gives each band and facet its own normal."""
    def ring(r, z, nr, nz, v):
        return [((r * math.cos(t), r * math.sin(t), z), _unit(nr * math.cos(t), nr * math.sin(t), nz),
                 (j / seg, v)) for j, t in ((j, 2 * math.pi * j / seg) for j in range(seg + 1))]
    top, bottom = profile[-1][1], profile[0][1]
    span = (top - bottom) or 1.0
    slopes = []
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        n = math.hypot(z1 - z0, r1 - r0) or 1.0
        slopes.append(((z1 - z0) / n, (r0 - r1) / n))
    if flat:
        out = []
        for ((r0, z0), (r1, z1)), (nr, nz) in zip(zip(profile, profile[1:]), slopes):
            rows = [ring(r0, z0, nr, nz, (top - z0) / span), ring(r1, z1, nr, nz, (top - z1) / span)]
            out += facet(grid(rows))
        return out
    rows = []
    for i, (r, z) in enumerate(profile):
        near = slopes[max(0, i - 1):i + 1]
        rows.append(ring(r, z, sum(n[0] for n in near), sum(n[1] for n in near), (top - z) / span))
    return grid(rows)


def facet(mesh):
    """Each triangle given its own flat normal."""
    out = []
    for i in range(0, len(mesh), 3):
        a, b, c = mesh[i:i + 3]
        u = [b[0][k] - a[0][k] for k in range(3)]
        v = [c[0][k] - a[0][k] for k in range(3)]
        n = _unit(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        out += [(p[0], n, p[2]) for p in (a, b, c)]
    return out


def ball(rx, ry=None, rz=None, seg=10, rings=6):
    """An ellipsoid about the origin."""
    ry, rz = ry or rx, rz or rx
    unit = lathe([(math.sin(math.pi * i / rings), -math.cos(math.pi * i / rings))
                  for i in range(rings + 1)], seg)
    return [((x * rx, y * ry, z * rz), _unit(x / rx, y / ry, z / rz), uv) for (x, y, z), _, uv in unit]


def limb(points, radii, seg=7):
    """A round-ended tube through points, radii[i] thick at each."""
    rows = []
    n = len(points)
    dirs = [_unit(*(points[min(i + 1, n - 1)][k] - points[max(i - 1, 0)][k] for k in range(3)))
            for i in range(n)]
    ref = (1.0, 0.0, 0.0) if abs(dirs[0][0]) < 0.8 else (0.0, 1.0, 0.0)

    def ring(p, d, r, push, v):
        a = _unit(d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0])
        b = (d[1] * a[2] - d[2] * a[1], d[2] * a[0] - d[0] * a[2], d[0] * a[1] - d[1] * a[0])
        row = []
        for j in range(seg + 1):
            t = 2 * math.pi * j / seg
            c, s = math.cos(t), math.sin(t)
            side = [a[k] * c + b[k] * s for k in range(3)]
            nrm = _unit(*(side[k] * (1 - abs(push)) + d[k] * push for k in range(3)))
            row.append((tuple(p[k] + side[k] * r for k in range(3)), nrm, (j / seg, v)))
        return row

    def beyond(p, d, r):
        return tuple(p[k] + d[k] * r for k in range(3))
    first, last = radii[0], radii[-1]
    rows.append(ring(beyond(points[0], dirs[0], -first), dirs[0], 0.0, -1.0, 0.0))
    rows.append(ring(beyond(points[0], dirs[0], -first * 0.6), dirs[0], first * 0.8, -0.6, 0.04))
    for i, p in enumerate(points):
        rows.append(ring(p, dirs[i], radii[i], 0.0, 0.1 + 0.8 * i / max(1, n - 1)))
    rows.append(ring(beyond(points[-1], dirs[-1], last * 0.6), dirs[-1], last * 0.8, 0.6, 0.96))
    rows.append(ring(beyond(points[-1], dirs[-1], last), dirs[-1], 0.0, 1.0, 1.0))
    return grid(rows)


def block(w, d, h, cut=0.0):
    """A box w x d x h standing on z 0, its edges cut by cut."""
    x, y = w / 2, d / 2
    if not cut:
        return _box(x, y, 0.0, h)
    c = cut
    out = []
    faces = [  # normal, the face's middle, its two half-axes, all inside the cut
        ((0, 0, 1), (0, 0, h), (x - c, 0, 0), (0, y - c, 0)), ((0, 0, -1), (0, 0, 0), (x - c, 0, 0), (0, y - c, 0)),
        ((1, 0, 0), (x, 0, h / 2), (0, y - c, 0), (0, 0, h / 2 - c)),
        ((-1, 0, 0), (-x, 0, h / 2), (0, y - c, 0), (0, 0, h / 2 - c)),
        ((0, 1, 0), (0, y, h / 2), (x - c, 0, 0), (0, 0, h / 2 - c)),
        ((0, -1, 0), (0, -y, h / 2), (x - c, 0, 0), (0, 0, h / 2 - c))]
    corners = {}
    for n, m, a, b in faces:
        quad = []
        for s, t, uv in ((-1, -1, (0, 1)), (1, -1, (1, 1)), (1, 1, (1, 0)), (-1, 1, (0, 0))):
            p = tuple(m[k] + a[k] * s + b[k] * t for k in range(3))
            quad.append((p, n, uv))
            key = (p[0] > 0, p[1] > 0, p[2] > h / 2)
            corners.setdefault(key, []).append((p, n, uv))
        _tri(out, *quad[:3])
        _tri(out, quad[0], quad[2], quad[3])
    for tri in corners.values():
        _tri(out, *tri)
    keys = list(corners)
    for i, k0 in enumerate(keys):       # the bevels between neighbouring corners
        for k1 in keys[i + 1:]:
            if sum(p != q for p, q in zip(k0, k1)) != 1:
                continue
            axis = [p != q for p, q in zip(k0, k1)].index(True)
            a = [v for v in corners[k0] if not v[1][axis]]
            b = [next(w for w in corners[k1] if w[1] == v[1]) for v in a]
            _tri(out, a[0], a[1], b[1])
            _tri(out, a[0], b[1], b[0])
    return out


def _box(x, y, z0, z1):
    out = []
    for n, c in (((0, 0, 1), [(-x, -y, z1), (x, -y, z1), (x, y, z1), (-x, y, z1)]),
                 ((0, 0, -1), [(-x, y, z0), (x, y, z0), (x, -y, z0), (-x, -y, z0)]),
                 ((1, 0, 0), [(x, -y, z0), (x, y, z0), (x, y, z1), (x, -y, z1)]),
                 ((-1, 0, 0), [(-x, y, z0), (-x, -y, z0), (-x, -y, z1), (-x, y, z1)]),
                 ((0, 1, 0), [(x, y, z0), (-x, y, z0), (-x, y, z1), (x, y, z1)]),
                 ((0, -1, 0), [(-x, -y, z0), (x, -y, z0), (x, -y, z1), (-x, -y, z1)])):
        q = [(p, n, uv) for p, uv in zip(c, ((0, 1), (1, 1), (1, 0), (0, 0)))]
        _tri(out, *q[:3])
        _tri(out, q[0], q[2], q[3])
    return out


def sheet(points, uvs=((0, 1), (1, 1), (1, 0), (0, 0))):
    """A four-cornered sheet seen from both sides."""
    a, b, c = points[:3]
    u = [b[k] - a[k] for k in range(3)]
    v = [c[k] - a[k] for k in range(3)]
    n = _unit(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    out = []
    for nrm in (n, tuple(-k for k in n)):
        q = [(tuple(p), nrm, uv) for p, uv in zip(points, uvs)]
        _tri(out, *q[:3])
        _tri(out, q[0], q[2], q[3])
    return out


def torus(r, tube, seg=14, sides=6):
    """A ring about the z axis."""
    rows = []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(sides + 1):
            b = 2 * math.pi * j / sides
            n = (math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
            row.append(((math.cos(a) * r + n[0] * tube, math.sin(a) * r + n[1] * tube, n[2] * tube),
                        n, (i / seg, j / sides)))
        rows.append(row)
    return grid(rows)


# ─── Moving and dressing them ────────────────────────────────────────────────

def move(mesh, x=0.0, y=0.0, z=0.0):
    return [((p[0] + x, p[1] + y, p[2] + z), n, uv) for p, n, uv in mesh]


def turn(mesh, axis, degrees, about=(0.0, 0.0, 0.0)):
    """mesh turned about a line along axis ("x", "y", "z") through about."""
    if not degrees:
        return mesh
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    out = []
    for p, n, uv in mesh:
        p, n = list(p), list(n)
        a, b = p[i] - about[i], p[j] - about[j]
        p[i], p[j] = about[i] + a * c - b * s, about[j] + a * s + b * c
        n[i], n[j] = n[i] * c - n[j] * s, n[i] * s + n[j] * c
        out.append((tuple(p), tuple(n), uv))
    return out


def size(mesh, x, y=None, z=None):
    y, z = x if y is None else y, x if z is None else z
    return [((p[0] * x, p[1] * y, p[2] * z), _unit(n[0] / x, n[1] / y, n[2] / z), uv) for p, n, uv in mesh]


def skin(mesh, material, tile=1.0):
    """mesh's uvs moved into one of the atlas's materials."""
    cx, cy = material % ATLAS, material // ATLAS
    edge = 0.06      # clear of the neighbours, whatever the mipmap

    def at(t, c):
        t = t * tile
        t = 1.0 if t and t == int(t) else t % 1.0
        return (c + edge + (1 - 2 * edge) * t) / ATLAS
    return [(p, n, (at(uv[0], cx), at(uv[1], cy))) for p, n, uv in mesh]


def mirrored(mesh):
    """mesh and its reflection across x 0."""
    out = list(mesh)
    for i in range(0, len(mesh), 3):
        a, b, c = [((-p[0], p[1], p[2]), (-n[0], n[1], n[2]), uv) for p, n, uv in mesh[i:i + 3]]
        out += [a, c, b]
    return out
