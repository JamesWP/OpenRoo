"""A world's theme file (src/drawhelpers/theme.cpp reads it): which models,
textures, particles and effects draw each kind of thing.

A record is a model, a field (a tile-top square), a billboard or a particle
system.  Under it go its placement keywords, then its textures, each drawn as
a pass with its own blend, condition and effect.
"""
from .surfaces import VARIATIONS
from .worlds import ORBIT

ADD = ("SrcBlend One", "DestBlend One")
BLEND = ("SrcBlend SrcAlpha", "DestBlend InvSrcAlpha")

COLOUR_KEYS = ("HUD", "MenuNewGame", "MenuLoadGame", "MenuHighscores", "MenuOptions", "MenuCredits", "MenuQuit",
               "MenuLoadGameEntries", "MenuSaveGameEntries", "MenuHighscoresEntries", "MenuOptionsControl",
               "MenuOptionsVideo", "MenuOptionsAudio", "MenuControlEntries", "MenuControlCamera",
               "MenuVideoReflection", "MenuVideoShadow", "MenuVideoHighlight", "MenuVideoParticle",
               "MenuAudio3DSound", "MenuAudioSoundVol", "MenuAudioCDMusic", "MenuAudioCDVol",
               "MenuSummaryEntries", "MenuSummaryNext", "MenuSummarySave")

# The theme's sound events (audio/themesounds.cpp) and the wave of each.
SOUNDS = {
    "MoveJJ": "step", "MoveCatcher": "catcher", "MoveThrower": "thrower", "MoveIceSliding": "ice",
    "MoveSliding": "slide", "MoveParagliding": "glide", "MoveParaglidingStart": "open", "MoveJumpPad": "spring",
    "Teleporter": "teleport", "Elevator": "lift", "Platform": "platform", "Switch": "switch", "Glue": "glue",
    "Bridge": "bridge", "DestructStart": "crack", "DestructRegen": "regen", "Obstacle": "crack",
    "Crystal": "crystal", "SplatJJ": "splat", "SplatCatcher": "splat", "SplatThrower": "splat",
    "FallJJ": "fall", "FallCatcher": "foefall", "FallThrower": "foefall", "BombTick": "tick",
    "ExplosionBomb": "boom", "ExplosionCatcher": "boom",
}


def write(w):
    low = w.name.lower()
    tex, mdl = "textures\\%s\\" % low, "models\\%s\\" % low

    def look(texture, *state):
        """One pass: a texture and its state."""
        alpha = " alpha" if BLEND[0] in state else ""
        out = ["\t\tTexture %s%s.tga%s" % ("textures\\" if "\\" in texture else tex, texture, alpha)]
        return out + ["\t\t{", *("\t\t\t" + s for s in state), "\t\t}"] if state else out

    def record(head, looks, extra=()):
        return ["\t" + head, "\t{", *("\t\t" + e for e in extra), *(l for k in looks for l in k), "\t}"]

    def field(*looks, extra=()):
        return record("Field", looks, extra)

    def model(name, *looks, extra=(), ani=None, clock=False):
        folder = "models\\roo\\" if name in ("roo", "pack") else mdl
        head = "Model %s%s.mdl" % (folder, name)
        if ani:
            head += " %s%s.ani" % (folder, ani) + (" nomovestates" if clock else "")
        return record(head, looks or (look("atlas"),), extra)

    def billboard(scale, *looks, extra=()):
        return record("Billboard %g" % scale, looks, ("NoZWrite",) + tuple(extra))

    def particles(name, *state, extra=(), texture="spark", follow="notMovable"):
        return record("ParticleSystem %s%s.par %s" % (mdl, name, follow), (look(texture, *(ADD + state)),), extra)

    env = lambda *more: look("reflection", *ADD, "Environment", *more)
    explode = ("Explode 2.4 0.25 260 0 0.5 0",)
    floating = ("RandomYAngle", "Rotate 0 0.0012 0", "Oscillate 0.06 0.003 random")

    def pickup(name, shine=False):
        halo = billboard(0.42, look("halo", *ADD), extra=("Position 0 0.34 0", "Oscillate 0.06 0.003 random"))
        return model(name, look("atlas"), *([env()] if shine else []), extra=floating + ("Specular",)) + halo

    def foe(name):
        return model(name, look(name), ani=name, extra=("Specular",))
    catcher, thrower = foe("catcher"), foe("thrower")
    if w.kind == "Orbit":
        thrower += particles("thruster", extra=("Position 0 0.15 0",), follow="movable1")

    # The player: the body, what the world has it wear, its folded glider
    # while it carries one; dead, a pale ghost of itself.
    alive, dead = "Condition Alive", "Condition Dead"
    player = model("roo", look("roo\\roo", alive), look("ghost", *ADD, dead), ani="roo") \
        + model("hat", look("atlas", alive), ani="hat") \
        + model("pack", look("atlas", "Condition Paraglide"), ani="pack")
    if w.kind == "Orbit":
        player += model("glass", look("reflection", *ADD, "Environment", alive), ani="glass", extra=("NoZWrite", "NoShadow"))

    box = "crate" if w.name == "Dust" else "atlas"
    plate = field(look("plate"))     # what stands on a tile brings the plain floor with it
    objects = {
        "John": player,
        "Catcher": catcher,
        "CatcherFX": model("catcher", look("catcher"), extra=explode) + particles("burst"),
        "Thrower": thrower,
        "ThrowerFX": model("thrower", look("thrower"), extra=explode) + particles("burst"),
        "Plate": field(look("plates")),
        "Side": field(look("side", *BLEND, "TextureAdress Wrap")),
        "Exit": field(look("exit"), look("rays", *ADD, "Turn 0.0012", "Condition Active"))
        + particles("exit", "Condition Active")
        + billboard(0.9, look("beacon", *ADD, "Condition Active"), extra=("Position 0 0.5 0", "Oscillate 0.12 0.003")),
        # Glue holds once: wet and wobbling until then, dried once "active".
        "Glue": field(look("glue", "Wobble 0.0011 0.05 0.04", "Condition InActive"), look("glue_spent", "Condition Active")),
        # A fallen tile is "active" until it is back: only then is it drawn.
        "DestructField": model("falling", look("atlas", "Condition InActive")),
        "DestructFieldFX": particles("dust"),
        "JumpPad": plate + model("jumppad", ani="jumppad", extra=("Specular",)),
        "Teleporter": field(look("teleporter"), look("swirl", *ADD, "Turn 0.003")) + particles("teleporter")
        + field(look("rays", *ADD, "Turn -0.004", "Condition Active")),
        "Slide": model("chute", look("chute", "TextureAdress Wrap")) + model("chute_frame"),
        "Ice": field(look("ice"), look("glint", *ADD, "TextureAdress Wrap", "Flash 1 0.00025 3")),
        "Switch": field(look("switch"), look("switch_glow", *ADD, "Pulse 0.004 0")),
        "Bridge": model("bridge", look("bridge"), ani="bridge"),
        "Stair": model("stair"),
        "Elevator": model("lift", extra=("Specular",)),
        "Platform": model("platform", ani="platform", extra=("Specular",)),
        "Crystal": model("crystal", look("gem"), env(), extra=floating + ("Specular",))
        + billboard(0.5, look("gem_glow", *ADD), extra=("Position 0 0.36 0", "Oscillate 0.06 0.003 random")),
        "CrystalFX": particles("crystal"),
        "CollFX": particles("collect"),
        "Ammunition": pickup("ammo", shine=True),
        "Freeze": pickup("freeze"),
        "Speed": pickup("speed"),
        "Life": model("life", look("atlas"), env(), extra=("RandomYAngle", "Rotate 0 0.0012 0", "Specular", "Pump 0.18 0.18 0.18 0.006"))
        + billboard(0.42, look("halo", *ADD), extra=("Position 0 0.34 0",)),
        "Time": pickup("time"),
        "Protection": pickup("protection", shine=True),
        "Paraglide": pickup("paraglide"),
        "ParaglideFX": model("glider") + particles("wake", extra=("Position 0 1.2 0",)),
        "Surprise": pickup("surprise"),
        "ProtectionFX": model("bubble", env(), extra=("Position 0 0.5 0", "NoZWrite", "NoShadow", "Rotate 0 0.002 0",
                                                      "Pump 0.06 0.06 0.06 0.008"))
        + particles("shield"),
        "Bomb": model("bomb", look("atlas"), env(), extra=("Specular", "Pump 0.10 0.10 0.10 0.02"))
        + particles("fuse", extra=("Position 0.07 0.55 0",)),
        "Explosion": model("bomb", extra=explode) + particles("explosion") + particles("embers"),
        "SpeedFX": particles("speed", follow="movable2"),
        "Obstacle": plate + model("obstacle", look(box, "Condition InActive")),
        "ObstacleFX": plate + model("obstacle", look(box), extra=("Explode 3 0.4 260 0 0.4 0",)),
    }

    lines = ["// %s (tools/gen_assets.py made this; tools/freeassets/theme.py)" % w.name, "", "Environment", "{"]
    for slot, name in (("HUD", "hud"), ("Menu", "menu"), ("Edge", "edge"), ("Pointer", "pointer"), ("Radar", "radar"),
                       ("Freeze", "bonus_freeze"), ("InverseControl", "bonus_inverse"), ("Protection", "bonus_protection"),
                       ("Slowdwon", "bonus_slow"), ("Speed", "bonus_speed")):
        lines.append("\t%s\t%s%s.tga alpha" % (slot, tex, name))
    lines += ["\t%sTextColors\t%06X\t%06X" % ((key,) + w.text) for key in COLOUR_KEYS]
    lines.append("\tAmbient\t%06X" % w.ambient)
    if w.fog:
        lines.append("\tFog linear %g %g %06X" % w.fog)
    lines += ["\tSky\t%ssky\\sky" % tex, "\tSideHeight\t1.0", "\tFloorVariations\t%d" % VARIATIONS]
    lines += ["\tSound %s\twaves\\%s\\%s.wav" % (event, low, wave) for event, wave in SOUNDS.items()]
    lines.append("}")
    for name, body in objects.items():
        lines += ["", name, "{", *body, "}"]
    return ("\r\n".join(lines) + "\r\n").encode("ascii")
