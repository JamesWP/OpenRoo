"""The interface art: the HUD, the radar and needle, the menu panel, its
headings and widgets.

Each image is drawn against where the game puts it, in the 640x480 space the
layout code uses (screens/hud.cpp, screens/menuscreens.cpp), at two or more
pixels to the unit:

    HUD      256x256; the top half is the left corner panel, drawn 1:1 at
             (0..256, 0..126), the bottom half the right one at (384..640,
             0..126).  The timer sits between them, about x 208..432 and
             y 0..42, so neither panel reaches in there.
    needle   a 128x128 quad turned about its centre at (541, 92): straight
             up at half vitality, left at none, right at full.
    radar    a 128x128 disc at (576, 416); the foes are white blips on it.
    menu     256x256 at (192..448, 112..368); the controls page, the captions
             and the score overlay stretch its middle fifth over the screen,
             so that is plain.
    edge     the bar along the top of the captions, stretched across.
    menu_N   two 128x64 headings each, drawn at (256..384, 112..176).
    widgets  20x20: the toggle's on and off, a dial and its knob, which
             turns through 270 degrees, and the cursor marker, mirrored on
             the right.

A world's panels are framed in what it is built of: planks, runestone, hull
plate.  The menus' headings and widgets serve every world, in gold on slate.
"""
import functools
import math

from . import creatures, materials, paint as P, props, roo, surfaces
from .canvas import Canvas, arc, circle, polygon, rect, ring, segment
from .materials import BARK, METAL, ROCK
from .render import outlined, picture
from .worlds import CAVERN, MEADOW, ORBIT

GOLD, SLATE = 0xf0c040, 0x1c2434
TEXT = 0xffffff

# The headings, in each menu_N texture's order: top half, bottom half.
HEADINGS = {
    1: ("MAIN MENU", "LOAD GAME"),
    2: ("HIGHSCORES", "OPTIONS"),
    3: ("CONTROLS", "VIDEO"),
    4: ("SOUND", "SAVE GAME"),
}


# ─── Panels ──────────────────────────────────────────────────────────────────

@functools.lru_cache(maxsize=None)
def _atlas(w):
    return materials.picture(w)


def _stuff(w):
    """(the picture a world's frames are cut from, how much it is brightened)."""
    kind, bright = {"Meadow": (BARK, 1.25), "Cavern": (ROCK, 1.15), "Orbit": (METAL, 1.0)}[w.kind]
    return materials.parts(w)[kind], bright


def panel(c, w, shape, box=None, band=8.0, solid=0.80):
    """A raised frame, band wide and just inside shape, round a dark
    translucent pane with a lit line where they meet."""
    tex, bright = _stuff(w)
    n = len(tex)
    dark, glow = P.rgb(w.panel), P.rgb(w.rim)

    def frame(x, y, d):
        # A half-round moulding, lit from the upper left.
        d = shape(x, y)
        gx, gy = shape(x + 0.5, y) - shape(x - 0.5, y), shape(x, y + 0.5) - shape(x, y - 0.5)
        across = math.cos(math.pi * min(1.0, max(0.0, -d / band)))
        lit = (gx * -0.5 + gy * -0.8) * across
        t = tex[int(y * 1.6) % n][int(x * 1.6) % n]
        k = bright * (0.95 + 0.55 * lit)
        if d > -1.0 or d < 1.0 - band:
            k *= 0.45                    # the edges, drawn in
        shine = 70 * max(0.0, lit) ** 6
        return tuple(min(255.0, max(0.0, v * k + shine)) for v in t[:3])

    def pane(x, y, d):
        deep = -d                        # in from the moulding
        t = tex[int(y * 0.8) % n][int(x * 0.8) % n]
        k = 0.55 + 0.45 * P.step(0, 10, deep)
        base = [(v * 0.85 + 0.12 * q) * k for v, q in zip(dark, t)]
        line = max(0.0, 1 - abs(deep - 1.6) / 1.4) + 0.28 * max(0.0, 1 - deep / 9)
        return tuple(min(255.0, b + (g - b) * min(1.0, line)) for b, g in zip(base, glow)) + (min(1.0, solid + line * 0.2),)
    c.fill(lambda x, y: shape(x, y) + band, pane, box=box)
    c.fill(lambda x, y: max(shape(x, y), -shape(x, y) - band), frame, box=box)


def stud(c, w, x, y, r=2.6):
    """A bolt, a nail or a rune's pinprick of light."""
    head = w.glow if w.kind == "Cavern" else 0xd8d8e0 if w.kind == "Orbit" else 0xe0b060
    box = (x - r - 4, y - r - 4, x + r + 4, y + r + 4)
    c.fill(circle(x + 0.5, y + 0.9, r + 0.6), 0x000000, 0.5, box=box)
    c.fill(circle(x, y, r), head, box=box)
    c.fill(circle(x + 0.5, y + 0.6, r * 0.7), 0x000000, 0.25, box=box)
    c.fill(circle(x - r * 0.3, y - r * 0.35, r * 0.35), 0xffffff, 0.9, box=box)
    if w.kind == "Cavern":
        c.fill(circle(x, y, r), w.glow, 0.5, box=box, soft=4)


def well(c, x0, y0, x1, y1, radius=6.0):
    """A sunk plate for a number to sit on."""
    shape = rect(x0, y0, x1, y1, radius)
    box = (x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    c.fill(lambda x, y: shape(x, y - 1), 0xffffff, 0.20, box=box)      # the lower lip catches the light
    c.fill(shape, lambda x, y, d: (0, 0, 0, 0.42 + 0.25 * max(0.0, 1 - (y - y0) / 6)), box=box)


def icon(w, mesh, size, texture=None, **view):
    """A model's picture, edged, size pixels across."""
    parts = mesh if mesh and isinstance(mesh[0][0], list) else [(mesh, texture or _atlas(w))]
    pic = picture(parts, None, size - 6, **view)
    pad = [(0, 0, 0, 0.0)] * size
    side = [(0, 0, 0, 0.0)] * 3
    return outlined([pad] * 3 + [side + row + side for row in pic] + [pad] * 3, 2)


def gem_icon(w, size):
    return icon(w, props.crystal(), size, surfaces.gem_picture(w), yaw=20, pitch=12)


def face(w, size):
    """The player's head, in the world's hat."""
    mesh = roo.shape()
    # Only what is above the shoulders.
    head = [i for i in range(0, len(mesh), 3) if min(mesh[i + k][0][2] for k in range(3)) > 0.60]
    return icon(w, [([mesh[i + k] for i in head for k in range(3)], roo.body().texture()),
                    (creatures.HATS[w.kind]()(), _atlas(w))], size, yaw=28, pitch=6)


def hud(w):
    c = Canvas(256, 256, 2)
    # Left, texture rows 0..126.  It stops at x 190, clear of the timer.
    left = (0, 0, 200, 112)
    panel(c, w, rect(-40, -40, 188, 96, 30), box=left)
    for x, y in ((22, 92), (176, 12), (164, 82) if w.kind == "Orbit" else (100, 92)):
        stud(c, w, x, y)
    c.text(w.name.upper(), 90, 13, 1.3, w.rim, outline=0x000000)
    well(c, 5, 27, 96, 53)               # crystals, "n/m" at (10, 32)
    c.paste(gem_icon(w, 50), 83, 40)
    well(c, 100, 33, 162, 59)            # gliders, "xN" at (121, 38)
    c.paste(icon(w, props.glider(), 54, yaw=30, pitch=28), 109, 45)
    well(c, 5, 57, 82, 83)               # bombs, "Nx" centred on (32, 62)
    c.paste(icon(w, props.bomb(), 48, yaw=30, pitch=20), 67, 69)

    # Right, screen (384..640, 0..126) = texture rows 130..256, x - 384.
    ox, oy = -384, 130
    right = (54, 130, 256, 256)
    panel(c, w, rect(446 + ox, -40 + oy, 690 + ox, 125 + oy, 38), box=right)
    for x, y in ((452, 20), (486, 116), (630, 121)):
        stud(c, w, x + ox, y + oy)
    well(c, 480 + ox, 3 + oy, 532 + ox, 24 + oy)   # lives, "xN" at (490, 6)
    c.paste(face(w, 58), 473 + ox, 17 + oy)
    c.text("LEVEL", 616 + ox, 11 + oy, 1.0, w.rim, outline=0x000000)
    well(c, 596 + ox, 18 + oy, 635 + ox, 42 + oy)  # the level, right at (630, 23)

    # The gauge, about the needle's pivot.
    px, py = 541 + ox, 92 + oy
    dial = lambda x, y: max(circle(px, py, 64)(x, y), y - (py + 16))
    near = (px - 74, py - 74, px + 74, py + 25)
    c.fill(dial, lambda x, y, d: P.mix((8, 10, 16), P.mix(P.rgb(w.panel), (255, 255, 255), 0.10),
                                       max(0.0, 1 - math.hypot(x - px, y - py) / 64)), box=near)
    c.fill(lambda x, y: abs(dial(x, y)) - 1.4, w.rim, box=near)
    span, steps = 0.9519978, 15
    for i in range(steps):                         # vitality: red, left, to green
        t = i / (steps - 1)
        k = P.ramp([(0, 0xff3020), (0.5, 0xffd020), (1, 0x30e050)], t)
        a0, a1 = -span + 2 * span * (i + 0.12) / steps, -span + 2 * span * (i + 0.88) / steps
        c.fill(arc(px, py, 46, 58, a0, a1),
               lambda x, y, d, k=k: P.mix(k, (0, 0, 0), 0.45 * (1 - P.step(46, 57, math.hypot(x - px, y - py)))), box=near)
    for i in range(5):                             # quarters
        a = -span + 2 * span * i / 4
        c.fill(segment(px + 40 * math.sin(a), py - 40 * math.cos(a), px + 44 * math.sin(a), py - 44 * math.cos(a), 1.4),
               0xffffff, 0.8, box=near)
    for hx, r, k in ((-34, 3.2, 0x803030), (34, 5.0, 0xff5060)):   # a small heart, a big one
        x, y = px + hx, py + 6
        heart = lambda u, v, x=x, y=y, r=r: min(circle(x - r * 0.62, y, r * 0.72)(u, v), circle(x + r * 0.62, y, r * 0.72)(u, v),
                                                polygon([(x - r * 1.25, y + r * 0.3), (x + r * 1.25, y + r * 0.3), (x, y + r * 1.8)])(u, v))
        c.fill(heart, k, box=near)
    return {_name(w, "hud"): c.tga()}


def _name(w, image):
    return "textures/%s/%s.tga" % (w.name.lower(), image)


def needle():
    c = Canvas(128, 128, 2)
    near = (50, 4, 78, 80)
    blade = polygon([(60.4, 66), (64, 8), (67.6, 66)])
    c.fill(lambda x, y: blade(x, y) - 1.2, 0x000000, 0.6, box=near)
    c.fill(blade, lambda x, y, d: (255, 96, 72) if x < 64 else (196, 24, 24), box=near)
    c.fill(circle(64, 64, 8), 0x101018, box=near)
    c.fill(circle(64, 64, 6.6), lambda x, y, d: P.mix((240, 240, 248), (90, 92, 104), P.step(-8, 8, x + y - 128)), box=near)
    c.fill(circle(64, 64, 2.2), 0x30323c, box=near)
    return c.tga()


def radar(w):
    c = Canvas(128, 128, 2)
    panel(c, w, circle(64, 64, 63), solid=0.72)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        stud(c, w, 64 + 59 * math.cos(a), 64 + 59 * math.sin(a), 1.7)
    glow = P.rgb(w.glow)
    # A sweep fading round behind its bright edge.
    c.fill(circle(64, 64, 53), lambda x, y, d: glow + (0.34 * max(0.0, 1 - ((math.atan2(x - 64, 64 - y) - 0.7) % (2 * math.pi)) / 6.0) ** 2.2,))
    # The blips are four units to a cell: rings at 4, 8 and 12 cells.
    for r in (16, 32, 48):
        c.fill(ring(64, 64, r - 0.5, r + 0.5), w.rim, 0.55)
    for a in range(0, 360, 30):
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        r0 = 0 if a % 90 == 0 else 45
        c.fill(segment(64 + r0 * s, 64 + r0 * k, 64 + 52 * s, 64 + 52 * k, 0.9), w.rim, 0.40)
    # The player, facing up the disc.
    c.fill(polygon([(58, 69), (64, 56), (70, 69)]), 0x000000, 0.6)
    c.fill(polygon([(59.5, 68), (64, 58), (68.5, 68)]), 0xffe060)
    return c.tga()


def menu(w):
    c = Canvas(256, 256, 2)
    panel(c, w, rect(2, 2, 254, 254, 24), band=7.5)
    gem = gem_icon(w, 44)
    tex, bright = _stuff(w)
    for x, y in ((20, 20), (236, 20), (20, 236), (236, 236)):       # a boss on each corner
        near = (x - 20, y - 20, x + 20, y + 20)
        c.fill(circle(x + 1, y + 2, 17), 0x000000, 0.45, box=near)
        c.fill(circle(x, y, 16.5), lambda u, v, d, x=x, y=y: tuple(
            min(255.0, q * bright * (0.95 - 0.028 * (u - x + v - y) * (1 if d > -5 else -0.6)))
            for q in tex[int(v * 1.6) % 64][int(u * 1.6) % 64][:3]), box=near)
        c.fill(ring(x, y, 11.0, 12.2), w.rim, box=near)
        c.paste(gem, x, y)
    return c.tga()


def bar(w):
    """The captions' top edge: a lit moulding."""
    k = P.rgb(w.rim)
    lights = (0.10, 0.75, 1.25, 1.10, 0.95, 0.80, 0.60, 0.40, 0.28, 0.20, 0.55, 0.95, 0.55, 0.12, 0.08, 0.05)
    return P.tga([[tuple(min(255.0, v * f) for v in k)] * 8 for f in lights])


def badges(w):
    """What is in force on the player, each beside its seconds left."""
    made = {
        "freeze": (0x60b8ff, icon(w, props.freeze(), 46)),
        "speed": (0xff8040, icon(w, props.speed(), 46)),
        "protection": (0xffe060, icon(w, props.protection(), 46)),
        "inverse": (0xe070ff, None), "slow": (0x98a4b8, None),
    }
    out = {}
    for name, (colour, pic) in made.items():
        c = Canvas(32, 32, 2)
        k = P.rgb(colour)
        c.fill(circle(16, 16, 15.5), 0x000000, 0.7)
        c.fill(circle(16, 16, 14.6), lambda x, y, d: P.mix(P.mix(k, (255, 255, 255), 0.5), P.mix(k, (0, 0, 0), 0.4), y / 32))
        c.fill(circle(16, 16, 12), lambda x, y, d: P.mix(P.mix(k, (0, 0, 0), 0.75), P.mix(k, (0, 0, 0), 0.35), y / 32))
        if pic:
            c.paste(pic, 16, 16)
        for dx, up in ((-4, 1), (4, -1)) if name == "inverse" else ():     # left for right
            c.fill(segment(16 + dx, 16 - 6 * up, 16 + dx, 16 + 4 * up, 2.6), 0xffffff)
            c.fill(polygon([(16 + dx - 4, 16 + 2 * up), (16 + dx + 4, 16 + 2 * up), (16 + dx, 16 + 8 * up)]), 0xffffff)
        for y in (9, 15) if name == "slow" else ():                       # sinking
            for s in (-1, 1):
                c.fill(segment(16 + 6 * s, y, 16, y + 6, 2.8), 0xffffff)
        out[_name(w, "bonus_" + name)] = c.tga()
    return out


def frames(w):
    return {_name(w, "menu"): menu(w), _name(w, "pointer"): needle(), _name(w, "radar"): radar(w), _name(w, "edge"): bar(w)}


# ─── Every world's ───────────────────────────────────────────────────────────

def _gilt(x, y, d, top=0.0, height=48.0):
    """Gold leaf, bright at the top."""
    return P.mix((255, 232, 140), (176, 112, 24), max(0.0, min(1.0, (y - top) / height)))


def headings(top, bottom):
    c = Canvas(128, 128, 2)
    for word, y0 in ((top, 0), (bottom, 64)):
        box = (0, y0, 128, y0 + 64)
        plate = rect(5, y0 + 14, 123, y0 + 50, 10)
        c.fill(lambda x, y: plate(x, y - 2), 0x000000, 0.45, box=box, soft=4)
        c.fill(plate, lambda x, y, d: _gilt(x, y, d, y0 + 14, 36), box=box)
        c.fill(lambda x, y: plate(x, y) + 2.2, lambda x, y, d: P.mix((44, 56, 84), (18, 22, 36), (y - y0 - 14) / 36), box=box)
        c.fill(lambda x, y: abs(plate(x, y) + 5) - 0.4, GOLD, 0.5, box=box)
        scale = min(2.0, 100 / (len(word) * 6))
        c.text(word, 64, y0 + 32, scale, TEXT, outline=0x000000)
    return c.tga()


def toggle(on):
    c = Canvas(32, 32, 2)
    c.fill(circle(16, 16, 15), lambda x, y, d: _gilt(x, y, d, 1, 30))
    c.fill(circle(16, 16, 12), 0x10141e)
    k = (60, 240, 90) if on else (70, 78, 92)
    c.fill(circle(16, 16, 9.5), lambda x, y, d: P.mix(P.mix(k, (255, 255, 255), 0.35), P.mix(k, (0, 0, 0), 0.45),
                                                      min(1.0, math.hypot(x - 13, y - 12) / 13)))
    if on:
        c.fill(circle(16, 16, 9.5), 0x40ff70, 0.35, soft=5)
    c.fill(circle(12.5, 11.5, 2.4), 0xffffff, 0.75 if on else 0.3)
    return c.tga()


def dial():
    """The knob's scale: ticks round 270 degrees, the gap at the bottom."""
    c = Canvas(32, 32, 2)
    c.fill(circle(16, 16, 15.5), SLATE, 0.9)
    for i in range(11):
        t = i / 10
        a = -0.75 * math.pi + 1.5 * math.pi * t
        s, k = math.sin(a), -math.cos(a)
        r, g, b = (int(v) for v in P.ramp([(0, 0x50d0ff), (0.6, 0x60ff80), (1, 0xffb040)], t))
        c.fill(segment(16 + 12 * s, 16 + 12 * k, 16 + 14.4 * s, 16 + 14.4 * k, 1.8), r << 16 | g << 8 | b)
    return c.tga()


def knob():
    """Turned by the game: its mark points up at mid value."""
    c = Canvas(32, 32, 2)
    # Ribbed round the edge and lit evenly, as it turns.
    c.fill(lambda x, y: math.hypot(x - 16, y - 16) - 9.6 - 0.5 * math.cos(16 * math.atan2(x - 16, 16 - y)), 0x30343e)
    c.fill(circle(16, 16, 7.8), lambda x, y, d: P.mix((226, 230, 240), (128, 134, 150), min(1.0, -d / 7.8)))
    c.fill(segment(16, 13.5, 16, 7.5, 2.4), 0xff4030)
    return c.tga()


def selector():
    """The cursor marker, pointing right at the row; mirrored on the right."""
    c = Canvas(32, 32, 2)
    dart = lambda x, y: max(polygon([(5, 5), (29, 16), (5, 27)])(x, y), 4 - math.hypot(x - 5, y - 16) + 1)
    c.fill(lambda x, y: dart(x, y) - 1.4, 0x000000, 0.6)
    c.fill(dart, lambda x, y, d: P.mix((255, 240, 150), (255, 190, 40), P.step(5, 16, y)) if y < 16 else
           P.mix((232, 150, 24), (168, 96, 12), P.step(16, 27, y)))
    return c.tga()


def logo():
    c = Canvas(128, 128, 2)
    c.fill(circle(64, 56, 50), lambda x, y, d: P.mix((255, 224, 120), (232, 96, 72), P.step(8, 100, y)))   # a low sun
    c.fill(ring(64, 56, 49, 52), lambda x, y, d: _gilt(x, y, d, 4, 104))
    pose = roo.hop(0.45)
    figure = [(roo.shape(**pose), roo.body().texture()), (creatures.straw_hat()(**pose), _atlas(MEADOW))]
    c.paste(icon(MEADOW, figure, 200, yaw=52, pitch=8), 64, 52)
    c.text("OPEN ROO", 64, 110, 2.3, 0xffe060, outline=0x201408)
    return c.tga()


def textures():
    t = {
        "textures/karoo128.tga": logo(),
        "textures/selector.tga": selector(),
        "textures/knopf_ein.tga": toggle(True),
        "textures/knopf_aus.tga": toggle(False),
        "textures/drehknopf.tga": knob(),
        "textures/scale.tga": dial(),
    }
    for n, (top, bottom) in HEADINGS.items():
        t["textures/menu_%d.tga" % n] = headings(top, bottom)
    return t
