/* A cell of each world's bridge, laid out flat along -y, the way it extends.
 * Four links, "seg0" nearest the anchor, each hinged at its near edge, so the
 * cell can unroll, unfold or drop into place (tools/freeassets/foes.py). */
#include "sculpt.h"

static const char *SEG[4] = {"seg0", "seg1", "seg2", "seg3"};

static void links(Sculpt &s)
{
    for (int i = 0; i < 4; i++)
        s.bone(SEG[i], i ? SEG[i - 1] : "", {0, .5f - .25f * i, -.03f}, {0, .25f - .25f * i, -.03f});
}

static V3 grained(V3 c, V3 p, float size, float much) { return c * (1 - much + 2 * much * fbm3(p * (1 / size), 3)); }

/* Meadow: a frond that unrolls, broad leaves for a deck. */
Sculpt fern()
{
    Sculpt s;
    s.name = "fern"; s.triangles = 1100; s.texture = 512; s.hollow = .05f;
    links(s);
    std::vector<Ring> rib, rail;
    for (int i = 0; i <= 8; i++) {
        float y = .5f - .125f * i;
        rib.push_back({{0, y, -.050f}, .042f, .038f});
        rail.push_back({{.40f + .025f * std::sin(i * 1.571f), y, -.030f + .015f * std::cos(i * 1.571f)}, .030f, .030f});
    }
    s.loft("rib", rib, 0, 0x7a9a3c, "seg0 seg1 seg2 seg3");
    s.mirrored(s.loft("rail", rail, .01f, 0x86683c, "seg0 seg1 seg2 seg3"));
    for (int i = 0; i < 4; i++) {
        float y = .375f - .25f * i;
        for (int k = 0; k < 2; k++) {
            float at = y + .0625f - .125f * k, z = -.022f + .005f * k;
            s.mirrored(s.add("leaf", [=](V3 p) {          // a pointed oval, cupped along its vein
                V3 q = p - V3{.215f, at, z};
                q.y += q.x * .22f;
                float w = .100f * std::sqrt(std::max(0.f, 1 - (q.x / .245f) * (q.x / .245f)));
                float top = .012f - .9f * q.y * q.y + .010f * std::cos(q.x * 9);
                return std::max({(std::fabs(q.y) - w) * .8f, std::fabs(q.z - top) - .011f, std::fabs(q.x) - .245f});
            }, .008f, 0x5aa03a, SEG[i]));
        }
    }
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour; float ax = std::fabs(p.x);
        if (s.near("rail") < .004f) return mix(rgb(0x4c3820), rgb(0xa8885c), smooth(.25f, .75f, fbm3({p.x * 30, p.y * 6, p.z * 30}, 3)));
        if (s.near("rib") < .004f) return grained(rgb(0x90b04c), p, .03f, .15f);
        float y = (p.y + (ax - .215f) * .22f + .5f) * 8, f = y - std::floor(y), leaf = noise3({std::floor(y) * 5.3f + .5f, p.x > 0 ? 3.5f : 8.5f, .5f});
        c = mix(rgb(0x3e8a30), rgb(0x86c448), .25f + .6f * leaf);
        float vein = smooth(.07f, .02f, std::fabs(f - .5f));
        float side = std::fabs(f - .5f) * 1.6f + ax * 14; side -= std::floor(side);
        vein = std::max(vein, .55f * smooth(.12f, .04f, std::fabs(side - .5f)));
        c = mix(c, rgb(0xcfe88c), .6f * vein);
        c = mix(c, rgb(0x2c6424), .6f * smooth(.34f, .5f, std::fabs(f - .5f)));
        return grained(c, p, .02f, .08f) * (s.n.z < 0 ? .6f : 1.f);
    };
    return s;
}

/* Cavern: slabs of rune-cut stone on chains. */
Sculpt slabs()
{
    Sculpt s;
    s.name = "slabs"; s.triangles = 800; s.texture = 512; s.hollow = .04f;
    links(s);
    for (int i = 0; i < 4; i++) {
        float y = .375f - .25f * i, in = .02f * ((i * 3) % 4) / 3;
        s.add("slab", lumpy(boxField({0, y, -.040f}, {.42f - in, .112f, .040f}, .014f), .06f, .006f), 0, 0x7a7088, SEG[i]);
        s.mirrored(s.add("link", ringField({.37f, y - .125f, -.040f}, .034f, .011f, {0, 90, 0}), .002f, 0xb08a58, SEG[i]));
    }
    s.paint = [](const Spot &s) {
        V3 p = s.p; float ax = std::fabs(p.x);
        if (s.near("link") < .003f) return mix(rgb(0x5c4430), rgb(0xd0a468), smooth(.3f, .7f, fbm3(p * 40, 2)));
        V3 c = mix(rgb(0x4a4356), rgb(0x9a90a8), smooth(.3f, .7f, fbm3(p * 12, 4)));
        if (s.n.z > .5f) {                                // a rune on each, and a lit groove round it
            float y = (.5f - p.y) * 4; int i = (int)y; float f = (y - i - .5f) * .25f;
            float a = std::fabs(ax - .10f - .25f * std::fabs(f)), b = std::fabs(std::fabs(f) - .035f - (i & 1 ? .10f * std::fabs(ax - .05f) : 0.f));
            float cut = std::min(ax < .20f ? a : 1.f, ax < .075f ? b : 1.f);
            cut = std::min(cut, std::max(std::fabs(ax - .33f), std::fabs(f) - .07f));
            c = mix(c, mix(rgb(0x58ffe0), rgb(0xe0fffa), smooth(.004f, .0f, cut)), smooth(.013f, .006f, cut));
        }
        return grained(c, p, .012f, .10f);
    };
    return s;
}

/* Orbit: a deck that unfolds, its edges lit. */
Sculpt deck()
{
    Sculpt s;
    s.name = "deck"; s.triangles = 700; s.texture = 512; s.hollow = .03f;
    links(s);
    for (int i = 0; i < 4; i++) {
        float y = .375f - .25f * i;
        s.add("panel", boxField({0, y, -.030f}, {.40f, .119f, .026f}, .008f), 0, 0xaab4c2, SEG[i]);
        s.mirrored(s.add("edge", boxField({.42f, y, -.024f}, {.030f, .121f, .030f}, .010f), .002f, 0x40c8ff, SEG[i]));
        s.add("hinge", drumField({0, y + .122f, -.036f}, .022f, .30f, .006f, {0, 90, 0}), .002f, 0x4a5464, SEG[i]);
    }
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour; float ax = std::fabs(p.x);
        if (s.near("edge") < .002f) return s.n.z > .5f ? mix(rgb(0x40c8ff), rgb(0xf0fcff), smooth(.02f, .008f, std::fabs(ax - .42f))) : rgb(0x5a6878);
        c = c * (.86f + .22f * fbm3(p * 26, 3));
        if (s.near("panel") < .002f && s.n.z > .5f) {     // tread plate between two hazard bars
            float y = (.5f - p.y) * 4, f = y - std::floor(y);
            float u = p.x * 22, v = f * 5.5f, k = (int)(std::floor(u) + std::floor(v)) & 1 ? 1.f : -1.f;
            float t = std::fabs((u - std::floor(u) - .5f) + k * (v - std::floor(v) - .5f)), l = std::fabs((u - std::floor(u) - .5f) - k * (v - std::floor(v) - .5f));
            c = c * (1 + .30f * smooth(.22f, .10f, t) * smooth(.62f, .45f, l));
            if (ax > .325f && ax < .375f) c = std::sin((p.x * (p.x > 0 ? 1 : -1) + p.y) * 75) > 0 ? rgb(0xff9030) : rgb(0x242c38);
        }
        return c;
    };
    return s;
}
