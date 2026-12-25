"""The worlds: what tells one theme from another.

    Meadow   floating garden islands in the sun
    Cavern   ruins over a glowing underground lake, in fog
    Dust     a walled desert town, for one level only; built as Cavern is
    Orbit    a space station's decks above a planet

A world's colours are 0xRRGGBB; everything that paints or models takes the
world and draws in them.  Its kind is the world whose shapes it has, itself or
another's.  The materials are the atlas every model of the world
is skinned from (materials.py).
"""
from types import SimpleNamespace


class World(SimpleNamespace):
    """One world, compared by name: the parts that use it run in other
    processes, on copies."""
    def __eq__(self, other):
        return self.name == other.name

    def __hash__(self):
        return hash(self.name)


MEADOW = World(
    name="Meadow", kind="Meadow", loading="MEADOW",
    ground=0x5f9e3a, ground2=0x86c04c, joint=0x3c6a26, earth=0x7a5534, earth2=0x4a3220,
    accent=0xffd23c, glow=0x6cff6c, energy=0xffb030, panel=0x24401c, rim=0xb8e08a, text=(0xffffff, 0xffe060),
    gem=0xff4f9a, metal=0xb08a50, wood=0x9a6a3c, leaf=0x4c9434, rock=0x8f8c80,
    catcher=0xd8402c, catcher2=0x2a1c18, thrower=0x6a9c30, thrower2=0xe8d8a0,
    ambient=0x848a88, fog=None)

CAVERN = World(
    name="Cavern", kind="Cavern", loading="CAVERN",
    ground=0x6d6478, ground2=0x887e90, joint=0x35303e, earth=0x4a4354, earth2=0x241f2c,
    accent=0x58e0ff, glow=0x40ffd8, energy=0x9060ff, panel=0x1c1830, rim=0x7c8cff, text=(0xe8f4ff, 0x60f0ff),
    gem=0x4ce0ff, metal=0x8c6a48, wood=0x6a4a30, leaf=0x3a8c78, rock=0x5c5468,
    catcher=0x7a4cc0, catcher2=0x1c1424, thrower=0x8a7c70, thrower2=0xff7030,
    ambient=0x686a88, fog=(14, 46, 0x141a30))

DUST = World(
    name="Dust", kind="Cavern", loading="DUST",
    ground=0xc09a62, ground2=0xdcbc84, joint=0x8a6a40, earth=0xb08a54, earth2=0x7a5a34,
    accent=0xffd060, glow=0xffe0a0, energy=0xff9030, panel=0x3a2814, rim=0xe8c080, text=(0xfff4dc, 0xffc850),
    gem=0x50d0ff, metal=0x9a8a70, wood=0x9c6c38, leaf=0x7a9440, rock=0xb49468,
    catcher=0xc08030, catcher2=0x2c1c10, thrower=0xa88c60, thrower2=0xff6030,
    ambient=0x948a78, fog=None)

ORBIT = World(
    name="Orbit", kind="Orbit", loading="ORBIT",
    ground=0x8a96a4, ground2=0xaab6c2, joint=0x3a4450, earth=0x5a6674, earth2=0x28303a,
    accent=0xff8a30, glow=0x40c0ff, energy=0x40ff9a, panel=0x101c30, rim=0x50c0ff, text=(0xffffff, 0xffb050),
    gem=0x60ff70, metal=0xb4bec8, wood=0x607080, leaf=0x3878c8, rock=0x6a6058,
    catcher=0xe8a020, catcher2=0x283038, thrower=0xc8ccd4, thrower2=0xff3848,
    ambient=0x68707e, fog=None)

WORLDS = (MEADOW, CAVERN, DUST, ORBIT)
