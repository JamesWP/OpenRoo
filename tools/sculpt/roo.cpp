/* The player: a young kangaroo in a spotted neckerchief. */
#include "sculpt.h"

static const unsigned COAT = 0xc07a3c, CREAM = 0xf6ddb0, SOCK = 0x5b3520, NOSE = 0x2a1a18, PINK = 0xe99a86, SCARF = 0xd8322c;

Sculpt roo()
{
    Sculpt s;
    s.name = "roo";
    s.triangles = 1900;
    s.texture = 1024;

    s.bone("hips", "", {0, .085f, .27f}, {0, .05f, .36f});
    s.bone("spine", "hips", {0, .05f, .37f}, {0, .0f, .46f});
    s.bone("chest", "spine", {0, -.005f, .465f}, {0, -.045f, .55f});
    s.bone("neck", "chest", {0, -.05f, .56f}, {0, -.075f, .62f});
    s.bone("head", "neck", {0, -.08f, .635f}, {0, -.26f, .665f});
    s.both("ear", "head", {.045f, -.055f, .765f}, {.070f, -.050f, .85f});
    s.both("eartip", "ear", {.072f, -.050f, .865f}, {.098f, -.045f, .985f});
    s.both("lid", "head", {.049f, -.156f, .714f}, {.049f, -.19f, .714f});
    s.bone("tail1", "hips", {0, .165f, .225f}, {0, .265f, .135f});
    s.bone("tail2", "tail1", {0, .275f, .125f}, {0, .385f, .070f});
    s.bone("tail3", "tail2", {0, .395f, .066f}, {0, .505f, .058f});
    s.bone("tail4", "tail3", {0, .515f, .058f}, {0, .66f, .11f});
    s.both("arm", "chest", {.080f, -.030f, .500f}, {.120f, .000f, .412f});
    s.both("fore", "arm", {.122f, .002f, .405f}, {.110f, -.080f, .378f});
    s.both("hand", "fore", {.109f, -.092f, .374f}, {.102f, -.150f, .358f});
    s.both("thigh", "hips", {.085f, .085f, .295f}, {.122f, -.035f, .215f});
    s.both("shin", "thigh", {.124f, -.045f, .205f}, {.118f, .085f, .085f});
    s.both("foot", "shin", {.118f, .098f, .062f}, {.124f, -.10f, .030f});
    s.both("toes", "foot", {.125f, -.115f, .028f}, {.128f, -.205f, .018f});

    // The trunk, from a heavy seat to a slight neck.
    s.loft("trunk", {{{0, .115f, .235f}, .098f, .092f}, {{0, .085f, .305f}, .128f, .122f}, {{0, .040f, .390f}, .116f, .110f},
                     {{0, -.010f, .475f}, .092f, .086f}, {{0, -.045f, .550f}, .062f, .060f}, {{0, -.072f, .625f}, .052f, .054f}},
           .0f, COAT, "hips spine chest neck", {0, 1, 0});
    s.ball("belly", {0, -.045f, .350f}, {.090f, .062f, .100f}, .07f, COAT, "hips spine", {18, 0, 0});
    s.ball("breast", {0, -.085f, .490f}, {.055f, .034f, .055f}, .05f, COAT, "chest");

    // The skull, the long soft muzzle, the cheeks and brow.
    s.ball("skull", {0, -.090f, .708f}, {.096f, .102f, .090f}, .05f, COAT, "head");
    s.loft("muzzle", {{{0, -.130f, .682f}, .070f, .062f}, {{0, -.185f, .663f}, .055f, .046f}, {{0, -.232f, .652f}, .045f, .037f}, {{0, -.256f, .650f}, .036f, .029f}},
           .045f, COAT, "head");
    s.mirrored(s.ball("jowl", {.031f, -.214f, .637f}, {.026f, .036f, .023f}, .025f, COAT, "head"));
    s.ball("chin", {0, -.222f, .618f}, {.025f, .034f, .016f}, .020f, COAT, "head");
    s.mirrored(s.ball("cheek", {.056f, -.125f, .664f}, {.038f, .046f, .040f}, .040f, COAT, "head"));
    s.mirrored(s.ball("brow", {.046f, -.150f, .752f}, {.030f, .022f, .013f}, .030f, COAT, "head", {0, -16, 18}));
    s.carve(s.mirrored(s.ball("socket", {.054f, -.176f, .714f}, {.034f, .030f, .036f}, .012f, COAT, "head", {0, 0, 24})));
    s.ball("nose", {0, -.279f, .669f}, {.0245f, .0165f, .0165f}, .006f, NOSE, "head", {-20, 0, 0});

    s.eyes.push_back({{.049f, -.156f, .714f}, .0365f, {.50f, -.86f, .03f}, "head", "lid", 0x6b3a16, 0xfdf6ea, 0xa8642e, .60f, .64f, 47, .84f});

    // Ears: cupped leaves.
    s.mirrored(s.loft("earback", {{{.042f, -.056f, .758f}, .021f, .017f}, {{.060f, -.054f, .815f}, .034f, .017f}, {{.079f, -.050f, .880f}, .037f, .013f},
                                  {{.092f, -.047f, .940f}, .025f, .009f}, {{.099f, -.045f, .990f}, .006f, .004f}},
                      .024f, COAT, "ear eartip", {.25f, 1, 0}));
    s.carve(s.mirrored(s.loft("earcup", {{{.056f, -.075f, .800f}, .015f, .013f}, {{.068f, -.074f, .835f}, .024f, .017f}, {{.080f, -.069f, .885f}, .026f, .015f}, {{.090f, -.062f, .930f}, .015f, .012f}},
                             .010f, PINK, "ear eartip", {.25f, 1, 0})));
    // A tuft on the crown.
    s.loft("tuft1", {{{0, -.120f, .775f}, .017f, .015f}, {{.004f, -.145f, .806f}, .011f, .010f}, {{.010f, -.172f, .812f}, .002f, .002f}}, .018f, COAT, "head");
    s.loft("tuft2", {{{-.012f, -.100f, .780f}, .015f, .014f}, {{-.022f, -.116f, .815f}, .010f, .009f}, {{-.033f, -.140f, .830f}, .002f, .002f}}, .016f, COAT, "head");
    s.loft("tuft3", {{{.012f, -.085f, .782f}, .014f, .013f}, {{.018f, -.088f, .820f}, .009f, .009f}, {{.016f, -.104f, .845f}, .002f, .002f}}, .016f, COAT, "head");

    // Hind legs, all spring.
    s.mirrored(s.loft("thigh", {{{.074f, .100f, .285f}, .066f, .094f}, {{.100f, .045f, .262f}, .058f, .088f}, {{.121f, -.020f, .222f}, .043f, .058f}, {{.124f, -.046f, .200f}, .036f, .038f}},
                      .055f, COAT, "thigh"));
    s.mirrored(s.loft("shin", {{{.124f, -.040f, .200f}, .036f, .036f}, {{.122f, .020f, .152f}, .029f, .035f}, {{.119f, .072f, .098f}, .021f, .024f}, {{.118f, .100f, .062f}, .021f, .024f}},
                      .022f, COAT, "shin"));
    s.mirrored(s.loft("foot", {{{.118f, .116f, .046f}, .021f, .022f}, {{.119f, .060f, .035f}, .024f, .022f}, {{.122f, -.030f, .030f}, .030f, .022f}, {{.125f, -.110f, .026f}, .031f, .019f}},
                      .022f, SOCK, "foot toes"));
    s.mirrored(s.loft("toe", {{{.125f, -.110f, .025f}, .018f, .018f}, {{.127f, -.165f, .023f}, .0175f, .018f}, {{.128f, -.198f, .018f}, .012f, .013f}}, .012f, SOCK, "toes"));
    s.mirrored(s.loft("toeout", {{{.147f, -.095f, .022f}, .012f, .014f}, {{.156f, -.135f, .019f}, .012f, .013f}, {{.160f, -.158f, .015f}, .007f, .008f}}, .010f, SOCK, "toes"));
    s.mirrored(s.loft("toein", {{{.104f, -.095f, .021f}, .010f, .013f}, {{.099f, -.130f, .018f}, .010f, .011f}, {{.097f, -.150f, .014f}, .006f, .007f}}, .010f, SOCK, "toes"));

    // Arms, slight, the hands held in front.
    s.mirrored(s.ball("shoulder", {.076f, -.026f, .498f}, {.036f, .042f, .044f}, .040f, COAT, "arm chest"));
    s.mirrored(s.loft("upper", {{{.082f, -.028f, .498f}, .030f, .032f}, {{.106f, -.014f, .452f}, .024f, .026f}, {{.122f, .002f, .405f}, .021f, .022f}}, .025f, COAT, "arm"));
    s.mirrored(s.loft("fore", {{{.122f, .003f, .406f}, .021f, .021f}, {{.119f, -.040f, .390f}, .0205f, .021f}, {{.110f, -.088f, .375f}, .0145f, .015f}}, .012f, COAT, "fore"));
    s.mirrored(s.ball("palm", {.107f, -.112f, .368f}, {.0185f, .0235f, .0145f}, .010f, SOCK, "hand"));
    for (int i = 0; i < 3; i++) {
        float x = .119f - .0125f * i, r = i == 1 ? .154f : .148f;
        s.mirrored(s.loft("finger", {{{x, -.124f, .367f}, .0075f, .0078f}, {{x - .002f, -.140f, .361f}, .0070f, .0074f}, {{x - .004f, -r, .350f}, .0042f, .0044f}}, .004f, SOCK, "hand"));
    }
    s.mirrored(s.loft("thumb", {{{.093f, -.104f, .366f}, .0075f, .0075f}, {{.084f, -.120f, .360f}, .0065f, .0065f}, {{.081f, -.132f, .352f}, .004f, .004f}}, .005f, SOCK, "hand"));

    // The tail: a third leg at the root, a flourish at the tip.
    s.loft("tail", {{{0, .125f, .250f}, .082f, .078f}, {{0, .205f, .185f}, .068f, .066f}, {{0, .300f, .108f}, .052f, .052f}, {{0, .405f, .062f}, .040f, .040f},
                    {{0, .515f, .056f}, .031f, .031f}, {{0, .600f, .080f}, .026f, .026f}, {{0, .662f, .118f}, .017f, .017f}, {{0, .695f, .150f}, .003f, .003f}},
           .060f, COAT, "hips tail1 tail2 tail3 tail4", {0, 0, 1});

    // The pouch's lip.
    s.loft("pouch", {{{-.070f, -.072f, .372f}, .007f, .008f}, {{-.036f, -.102f, .352f}, .009f, .010f}, {{0, -.110f, .345f}, .009f, .011f}, {{.036f, -.102f, .352f}, .009f, .010f}, {{.070f, -.072f, .372f}, .007f, .008f}},
           .012f, CREAM, "hips spine");

    // The neckerchief: a roll about the neck, its point down the breast, a knot behind.
    std::vector<Ring> roll;
    for (int i = 0; i <= 16; i++) {
        float a = 6.2831853f * i / 16;
        roll.push_back({{.072f * std::sin(a), -.050f - .070f * std::cos(a), .552f - .017f * std::cos(a)}, .0150f, .0160f});
    }
    s.loft("roll", roll, .004f, SCARF, "chest neck");
    s.loft("bib", {{{0, -.116f, .536f}, .056f, .010f}, {{0, -.128f, .500f}, .040f, .009f}, {{0, -.130f, .462f}, .020f, .008f}, {{0, -.126f, .432f}, .004f, .005f}}, .006f, SCARF, "chest", {0, 1, 0});
    s.ball("knot", {0, .032f, .574f}, {.018f, .015f, .015f}, .005f, SCARF, "chest");
    s.mirrored(s.loft("ends", {{{.006f, .040f, .572f}, .010f, .006f}, {{.026f, .062f, .552f}, .015f, .006f}, {{.040f, .078f, .522f}, .014f, .004f}}, .004f, SCARF, "chest", {0, 1, .4f}));

    s.finer = [](V3 p) {
        float k = 1;
        if (p.z > .60f && p.z < .80f) k = 9;             // the face
        else if (p.z > .80f) k = 3;
        else if (std::fabs(p.x) > .07f && p.y < -.09f && p.z > .33f && p.z < .40f) k = 7;   // hands
        else if (p.z < .05f && p.y < -.06f) k = 3;       // toes
        return k;
    };

    s.paint = [](const Spot &s) {
        V3 p = s.p, c = s.colour;
        float ax = std::fabs(p.x);
        float cloth = std::min({s.near("roll"), s.near("bib"), s.near("knot"), s.near("ends")});
        if (cloth < .0025f) {                             // spots, and a hem
            V3 g{std::atan2(p.x, -(p.y + .05f)) * 5.2f, (p.z - .43f) * 34, 0};
            g.x += 0.5f * ((int)std::floor(g.y) & 1);
            float d = std::hypot(g.x - std::floor(g.x) - .5f, g.y - std::floor(g.y) - .5f);
            c = mix(rgb(SCARF), {1, .95f, .86f}, smooth(.27f, .20f, d));
            return c * (.9f + .2f * noise3(p * 220));
        }
        if (s.near("nose") < .003f) {
            float shine = smooth(.010f, .003f, len(p - V3{.005f, -.291f, .679f}));
            float hole = smooth(.0065f, .003f, len(V3{ax, p.y, p.z} - V3{.0115f, -.293f, .665f}));
            return mix(mix(rgb(NOSE), {.62f, .52f, .52f}, .75f * shine), {.05f, .02f, .02f}, hole);
        }
        // The coat: rich on the back, ruddy flanks, cream below, dark points.
        float sock = clamp01((rgb(COAT).x - c.x) / (rgb(COAT).x - rgb(SOCK).x));
        V3 coat = mix(rgb(COAT), rgb(0x9a5a2a), smooth(-.1f, .9f, s.n.z) * .55f + .25f * smooth(.10f, -.02f, ax) * (s.n.y > 0));
        coat = mix(coat, rgb(0x6e3f20), smooth(.52f, .67f, p.y) * .9f + smooth(.93f, .985f, p.z));
        float under = 0;                                  // cream: throat, belly, inner legs, tail's underside
        if (p.z > .16f && p.z < .60f && p.y < .06f) under = smooth(.075f, .045f, ax + .02f * noise3(p * 60)) * smooth(.0f, -.45f, s.n.y);
        under = std::max(under, smooth(.10f, .24f, p.y) * smooth(.15f, -.65f, s.n.z) * .8f);
        if (p.z > .59f && p.z < .80f) {
            float jaw = smooth(.672f, .648f, p.z + .012f * noise3(p * 70) - .10f * std::max(0.f, -.20f - p.y));
            under = std::max(under, jaw * smooth(-.06f, -.12f, p.y));
            under = std::max(under, .85f * smooth(.012f, .0f, std::hypot(ax - .050f, p.z - .762f) - .010f) * (p.y < -.135f));   // the brows' light
        }
        c = mix(coat, rgb(SOCK), smooth(.25f, .9f, sock));
        c = mix(c, rgb(CREAM), under * (1 - smooth(.2f, .7f, sock)));
        if (s.near("pouch") < .004f) c = mix(c, rgb(0xe8b98a), .5f);
        float ear = s.near("earcup");
        if (p.z > .78f && ear < .004f) c = mix(c, mix(rgb(PINK), rgb(0xb85a50), smooth(.90f, .80f, p.z)), smooth(.004f, .0f, ear));
        // Fur: strokes laid back along the body, lying down where it hangs.
        V3 lie = unit(V3{0, .8f, -.6f} - s.n * dot(s.n, {0, .8f, -.6f})), over = cross(s.n, lie);
        V3 g{dot(p, lie) * 42, dot(p, over) * 250, dot(p, s.n) * 60};
        float fur = fbm3(g, 3), clump = noise3(V3{dot(p, lie) * 24, dot(p, over) * 70, 3});
        c = c * (.80f + .30f * fur + .12f * clump);
        // Face: the mouth's line, whisker dots, a blush, dark rims to the eyes.
        if (p.z > .59f && p.y < -.13f) {
            float mx = ax, my = p.y;
            float line = .632f + .55f * (mx * mx) / .06f * .12f + .20f * std::max(0.f, my + .235f);
            float mouth = smooth(.0032f, .0012f, std::fabs(p.z - line)) * smooth(-.170f, -.186f, my);
            float lip = smooth(.0028f, .001f, ax) * (p.y < -.25f) * smooth(.628f, .634f, p.z) * smooth(.660f, .652f, p.z);
            c = mix(c, rgb(0x4a2418), std::max(mouth, lip) * .9f);
            for (int i = 0; i < 3; i++) c = mix(c, rgb(0x7a4a30), .8f * smooth(.0030f, .0015f, len(V3{ax, p.y, p.z} - V3{.036f + .004f * (i % 2), -.222f + .012f * i, .646f + .006f * (i == 1)}) - .001f));
            c = mix(c, rgb(0xf08870), .35f * smooth(.026f, .006f, len(V3{ax, p.y, p.z} - V3{.080f, -.146f, .660f})));
            c = mix(c, rgb(0x3a2014), .75f * smooth(.0055f, .0f, s.near("socket")));
        }
        // Claws.
        float claw = std::max(p.z < .04f ? smooth(-.186f, -.194f, p.y) + (ax > .150f) * smooth(-.146f, -.152f, p.y) + (ax < .104f) * smooth(-.138f, -.144f, p.y) : 0.f,
                              s.near("finger") < .003f || s.near("thumb") < .003f ? smooth(-.141f, -.147f, p.y) : 0.f);
        return mix(c, rgb(0x201612), clamp01(claw));
    };
    return s;
}
