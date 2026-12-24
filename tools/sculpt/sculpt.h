/* sculpt.h -- a sculpting kit for the free assets' characters and plants.
 *
 * A Sculpt is clay: lofts, balls and cuts melted into one another, each part
 * belonging to some bones and carrying a colour.  bake() takes one continuous
 * skin off it, thins that to a triangle budget (finest where asked), gives
 * each vertex its bone weights, unwraps it, and paints a texture from the
 * clay: colour, fur or grain, and the shade in the hollows.
 *
 * Models are Z-up, about a unit to a cell, facing -y.  `both` parts are
 * modelled at +x and mirrored; their bones are named with a trailing L, and
 * the mirrored half takes the R ones. */
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <functional>
#include <string>
#include <vector>

struct V3 {
    float x = 0, y = 0, z = 0;
    V3 operator+(V3 o) const { return {x + o.x, y + o.y, z + o.z}; }
    V3 operator-(V3 o) const { return {x - o.x, y - o.y, z - o.z}; }
    V3 operator*(float s) const { return {x * s, y * s, z * s}; }
    float operator[](int i) const { return i == 0 ? x : i == 1 ? y : z; }
};
inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline float len(V3 a) { return std::sqrt(dot(a, a)); }
inline V3 unit(V3 a) { float n = len(a); return n > 1e-12f ? a * (1 / n) : V3{0, 0, 1}; }
inline V3 mix(V3 a, V3 b, float t) { return a + (b - a) * t; }
inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
inline float clamp01(float t) { return t < 0 ? 0 : t > 1 ? 1 : t; }
inline float smooth(float lo, float hi, float x) { float t = clamp01((x - lo) / (hi - lo)); return t * t * (3 - 2 * t); }
inline V3 rgb(unsigned c) { return {((c >> 16) & 255) / 255.f, ((c >> 8) & 255) / 255.f, (c & 255) / 255.f}; }

float noise3(V3 p);                 // smooth value noise, 0..1, a unit to a lump
float fbm3(V3 p, int octaves);

/* A point of a loft: where, and how far it reaches to its side and up. */
struct Ring { V3 at; float side, up; };

struct Bone { std::string name; int parent; V3 at, end; };

struct Part {
    std::function<float(V3)> dist;
    float melt;                     // how far it runs into what is already there
    bool cut, both;
    std::vector<int> bones, bonesR; // the chain it hangs on
    V3 colour;
};

/* An eye: a glossy ball set in the clay, looking along `look`, and an upper
 * lid that turns about its own bone to blink.  Modelled at +x and mirrored. */
struct Eye {
    V3 at;
    float r;
    V3 look;
    std::string bone, lid;          // without the L or R
    unsigned iris, white, skin;
    float pupilWide = 0.5f, pupilHigh = 0.5f;   // of the iris
    float open = 28;                // how far above `look` the lid's edge rests, degrees
    float irisSize = 0.80f;         // of the ball
};

/* What a painter is told of a point of the skin. */
struct Spot {
    V3 p, n;                        // p as modelled, not mirrored
    V3 colour;                      // the parts', melted as they are
    std::function<float(const char *)> near;  // distance to the nearest part of a name
};

struct Sculpt {
    std::string name;
    std::vector<Bone> bones;
    std::vector<Part> parts;
    std::vector<std::pair<std::string, int>> names;
    std::vector<Eye> eyes;

    int   triangles = 2000;
    int   texture = 1024;
    float cell = 0.0075f;           // the clay's grain
    float hollow = 0.05f;           // how far round a hollow is looked for
    std::function<float(V3)> finer = [](V3) { return 1.f; };  // more than 1: keep more triangles here
    std::function<V3(const Spot &)> paint = [](const Spot &s) { return s.colour; };

    int  bone(const char *name, const char *parent, V3 at, V3 end);
    void both(const char *name, const char *parent, V3 at, V3 end);   // an L and an R

    /* The parts.  bones: names separated by spaces. */
    Part &add(const char *name, std::function<float(V3)> d, float melt, unsigned colour, const char *bones);
    Part &loft(const char *name, std::vector<Ring> rings, float melt, unsigned colour, const char *bones, V3 up = {0, 0, 1});
    Part &ball(const char *name, V3 at, V3 r, float melt, unsigned colour, const char *bones, V3 turn = {0, 0, 0});
    Part &mirrored(Part &p) { p.both = true; return p; }
    Part &carve(Part &p) { p.cut = true; return p; }

    float field(V3 p) const;
    V3 normal(V3 p) const;
    bool bake(const std::string &dir) const;
};

std::function<float(V3)> loftField(std::vector<Ring> rings, V3 up = {0, 0, 1});
std::function<float(V3)> boxField(V3 at, V3 half, float round, V3 turnDegrees = {0, 0, 0});
std::function<float(V3)> ringField(V3 at, float radius, float thick, V3 turnDegrees = {0, 0, 0});  // about z
std::function<float(V3)> drumField(V3 at, float radius, float half, float round, V3 turnDegrees = {0, 0, 0});  // about z
/* A field with its surface roughened: lumps of a size, in and out by depth. */
std::function<float(V3)> lumpy(std::function<float(V3)> d, float size, float depth, int octaves = 2);
std::function<float(V3)> ballField(V3 at, V3 r, V3 turnDegrees = {0, 0, 0});
