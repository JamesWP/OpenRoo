/* What stands about the levels. */
#include "sculpt.h"

/* Foliage: clumps of leaves, lit from above and dark within. */
static V3 leaves(const Spot &s, unsigned deep, unsigned mid, unsigned light, float size)
{
    V3 p = s.p, g = p * (1 / size);
    // The nearest of jittered leaf centres, and how far across it p is.
    float best = 9, tone = 0; V3 off;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) for (int k = -1; k <= 1; k++) {
        V3 c{std::floor(g.x) + i, std::floor(g.y) + j, std::floor(g.z) + k};
        V3 q{c.x + noise3(c * 1.7f + V3{.5f, .5f, .5f}), c.y + noise3(c * 1.9f + V3{7.5f, .5f, .5f}), c.z + noise3(c * 2.1f + V3{.5f, 9.5f, .5f})};
        float d = len(g - q);
        if (d < best) { best = d; off = g - q; tone = noise3(c * 3.3f + V3{.4f, .2f, .7f}); }
    }
    float lit = clamp01(.42f + .40f * s.n.z + .9f * (tone - .5f) - .45f * smooth(.25f, .8f, best) + .25f * off.z);
    V3 c = lit < .5f ? mix(rgb(deep), rgb(mid), lit * 2) : mix(rgb(mid), rgb(light), lit * 2 - 1);
    return c;
}

static V3 bark(V3 p, unsigned dark, unsigned light)
{
    float a = std::atan2(p.y, p.x);
    return mix(rgb(dark), rgb(light), smooth(.25f, .75f, fbm3({std::cos(a) * 6, std::sin(a) * 6, p.z * 5}, 3)));
}

static std::function<float(V3)> clump(V3 at, V3 r) { return lumpy(ballField(at, r), .13f, .055f, 2); }

/* A round-headed oak, leaning a little. */
Sculpt oak()
{
    Sculpt s;
    s.name = "oak"; s.triangles = 1500; s.texture = 512; s.cell = .02f; s.hollow = .16f;
    s.bone("trunk", "", {0, 0, 0}, {.02f, 0, .9f});
    s.bone("crown", "trunk", {.03f, 0, 1.0f}, {0, 0, 2.1f});
    s.loft("trunk", {{{0, 0, -.08f}, .20f, .19f}, {{.0f, 0, .12f}, .125f, .12f}, {{.05f, .02f, .55f}, .095f, .095f}, {{.02f, .0f, 1.05f}, .10f, .10f}, {{0, 0, 1.4f}, .08f, .08f}}, 0, 0x6e4c30, "trunk crown", {0, 1, 0});
    for (int i = 0; i < 5; i++) {
        float a = 1.2566f * i + .4f, c = std::cos(a), q = std::sin(a);
        s.loft("root", {{{.07f * c, .07f * q, .12f}, .05f, .05f}, {{.19f * c, .19f * q, .02f}, .038f, .035f}, {{.30f * c, .30f * q, -.05f}, .018f, .018f}}, .06f, 0x6e4c30, "trunk");
    }
    const float limbs[4][3] = {{.42f, .12f, 1.42f}, {-.40f, -.18f, 1.48f}, {.05f, .42f, 1.5f}, {.0f, -.36f, 1.35f}};
    for (auto &l : limbs)
        s.loft("limb", {{{.03f, 0, .92f}, .055f, .055f}, {{l[0] * .55f, l[1] * .55f, 1.16f}, .042f, .042f}, {{l[0], l[1], l[2]}, .03f, .03f}}, .05f, 0x6e4c30, "trunk crown");
    const float cl[9][6] = {{0, 0, 1.95f, .50f, .50f, .40f}, {.44f, .12f, 1.62f, .36f, .36f, .28f}, {-.43f, -.18f, 1.68f, .37f, .35f, .29f}, {.06f, .45f, 1.70f, .35f, .35f, .28f}, {.02f, -.42f, 1.56f, .35f, .33f, .26f},
                            {.33f, -.32f, 1.80f, .30f, .30f, .24f}, {-.33f, .32f, 1.78f, .31f, .31f, .25f}, {.22f, .22f, 2.15f, .28f, .28f, .22f}, {-.2f, -.12f, 2.20f, .28f, .28f, .22f}};
    for (auto &c : cl) s.add("leaves", clump({c[0], c[1], c[2]}, {c[3], c[4], c[5]}), .05f, 0x4c9434, "crown");
    s.paint = [](const Spot &s) {
        return s.colour.x > s.colour.y ? bark(s.p, 0x4a3220, 0x94704a) : leaves(s, 0x1f5a22, 0x4e9a34, 0xb4dc5c, .085f);
    };
    return s;
}

/* A tall fir in drooping skirts. */
Sculpt fir()
{
    Sculpt s;
    s.name = "fir"; s.triangles = 1500; s.texture = 512; s.cell = .02f; s.hollow = .14f;
    s.bone("trunk", "", {0, 0, 0}, {0, 0, .6f});
    s.bone("crown", "trunk", {0, 0, .7f}, {0, 0, 2.6f});
    s.loft("trunk", {{{0, 0, -.08f}, .15f, .15f}, {{0, 0, .15f}, .09f, .09f}, {{0, 0, .8f}, .07f, .07f}}, 0, 0x6e4c30, "trunk", {0, 1, 0});
    for (int i = 0; i < 6; i++) {
        float z = .42f + .33f * i, r = .62f - .088f * i, h = .52f - .02f * i, turn = 1.1f * i;
        s.add("skirt", [=](V3 p) {                        // a cone whose hem hangs in points
            float a = std::atan2(p.y, p.x) + turn, q = std::hypot(p.x, p.y), t = (p.z - z) / h;
            float hem = 1 + .16f * std::sin(a * 7) + .07f * std::sin(a * 11 + 2);
            float out = q - r * hem * (1 - t) * (.82f + .30f * t);
            return std::max({out * .62f, (z - .05f * hem + q * .22f - .06f - p.z) * .8f, (p.z - z - h) * .8f}) + .03f * (.5f - noise3(p * 11));
        }, .03f, 0x2f7a48, "crown");
    }
    s.paint = [](const Spot &s) {
        if (s.colour.x > s.colour.y) return bark(s.p, 0x3c2a20, 0x7c5c40);
        V3 c = leaves(s, 0x12402c, 0x2f7e48, 0x92cc70, .06f);
        float a = std::atan2(s.p.y, s.p.x);
        return c * (.82f + .30f * noise3({a * 14, s.p.z * 5, 2}));
    };
    return s;
}

/* A flowering bush, filling a cell. */
Sculpt bush()
{
    Sculpt s;
    s.name = "bush"; s.triangles = 900; s.texture = 512; s.cell = .012f; s.hollow = .09f;
    s.bone("bush", "", {0, 0, 0}, {0, 0, .6f});
    const float cl[7][4] = {{0, 0, .40f, .30f}, {.20f, .14f, .24f, .24f}, {-.21f, .12f, .26f, .24f}, {.17f, -.18f, .23f, .23f}, {-.17f, -.19f, .22f, .22f}, {.02f, .24f, .30f, .20f}, {.0f, -.25f, .30f, .18f}};
    for (auto &c : cl) s.add("leaves", lumpy(ballField({c[0], c[1], c[2]}, {c[3], c[3], c[3] * .95f}), .075f, .030f, 2), .03f, 0x4c9434, "bush");
    s.carve(s.add("floor", [](V3 p) { return p.z; }, .0f, 0x4c9434, "bush"));
    s.paint = [](const Spot &s) {
        V3 c = leaves(s, 0x1f5a22, 0x4a9634, 0xb0d858, .05f);
        for (int i = 0; i < 22; i++) {                    // five-petalled flowers, facing out
            float a = 2.4f * i, z = .06f + .90f * (i + .5f) / 22, q = std::sqrt(1 - z * z);
            V3 w{q * std::cos(a), q * std::sin(a), z}, at = V3{0, 0, .22f} + w * .40f, d = s.p - at;
            d = d - w * dot(d, w);
            if (dot(s.p - V3{0, 0, .22f}, w) < .2f) continue;
            V3 u = unit(cross(w, {.1f, .2f, 1})), v = cross(w, u);
            float r = len(d), t = std::atan2(dot(d, v), dot(d, u));
            float petal = .030f + .013f * std::cos(5 * t + i);
            c = mix(c, i % 3 == 0 ? rgb(0xfff4f0) : i % 3 == 1 ? rgb(0xff78b0) : rgb(0xffa8d0), smooth(petal, petal - .006f, r));
            c = mix(c, rgb(0xffc830), smooth(.012f, .009f, r));
        }
        return c;
    };
    return s;
}

/* A tower mill.  The cap carries the shaft and the shaft the sails, so they
 * are one thing; "sails" turns about the shaft. */
Sculpt windmill()
{
    Sculpt s;
    s.name = "windmill"; s.triangles = 2600; s.texture = 1024; s.cell = .016f; s.hollow = .12f;
    const float SY = -.60f, SZ = 1.96f, tilt = .0f;
    (void)tilt;
    s.bone("tower", "", {0, 0, 0}, {0, 0, 1.6f});
    s.bone("sails", "tower", {0, SY, SZ}, {0, SY - .1f, SZ});
    s.add("tower", [](V3 p) {
        float r = mixf(.50f, .325f, clamp01(p.z / 1.72f)), d = -9;
        for (int k = 0; k < 8; k++) { float t = .7854f * k; d = std::max(d, p.x * std::cos(t) + p.y * std::sin(t)); }
        return std::max({(d - r) * .97f, -.05f - p.z, p.z - 1.74f}) - .008f;
    }, 0, 0xf2e8d2, "tower");
    s.add("foot", drumField({0, 0, .06f}, .585f, .10f, .03f), .02f, 0x9a9488, "tower");
    s.add("gallery", drumField({0, 0, .78f}, .60f, .022f, .008f), .006f, 0x8a5f38, "tower");
    for (int i = 0; i < 8; i++) {
        float a = .7854f * i + .3927f, c = std::cos(a), q = std::sin(a);
        s.loft("post", {{{.565f * c, .565f * q, .78f}, .016f, .016f}, {{.565f * c, .565f * q, .95f}, .016f, .016f}}, .003f, 0x8a5f38, "tower", {0, 1, 0});
        s.loft("brace", {{{.40f * c, .40f * q, .60f}, .020f, .020f}, {{.55f * c, .55f * q, .77f}, .020f, .020f}}, .003f, 0x8a5f38, "tower", {0, 1, 0});
    }
    s.add("rail", ringField({0, 0, .955f}, .565f, .016f), .003f, 0x8a5f38, "tower");
    s.add("eaves", drumField({0, 0, 1.76f}, .395f, .030f, .012f), .004f, 0x8a5f38, "tower");
    s.ball("cap", {0, .02f, 1.79f}, {.375f, .43f, .43f}, .010f, 0xb8442c, "tower");
    s.carve(s.add("under", [](V3 p) { return std::max({p.z - 1.735f, 1.3f - p.z, .38f - std::hypot(p.x, p.y)}); }, 0, 0xb8442c, "tower"));
    s.ball("finial", {0, .02f, 2.25f}, {.035f, .035f, .055f}, .012f, 0xf0c040, "tower");
    s.add("door", boxField({0, -.485f, .30f}, {.125f, .055f, .22f}, .03f), .004f, 0x6a4326, "tower");
    s.add("window", boxField({0, -.375f, 1.28f}, {.075f, .05f, .10f}, .02f), .004f, 0x6a4326, "tower");
    s.add("shaft", drumField({0, -.42f, SZ}, .052f, .22f, .012f, {90, 0, 0}), .008f, 0x6a4326, "tower");
    s.add("hub", drumField({0, SY, SZ}, .085f, .055f, .02f, {90, 0, 0}), .002f, 0xf0c040, "sails");
    for (int i = 0; i < 4; i++) {
        float a = 90.f * i + 20, c = std::cos(a * .0174533f), q = std::sin(a * .0174533f);
        // Along its arm (0, 0, 1) turned about y; the cloth on one side of it.
        auto put = [=](float x, float z) { return V3{x * c + z * q, SY, SZ - x * q + z * c}; };
        s.add("arm", boxField(put(0, .55f), {.026f, .026f, .56f}, .008f, {0, a, 0}), .006f, 0x6a4326, "sails");
        s.add("cloth", boxField(put(.155f, .70f) + V3{0, .008f, 0}, {.135f, .013f, .385f}, .006f, {0, a, 0}), .003f, 0xf6eedc, "sails");
    }
    s.finer = [](V3 p) { return p.y < -.5f && p.z > .9f ? 2.f : 1.f; };
    s.paint = [=](const Spot &s) {
        V3 p = s.p, c = s.colour; float a = std::atan2(p.x, -p.y);
        auto planks = [&](float along, float n) { return .80f + .28f * noise3({std::floor(along * n) * 3.7f, p.z * 9, p.x * 9 + p.y * 9}) - .35f * smooth(.43f, .5f, std::fabs(along * n - std::floor(along * n) - .5f)); };
        if (s.near("cloth") < .004f && p.y < SY + .05f && p.y > SY - .05f) {
            float dx = p.x, dz = p.z - SZ;                // a lattice under canvas
            float t = std::fmod(std::atan2(dx, dz) - .349f + 12.566f, 1.5708f), r = std::hypot(dx, dz), u = r * std::sin(t), v = r * std::cos(t);
            float bar = std::max(smooth(.40f, .47f, std::fabs(v * 9 - std::floor(v * 9) - .5f)), smooth(.40f, .47f, std::fabs(u * 11 - std::floor(u * 11) - .5f)));
            return mix(rgb(0xf8f0de), rgb(0xa88860), .55f * bar) * (.9f + .15f * noise3(p * 18));
        }
        if (s.near("cap") < .005f && p.z > 1.74f) {       // shingles
            float row = std::floor(p.z * 17), x = a * 9 + .5f * ((int)row & 1), fz = p.z * 17 - row, fx = std::fabs(x - std::floor(x) - .5f);
            float n = noise3({std::floor(x) * 2.3f + .5f, row * 3.1f + .5f, .5f});
            return mix(rgb(0x8c2f22), rgb(0xd8603a), n) * (.70f + .40f * fz) * (1 - .4f * smooth(.42f, .5f, fx));
        }
        if (s.near("door") < .005f && p.y < -.46f) {
            c = rgb(0x4c7ab0) * planks(p.x, 16);
            return mix(c, rgb(0xf0c040), smooth(.018f, .012f, std::hypot(p.x - .07f, p.z - .30f)));
        }
        if (s.near("window") < .005f && p.y < -.40f)
            return std::max(std::fabs(p.x) - .052f, std::fabs(p.z - 1.28f) - .075f) > 0 || std::min(std::fabs(p.x), std::fabs(p.z - 1.28f)) < .008f ? rgb(0xf4ead4) : mix(rgb(0x4878a0), rgb(0xb8e0f4), smooth(1.22f, 1.36f, p.z + p.x));
        if (s.near("tower") < .005f) {                    // limewash worn back to stone low down
            float w = smooth(.35f, .75f, fbm3(p * 5, 4) + .55f * smooth(.5f, .1f, p.z));
            float row = std::floor(p.z * 11), x = a * 6 + .5f * ((int)row & 1);
            float joint = std::max(smooth(.38f, .48f, std::fabs(x - std::floor(x) - .5f)), smooth(.36f, .47f, std::fabs(p.z * 11 - row - .5f)));
            return mix(rgb(0xf6eedc) * (.90f + .14f * fbm3(p * 9, 2)), mix(rgb(0xb0a48e), rgb(0x7c7262), joint), .85f * w);
        }
        if (s.near("foot") < .005f) return mix(rgb(0x6c685e), rgb(0xb8b2a4), smooth(.3f, .7f, fbm3(p * 10, 3)));
        return c * planks(p.x + p.y, 14);
    };
    return s;
}

/* A floating rock: grass above, crumbling stone and roots beneath. */
static Sculpt floating(const char *name, unsigned top, unsigned top2, unsigned stone, unsigned stone2)
{
    Sculpt s;
    s.name = name; s.triangles = 900; s.texture = 512; s.cell = .025f; s.hollow = .2f;
    s.bone("rock", "", {0, 0, 0}, {0, 0, .1f});
    s.add("rock", [](V3 p) {
        // Hung points under a table top.
        float q = std::hypot(p.x, p.y), a = std::atan2(p.y, p.x);
        float r = 1.22f + .13f * std::sin(a * 3 + 1) + .08f * std::sin(a * 5) + .12f * (noise3({p.x * 3, p.y * 3, 4}) - .5f);
        float deep = -1.05f * (1 - (q / r) * (q / r)) * (.65f + .7f * noise3({p.x * 4.2f, p.y * 4.2f, 9}));
        float top = .05f * noise3({p.x * 2, p.y * 2, 1});
        return std::max({(q - r) * .7f, p.z - top, (deep - .06f - p.z) * .55f}) + .05f * (.5f - noise3(p * 7));
    }, 0, stone, "rock");
    s.paint = [=](const Spot &s) {
        V3 p = s.p;
        float strata = fbm3({p.x * 3, p.y * 3, p.z * 14}, 3);
        V3 c = mix(rgb(stone2), rgb(stone), smooth(.3f, .7f, strata));
        float up = smooth(.35f, .75f, s.n.z + .5f * (noise3(p * 13) - .5f)) * smooth(-.10f, -.02f, p.z + .05f * noise3(p * 20));
        V3 g = mix(rgb(top2), rgb(top), smooth(.3f, .7f, fbm3(p * 8, 3))) * (.85f + .3f * noise3(p * 60));
        return mix(c, g, up);
    };
    return s;
}
Sculpt islet() { return floating("islet", 0x7cb848, 0x4f8c34, 0x9c7850, 0x5c4028); }
Sculpt crag() { return floating("crag", 0x7a7088, 0x5a5268, 0x5c5468, 0x2e2838); }

/* Cavern's great mushrooms, lit from under their caps. */
Sculpt mushrooms()
{
    Sculpt s;
    s.name = "mushrooms"; s.triangles = 1300; s.texture = 512; s.cell = .015f; s.hollow = .1f;
    s.bone("root", "", {0, 0, 0}, {0, 0, .3f});
    struct M { V3 at; float h, r, lean; };
    const M all[5] = {{{0, 0, 0}, 1.25f, .50f, .10f}, {{.42f, .22f, 0}, .78f, .32f, -.10f}, {{-.40f, .16f, 0}, .62f, .27f, -.12f}, {{.22f, -.40f, 0}, .46f, .21f, .06f}, {{-.24f, -.34f, 0}, .30f, .15f, -.05f}};
    for (auto &m : all) {
        V3 top = m.at + V3{m.lean, 0, m.h};
        s.loft("stalk", {{m.at + V3{0, 0, -.05f}, m.r * .30f, m.r * .30f}, {m.at + V3{m.lean * .2f, 0, m.h * .4f}, m.r * .17f, m.r * .17f}, {top, m.r * .15f, m.r * .15f}}, .02f, 0xb8c8d8, "root", {0, 1, 0});
        float r = m.r;
        s.add("cap", [=](V3 p) {
            V3 q = p - top; float d = std::hypot(q.x, q.y);
            float dome = ballField({0, 0, -.12f * r}, {r, r, r * .72f})(q);
            return std::max(dome, -(q.z + r * .10f - .30f * d * d / r + .16f * r));
        }, .012f, 0x3a8cc0, "root");
    }
    s.paint = [=](const Spot &s) {
        V3 p = s.p, c = s.colour;
        if (s.near("stalk") > .006f) for (auto &m : all) {
            V3 q = p - (m.at + V3{m.lean, 0, m.h}); float d = std::hypot(q.x, q.y);
            if (d > m.r * 1.08f || std::fabs(q.z) > m.r || d < m.r * .16f) continue;
            if (s.n.z > .02f) {
                c = mix(rgb(0x2c58b0), rgb(0x38c8d8), smooth(.2f, 1.f, d / m.r));
                float spot = noise3(q * (7 / m.r * .5f) + V3{m.h * 9, 0, 0});
                return mix(c, rgb(0xd8fff8), smooth(.68f, .76f, spot)) * (.85f + .25f * fbm3(p * 20, 2));
            }
            float gill = .5f + .5f * std::sin(std::atan2(q.y, q.x) * 34);
            return mix(rgb(0x30c8b0), rgb(0xc8fff0), gill) * 1.25f;
        }
        return mix(rgb(0x6a7c9c), rgb(0xd0e0e8), smooth(.3f, .7f, fbm3({p.x * 20, p.y * 20, p.z * 3}, 3)));
    };
    return s;
}

/* Orbit's asteroid, pitted. */
Sculpt asteroid()
{
    Sculpt s;
    s.name = "asteroid"; s.triangles = 900; s.texture = 512; s.cell = .025f; s.hollow = .14f;
    s.bone("rock", "", {0, 0, 0}, {0, 0, .3f});
    s.add("rock", lumpy(ballField({0, 0, .25f}, {.92f, .70f, .62f}, {0, 12, 20}), .55f, .17f, 3), 0, 0x6a6058, "rock");
    std::vector<V3> pits;
    for (int i = 0; i < 13; i++) {
        float a = 2.4f * i, z = 1 - 2 * (i + .5f) / 13, q = std::sqrt(1 - z * z), r = .10f + .11f * noise3({i * 3.3f, 2, 2});
        V3 at{.95f * q * std::cos(a), .74f * q * std::sin(a), .25f + .66f * z};
        pits.push_back(at);
        s.carve(s.ball("pit", at, {r, r, r}, .05f, 0x6a6058, "rock"));
    }
    s.paint = [](const Spot &s) {
        V3 c = mix(rgb(0x4a423c), rgb(0xa0948a), smooth(.28f, .72f, fbm3(s.p * 5, 5)));
        return mix(c, rgb(0x7c5038), .5f * smooth(.5f, .75f, noise3(s.p * 3 + V3{5, 5, 5})));
    };
    return s;
}
