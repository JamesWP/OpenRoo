"""Pictures of the models, for the interface: a small software renderer.  The
HUD's icons are the very things they count."""
import math

from . import paint as P

LIGHT = (-0.42, -0.62, 0.66)


def picture(mesh, texture, size, yaw=25.0, pitch=20.0, crop=None, fine=3):
    """mesh in its texture (a paint picture) as size x size (r, g, b, a) pixels,
    0..255 and 0..1, filling the frame.  yaw turns it, pitch looks down on it.
    A mesh of [(mesh, texture)...] with no texture is several at once.
    crop (x0, z0, x1, z1), each 0..1, shows just that part of its outline."""
    parts = mesh if texture is None else [(mesh, texture)]
    skins = [t for m, t in parts for _ in range(0, len(m), 3)]
    mesh = [v for m, _ in parts for v in m]
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def view(p):                         # right, away, up
        x, y, z = p[0] * cy - p[1] * sy, p[0] * sy + p[1] * cy, p[2]
        return x, y * cp - z * sp, y * sp + z * cp
    verts = [(view(p), view(n), uv) for p, n, uv in mesh]
    x0, x1 = min(v[0][0] for v in verts), max(v[0][0] for v in verts)
    z0, z1 = min(v[0][2] for v in verts), max(v[0][2] for v in verts)
    if crop:
        x0, x1 = x0 + (x1 - x0) * crop[0], x0 + (x1 - x0) * crop[2]
        z0, z1 = z0 + (z1 - z0) * crop[1], z0 + (z1 - z0) * crop[3]
    n = size * fine
    k = (n - 2) / max(x1 - x0, z1 - z0)
    ox, oz = (x0 + x1) / 2, (z0 + z1) / 2
    depth = [[1e9] * n for _ in range(n)]
    colour = [[None] * n for _ in range(n)]
    for i in range(0, len(verts), 3):
        texture = skins[i // 3]
        th, tw = len(texture), len(texture[0])
        pts = [((p[0] - ox) * k + n / 2, n / 2 - (p[2] - oz) * k, p[1]) for p, _, _ in verts[i:i + 3]]
        (ax, ay, ad), (bx, by, bd), (cx, cy_, cd) = pts
        area = (bx - ax) * (cy_ - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-9:
            continue
        _, (na, nb, nc), (ta, tb, tc) = zip(*verts[i:i + 3])
        for y in range(max(0, int(min(ay, by, cy_))), min(n, int(max(ay, by, cy_)) + 1)):
            for x in range(max(0, int(min(ax, bx, cx))), min(n, int(max(ax, bx, cx)) + 1)):
                px, py = x + 0.5, y + 0.5
                b = ((px - ax) * (cy_ - ay) - (cx - ax) * (py - ay)) / area
                c = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / area
                a = 1 - b - c
                if a < 0 or b < 0 or c < 0:
                    continue
                d = a * ad + b * bd + c * cd
                if d >= depth[y][x]:
                    continue
                depth[y][x] = d
                nx, ny, nz = (a * na[j] + b * nb[j] + c * nc[j] for j in range(3))
                ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                lit = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / ln
                u, v = a * ta[0] + b * tb[0] + c * tc[0], a * ta[1] + b * tb[1] + c * tc[1]
                t = texture[int(v * th) % th][int(u * tw) % tw]
                shine = 90 * max(0.0, lit) ** 14
                f = 0.55 + 0.75 * max(0.0, lit)
                colour[y][x] = tuple(min(255.0, q * f + shine) for q in t[:3])
    out = []
    for y in range(size):
        row = []
        for x in range(size):
            some = [c for r in colour[y * fine:(y + 1) * fine] for c in r[x * fine:(x + 1) * fine] if c]
            m = len(some)
            row.append((sum(c[0] for c in some) / m, sum(c[1] for c in some) / m, sum(c[2] for c in some) / m,
                        m / fine ** 2) if m else (0, 0, 0, 0.0))
        out.append(row)
    return out


def outlined(pic, width, colour=(16, 18, 26)):
    """pic with a dark edge width pixels wide behind it."""
    n = len(pic)
    near = [(dx, dy) for dx in range(-width, width + 1) for dy in range(-width, width + 1)
            if dx * dx + dy * dy <= width * width + 1]
    out = []
    for y in range(n):
        row = []
        for x in range(n):
            r, g, b, a = pic[y][x]
            if a < 1:
                edge = max(pic[y + dy][x + dx][3] for dx, dy in near if 0 <= x + dx < n and 0 <= y + dy < n)
                whole = a + edge * (1 - a)
                if whole:
                    r, g, b = P.mix(colour, (r, g, b), a / whole)
                a = whole
            row.append((r, g, b, a))
        out.append(row)
    return out
