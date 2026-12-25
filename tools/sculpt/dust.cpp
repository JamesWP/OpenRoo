/* A dusty desert town: walls that stand on a cell each, and what is left
 * about in its streets.  -y is the front. */
#include "sculpt.h"

static V3 plaster(V3 p, V3 n)
{
    V3 c = mix(rgb(0xb08a58), rgb(0xe2c48e), smooth(.25f, .75f, fbm3(p * 3.2f, 4)));
    float course = p.z / .22f, row = std::floor(course), along = (std::fabs(n.x) > std::fabs(n.y) ? p.y : p.x) / .40f + .5f * (((int)row) & 1);
    float bare = smooth(.54f, .60f, fbm3(p * 2.3f + V3{7, 3, 1}, 3));             // where the plaster is off, bricks
    float gap = std::min(std::min(course - row, 1 - course + row) * .22f, std::min(along - std::floor(along), 1 - along + std::floor(along)) * .40f);
    V3 brick = mix(rgb(0x9c6e40), rgb(0xc89a60), noise3({row * 3.7f, std::floor(along) * 5.1f, 2})) * (1 - .5f * smooth(.018f, .006f, gap));
    c = mix(c, brick, bare * (std::fabs(n.z) < .6f ? 1.f : 0.f));
    return c * (.70f + .30f * smooth(0, .35f, p.z)) * (.94f + .12f * fbm3(p * 24, 2));
}

static Sculpt block(const char *name, bool window)
{
    Sculpt s;
    s.name = name; s.triangles = window ? 320 : 84; s.texture = 512; s.cell = .016f; s.hollow = .1f;
    s.bone("stone", "", {0, 0, 0}, {0, 0, 1});
    s.add("body", boxField({0, 0, .47f}, {.495f, .495f, .47f}, .012f), 0, 0xd8b880, "stone");
    s.add("cap", boxField({0, 0, .97f}, {.53f, .53f, .055f}, .02f), .004f, 0xc8a468, "stone");
    if (window)
        for (int k = 0; k < 4; k++) {
            float x = k == 0 ? .5f : k == 1 ? -.5f : 0, y = k == 2 ? .5f : k == 3 ? -.5f : 0;
            s.carve(s.add("hole", [=](V3 p) {                    // an arched slit in each face
                float a = x != 0 ? p.y : p.x, d = x != 0 ? std::fabs(p.x - x) : std::fabs(p.y - y);
                float arch = p.z > .62f ? std::hypot(a, p.z - .62f) - .13f : std::max(std::fabs(a) - .13f, .34f - p.z);
                return std::max(arch, d - .09f);
            }, .006f, 0x4c3420, "stone"));
        }
    s.paint = [](const Spot &s) {
        if (s.near("cap") < .004f) return mix(rgb(0xa88450), rgb(0xdcbc84), fbm3(s.p * 6, 3)) * (.9f + .2f * fbm3(s.p * 26, 2));
        V3 c = plaster(s.p, s.n);
        if (std::fabs(s.p.x) < .455f && std::fabs(s.p.y) < .455f && s.p.z < .90f) c = c * .38f;
        return c;
    };
    return s;
}
Sculpt wall() { return block("wall", false); }
Sculpt window() { return block("window", true); }

/* A gateway three cells wide, clear in the middle one, its doors ajar. */
Sculpt doors()
{
    Sculpt s;
    s.name = "doors"; s.triangles = 1300; s.texture = 1024; s.cell = .018f; s.hollow = .1f;
    s.bone("gate", "", {0, 0, 0}, {0, 0, 2});
    s.mirrored(s.add("post", boxField({.66f, 0, .95f}, {.15f, .24f, .95f}, .02f), 0, 0xd0ac70, "gate"));
    s.add("beam", boxField({0, 0, 1.98f}, {.98f, .27f, .16f}, .03f), .01f, 0xc8a468, "gate");
    s.mirrored(s.add("step", boxField({.66f, 0, 2.18f}, {.22f, .20f, .08f}, .02f), .005f, 0xc8a468, "gate"));
    s.mirrored(s.add("leaf", boxField({.50f, -.47f, .90f}, {.030f, .45f, .86f}, .008f, {0, 0, 14}), .002f, 0x5c7a78, "gate"));
    for (int k = 0; k < 3; k++)
        s.mirrored(s.add("iron", boxField({.50f, -.47f, .30f + .60f * k}, {.045f, .44f, .035f}, .008f, {0, 0, 14}), .002f, 0x4a4038, "gate"));
    s.paint = [](const Spot &s) {
        V3 p = s.p;
        if (s.near("iron") < .003f) return mix(rgb(0x3c342c), rgb(0x8a5a34), fbm3(p * 14, 3));
        if (s.near("leaf") < .004f) {
            float b = (p.y + .92f) / .15f, f = b - std::floor(b);
            V3 c = mix(rgb(0x3f6460), rgb(0x86a59a), fbm3({p.x * 8, std::floor(b) * 3.1f, p.z * 2.5f}, 3));    // old green paint
            c = mix(c, rgb(0x8a6238), smooth(.55f, .62f, fbm3({p.y * 14, p.x * 9, p.z * 4}, 3)));
            return c * (1 - .55f * smooth(.10f, .03f, std::min(f, 1 - f)));
        }
        return plaster(p, s.n);
    };
    return s;
}

Sculpt crate()
{
    Sculpt s;
    s.name = "crate"; s.triangles = 620; s.texture = 512; s.cell = .013f; s.hollow = .08f;
    s.bone("box", "", {0, 0, 0}, {0, 0, .8f});
    s.add("body", boxField({0, 0, .41f}, {.37f, .37f, .37f}, .006f), 0, 0xa8783c, "box");
    for (int a = -1; a <= 1; a += 2) {
        for (int b = -1; b <= 1; b += 2) {
            s.add("frame", boxField({.375f * a, .375f * b, .41f}, {.045f, .045f, .41f}, .008f), .002f, 0x8a5c2c, "box");
            s.add("frame", boxField({.375f * a, 0, .41f + .365f * b}, {.045f, .41f, .045f}, .008f), .002f, 0x8a5c2c, "box");
            s.add("frame", boxField({0, .375f * a, .41f + .365f * b}, {.41f, .045f, .045f}, .008f), .002f, 0x8a5c2c, "box");
        }
        s.add("brace", boxField({.385f * a, 0, .41f}, {.020f, .46f, .045f}, .006f, {45, 0, 0}), .002f, 0x8a5c2c, "box");
        s.add("brace", boxField({0, .385f * a, .41f}, {.46f, .020f, .045f}, .006f, {0, 45, 0}), .002f, 0x8a5c2c, "box");
    }
    s.paint = [](const Spot &s) {
        V3 p = s.p; bool trim = s.near("frame") < .003f || s.near("brace") < .003f;
        float along = std::fabs(s.n.z) > .7f ? p.x : p.z, b = along / .125f, f = b - std::floor(b);
        V3 c = mix(rgb(0x94683a), rgb(0xcf9e5c), .5f * fbm3({p.x * 6, p.y * 6, p.z * 30}, 3) + .5f * noise3({std::floor(b) * 4.3f, 1, 2}));
        if (trim) return mix(rgb(0x6e4826), rgb(0xa87440), fbm3(p * 16, 3)) * (.9f + .2f * fbm3(p * 40, 2));
        return c * (1 - .5f * smooth(.08f, .02f, std::min(f, 1 - f)));
    };
    return s;
}

/* A burnt-out saloon on its rims, about 1 x 2 cells. */
Sculpt car()
{
    Sculpt s;
    s.name = "car"; s.triangles = 1700; s.texture = 1024; s.cell = .016f; s.hollow = .09f;
    s.bone("body", "", {0, 0, .2f}, {0, 0, .8f});
    s.add("hull", [](V3 p) {
        float hood = .47f + .05f * smooth(-.95f, -.35f, p.y) - .03f * smooth(.55f, .95f, p.y);
        V3 q = {std::fabs(p.x) - .41f + .05f * smooth(.30f, .52f, p.z), std::fabs(p.y) - .93f + .05f * smooth(.3f, .5f, p.z), std::max(p.z - hood, .17f - p.z)};
        return std::max({q.x, q.y, q.z}) * .85f - .025f;
    }, 0, 0x5f86a0, "body");
    s.add("cabin", [](V3 p) {
        float t = clamp01((p.z - .48f) / .28f);
        return std::max({std::fabs(p.x) - (.38f - .08f * t), -.36f + .17f * t - p.y, p.y - (.56f - .13f * t), p.z - .74f, .4f - p.z}) * .8f - .025f;
    }, .02f, 0x5f86a0, "body");
    for (int k = -1; k <= 1; k += 2) {
        s.mirrored(s.carve(s.add("arch", drumField({.42f, .58f * k, .20f}, .205f, .10f, .01f, {0, 90, 0}), .01f, 0x20201e, "body")));
        s.mirrored(s.add("wheel", drumField({.385f, .58f * k, .165f}, .165f, .055f, .02f, {0, 90, 0}), .002f, 0x26241f, "body"));
        s.add("bumper", boxField({0, .97f * k, .27f}, {.42f, .035f, .045f}, .02f), .004f, 0x9a948a, "body");
    }
    s.paint = [](const Spot &s) {
        V3 p = s.p; float ax = std::fabs(p.x);
        if (s.near("wheel") < .004f) return std::hypot(std::fabs(p.y) - .58f, p.z - .165f) < .085f ? mix(rgb(0x6a6660), rgb(0xa8a298), fbm3(p * 20, 2)) : rgb(0x2a2824) * (.8f + .4f * fbm3(p * 30, 2));
        if (s.near("bumper") < .004f) return mix(rgb(0x7a746a), rgb(0xb8b2a4), fbm3(p * 12, 3));
        if (s.near("arch") < .02f && ax < .40f && p.z < .4f) return rgb(0x1c1a18);
        float t = clamp01((p.z - .48f) / .28f);
        bool side = std::fabs(s.n.x) > .6f, glass = p.z > .53f && p.z < .715f &&
            (side ? (p.y > -.28f + .17f * t && p.y < .48f - .13f * t && std::fabs(p.y - .09f) > .025f) : ax < .30f && std::fabs(s.n.y) > .4f);
        if (glass) return mix(rgb(0x1c2428), rgb(0x4c5a5c), smooth(.4f, .7f, fbm3(p * 5, 3)));
        V3 c = mix(rgb(0x4e7890), rgb(0x86a8b4), fbm3(p * 3, 3));
        c = mix(c, mix(rgb(0x5a3018), rgb(0xa8602c), fbm3(p * 16, 3)), smooth(.52f, .60f, fbm3(p * 4 + V3{2, 5, 1}, 4)));   // rust
        c = mix(c, rgb(0xd0b080), .55f * smooth(.35f, .1f, p.z) + .30f * smooth(.6f, 1.f, s.n.z));                         // dust
        if (side && p.z > .2f && p.z < .5f && std::min(std::fabs(p.y + .30f), std::min(std::fabs(p.y - .10f), std::fabs(p.y - .50f))) < .008f) c = c * .4f;
        if (p.y < -.90f && std::fabs(ax - .29f) < .07f && std::fabs(p.z - .39f) < .045f) c = rgb(0xe8e0c0);
        return c;
    };
    return s;
}

Sculpt palm()
{
    Sculpt s;
    s.name = "palm"; s.triangles = 1500; s.texture = 1024; s.cell = .020f; s.hollow = .05f;
    s.bone("trunk", "", {0, 0, 0}, {.2f, 0, 1.9f});
    std::vector<Ring> t;
    for (int i = 0; i <= 12; i++) { float h = i / 12.f; t.push_back({{.24f * h * h, 0, 1.95f * h}, .105f - .040f * h + (i == 0 ? .05f : 0), .105f - .040f * h + (i == 0 ? .05f : 0)}); }
    s.loft("trunk", t, 0, 0x8a6a44, "trunk");
    for (int k = 0; k < 9; k++) {
        float a = k * 6.2832f / 9 + .2f * std::sin(k * 5.f), droop = .55f + .25f * noise3({k * 3.3f, 1, 1}), ca = std::cos(a), sa = std::sin(a);
        s.add("frond", [=](V3 p) {
            V3 q = p - V3{.24f, 0, 1.93f};
            float r = q.x * ca + q.y * sa, w = -q.x * sa + q.y * ca, u = clamp01(r / .95f);
            float mid = .32f * std::sin(u * 2.2f) - droop * u * u, half = .135f * std::sqrt(std::max(0.f, u * (1.05f - u)) * 3.2f) + .02f;
            return std::max({(std::fabs(q.z - mid + .45f * std::fabs(w)) - .030f) * .62f, (std::fabs(w) - half) * .7f, r - .95f, -r});
        }, .006f, 0x6a8c3a, "trunk");
    }
    for (int k = 0; k < 4; k++) s.ball("nut", {.24f + .085f * std::cos(k * 1.57f), .085f * std::sin(k * 1.57f), 1.84f}, {.05f, .05f, .06f}, .005f, 0x6a4420, "trunk");
    s.paint = [](const Spot &s) {
        V3 p = s.p;
        if (s.near("nut") < .004f) return rgb(0x7a4c24) * (.8f + .4f * fbm3(p * 20, 2));
        if (s.near("trunk") < .006f) { float f = p.z / .11f; f -= std::floor(f); return mix(rgb(0x6c5030), rgb(0xb0905c), f) * (.8f + .4f * fbm3(p * 18, 3)); }
        float r = std::hypot(p.x - .24f, p.y);
        return mix(rgb(0x4c7a2c), rgb(0xa8b450), smooth(.35f, .95f, r) * .7f + .3f * fbm3(p * 9, 3)) * (.78f + .3f * std::fabs(std::sin(r * 31))) * (s.n.z < 0 ? .7f : 1.f);
    };
    return s;
}

/* A tower with a dome, for the skyline; four cells tall. */
Sculpt tower()
{
    Sculpt s;
    s.name = "tower"; s.triangles = 1500; s.texture = 1024; s.cell = .034f; s.hollow = .15f;
    s.bone("stone", "", {0, 0, 0}, {0, 0, 4});
    s.add("house", boxField({0, 0, .70f}, {1.15f, .95f, .90f}, .03f), 0, 0xd8b880, "stone");
    s.add("ledge", boxField({0, 0, 1.63f}, {1.22f, 1.02f, .07f}, .02f), .01f, 0xc8a468, "stone");
    s.add("shaft", boxField({.35f, .1f, 2.3f}, {.46f, .46f, .80f}, .03f), .01f, 0xd8b880, "stone");
    s.add("ring", boxField({.35f, .1f, 3.10f}, {.56f, .56f, .07f}, .02f), .01f, 0xc8a468, "stone");
    s.ball("dome", {.35f, .1f, 3.18f}, {.46f, .46f, .56f}, .01f, 0x4a9a98, "stone");
    s.loft("spike", {{{.35f, .1f, 3.6f}, .05f, .05f}, {{.35f, .1f, 4.1f}, .015f, .015f}}, .02f, 0xd8a840, "stone", {0, 1, 0});
    s.paint = [](const Spot &s) {
        V3 p = s.p, q = p - V3{.35f, .1f, 0};
        if (s.near("dome") < .008f && p.z > 3.16f) { float a = std::atan2(q.y, q.x) * 8 / 3.14159f; a -= std::floor(a); return mix(rgb(0x2f7c80), rgb(0x7cc0b4), fbm3(p * 5, 3)) * (1 - .3f * smooth(.12f, .04f, std::min(a, 1 - a))); }
        if (s.near("spike") < .01f) return rgb(0xe0b040);
        V3 c = plaster(p * .6f, s.n) * 1.05f;
        float a = std::fabs(s.n.x) > .7f ? q.y : q.x;                                                        // painted arches
        bool belfry = p.z > 2.2f && p.z < 2.95f && std::fabs(s.n.z) < .5f && (p.z > 2.72f ? std::hypot(a, p.z - 2.72f) < .20f : std::fabs(a) < .20f);
        float b = (std::fabs(s.n.x) > .7f ? p.y : p.x) / .55f; b = (b - std::floor(b) - .5f) * .55f;
        bool window = p.z > .75f && p.z < 1.25f && std::fabs(s.n.z) < .5f && (p.z > 1.10f ? std::hypot(b, p.z - 1.10f) < .11f : std::fabs(b) < .11f);
        return belfry || window ? rgb(0x3a2a20) : c;
    };
    return s;
}

/* A board on the wall with a letter and an arrow of spray paint. */
static float stroke(float x, float z, float ax, float az, float bx, float bz)
{
    float dx = bx - ax, dz = bz - az, t = clamp01(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz));
    return std::hypot(x - ax - t * dx, z - az - t * dz);
}
static Sculpt sign(const char *name, bool a)
{
    Sculpt s;
    s.name = name; s.triangles = 160; s.texture = 512; s.cell = .012f; s.hollow = .04f;
    s.bone("board", "", {0, 0, 1}, {0, 0, 2});
    s.add("board", boxField({0, 0, 1.42f}, {.42f, .035f, .42f}, .01f), 0, 0xe0c898, "board");
    s.mirrored(s.add("leg", boxField({.32f, .03f, .5f}, {.035f, .03f, .55f}, .008f), .003f, 0x6a4826, "board"));
    s.paint = [a](const Spot &s) {
        V3 p = s.p; float x = s.n.y < 0 ? p.x : -p.x, z = p.z - 1.42f;
        if (s.near("leg") < .003f) return rgb(0x7a5630) * (.8f + .4f * fbm3(p * 20, 2));
        float d = a ? std::min({stroke(x, z, -.20f, -.27f, 0, .27f), stroke(x, z, 0, .27f, .20f, -.27f), stroke(x, z, -.12f, -.07f, .12f, -.07f)})
                    : std::min({stroke(x, z, -.17f, -.27f, -.17f, .27f), std::fabs(std::hypot(std::max(0.f, x + .03f), z - .135f) - .135f) + (x < -.03f ? std::max(0.f, -.17f - x) : 0), std::fabs(std::hypot(std::max(0.f, x + .03f), z + .135f) - .135f) + (x < -.03f ? std::max(0.f, -.17f - x) : 0)});
        V3 c = mix(rgb(0xc8a870), rgb(0xecd8a8), fbm3({p.x * 5, 1, p.z * 24}, 3));
        return mix(c, rgb(0xc02818), .92f * smooth(.055f, .040f, d + .02f * (fbm3(p * 22, 2) - .5f)) * (std::fabs(s.n.y) > .5f ? 1.f : 0.f));
    };
    return s;
}
Sculpt signa() { return sign("signa", true); }
Sculpt signb() { return sign("signb", false); }
