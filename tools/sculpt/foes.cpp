/* The foes: each world's catcher and thrower. */
#include "sculpt.h"

static V3 grained(V3 c, V3 p, float size, float much) { return c * (1 - much + 2 * much * fbm3(p * (1 / size), 3)); }

/* Meadow's catcher: a stag beetle, lacquered red. */
Sculpt beetle()
{
    Sculpt s;
    s.name = "beetle"; s.triangles = 1300; s.texture = 512;
    const unsigned RED = 0xd83a24, DARK = 0x2b1b24;
    s.bone("body", "", {0, .08f, .22f}, {0, .30f, .24f});
    s.bone("head", "body", {0, -.13f, .22f}, {0, -.30f, .23f});
    s.both("jaw", "head", {.055f, -.29f, .20f}, {.05f, -.46f, .20f});
    s.both("feeler", "head", {.05f, -.27f, .29f}, {.16f, -.42f, .42f});
    s.both("lid", "head", {.085f, -.245f, .285f}, {.085f, -.28f, .285f});
    const float ys[3] = {-.07f, .09f, .24f};
    const char *up[3] = {"legA", "legB", "legC"}, *low[3] = {"shinA", "shinB", "shinC"};
    for (int i = 0; i < 3; i++) {
        float y = ys[i], f = (i - 1) * .10f;
        s.both(up[i], "body", {.14f, y, .18f}, {.29f, y + f * .5f, .25f});
        s.both(low[i], up[i], {.29f, y + f * .5f, .25f}, {.40f, y + f, .01f});
    }
    s.ball("shell", {0, .11f, .25f}, {.225f, .285f, .195f}, 0, RED, "body");
    s.carve(s.ball("under", {0, .1f, -.02f}, {.4f, .5f, .14f}, .03f, DARK, "body"));
    s.ball("belly", {0, .08f, .165f}, {.19f, .25f, .07f}, .015f, DARK, "body");
    s.carve(s.loft("seam", {{{0, -.10f, .40f}, .007f, .03f}, {{0, .08f, .448f}, .007f, .03f}, {{0, .28f, .40f}, .008f, .03f}, {{0, .41f, .25f}, .010f, .03f}}, .008f, DARK, "body"));
    s.ball("collar", {0, -.125f, .245f}, {.165f, .085f, .125f}, .012f, RED, "body");
    s.ball("skull", {0, -.225f, .235f}, {.115f, .095f, .092f}, .014f, DARK, "head");
    s.mirrored(s.loft("jaw", {{{.055f, -.285f, .205f}, .030f, .026f}, {{.115f, -.355f, .20f}, .028f, .022f}, {{.115f, -.43f, .20f}, .020f, .017f}, {{.055f, -.485f, .205f}, .005f, .005f}}, .012f, DARK, "jaw"));
    s.mirrored(s.loft("tooth", {{{.108f, -.385f, .20f}, .013f, .012f}, {{.062f, -.405f, .20f}, .004f, .004f}}, .010f, DARK, "jaw"));
    s.mirrored(s.loft("feeler", {{{.045f, -.265f, .295f}, .011f, .011f}, {{.10f, -.32f, .39f}, .008f, .008f}, {{.165f, -.40f, .415f}, .007f, .007f}}, .006f, DARK, "feeler"));
    s.mirrored(s.ball("knob", {.172f, -.41f, .417f}, {.018f, .018f, .018f}, .006f, 0xffb030, "feeler"));
    s.eyes.push_back({{.072f, -.262f, .292f}, .046f, {.35f, -.90f, .15f}, "head", "lid", 0xffc840, 0xfff6e0, DARK, .5f, .62f, 22, .78f});
    for (int i = 0; i < 3; i++) {
        float y = ys[i], f = (i - 1) * .10f;
        s.mirrored(s.loft("leg", {{{.12f, y, .175f}, .032f, .032f}, {{.22f, y + f * .3f, .235f}, .027f, .029f}, {{.29f, y + f * .5f, .25f}, .022f, .022f}}, .012f, DARK, up[i]));
        s.mirrored(s.loft("shin", {{{.29f, y + f * .5f, .25f}, .022f, .022f}, {{.355f, y + f * .8f, .14f}, .017f, .017f}, {{.385f, y + f * .95f, .035f}, .012f, .012f}, {{.415f, y + f * 1.1f, .012f}, .013f, .010f}}, .008f, DARK, low[i]));
    }
    s.finer = [](V3 p) { return p.y < -.15f ? 4.f : p.z < .2f ? 2.f : 1.f; };
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour; float ax = std::fabs(p.x);
        bool shell = s.near("shell") < .004f && p.z > .13f, collar = s.near("collar") < .004f && p.y < -.03f;
        if (shell || collar) {
            c = mix(rgb(0x8c1a18), rgb(0xe8482a), smooth(.14f, .40f, p.z));
            // The spots, dark and ringed, and a gloss off the lacquer.
            const V3 at[4] = {{.115f, .00f, 0}, {.165f, .17f, 0}, {.075f, .20f, 0}, {.09f, .335f, 0}};
            const float r[4] = {.046f, .036f, .040f, .030f};
            if (shell) for (int i = 0; i < 4; i++) c = mix(c, rgb(0x2a1418), smooth(r[i] + .006f, r[i] - .004f, std::hypot(ax - at[i].x, p.y - at[i].y)));
            c = mix(c, rgb(0x2a1418), smooth(.0125f, .006f, ax) * (shell ? 1.f : 0.f));
            c = c + V3{1, .85f, .8f} * (.38f * smooth(.86f, .97f, dot(s.n, unit({-.35f, -.45f, .82f}))));
            return grained(c, p, .03f, .05f);
        }
        c = c + V3{.25f, .22f, .35f} * (.6f * smooth(.55f, .95f, dot(s.n, unit({-.3f, -.5f, .8f}))));
        return grained(c, p, .02f, .12f);
    };
    return s;
}

/* Meadow's thrower: a toad with a bomb-sized mouth. */
Sculpt toad()
{
    Sculpt s;
    s.name = "toad"; s.triangles = 1300; s.texture = 512;
    const unsigned SKIN = 0x6f9c36, PALE = 0xe9dda4;
    s.bone("body", "", {0, .16f, .14f}, {0, .0f, .24f});
    s.bone("head", "body", {0, -.06f, .24f}, {0, -.26f, .28f});
    s.bone("jaw", "head", {0, -.05f, .19f}, {0, -.30f, .17f});
    s.bone("throat", "jaw", {0, -.10f, .14f}, {0, -.20f, .13f});
    s.both("lid", "head", {.118f, -.115f, .385f}, {.118f, -.15f, .385f});
    s.both("thigh", "body", {.17f, .19f, .15f}, {.30f, .06f, .17f});
    s.both("shin", "thigh", {.30f, .05f, .17f}, {.26f, .23f, .045f});
    s.both("foot", "shin", {.26f, .24f, .035f}, {.33f, .02f, .02f});
    s.both("arm", "body", {.155f, -.08f, .16f}, {.24f, -.13f, .10f});
    s.both("hand", "arm", {.24f, -.13f, .095f}, {.235f, -.27f, .02f});
    s.add("back", lumpy(ballField({0, .09f, .20f}, {.225f, .245f, .165f}, {14, 0, 0}), .05f, .010f), 0, SKIN, "body");
    s.ball("skull", {0, -.115f, .265f}, {.215f, .175f, .110f}, .07f, SKIN, "head");
    s.ball("jaw", {0, -.115f, .185f}, {.205f, .170f, .070f}, .012f, PALE, "jaw");
    s.ball("throat", {0, -.135f, .145f}, {.130f, .110f, .075f}, .04f, PALE, "throat");
    s.ball("belly", {0, .02f, .13f}, {.18f, .18f, .10f}, .05f, PALE, "body");
    s.carve(s.loft("mouth", {{{.23f, -.03f, .235f}, .012f, .006f}, {{.16f, -.22f, .222f}, .02f, .007f}, {{0, -.295f, .220f}, .02f, .008f}, {{-.16f, -.22f, .222f}, .02f, .007f}, {{-.23f, -.03f, .235f}, .012f, .006f}}, .008f, 0x5a2030, "jaw"));
    s.mirrored(s.ball("eyeball", {.115f, -.10f, .365f}, {.068f, .066f, .064f}, .035f, SKIN, "head"));
    s.carve(s.mirrored(s.ball("socket", {.124f, -.150f, .385f}, {.052f, .040f, .052f}, .010f, SKIN, "head", {0, 0, 15})));
    s.eyes.push_back({{.116f, -.122f, .378f}, .055f, {.28f, -.94f, .12f}, "head", "lid", 0xf0a020, 0xf0c848, SKIN, .78f, .26f, 38, .97f});
    s.mirrored(s.ball("gland", {.12f, .03f, .335f}, {.035f, .062f, .026f}, .03f, SKIN, "body", {-14, 0, -18}));
    s.mirrored(s.loft("thigh", {{{.15f, .20f, .14f}, .075f, .080f}, {{.245f, .13f, .165f}, .062f, .070f}, {{.305f, .045f, .170f}, .040f, .042f}}, .03f, SKIN, "thigh"));
    s.mirrored(s.loft("shin", {{{.305f, .045f, .165f}, .038f, .038f}, {{.30f, .15f, .095f}, .034f, .034f}, {{.262f, .24f, .040f}, .024f, .022f}}, .010f, SKIN, "shin"));
    s.mirrored(s.loft("foot", {{{.262f, .24f, .035f}, .022f, .020f}, {{.30f, .11f, .024f}, .030f, .015f}, {{.325f, .02f, .018f}, .044f, .010f}}, .012f, SKIN, "foot"));
    for (int i = -1; i <= 1; i++)
        s.mirrored(s.loft("toe", {{{.325f + .02f * i, .03f, .016f}, .013f, .011f}, {{.335f + .048f * i, -.035f + .012f * i * i, .013f}, .013f, .010f}}, .010f, PALE, "foot"));
    s.mirrored(s.loft("arm", {{{.15f, -.06f, .165f}, .046f, .046f}, {{.215f, -.11f, .115f}, .034f, .034f}, {{.245f, -.135f, .090f}, .030f, .028f}}, .03f, SKIN, "arm"));
    s.mirrored(s.loft("hand", {{{.245f, -.135f, .090f}, .028f, .028f}, {{.243f, -.19f, .035f}, .022f, .020f}, {{.235f, -.235f, .018f}, .032f, .011f}}, .010f, SKIN, "hand"));
    for (int i = -1; i <= 1; i++)
        s.mirrored(s.loft("finger", {{{.236f + .012f * i, -.23f, .016f}, .012f, .010f}, {{.238f + .042f * i, -.275f + .012f * i * i, .012f}, .012f, .009f}}, .008f, PALE, "hand"));
    s.finer = [](V3 p) { return p.y < -.02f && p.z > .15f ? 3.f : p.z < .06f ? 2.5f : 1.f; };
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour;
        float pale = clamp01((c.x - .435f) / (.914f - .435f));
        float blot = fbm3(p * 13, 3), wart = noise3(p * 34);
        V3 skin = mix(rgb(0x4c7a26), rgb(0x9cc04a), smooth(.35f, .62f, blot));
        skin = mix(skin, rgb(0x35511c), .7f * smooth(.60f, .72f, noise3(p * 11 + V3{4, 1, 7})));
        skin = mix(skin, rgb(0xc8d868), .65f * smooth(.70f, .82f, wart));
        c = mix(skin, mix(rgb(PALE), rgb(0xcbb878), noise3(p * 28)), pale);
        if (p.y < -.02f) c = mix(c, rgb(0x54202c), .9f * smooth(.004f, .0f, s.near("mouth")));
        c = c + V3{.8f, .9f, .6f} * (.14f * smooth(.88f, .97f, dot(s.n, unit({-.3f, -.5f, .8f}))));
        return grained(c, p, .012f, .08f);
    };
    return s;
}

/* Cavern's catcher: a spider with crystals growing from its back. */
Sculpt crawler()
{
    Sculpt s;
    s.name = "crawler"; s.triangles = 1500; s.texture = 512;
    const unsigned HIDE = 0x553a78, CRYSTAL = 0x50e0ff, FANG = 0xe8dcc8;
    s.bone("body", "", {0, .0f, .25f}, {0, -.10f, .25f});
    s.bone("rump", "body", {0, .05f, .27f}, {0, .32f, .33f});
    s.bone("head", "body", {0, -.13f, .25f}, {0, -.24f, .25f});
    s.both("fang", "head", {.035f, -.225f, .225f}, {.04f, -.27f, .10f});
    const char *up[4] = {"legA", "legB", "legC", "legD"}, *low[4] = {"shinA", "shinB", "shinC", "shinD"};
    const float spread[4] = {-.20f, -.075f, .06f, .19f};
    for (int i = 0; i < 4; i++) {
        float y = -.11f + .05f * i;
        s.both(up[i], "body", {.09f, y, .25f}, {.26f, y + spread[i] * .7f, .43f});
        s.both(low[i], up[i], {.26f, y + spread[i] * .7f, .43f}, {.42f, y + spread[i] * 1.5f, .01f});
    }
    s.ball("front", {0, -.055f, .25f}, {.115f, .120f, .085f}, 0, HIDE, "body");
    s.add("rump", lumpy(ballField({0, .215f, .315f}, {.175f, .200f, .155f}, {-12, 0, 0}), .05f, .008f), .02f, HIDE, "rump");
    s.ball("skull", {0, -.180f, .255f}, {.088f, .075f, .072f}, .02f, HIDE, "head");
    const float cr[6][6] = {{0, .20f, .43f, 0, .02f, .26f}, {.075f, .13f, .42f, .10f, -.04f, .17f}, {-.08f, .15f, .42f, -.12f, -.01f, .19f}, {.06f, .28f, .41f, .08f, .10f, .15f}, {-.055f, .29f, .41f, -.05f, .12f, .13f}, {.0f, .09f, .40f, .0f, -.06f, .12f}};
    for (auto &c : cr) {
        V3 a{c[0], c[1], c[2] - .04f}, b = a + V3{c[3], c[4], c[5]}, ax = unit(b - a), u = unit(cross(ax, {0, 1, 0})), v = cross(ax, u);
        float l = len(b - a) + .02f, r = .036f * (.5f + l * 2.2f);
        s.add("crystal", [=](V3 p) {                      // a six-sided prism drawn to a point
            V3 q = p - a; float h = dot(q, ax), x = dot(q, u), y = dot(q, v), d = -1;
            for (int k = 0; k < 6; k++) { float t = 1.0472f * k; d = std::max(d, x * std::cos(t) + y * std::sin(t)); }
            float taper = r * std::min(1.f, (l - h) / (l * .42f));
            return std::max({(d - taper) * .9f, -h - .02f, h - l});
        }, .003f, CRYSTAL, "rump");
    }
    s.mirrored(s.loft("fang", {{{.034f, -.225f, .235f}, .024f, .022f}, {{.044f, -.255f, .175f}, .016f, .016f}, {{.030f, -.262f, .095f}, .003f, .003f}}, .010f, FANG, "fang", {0, 1, 0}));
    for (int i = 0; i < 4; i++) {
        float y = -.11f + .05f * i, f = spread[i];
        s.mirrored(s.loft("leg", {{{.08f, y, .24f}, .030f, .030f}, {{.17f, y + f * .4f, .355f}, .024f, .026f}, {{.26f, y + f * .7f, .435f}, .020f, .020f}}, .012f, HIDE, up[i], {0, 1, 0}));
        s.mirrored(s.loft("shin", {{{.26f, y + f * .7f, .435f}, .021f, .021f}, {{.345f, y + f * 1.1f, .27f}, .015f, .016f}, {{.42f, y + f * 1.5f, .006f}, .005f, .005f}}, .006f, HIDE, low[i], {0, 1, 0}));
    }
    s.finer = [](V3 p) { return p.y < -.12f && std::fabs(p.x) < .1f ? 4.f : p.z > .42f && std::fabs(p.x) < .2f ? 2.f : 1.f; };
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour; float ax = std::fabs(p.x);
        if (c.y > .62f && c.z > .8f && c.x < .6f) {
            c = mix(rgb(0x2888d8), rgb(0xb8fbff), smooth(.40f, .66f, p.z + .06f * noise3(p * 40)));
            return c + V3{.3f, .3f, .3f} * smooth(.6f, .9f, noise3(p * 55));
        }
        if (s.near("fang") < .002f) return mix(rgb(FANG), rgb(0x6a4030), smooth(.19f, .24f, p.z));
        c = mix(rgb(0x3b2658), rgb(0x8458b4), smooth(.35f, .68f, fbm3(p * 16, 3)));
        c = mix(c, rgb(0x231634), .75f * smooth(.40f, .6f, std::sin(len(p) * 90) * (p.x * p.x + p.z * .1f > .06f ? 1.f : 0.f)));   // banded legs
        if (p.z < .10f && ax > .3f) c = mix(c, rgb(0x60e8ff), .8f * smooth(.08f, .02f, p.z));
        if (s.near("rump") < .003f) c = mix(c, rgb(0x60e8ff), .75f * smooth(.026f, .012f, std::fabs(std::hypot(ax - .10f, p.z - .33f) - .035f) + .012f));
        const float eye[4][3] = {{.036f, .276f, .023f}, {.066f, .262f, .014f}, {.026f, .238f, .012f}, {.054f, .297f, .010f}};
        if (p.y < -.17f) for (auto &e : eye) {
            float d = std::hypot(ax - e[0], p.z - e[1]);
            c = mix(c, rgb(0x120818), smooth(e[2] + .005f, e[2] + .001f, d));
            c = mix(c, mix(rgb(0xffffff), rgb(0x58ffd0), smooth(.0f, e[2] * .7f, std::hypot(ax - e[0] + e[2] * .3f, p.z - e[1] - e[2] * .3f))), smooth(e[2], e[2] - .003f, d));
        }
        return grained(c, p, .012f, .14f);
    };
    return s;
}

/* Cavern's thrower: boulders about a furnace. */
Sculpt golem()
{
    Sculpt s;
    s.name = "golem"; s.triangles = 1300; s.texture = 512;
    const unsigned STONE = 0x7d7486;
    s.bone("hips", "", {0, .02f, .24f}, {0, .02f, .30f});
    s.bone("chest", "hips", {0, .02f, .32f}, {0, .02f, .56f});
    s.bone("head", "chest", {0, -.05f, .60f}, {0, -.10f, .72f});
    s.bone("jaw", "head", {0, -.05f, .625f}, {0, -.19f, .60f});
    s.both("arm", "chest", {.225f, .02f, .53f}, {.315f, -.01f, .39f});
    s.both("fist", "arm", {.32f, -.015f, .36f}, {.33f, -.07f, .15f});
    s.both("leg", "hips", {.11f, .02f, .24f}, {.13f, .0f, .03f});
    auto rock = [&](const char *n, V3 at, V3 r, const char *b, V3 turn = {0, 0, 0}) -> Part & {
        // Cut faces: a ball held inside a few flat planes, then roughened.
        auto ball = ballField(at, r, turn);
        float k = at.x * 7 + at.z * 13 + at.y * 5;
        return s.add(n, lumpy([=](V3 p) {
            float d = ball(p);
            for (int i = 0; i < 9; i++) {
                float a = 2.4f * i + k, z = -0.9f + .225f * i, c = std::sqrt(1 - z * z);
                V3 w{c * std::cos(a), c * std::sin(a), z};
                float reach = len({w.x * r.x, w.y * r.y, w.z * r.z});
                d = std::max(d, dot(p - at, w) - .86f * reach);
            }
            return d;
        }, .05f, .008f), .006f, STONE, b);
    };
    rock("hips", {0, .02f, .235f}, {.150f, .125f, .090f}, "hips");
    rock("chest", {0, .03f, .425f}, {.235f, .185f, .185f}, "chest");
    s.mirrored(rock("shoulder", {.215f, .03f, .545f}, {.110f, .105f, .095f}, "arm"));
    rock("skull", {0, -.075f, .675f}, {.115f, .105f, .080f}, "head");
    rock("brow", {0, -.155f, .710f}, {.100f, .040f, .028f}, "head");
    rock("jaw", {0, -.105f, .605f}, {.095f, .090f, .034f}, "jaw");
    s.mirrored(rock("upper", {.300f, .005f, .425f}, {.070f, .070f, .085f}, "arm"));
    s.mirrored(rock("fore", {.330f, -.030f, .285f}, {.082f, .080f, .095f}, "fist"));
    s.mirrored(rock("fist", {.335f, -.065f, .150f}, {.105f, .110f, .090f}, "fist"));
    s.mirrored(rock("leg", {.125f, .015f, .135f}, {.080f, .080f, .085f}, "leg"));
    s.mirrored(rock("foot", {.135f, -.030f, .050f}, {.095f, .120f, .052f}, "leg"));
    s.carve(s.ball("furnace", {0, -.150f, .415f}, {.095f, .075f, .085f}, .015f, 0xffa030, "chest"));
    s.hollow = .035f;
    s.finer = [](V3 p) { return p.z > .56f && std::fabs(p.x) < .13f ? 3.f : 1.f; };
    s.paint = [](const Spot &s) {
        V3 p = s.p; float ax = std::fabs(p.x);
        float g = fbm3(p * 15, 4);
        V3 c = mix(rgb(0x4e485a), rgb(0xa098a8), smooth(.3f, .7f, g));
        c = mix(c, rgb(0x4a7868), .55f * smooth(.45f, .75f, noise3(p * 9 + V3{3, 3, 3})) * smooth(.2f, .8f, s.n.z));   // moss
        // Fire in the cracks, near the furnace and down the arms.
        float crack = std::fabs(noise3(p * 11 + V3{fbm3(p * 25, 2), 0, 0}) - .5f);
        float heat = smooth(.40f, .10f, len(p - V3{0, -.10f, .42f})) + .5f * smooth(.2f, .32f, ax);
        c = mix(c, rgb(0xff8420), clamp01(heat) * smooth(.035f, .008f, crack));
        float f = s.near("furnace");
        if (f < .004f && p.y < -.05f) c = mix(rgb(0xff5a10), rgb(0xfff0a0), smooth(.085f, .02f, std::hypot(ax, p.z - .41f)) + .3f * noise3(p * 60) - .15f) * 1.7f;
        if (p.y < -.12f && p.z > .62f && p.z < .70f) {
            float d = std::hypot((ax - .048f) * .8f, (p.z - .668f - .25f * (ax - .048f)) * 1.5f);
            c = mix(c, mix(rgb(0xfff4b0), rgb(0xff7818), smooth(.0f, .018f, d)) * 1.5f, smooth(.021f, .016f, d));
        }
        return grained(c, p, .010f, .12f);
    };
    return s;
}

/* Steel, painted: worn at its edges, dirty in its corners. */
static V3 plated(const Spot &s, V3 c)
{
    V3 p = s.p;
    c = c * (.90f + .18f * fbm3(p * 30, 3));
    c = mix(c, c * .55f, .5f * smooth(.55f, .8f, fbm3(p * 12 + V3{9, 2, 4}, 3)));
    return c + V3{1, 1, 1} * (.22f * smooth(.86f, .98f, dot(s.n, unit({-.35f, -.5f, .8f}))));
}

/* Orbit's catcher: a two-legged security robot. */
Sculpt rover()
{
    Sculpt s;
    s.name = "rover"; s.triangles = 1400; s.texture = 512;
    const unsigned YELLOW = 0xf0a81c, STEEL = 0x8f9aa8, DARK = 0x2a313c;
    s.bone("body", "", {0, .02f, .36f}, {0, .02f, .56f});
    s.bone("head", "body", {0, .0f, .59f}, {0, -.05f, .70f});
    s.bone("dish", "head", {0, .06f, .74f}, {0, .06f, .84f});
    s.both("leg", "body", {.105f, .03f, .33f}, {.13f, .07f, .19f});
    s.both("shin", "leg", {.13f, .07f, .19f}, {.13f, .0f, .07f});
    s.both("foot", "shin", {.13f, .0f, .06f}, {.13f, -.12f, .02f});
    s.both("arm", "body", {.195f, .02f, .515f}, {.255f, .03f, .39f});
    s.both("fore", "arm", {.255f, .03f, .385f}, {.245f, -.14f, .37f});
    s.both("claw", "fore", {.245f, -.155f, .37f}, {.245f, -.27f, .37f});
    s.add("body", boxField({0, .02f, .445f}, {.165f, .125f, .130f}, .045f), 0, YELLOW, "body");
    s.add("chest", boxField({0, -.095f, .455f}, {.105f, .025f, .070f}, .014f), .008f, DARK, "body");
    s.add("tank", drumField({0, .16f, .46f}, .055f, .115f, .025f, {0, 90, 0}), .008f, STEEL, "body");
    s.add("waist", drumField({0, .02f, .315f}, .085f, .03f, .012f), .008f, DARK, "body");
    s.add("neck", drumField({0, .01f, .585f}, .050f, .03f, .008f), .004f, DARK, "head");
    s.add("head", boxField({0, .0f, .670f}, {.135f, .100f, .068f}, .040f), .003f, YELLOW, "head");
    s.add("visor", boxField({0, -.080f, .672f}, {.110f, .034f, .036f}, .026f), .004f, DARK, "head");
    s.mirrored(s.add("ear", drumField({.140f, .01f, .67f}, .036f, .018f, .008f, {0, 90, 0}), .003f, STEEL, "head"));
    s.loft("mast", {{{0, .06f, .72f}, .010f, .010f}, {{0, .06f, .84f}, .008f, .008f}}, .004f, STEEL, "dish");
    s.ball("lamp", {0, .06f, .855f}, {.026f, .026f, .026f}, .003f, 0xff3030, "dish");
    s.mirrored(s.ball("hip", {.115f, .03f, .325f}, {.045f, .050f, .050f}, .006f, STEEL, "leg"));
    s.mirrored(s.loft("thigh", {{{.118f, .035f, .32f}, .032f, .036f}, {{.13f, .070f, .19f}, .028f, .030f}}, .006f, DARK, "leg", {0, 1, 0}));
    s.mirrored(s.add("knee", drumField({.13f, .070f, .19f}, .038f, .036f, .008f, {0, 90, 0}), .003f, STEEL, "shin"));
    s.mirrored(s.loft("shin", {{{.13f, .068f, .185f}, .030f, .034f}, {{.13f, .02f, .09f}, .036f, .044f}, {{.13f, .0f, .05f}, .030f, .034f}}, .006f, YELLOW, "shin", {0, 1, 0}));
    s.mirrored(s.add("foot", boxField({.13f, -.030f, .030f}, {.055f, .105f, .028f}, .016f), .008f, DARK, "foot"));
    s.mirrored(s.ball("shoulder", {.200f, .02f, .515f}, {.050f, .052f, .052f}, .005f, STEEL, "arm"));
    s.mirrored(s.loft("upper", {{{.215f, .02f, .50f}, .026f, .026f}, {{.255f, .03f, .39f}, .024f, .024f}}, .006f, DARK, "arm", {0, 1, 0}));
    s.mirrored(s.loft("fore", {{{.255f, .04f, .385f}, .034f, .034f}, {{.250f, -.06f, .378f}, .042f, .042f}, {{.246f, -.14f, .372f}, .034f, .034f}}, .005f, YELLOW, "fore"));
    for (int i = -1; i <= 1; i += 2)
        s.mirrored(s.loft("claw", {{{.245f + .018f * i, -.145f, .371f}, .014f, .018f}, {{.245f + .048f * i, -.205f, .371f}, .013f, .018f}, {{.245f + .014f * i, -.275f, .371f}, .006f, .010f}}, .005f, STEEL, "claw"));
    s.finer = [](V3 p) { return p.z > .58f ? 2.5f : p.y < -.12f ? 2.f : 1.f; };
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = plated(s, s.colour); float ax = std::fabs(p.x);
        if (s.near("body") < .003f && p.z < .372f && p.z > .33f && std::fabs(s.n.z) < .5f)      // hazard stripes
            c = plated(s, std::sin((p.x + p.y + p.z) * 95) > 0 ? rgb(0x20242c) : rgb(YELLOW));
        if (s.near("body") < .003f) c = c * (1 - .5f * smooth(.003f, .001f, std::fabs(ax - .118f)) * (s.n.y < -.6f));
        if (s.near("visor") < .003f && p.y < -.09f) {
            float d = std::hypot((ax - .045f), (p.z - .674f) * 1.1f);
            c = mix(rgb(0x101820), mix(rgb(0xe0fff0), rgb(0x30f090), smooth(.004f, .018f, d)), smooth(.027f, .021f, d));
            c = c * (.86f + .14f * std::sin(p.z * 900));
        }
        if (s.near("chest") < .003f && p.y < -.112f) {
            for (int i = 0; i < 3; i++) c = mix(c, i == 0 ? rgb(0xff5040) : i == 1 ? rgb(0xffd040) : rgb(0x40f090), smooth(.013f, .010f, std::hypot(p.x + .06f, p.z - .49f + .036f * i)));
            if (p.x > -.02f && p.x < .085f && p.z > .41f && p.z < .50f) c = mix(rgb(0x0c2c28), rgb(0x50ffc0), smooth(.006f, .002f, std::fabs(p.z - .455f - .022f * std::sin(p.x * 130))));
        }
        if (s.near("lamp") < .003f) c = mix(rgb(0xffd0c0), rgb(0xff2828), smooth(.0f, .03f, len(p - V3{-.01f, .045f, .875f})));
        return c;
    };
    return s;
}

/* Orbit's thrower: a hovering launcher. */
Sculpt turret()
{
    Sculpt s;
    s.name = "turret"; s.triangles = 1300; s.texture = 512;
    const unsigned WHITE = 0xd8dce4, STEEL = 0x788494, DARK = 0x262c38;
    s.bone("body", "", {0, 0, .30f}, {0, 0, .42f});
    s.bone("gun", "body", {0, .0f, .40f}, {0, -.30f, .56f});
    s.both("fin", "body", {.20f, .10f, .30f}, {.36f, .22f, .22f});
    s.add("hull", ballField({0, 0, .325f}, {.265f, .265f, .125f}), 0, WHITE, "body");
    s.add("rim", ringField({0, 0, .315f}, .262f, .026f), .004f, STEEL, "body");
    s.add("skirt", drumField({0, 0, .215f}, .135f, .035f, .016f), .015f, DARK, "body");
    s.add("jet", drumField({0, 0, .170f}, .100f, .022f, .010f), .004f, 0x60ffb8, "body");
    s.add("turn", drumField({0, .02f, .435f}, .125f, .035f, .015f), .010f, STEEL, "gun");
    auto along = [](float t) { return V3{0, .06f - .30f * t, .435f + .185f * t}; };
    s.loft("barrel", {{along(-.1f), .070f, .070f}, {along(.35f), .078f, .078f}, {along(.7f), .070f, .070f}, {along(1.f), .074f, .074f}}, .010f, DARK, "gun");
    s.add("muzzle", ringField(along(1.02f), .074f, .021f, {58, 0, 0}), .004f, 0xff3848, "gun");
    s.add("band", ringField(along(.42f), .078f, .013f, {58, 0, 0}), .004f, STEEL, "gun");
    s.carve(s.loft("bore", {{along(.55f), .046f, .046f}, {along(1.3f), .053f, .053f}}, .004f, 0x100c14, "gun"));
    s.carve(s.ball("socket", {0, -.245f, .335f}, {.075f, .06f, .055f}, .010f, DARK, "body"));
    s.add("eye", ballField({0, -.205f, .333f}, {.060f, .050f, .046f}), .002f, 0xff3040, "body");
    s.mirrored(s.add("pod", boxField({.265f, .02f, .345f}, {.040f, .085f, .036f}, .018f), .008f, WHITE, "body"));
    s.mirrored(s.loft("fin", {{{.17f, .12f, .31f}, .030f, .018f}, {{.28f, .20f, .27f}, .040f, .014f}, {{.37f, .27f, .19f}, .018f, .010f}}, .010f, STEEL, "fin"));
    s.loft("aerial", {{{.09f, .12f, .43f}, .008f, .008f}, {{.12f, .17f, .60f}, .005f, .005f}}, .004f, STEEL, "body");
    s.ball("tip", {.121f, .172f, .612f}, {.017f, .017f, .017f}, .002f, 0x60ffb8, "body");
    s.finer = [](V3 p) { return p.y < -.12f ? 2.5f : 1.f; };
    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour;
        if (s.near("eye") < .003f && p.y < -.2f) {
            float d = std::hypot(p.x, p.z - .333f);
            c = mix(rgb(0xfff0e0), rgb(0xff2838), smooth(.005f, .020f, d));
            return mix(c, rgb(0x600812), smooth(.030f, .044f, d));
        }
        c = plated(s, c);
        float a = std::atan2(p.x, -p.y);
        if (s.near("hull") < .003f) {
            c = c * (1 - .45f * smooth(.014f, .005f, std::fabs(std::fmod(a + 6.2832f + .3927f, .7854f) - .3927f)) * (p.z > .33f));   // panel lines
            if (p.z > .375f && p.z < .395f) c = plated(s, rgb(0xff6a30));
        }
        if (s.near("rim") < .003f) c = mix(c, rgb(0x60ffb8), smooth(.10f, .06f, std::fabs(std::fmod(a + 6.2832f + .2618f, .5236f) - .2618f)) * (std::hypot(p.x, p.y) > .275f));
        if (s.near("jet") < .003f) c = mix(rgb(0x60ffb8), rgb(0xf0fff8), smooth(.17f, .15f, p.z));
        if (s.near("bore") < .003f) c = rgb(0x18121c);
        return c;
    };
    return s;
}
