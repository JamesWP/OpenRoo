"""A small 2D canvas for the interface art: shapes as signed distances,
composited in order with a one-pixel soft edge.

A shape is a function (x, y) -> distance in pixels, negative inside.  The
coordinates are pixel centres, (0.5, 0.5) the top-left pixel's.
"""
import math

from . import formats as F
from . import lettering


class Canvas:
    """width x height units, each fine x fine pixels."""
    def __init__(self, width, height, fine=1):
        self.k = fine
        self.w, self.h = width * fine, height * fine
        self.px = [[(0.0, 0.0, 0.0, 0.0)] * self.w for _ in range(self.h)]

    def _over(self, x, y, r, g, b, a):
        pr, pg, pb, pa = self.px[y][x]
        oa = a + pa * (1 - a)
        self.px[y][x] = ((r * a + pr * pa * (1 - a)) / oa, (g * a + pg * pa * (1 - a)) / oa,
                         (b * a + pb * pa * (1 - a)) / oa, oa)

    def fill(self, shape, colour, alpha=1.0, box=None, soft=0.0):
        """Paints over shape.  colour is 0xRRGGBB, or a function (x, y,
        distance) giving 0..255 channels and, if there are four, an alpha.
        box (x0, y0, x1, y1) limits the pixels visited; the whole canvas by
        default.  soft spreads the edge outward by that much, for a glow."""
        flat = None if callable(colour) else tuple(((colour >> s) & 255) / 255 for s in (16, 8, 0))
        k = self.k
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        for y in range(max(0, int(y0 * k)), min(self.h, int(math.ceil(y1 * k)))):
            for x in range(max(0, int(x0 * k)), min(self.w, int(math.ceil(x1 * k)))):
                u, v = (x + 0.5) / k, (y + 0.5) / k
                d = shape(u, v)
                a = max(0.0, 1 - max(0.0, d) / soft) ** 2 if soft else max(0.0, min(1.0, 0.5 - d * k))
                a *= alpha
                if a <= 0:
                    continue
                if flat:
                    self._over(x, y, *flat, a)
                else:
                    c = colour(u, v, d)
                    self._over(x, y, c[0] / 255, c[1] / 255, c[2] / 255, a * (c[3] if len(c) > 3 else 1.0))

    def text(self, s, cx, cy, scale, colour, outline=None):
        """s centred on (cx, cy), each glyph pixel scale units; outline is the
        colour of an edge round it."""
        width = len(s) * 6 * scale - scale
        left, top = cx - width / 2, cy - 7 * scale / 2
        shape = lettering.line(s, left, top, scale)
        box = (left - 2 * scale, top - 2 * scale, left + width + 2 * scale, top + 10 * scale)
        if outline is not None:
            self.fill(lambda x, y: shape(x, y) - 0.6 * scale, outline, 0.85, box=box)
        self.fill(shape, colour, box=box)

    def paste(self, pic, cx, cy):
        """A square picture (render.py), its pixels this canvas's, centred."""
        n = len(pic)
        x0, y0 = int(cx * self.k - n / 2), int(cy * self.k - n / 2)
        for y in range(max(0, -y0), min(n, self.h - y0)):
            for x in range(max(0, -x0), min(n, self.w - x0)):
                r, g, b, a = pic[y][x]
                if a > 0:
                    self._over(x0 + x, y0 + y, r / 255, g / 255, b / 255, a)

    def tga(self):
        return F.tga(self.w, self.h, [[(int(r * 255 + .5), int(g * 255 + .5), int(b * 255 + .5),
                                        int(a * 255 + .5)) for r, g, b, a in row] for row in self.px])


# ─── Shapes ──────────────────────────────────────────────────────────────────

def circle(cx, cy, r):
    return lambda x, y: math.hypot(x - cx, y - cy) - r


def ring(cx, cy, r0, r1):
    return lambda x, y: abs(math.hypot(x - cx, y - cy) - (r0 + r1) / 2) - (r1 - r0) / 2


def rect(x0, y0, x1, y1, radius=0.0):
    """An axis-aligned rectangle with corners rounded by radius."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 - radius, (y1 - y0) / 2 - radius

    def d(x, y):
        qx, qy = abs(x - cx) - hx, abs(y - cy) - hy
        return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - radius
    return d


def segment(ax, ay, bx, by, width):
    """A line from a to b, width wide with round ends."""
    def d(x, y):
        px, py, vx, vy = x - ax, y - ay, bx - ax, by - ay
        t = max(0.0, min(1.0, (px * vx + py * vy) / (vx * vx + vy * vy)))
        return math.hypot(px - vx * t, py - vy * t) - width / 2
    return d


def polygon(points):
    """A convex polygon, its points in either order."""
    def d(x, y):
        best = -1e9
        n = len(points)
        sign = 1 if sum((points[i][0] * points[(i + 1) % n][1] - points[(i + 1) % n][0] * points[i][1])
                        for i in range(n)) > 0 else -1
        for i in range(n):
            (ax, ay), (bx, by) = points[i], points[(i + 1) % n]
            ex, ey = bx - ax, by - ay
            ln = math.hypot(ex, ey)
            best = max(best, sign * ((x - ax) * ey - (y - ay) * ex) / ln)
        return best
    return d


def arc(cx, cy, r0, r1, a0, a1):
    """A band between radii r0 and r1, from angle a0 to a1 (radians, 0 up,
    clockwise), with square ends."""
    band = ring(cx, cy, r0, r1)

    def d(x, y):
        a = math.atan2(x - cx, cy - y)
        if a0 <= a <= a1:
            return band(x, y)
        return max(band(x, y), min(abs(a - a0), abs(a - a1)) * math.hypot(x - cx, y - cy))
    return d
