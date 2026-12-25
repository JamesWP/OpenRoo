"""The free content: every file the game needs, made from nothing.

parts() lists the pieces, each a function and its arguments returning
{path under game/: bytes}; files() makes them all, on every core.  It is
deterministic, so two runs make identical files.  Every name is one the game
opens itself or one a theme, level or script here gives; nothing is copied or
derived from the original game's data.

    worlds.py     the three worlds' names and colours
    paint.py      the texture toolkit        mesh.py    the modelling toolkit
    surfaces.py   tiles, walls and skies     props.py   items, tiles, scenery
    materials.py  the models' skins          creatures.py  the animated models
    theme.py      the theme files            scenery.py    the .leo files
    levels.py     the maps                   scripts.py    their introductions
    sounds.py     the sound effects          ui.py         HUD and menus
"""
import concurrent.futures
import math

from . import creatures, formats as F, lettering, levels, materials, paint as P, props, rig, roo, scripts, sounds, surfaces, theme, ui
from . import foes as foe_shapes
from .lettering import distance
from .worlds import CAVERN, MEADOW, ORBIT, WORLDS


# ─── Fonts and loading screens ───────────────────────────────────────────────

def font_atlas(side, cols, rows, chars, scale):
    """White letters edged in black, so they read on anything once the game
    colours them; cell i holds chars[i], scale pixels to a glyph pixel."""
    cw, ch = side // cols, side // rows
    pix = [[(0, 0, 0, 0)] * side for _ in range(side)]
    for i, c in enumerate(chars):
        if not (33 <= ord(c) < 127):
            continue
        ox, oy = i % cols * cw, i // cols * ch
        # Centred by the capitals' height; what hangs below stays in the cell.
        left, top = (cw - 5 * scale) / 2, (ch - 7 * scale) / 2
        for y in range(ch):
            for x in range(cw):
                d = distance(c, (x + 0.5 - left) / scale, (y + 0.5 - top) / scale)
                if d < 0.6:
                    face = max(0.0, min(1.0, 0.5 - d * scale))
                    edge = max(0.0, min(1.0, 0.5 - (d - 0.45) * scale)) * 0.8
                    a = face + edge * (1 - face)
                    if a > 0:
                        v = int(255 * face / a)
                        pix[oy + y][ox + x] = (v, v, v, int(255 * a))
    return F.tga(side, side, pix)


def loading(w, title):
    """A 640x480 loading screen: the world's horizon behind its name."""
    sky = surfaces.SKIES[w.name]
    small = []
    for y in range(120):
        for_row = []
        for x in range(160):
            d = ((x - 80) / 80 * 0.9, (60 - y) / 80 * 0.9 - 0.18, 1.0)
            n = math.sqrt(sum(k * k for k in d))
            for_row.append(sky(*(k / n for k in d)))
        small.append(for_row)
    pix = []
    for y in range(480):
        fy = max(0.0, min(118.99, y / 4 - 0.5))
        j, t = int(fy), fy - int(fy)
        a, b = small[j], small[j + 1]
        mid = [P.mix(p, q, t) for p, q in zip(a, b)]
        row = []
        for x in range(640):
            fx = max(0.0, min(158.99, x / 4 - 0.5))
            i = int(fx)
            row.append(P.mix(mid[i], mid[i + 1], fx - i))
        pix.append(row)
    shape = lettering.line(title, (640 - 48 * len(title) + 8) / 2, 206, 8)
    for y in range(180, 290):
        for x in range(640):
            d = shape(x + 0.5, y + 0.5)
            if d < 6:
                q = P.mix(pix[y][x], (8, 10, 18), 0.8 * max(0.0, 1 - max(0.0, d) / 6))
                pix[y][x] = P.mix(q, P.mix(P.rgb(w.text[0]), P.rgb(w.text[1]), (y - 206) / 56), max(0.0, min(1.0, 0.5 - d)))
    return F.bmp(640, 480, [[tuple(int(v) for v in c) + (255,) for c in row] for row in pix])


def interface():
    out = {}
    # The shadow pass draws each model flattened onto the ground with this
    # texture on the model's own uvs, so it must be the same all over.
    out["textures/shadow.tga"] = F.tga(2, 2, [[(0, 0, 0, 110)] * 2] * 2)
    out["textures/font2.tga"] = font_atlas(1024, 16, 16, [chr(i) for i in range(256)], 7.5)
    out["textures/numbers.tga"] = font_atlas(512, 4, 3, list("0123456789:."), 16)
    out["fonts/FONT1.FON"] = F.fon("textures\\font2.tga", 16, 16)
    out["fonts/NUMBERS.FON"] = F.fon("textures\\numbers.tga", 4, 3)
    out["bitmaps/LOADING.BMP"] = loading(MEADOW, "OPEN ROO")
    return out


# ─── A world's files ─────────────────────────────────────────────────────────

def _under(kind, w, files, ext):
    return {"%s/%s/%s.%s" % (kind, w.name.lower(), name, ext): data for name, data in files.items()}


# The sculpts each world's scenes use (scenery.py), and those of them that move.
SCULPTS = {"Meadow": ("oak", "fir", "bush", "windmill", "islet", "menhir", "fallen"),
           "Cavern": ("crag", "mushrooms", "column", "idol", "cart", "spire"),
           "Dust": ("wall", "window", "doors", "crate", "car", "palm", "tower", "signa", "signb"),
           "Orbit": ("asteroid", "buggy", "rocket", "crane")}
MOVING = ("oak", "fir", "windmill", "crane")


def textures(w):
    t = dict(surfaces.tiles(w))
    t.update({name: P.tga(rig.load(name).texture()) for name in
              SCULPTS[w.name]})
    t.update({
        "plate": P.tga(surfaces.plate(w)), "plates": surfaces.plates(w), "side": surfaces.side(w), "bridge": P.tga(rig.load(foe_shapes.BRIDGES[w.kind][0]).texture()), "swirl": surfaces.swirl(),
        "chute": surfaces.chute(w), "atlas": materials.atlas(w), "gem": surfaces.gem(w),
        "reflection": surfaces.reflection(w),
        "ghost": P.tga([[(70, 110, 150)] * 4] * 4),
        # Glows, drawn additively.
        "spark": P.glow(32, 0xffffff), "halo": P.glow(64, w.accent, 2.6), "gem_glow": P.glow(64, w.gem, 2.2),
        "beacon": P.glow(64, 0x40ff80, 2.4), "lamp": P.glow(64, {"Cavern": 0xff9040}.get(w.name, w.glow), 2.4),
        "rays": P.glow(128, 0x50ff90, 1.4, rays=4), "switch_glow": P.glow(64, 0xff5040, 1.2),
        "glint": P.tga(P.picture(64, lambda x, y: (90.0 * max(0.0, 1 - abs((x + y) % 64 - 32) / 5),) * 3)),
    })
    if w.name == "Dust":
        t["sand"] = surfaces.sand()
    return _under("textures", w, t, "tga")


def sky(w, face):
    return {"textures/%s/sky/sky_%s.tga" % (w.name.lower(), face): surfaces.sky_face(w, face)}


def _clock(frames, fps):
    """The .ani of a model that only loops."""
    return ("WALK_FORWARD\t0\t%d\t%d\r\n" % (frames, fps)).encode("ascii")


def _animated(folder, shapes, clips):
    out = {}
    for name, shape in shapes.items():
        frames, table = creatures.build(shape, clips)
        out["models/%s/%s.mdl" % (folder, name)] = F.mdl(frames)
        out["models/%s/%s.ani" % (folder, name)] = table
    return out


def player():
    """The player, the same in every world but for what it wears."""
    files = _animated("roo", {"roo": roo.shape, "pack": creatures.backpack()}, roo.CLIPS)
    files["textures/roo/roo.tga"] = P.tga(roo.body().texture())
    return files


def costume(w):
    shapes = {"hat": creatures.HATS[w.kind]()}
    if w.kind == "Orbit":
        shapes["glass"] = creatures.space_glass()
    return _animated(w.name.lower(), shapes, roo.CLIPS)


def foes(w):
    out = {}
    for kind, name in zip(("catcher", "thrower"), creatures.FOES[w.kind]):
        out.update(_animated(w.name.lower(), {kind: foe_shapes.shape(name)}, foe_shapes.clips(name)))
        out["textures/%s/%s.tga" % (w.name.lower(), kind)] = P.tga(rig.load(name).texture())
    return out


def models(w):
    m = {n: getattr(props, n)() for n in ("crystal", "ammo", "freeze", "speed", "life", "time", "protection", "paraglide",
                                          "glider", "surprise", "bomb")}
    m.update({n: getattr(props, n)(w) for n in ("stair", "lift", "falling", "obstacle", "chute", "chute_frame")})
    m["bubble"] = props.ball(0.62, seg=16, rings=10)
    for i, b in enumerate(props.blocks(w)):
        m["block%d" % i] = b
    m.update({"slab%d" % i: props.slab(i, surfaces.VARIATIONS) for i in range(surfaces.VARIATIONS ** 2)})
    m.update({n: rig.load(n).mesh({}) for n in SCULPTS[w.name] if n not in MOVING})
    loops = {"jumppad": (props.jumppad(), 24), "platform": (props.platform(w), 20), "bridge": (foe_shapes.bridge(w), 30)}    # fps unused: the game's own phase
    if w.kind == "Meadow":
        m.update(trim=props.flower(), apples=props.apples())
        loops.update(oak=(foe_shapes.swaying("oak", "crown"), 7), fir=(foe_shapes.swaying("fir", "crown", much=1.4), 6),
                     windmill=(foe_shapes.windmill(), 14), flyer=(props.butterfly(), 24))
    elif w.kind == "Cavern":
        m.update(islet=props.stalactites(), boulder=props.boulder(), shards=props.shards(), torch=props.torch(), trim=props.size(props.shards(5), 0.16))
        loops.update(flyer=(props.bat(), 24))
    else:
        m.update(module=props.module(), dish=props.dish(), flyer=props.satellite(),
                 trim=props.size(props.torch(), 0.32))
        loops.update(dish_head=(props.dish_head(), 6), crane=(foe_shapes.crane(), 8))
    if w.name == "Dust":
        m.update(obstacle=m["crate"], sand=props.sand())
    files = {n: F.mdl([mesh]) for n, mesh in m.items()}
    files.update({n: F.mdl(frames) for n, (frames, _) in loops.items()})
    tables = {}
    for n, (frames, fps) in loops.items():
        # A phase can touch 1, so those keep their last frame spare.
        tables[n] = _clock(len(frames) - (n in ("jumppad", "platform", "bridge")), fps)
    return {**_under("models", w, files, "mdl"), **_under("models", w, tables, "ani")}


def particles(w):
    g, e, gem = w.glow, w.energy, w.gem
    pale = sum(int(v) << s for v, s in zip(P.mix(P.rgb(g), (255, 255, 255), 0.6), (16, 8, 0)))
    out = {
        # Bursts: the whole count at once (the default rate).
        "explosion": F.par(140, 0.42, [(0xffa040, 3), (0xffe080, 1), (0xff4020, 2)], (0.55, 0.15), speed=(3.2, 1.0),
                           spread=(30, 12, 30), fade_ms=420, floor=True),
        "embers": F.par(60, 0.10, [(0xffe0a0, 1), (0xff9030, 1)], (1.1, 0.4), speed=(6.0, 2.0), spread=(1, 0.5, 1),
                        gravity=11, fade_ms=300, floor=True),
        "burst": F.par(70, 0.26, [(e, 2), (0xffffff, 1), (w.catcher, 2)], (0.6, 0.2), speed=(3.5, 1.0), spread=(1, 0.6, 1),
                       pos=(0, 0.3, 0), gravity=7, fade_ms=300, floor=True),
        "crystal": F.par(44, 0.15, [(gem, 3), (0xffffff, 1)], (0.65, 0.2), speed=(4.0, 1.0), spread=(1, 0.3, 1),
                         pos=(0, 0.4, 0), gravity=9, fade_ms=300),
        "collect": F.par(40, 0.16, [(0xffff60, 1), (0xff80ff, 1), (0x80ff80, 1)], (0.7, 0.2), speed=(5.0, 1.0),
                         spread=(0.4, 0.3, 0.4), pos=(0, 0.4, 0), gravity=14, fade_ms=250),
        "dust": F.par(36, 0.24, [(0x706050, 2), (0x504030, 1)], (0.7, 0.2), speed=(0.3, 0.3), spread=(1, 1, 1),
                      box=((-0.45, -0.4, -0.45), (0.45, 0.05, 0.45)), gravity=7, fade_ms=300),
        # Streams: a few a second, for as long as the object is there.
        "exit": F.par(60, 0.12, [(0x60ff90, 2), (0xffffff, 1)], (1.2, 0.3), speed=(1.0, 0.2), spread=(0.05, 0.1, 0.05),
                      box=((-0.4, 0, -0.4), (0.4, 0.05, 0.4)), rate=40),
        "teleporter": F.par(40, 0.10, [(0xc060ff, 2), (0xffffff, 1)], (0.9, 0.2), speed=(1.5, 0.2), spread=(0.02, 0.1, 0.02),
                            box=((-0.3, 0, -0.3), (0.3, 0.05, 0.3)), rate=30),
        "fuse": F.par(60, 0.08, [(0xffe080, 2), (0xff4020, 1)], (0.25, 0.05), speed=(1.5, 0.3), spread=(1, 1, 1), gravity=2,
                      rate=150, fade_ms=200),
        "shield": F.par(120, 0.10, [(0xffff80, 2), (0xffffff, 1)], (0.8, 0.1), speed=(0.6, 0.1), spread=(0.05, 0, 0.05),
                        pos=(0, 0.1, 0), pos_spread=(0.42, 0.05, 0.42), rate=120, fade_ms=300),
        "speed": F.par(80, 0.16, [(0xff8040, 1), (0xffe080, 1)], (0.6, 0.1), pos_spread=(0.08, 0.10, 0.08),
                       spread=(0.01, 0, 0.01), rate=60, fade_ms=200),
        "wake": F.par(40, 0.07, [(0xffffff, 1), (pale, 1)], (0.8, 0.2), speed=(-0.8, 0.2), spread=(0.1, 0.1, 0.1),
                      pos_spread=(0.8, 0.02, 0.2), rate=30, fade_ms=300),
        "thruster": F.par(40, 0.13, [(g, 2), (0xffffff, 1)], (0.3, 0.05), speed=(-1.1, 0.2), spread=(0.15, 0.1, 0.15),
                          pos_spread=(0.07, 0, 0.07), rate=60, fade_ms=150),
        # The .leo files'.
        "fire": F.par(50, 0.34, [(0xff7020, 3), (0xffc050, 2), (0xc02808, 1)], (0.55, 0.15), speed=(1.1, 0.3),
                      spread=(0.12, 0.1, 0.12), pos_spread=(0.05, 0.02, 0.05), rate=45, fade_ms=300),
        "fall": F.par(160, 0.20, [(0x205868, 2), (0x40a0a8, 1)], (1.9, 0.3), speed=(0.6, 0.2), direction=(1, 0.3, 0),
                      spread=(0.1, 0.1, 0.25), pos_spread=(0.1, 0, 0.35), gravity=4, rate=80, fade_ms=600),
        "comet": F.par(60, 0.22, [(g, 2), (0xffffff, 1)], (0.7, 0.2), speed=(0.6, 0.3), spread=(1, 1, 1), rate=60, fade_ms=400),
        # Slow lights all round the level: pollen, spores, dust in the sun.
        "motes": F.par(150, 0.09 if w.kind != "Cavern" else 0.13, [(0xffffc0, 1), (pale, 2)] if w.kind != "Cavern" else [(g, 2), (e, 1)],
                       (6.0, 1.5), speed=(0.35, 0.2), spread=(0.5, 0.3, 0.5), box=((-12, 0, -9), (12, 6, 9)), rate=24, fade_ms=1500),
    }
    return _under("models", w, out, "par")


def world_misc(w):
    return {**models(w), **particles(w), "themes/%s.thm" % w.name: theme.write(w),
            "bitmaps/%s.bmp" % w.name: loading(w, w.loading)}


# ─── Everything ──────────────────────────────────────────────────────────────

def parts():
    """{group: [(function, arguments)]}, the slowest first."""
    def each(*fns):
        return [(fn, (w,)) for fn in fns for w in WORLDS]
    return {
        "models": [(player, ())] + each(world_misc, costume, foes),
        "textures": [(sky, (w, face)) for w in WORLDS for face in surfaces.FACES] + each(textures),
        "ui": each(ui.hud, ui.frames, ui.badges) + [(interface, ()), (ui.textures, ())],
        "sounds": each(sounds.world) + [(sounds.common, ())],
        "levels": [(scripts.files, ((w,),)) for w in WORLDS] + [(levels.files, (WORLDS,))],
    }


def _run(part):
    fn, args = part
    return fn(*args)


def files(only=None):
    """Every file, or one group's."""
    for w in WORLDS:                    # first: a mistake in a map shows at once
        for _, _, _, text in levels.LEVELS[w.name]:
            levels.compile_map(text)
    groups = parts()
    jobs = groups[only] if only else [part for group in groups.values() for part in group]
    out = {}
    with concurrent.futures.ProcessPoolExecutor() as pool:
        for made in pool.map(_run, jobs):
            out.update(made)
    return out
