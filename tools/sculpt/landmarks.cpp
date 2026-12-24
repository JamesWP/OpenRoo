/* What a level is built round: the big things that make one place unlike
 * another.  About a unit to a cell; most stand on one or in a gap of a few. */
#include "sculpt.h"

static V3 weathered(const Spot &s, unsigned dark, unsigned light, float size)
{
    V3 c = mix(rgb(dark), rgb(light), smooth(.28f, .72f, fbm3(s.p * size, 4)));
    return c * (.86f + .26f * noise3(s.p * (size * 6)));
}
static V3 moss(const Spot &s, V3 c, unsigned green, float much)
{
    return mix(c, rgb(green) * (.8f + .4f * noise3(s.p * 45)), much * smooth(.25f, .7f, s.n.z * .7f + .8f * (fbm3(s.p * 5, 3) - .35f)));
}
static V3 plate(const Spot &s, V3 c, float every)
{
    auto seam = [&](float x) { float f = x / every; return smooth(.475f, .492f, std::fabs(f - std::floor(f) - .5f)); };
    float line = std::max({seam(s.p.x) * (std::fabs(s.n.x) < .6f), seam(s.p.y) * (std::fabs(s.n.y) < .6f), seam(s.p.z) * (std::fabs(s.n.z) < .6f)});
    c = c * (.90f + .18f * fbm3(s.p * 7, 3)) * (1 - .45f * line);
    return mix(c, rgb(0x5a5048), .30f * smooth(.60f, .80f, fbm3(s.p * 9 + V3{4, 4, 4}, 4)));
}

/* A tall standing stone, a spiral cut in its face. */
Sculpt menhir()
{
    Sculpt s;
    s.name = "menhir"; s.triangles = 420; s.texture = 512; s.cell = .018f; s.hollow = .1f;
    s.bone("stone", "", {0, 0, 0}, {0, 0, 1});
    s.add("stone", lumpy([](V3 p) {
        float t = clamp01(p.z / 1.6f), w = mixf(.36f, .23f, t), d = mixf(.24f, .15f, t);
        float x = p.x - .06f * t;
        return std::max({std::fabs(x) + .35f * std::fabs(p.y) - w, std::fabs(p.y) - d, p.z - 1.55f - .35f * x, -.1f - p.z}) * .85f - .03f;
    }, .22f, .05f, 3), 0, 0x8f8c80, "stone");
    s.paint = [](const Spot &s) {
        V3 c = weathered(s, 0x6a675e, 0xb4b0a2, 6);
        float x = s.p.x - .04f, z = s.p.z - .98f, r = std::hypot(x, z), a = std::atan2(z, x);
        if (s.p.y < 0 && r < .20f) {
            float k = std::fmod(r / .055f + a / 6.2832f + 4, 1.f);
            c = mix(c, rgb(0x3e3c38), .75f * smooth(.20f, .12f, std::fabs(k - .5f)) * smooth(.20f, .18f, r));
        }
        return moss(s, c, 0x6a9a3c, .9f * smooth(1.0f, .0f, s.p.z) + .35f);
    };
    return s;
}

/* A trunk brought down long ago, hollow at the end. */
Sculpt fallen()
{
    Sculpt s;
    s.name = "fallen"; s.triangles = 520; s.texture = 512; s.cell = .014f; s.hollow = .1f;
    s.bone("log", "", {0, 0, 0}, {0, 0, .4f});
    s.add("log", lumpy(loftField({{{-.95f, 0, .24f}, .25f, .25f}, {{-.2f, .04f, .22f}, .21f, .21f}, {{.95f, -.03f, .20f}, .18f, .18f}}), .15f, .03f), 0, 0x6e4c30, "log");
    s.loft("stub", {{{.25f, 0, .30f}, .07f, .07f}, {{.36f, -.14f, .56f}, .045f, .045f}}, .05f, 0x6e4c30, "log");
    s.carve(s.ball("hole", {-1.18f, 0, .25f}, {.45f, .17f, .17f}, .02f, 0x241a12, "log"));
    s.carve(s.add("end", [](V3 p) { return .92f - p.x; }, 0, 0xd8b078, "log"));
    s.carve(s.add("endL", [](V3 p) { return p.x + .95f; }, 0, 0xd8b078, "log"));
    for (int i = 0; i < 5; i++) {
        float x = -.6f + .13f * i, z = .43f - .02f * i;
        s.loft("stem", {{{x, -.05f + .04f * (i % 3), z - .05f}, .014f, .014f}, {{x, -.05f + .04f * (i % 3), z + .07f}, .012f, .012f}}, .004f, 0xf0e4cc, "log", {0, 1, 0});
        s.ball("cap", {x, -.05f + .04f * (i % 3), z + .075f}, {.050f, .050f, .032f}, .004f, 0xc8402c, "log");
    }
    s.paint = [](const Spot &s) {
        V3 p = s.p;
        if (s.near("cap") < .004f) return s.n.z < -.1f ? rgb(0xf0e4cc) : mix(rgb(0xc83a26), rgb(0xfff4e4), smooth(.66f, .74f, noise3(p * 34)));
        if (s.near("stem") < .004f) return rgb(0xf0e4cc);
        float r = std::hypot(p.y, p.z - .22f), a = std::atan2(p.z - .22f, p.y);
        if (std::fabs(s.n.x) > .75f) return mix(rgb(0xc89a60), rgb(0x8a5c34), .5f + .5f * std::sin(r * 170 + 2 * noise3(p * 9)));
        V3 c = mix(rgb(0x3a2818), rgb(0x8c6844), smooth(.25f, .75f, fbm3({p.x * 4, std::cos(a) * 5, std::sin(a) * 5}, 4)));
        if (r < .15f) c = c * .45f;
        return moss(s, c, 0x5c9838, 1.f);
    };
    return s;
}

/* A fluted column, broken off, its drum fallen beside it. */
Sculpt column()
{
    Sculpt s;
    s.name = "column"; s.triangles = 620; s.texture = 512; s.cell = .015f; s.hollow = .1f;
    s.bone("stone", "", {0, 0, 0}, {0, 0, 1});
    auto flutes = [](V3 p, float r) { float a = std::atan2(p.y, p.x); return std::hypot(p.x, p.y) - r + .016f * std::fabs(std::cos(a * 6)); };
    s.add("plinth", boxField({0, 0, .07f}, {.40f, .40f, .08f}, .02f), 0, 0x9a90a8, "stone");
    s.add("foot", drumField({0, 0, .19f}, .33f, .05f, .03f), .01f, 0x9a90a8, "stone");
    s.add("shaft", [=](V3 p) { return std::max({flutes(p, .265f - .02f * p.z), .1f - p.z, p.z - 1.45f - .35f * p.x - .22f * noise3(p * 7)}) * .8f; }, .01f, 0x9a90a8, "stone");
    s.paint = [](const Spot &s) {
        V3 c = weathered(s, 0x5e566a, 0xb6acc2, 5);
        float f = s.p.z / .42f; f -= std::floor(f);
        if (s.near("shaft") < .004f) c = c * (1 - .5f * smooth(.022f, .008f, std::min(f, 1 - f) * .42f));
        c = mix(c, rgb(0x40e0c0), .75f * smooth(.60f, .70f, fbm3(s.p * 5 + V3{3, 1, 2}, 3)) * smooth(.9f, .1f, s.p.z));      // glowing lichen
        return c;
    };
    return s;
}

/* A great carved face, its eyes alight. */
Sculpt idol()
{
    Sculpt s;
    s.name = "idol"; s.triangles = 1300; s.texture = 1024; s.cell = .022f; s.hollow = .16f;
    s.bone("stone", "", {0, 0, 0}, {0, 0, 2});
    s.add("base", boxField({0, .05f, .14f}, {1.02f, .80f, .16f}, .04f), 0, 0x7c7288, "stone");
    s.add("head", lumpy([](V3 p) {
        float t = clamp01((p.z - .2f) / 2.1f), w = mixf(.78f, .62f, t);
        return std::max({std::fabs(p.x) - w, std::fabs(p.y - .1f) - mixf(.56f, .46f, t), p.z - 2.35f, .1f - p.z}) * .9f - .07f;
    }, .35f, .05f, 3), .03f, 0x7c7288, "stone");
    s.add("brow", boxField({0, -.52f, 1.74f}, {.66f, .14f, .11f}, .05f, {12, 0, 0}), .04f, 0x7c7288, "stone");
    s.add("nose", [](V3 p) { float t = clamp01((1.72f - p.z) / .72f); return std::max({std::fabs(p.x) - (.075f + .12f * t), -.50f - .26f * t - p.y, p.y + .3f, p.z - 1.72f, 1.0f - p.z}) * .8f - .02f; }, .05f, 0x7c7288, "stone");
    s.mirrored(s.carve(s.ball("socket", {.33f, -.60f, 1.46f}, {.20f, .20f, .14f}, .03f, 0x3c3446, "stone")));
    s.mirrored(s.ball("eye", {.33f, -.45f, 1.46f}, {.125f, .10f, .095f}, .004f, 0x40ffd8, "stone"));
    s.add("lips", boxField({0, -.56f, .76f}, {.42f, .10f, .15f}, .06f), .04f, 0x7c7288, "stone");
    s.carve(s.add("mouth", boxField({0, -.68f, .76f}, {.34f, .20f, .045f}, .02f), .01f, 0x2a2432, "stone"));
    s.mirrored(s.add("ear", boxField({.80f, .08f, 1.32f}, {.09f, .15f, .38f}, .05f), .03f, 0x7c7288, "stone"));
    s.add("crown", boxField({0, .06f, 2.45f}, {.52f, .40f, .13f}, .04f), .03f, 0x7c7288, "stone");
    s.paint = [](const Spot &s) {
        if (s.near("eye") < .008f) return mix(rgb(0x20c8a8), rgb(0xe8fff8), smooth(.12f, .02f, std::hypot(std::fabs(s.p.x) - .33f, s.p.z - 1.46f)));
        V3 c = weathered(s, 0x4e4658, 0xa89eb4, 3.5f);
        if (s.near("crown") < .02f || s.near("base") < .01f) {                      // a cut key pattern, lit
            float x = (std::fabs(s.n.y) > .6f ? s.p.x : s.p.y) * 6, f = std::fabs(x - std::floor(x) - .5f), z = s.p.z > 2 ? s.p.z - 2.45f : s.p.z - .14f;
            if (std::fabs(s.n.z) < .5f && std::fabs(z) < .07f && (f < .10f || std::fabs(std::fabs(z) - .05f) < .014f)) c = rgb(0x38d8c0);
        }
        return moss(s, c, 0x3c8c70, .55f);
    };
    return s;
}

/* A mine's tub, heaped with glowing ore, on a length of rail. */
Sculpt cart()
{
    Sculpt s;
    s.name = "cart"; s.triangles = 900; s.texture = 512; s.cell = .012f; s.hollow = .07f;
    s.bone("cart", "", {0, 0, 0}, {0, 0, .5f});
    auto tub = [](float in) { return [=](V3 p) { float k = .22f * (p.z - .5f); return std::max({std::fabs(p.x) - .27f - k + in, std::fabs(p.y) - .37f - k + in, p.z - .68f, .24f + in - p.z}) * .93f - .012f; }; };
    s.add("tub", tub(0), 0, 0x7a5636, "cart");
    s.carve(s.add("inside", tub(.045f), .002f, 0x3a2a20, "cart"));
    s.carve(s.add("mouth", boxField({0, 0, .80f}, {.29f, .39f, .14f}, .01f), 0, 0x3a2a20, "cart"));
    for (float z : {.30f, .62f}) s.add("band", [=](V3 p) { float k = .22f * (p.z - .5f); return std::max({std::max(std::fabs(p.x) - .285f - k, std::fabs(p.y) - .385f - k), std::fabs(p.z - z) - .022f, -std::max(std::fabs(p.x) - .25f - k, std::fabs(p.y) - .35f - k)}); }, .002f, 0x5c6470, "cart");
    for (int i = 0; i < 9; i++) {
        float a = 2.4f * i, r = .06f * std::sqrt((float)i) * 1.05f;
        s.add("ore", lumpy(ballField({r * std::cos(a), 1.35f * r * std::sin(a), .67f + .05f * (i % 3)}, {.105f, .10f, .09f}), .06f, .02f), .006f, 0x40e0d0, "cart");
    }
    s.add("bed", boxField({0, 0, .215f}, {.20f, .36f, .022f}, .006f), .002f, 0x5c6470, "cart");
    for (int k = -1; k <= 1; k += 2) s.mirrored(s.add("wheel", drumField({.235f, .23f * k, .165f}, .105f, .024f, .010f, {0, 90, 0}), .002f, 0x5c6470, "cart"));
    s.mirrored(s.add("rail", boxField({.235f, 0, .045f}, {.018f, .5f, .022f}, .004f), .001f, 0x8a6a50, "cart"));
    for (int k = 0; k < 3; k++) s.add("tie", boxField({0, -.36f + .36f * k, .012f}, {.36f, .055f, .018f}, .006f), .001f, 0x6a4a30, "cart");
    s.paint = [](const Spot &s) {
        V3 p = s.p;
        if (s.near("ore") < .005f) return mix(rgb(0x4a4456), mix(rgb(0x28b8b0), rgb(0xc8fff4), noise3(p * 40)), smooth(.42f, .52f, noise3(p * 16)));
        if (s.near("wheel") < .003f || s.near("band") < .003f || s.near("bed") < .003f) return weathered(s, 0x3a3e48, 0x9098a4, 12);
        if (s.near("rail") < .003f) return s.n.z > .7f ? rgb(0xc8ccd4) : weathered(s, 0x5a3420, 0xa06840, 14);
        bool x = std::fabs(s.n.x) > std::fabs(s.n.y); float along = x ? p.y : p.x, q = p.z * 11;
        if (s.near("tie") < .003f) { q = p.x * 2; along = p.y; }
        float f = std::fabs(q - std::floor(q) - .5f), n = noise3({along * 6, std::floor(q) * 3.7f, p.z * 30});
        return mix(rgb(0x5a3c24), rgb(0xa87c4e), n) * (1 - .55f * smooth(.42f, .5f, f));
    };
    return s;
}

/* Ice, grown up out of the frozen lake. */
Sculpt spire()
{
    Sculpt s;
    s.name = "spire"; s.triangles = 420; s.texture = 512; s.cell = .014f; s.hollow = .1f;
    s.bone("ice", "", {0, 0, 0}, {0, 0, 1});
    const float sp[6][5] = {{0, 0, 1.35f, .20f, .06f}, {.19f, .10f, .85f, .14f, .16f}, {-.18f, .10f, .95f, .15f, -.13f}, {.08f, -.20f, .62f, .13f, .10f}, {-.16f, -.15f, .50f, .12f, -.16f}, {.02f, .22f, .55f, .12f, .02f}};
    for (auto &c : sp) s.add("ice", [=](V3 p) {
        float t = clamp01(p.z / c[2]), x = p.x - c[0] - c[4] * t * c[2], y = p.y - c[1] * (1 + .5f * t), d = -9;
        for (int k = 0; k < 5; k++) { float a = 1.2566f * k + c[2] * 7; d = std::max(d, x * std::cos(a) + y * std::sin(a)); }
        return std::max((d - c[3] * (1 - t)) * .9f, -.05f - p.z);
    }, .012f, 0xb8e8ff, "ice");
    s.ball("snow", {0, 0, -.02f}, {.42f, .40f, .11f}, .06f, 0xffffff, "ice");
    s.paint = [](const Spot &s) {
        if (s.near("snow") < .012f) return rgb(0xf4faff) * (.92f + .1f * noise3(s.p * 30));
        float k = clamp01(.35f + .5f * s.n.x + .3f * s.n.z + .25f * (fbm3(s.p * 7, 3) - .5f));
        return mix(mix(rgb(0x4a98d8), rgb(0xf0fcff), k), rgb(0x80f0ff), .4f * smooth(.6f, .0f, s.p.z));
    };
    return s;
}

/* A moon buggy: four wire wheels, two seats, a dish. */
Sculpt buggy()
{
    Sculpt s;
    s.name = "buggy"; s.triangles = 1900; s.texture = 1024; s.cell = .013f; s.hollow = .09f;
    const unsigned WHITE = 0xe4e8ec, STEEL = 0x8f9aa8, DARK = 0x2a313c, GOLD = 0xe0a830;
    s.bone("body", "", {0, 0, .3f}, {0, 0, .8f});
    s.add("tray", boxField({0, 0, .36f}, {.42f, .82f, .045f}, .02f), 0, STEEL, "body");
    s.add("nose", boxField({0, -.74f, .46f}, {.36f, .20f, .09f}, .05f, {-10, 0, 0}), .01f, WHITE, "body");
    s.add("box", boxField({0, .62f, .53f}, {.36f, .24f, .15f}, .03f), .006f, GOLD, "body");
    s.mirrored(s.add("seat", boxField({.20f, .08f, .46f}, {.15f, .17f, .045f}, .03f), .004f, DARK, "body"));
    s.mirrored(s.add("back", boxField({.20f, .27f, .66f}, {.15f, .035f, .20f}, .03f, {-10, 0, 0}), .008f, DARK, "body"));
    s.add("dash", boxField({0, -.36f, .60f}, {.24f, .035f, .10f}, .015f, {20, 0, 0}), .004f, DARK, "body");
    s.add("stem", drumField({0, -.38f, .48f}, .03f, .10f, .006f), .004f, STEEL, "body");
    for (int k = -1; k <= 1; k += 2) {
        s.mirrored(s.add("tyre", [=](V3 p) {
            V3 q = p - V3{.60f, .60f * k, .27f}; float r = std::hypot(q.y, q.z), a = std::atan2(q.z, q.y);
            float grip = .014f * std::fabs(std::sin(a * 9 + (q.x > 0 ? 1.57f : 0)));
            return std::max({r - .265f - grip + .9f * q.x * q.x, std::fabs(q.x) - .115f, .15f - r}) * .85f - .008f;
        }, .003f, DARK, "body"));
        s.mirrored(s.add("hub", drumField({.60f, .60f * k, .27f}, .155f, .045f, .02f, {0, 90, 0}), .003f, WHITE, "body"));
        s.mirrored(s.loft("axle", {{{.30f, .60f * k, .36f}, .04f, .04f}, {{.60f, .60f * k, .27f}, .035f, .035f}}, .01f, STEEL, "body"));
        s.mirrored(s.add("guard", [=](V3 p) {
            V3 q = p - V3{.60f, .60f * k, .27f}; float r = std::hypot(q.y, q.z);
            return std::max({std::fabs(r - .345f) - .014f, std::fabs(q.x) - .125f, .19f - q.z});
        }, .003f, WHITE, "body"));
    }
    s.loft("mast", {{{.26f, -.80f, .50f}, .016f, .016f}, {{.26f, -.80f, 1.16f}, .013f, .013f}}, .004f, STEEL, "body", {0, 1, 0});
    s.add("dish", [](V3 p) { V3 q = p - V3{.26f, -.86f, 1.22f}; float y = q.y * .86f - q.z * .5f, z = q.z * .86f + q.y * .5f, r = std::hypot(q.x, z); return std::max(std::fabs(y + .08f - r * r * -1.1f - .10f) - .012f, r - .24f) * .8f; }, .004f, WHITE, "body");
    s.loft("aerial", {{{-.30f, .80f, .66f}, .012f, .012f}, {{-.32f, .86f, 1.42f}, .008f, .008f}}, .003f, STEEL, "body", {0, 1, 0});
    s.ball("bulb", {-.32f, .86f, 1.44f}, {.030f, .030f, .030f}, .002f, 0xff4030, "body");
    s.mirrored(s.add("lamp", drumField({.22f, -.93f, .49f}, .052f, .03f, .01f, {90, 0, 0}), .003f, 0xfff0b0, "body"));
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour;
        if (s.near("bulb") < .004f) return rgb(0xff5040);
        if (s.near("lamp") < .004f && p.y < -.94f) return rgb(0xfff8d0);
        if (s.near("tyre") < .004f) return rgb(0x3c424c) * (.7f + .5f * noise3(p * 40));
        if (s.near("hub") < .004f) { float r = std::hypot(std::fabs(p.y) - .60f, p.z - .27f); return mix(plate(s, c, 5), rgb(0xff8a30), smooth(.045f, .035f, r)); }
        if (s.near("dash") < .004f && p.y > -.40f && s.n.y > .3f) return noise3({std::floor(p.x * 22) * 3.1f, std::floor(p.z * 22) * 2.7f, 1}) > .55f ? rgb(0x50e0ff) : rgb(0x18242c);
        if (s.near("box") < .004f) return mix(rgb(0xa8701c), rgb(0xffdc78), smooth(.3f, .7f, fbm3(p * 16, 3)));      // foil
        if (s.near("nose") < .005f && std::fabs(p.x) < .07f) c = rgb(0xff8a30);
        if (s.near("guard") < .003f && std::fabs(std::fabs(p.x) - .60f) > .085f) c = rgb(0xff8a30);
        return plate(s, c, .30f);
    };
    return s;
}

/* A rocket on its fins, ready to go. */
Sculpt rocket()
{
    Sculpt s;
    s.name = "rocket"; s.triangles = 1000; s.texture = 1024; s.cell = .024f; s.hollow = .16f;
    s.bone("body", "", {0, 0, 0}, {0, 0, 3});
    auto wide = [](float z) { float t = clamp01((z - .5f) / 3.0f); return .50f * std::pow(std::max(0.f, 1 - t * t * t), .75f) * (.80f + .20f * smooth(.4f, 1.3f, z)); };
    s.add("hull", [=](V3 p) { return std::max({(std::hypot(p.x, p.y) - wide(p.z)) * .8f, .5f - p.z, p.z - 3.5f}); }, 0, 0xe8ecf0, "body");
    s.add("bell", [](V3 p) { float r = std::hypot(p.x, p.y); return std::max({(r - .20f - .28f * (.52f - p.z)) * .85f, .22f - p.z, p.z - .54f}); }, .004f, 0x5a626e, "body");
    s.carve(s.add("throat", [](V3 p) { float r = std::hypot(p.x, p.y); return std::max((r - .15f - .28f * (.52f - p.z)) * .85f, p.z - .44f); }, 0, 0x201c1c, "body"));
    for (int i = 0; i < 4; i++) {
        float a = 1.5708f * i + .7854f, c = std::cos(a), q = std::sin(a);
        s.add("fin", [=](V3 p) {
            float u = p.x * c + p.y * q, v = -p.x * q + p.y * c;
            return std::max({std::fabs(v) - .035f, (u - .98f + .55f * smooth(.35f, 1.5f, p.z)) * .8f, .30f - u, p.z - 1.55f + .65f * (u - .3f), (.72f - 1.05f * (u - .3f) - p.z) * .7f, -p.z}) - .008f;
        }, .02f, 0xff8a30, "body");
        s.add("shoe", drumField({.95f * c, .95f * q, .03f}, .10f, .03f, .01f), .008f, 0x5a626e, "body");
    }
    s.add("port", ringField({0, -.475f, 2.15f}, .15f, .035f, {90, 0, 0}), .01f, 0x8f9aa8, "body");
    s.ball("spike", {0, 0, 3.55f}, {.03f, .03f, .28f}, .02f, 0x8f9aa8, "body");
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour; float r = std::hypot(p.x, p.z - 2.15f);
        if (p.y < -.3f && r < .135f) return mix(rgb(0x1c3c60), rgb(0xa0e8ff), smooth(-.1f, .13f, p.z - 2.15f + p.x));
        if (s.near("throat") < .006f) return mix(rgb(0x2a2420), rgb(0xff9040), smooth(.25f, .45f, p.z));
        if (s.near("hull") < .005f) {
            if (p.z > 2.85f) c = rgb(0xff8a30);
            else if (std::fabs(p.z - 1.45f) < .11f) c = std::fmod(std::atan2(p.y, p.x) * 8 / 3.1416f + 16, 2.f) < 1 ? rgb(0x28303a) : rgb(0xe8ecf0);
            else if (std::fabs(p.z - 2.80f) < .035f) c = rgb(0x28303a);
        }
        return plate(s, c, .46f);
    };
    return s;
}

/* A loading arm: a base that turns, two links and a grab. */
Sculpt crane()
{
    Sculpt s;
    s.name = "crane"; s.triangles = 1000; s.texture = 512; s.cell = .013f; s.hollow = .08f;
    const unsigned STEEL = 0x8f9aa8, DARK = 0x2a313c, ORANGE = 0xff8a30;
    s.bone("base", "", {0, 0, 0}, {0, 0, .3f});
    s.bone("arm", "base", {0, 0, .42f}, {0, 0, 1.25f});
    s.bone("fore", "arm", {0, 0, 1.28f}, {0, -.72f, 1.34f});
    s.bone("grab", "fore", {0, -.74f, 1.34f}, {0, -.76f, 1.0f});
    s.add("foot", drumField({0, 0, .07f}, .40f, .07f, .02f), 0, DARK, "base");
    s.add("drum", drumField({0, 0, .24f}, .27f, .12f, .03f), .006f, ORANGE, "base");
    s.add("yoke", boxField({0, 0, .42f}, {.20f, .14f, .13f}, .04f), .008f, STEEL, "base");
    s.loft("arm", {{{0, 0, .42f}, .10f, .12f}, {{0, .02f, .85f}, .075f, .095f}, {{0, 0, 1.28f}, .085f, .10f}}, .006f, ORANGE, "arm", {0, 1, 0});
    s.add("elbow", drumField({0, 0, 1.28f}, .13f, .125f, .02f, {0, 90, 0}), .004f, STEEL, "arm");
    s.loft("fore", {{{0, 0, 1.28f}, .075f, .09f}, {{0, -.40f, 1.33f}, .060f, .070f}, {{0, -.74f, 1.34f}, .05f, .05f}}, .006f, ORANGE, "fore");
    s.add("wrist", drumField({0, -.75f, 1.34f}, .080f, .075f, .015f, {0, 90, 0}), .004f, STEEL, "grab");
    s.add("palm", boxField({0, -.75f, 1.20f}, {.10f, .08f, .05f}, .015f), .01f, DARK, "grab");
    s.mirrored(s.loft("claw", {{{.08f, -.75f, 1.19f}, .022f, .045f}, {{.16f, -.75f, 1.09f}, .020f, .042f}, {{.07f, -.75f, .97f}, .014f, .035f}}, .005f, STEEL, "grab", {0, 1, 0}));
    s.paint = [](const Spot &s) {
        V3 c = s.colour;
        if (s.near("foot") < .004f && s.n.z < .5f) c = std::sin((std::atan2(s.p.y, s.p.x) * 3 + s.p.z * 12) * 4) > 0 ? rgb(0xffc030) : rgb(0x20242c);
        return plate(s, c, .33f);
    };
    return s;
}
