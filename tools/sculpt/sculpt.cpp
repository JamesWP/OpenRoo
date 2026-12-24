#include "sculpt.h"
#include <cstdio>
#include <cstring>
#include <map>
#include <queue>
#include <set>
#include <sstream>
#include <thread>
#include <unordered_map>
#include <array>

/* ─── Noise ─────────────────────────────────────────────────────────────── */

static float hash3(int x, int y, int z)
{
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return ((h ^ (h >> 16)) & 0xffffff) / 16777215.f;
}

float noise3(V3 p)
{
    int i[3]; float f[3];
    for (int k = 0; k < 3; k++) { float q = std::floor(p[k]); i[k] = (int)q; f[k] = p[k] - q; f[k] = f[k] * f[k] * (3 - 2 * f[k]); }
    float v = 0;
    for (int c = 0; c < 8; c++) {
        int a = c & 1, b = (c >> 1) & 1, d = c >> 2;
        v += hash3(i[0] + a, i[1] + b, i[2] + d) * (a ? f[0] : 1 - f[0]) * (b ? f[1] : 1 - f[1]) * (d ? f[2] : 1 - f[2]);
    }
    return v;
}

float fbm3(V3 p, int octaves)
{
    float v = 0, a = 0.5f, n = 0;
    for (int o = 0; o < octaves; o++, a *= 0.5f, p = p * 2.03f) { v += a * noise3(p); n += a; }
    return v / n;
}

/* ─── Clay ──────────────────────────────────────────────────────────────── */

static Ring spline(const std::vector<Ring> &r, float t)
{
    int n = (int)r.size() - 1, i = std::min(n - 1, std::max(0, (int)t));
    float s = t - i;
    const Ring &a = r[std::max(0, i - 1)], &b = r[i], &c = r[i + 1], &d = r[std::min(n, i + 2)];
    auto cr = [s](float a, float b, float c, float d) {
        return b + 0.5f * s * (c - a + s * (2 * a - 5 * b + 4 * c - d + s * (3 * (b - c) + d - a)));
    };
    Ring o;
    o.at = {cr(a.at.x, b.at.x, c.at.x, d.at.x), cr(a.at.y, b.at.y, c.at.y, d.at.y), cr(a.at.z, b.at.z, c.at.z, d.at.z)};
    o.side = std::max(0.0015f, cr(a.side, b.side, c.side, d.side));
    o.up = std::max(0.0015f, cr(a.up, b.up, c.up, d.up));
    return o;
}

std::function<float(V3)> loftField(std::vector<Ring> rings, V3 up)
{
    struct Seg { V3 a, d; float ll; float s0, s1, u0, u1; V3 side, upv, ax; };
    std::vector<Seg> segs;
    const int per = rings.size() > 2 ? 5 : 1, n = ((int)rings.size() - 1) * per;
    Ring prev = spline(rings, 0);
    V3 lo = prev.at, hi = prev.at; float most = 0;
    for (int i = 1; i <= n; i++) {
        Ring q = spline(rings, (float)i / per);
        Seg s;
        s.a = prev.at; s.d = q.at - prev.at; s.ll = std::max(1e-10f, dot(s.d, s.d));
        s.s0 = prev.side; s.s1 = q.side; s.u0 = prev.up; s.u1 = q.up;
        s.ax = unit(s.d);
        s.side = cross(s.ax, up);
        s.side = len(s.side) < 1e-3f ? V3{1, 0, 0} : unit(s.side);
        s.upv = cross(s.side, s.ax);
        segs.push_back(s);
        for (V3 v : {prev.at, q.at}) {
            lo = {std::min(lo.x, v.x), std::min(lo.y, v.y), std::min(lo.z, v.z)};
            hi = {std::max(hi.x, v.x), std::max(hi.y, v.y), std::max(hi.z, v.z)};
        }
        most = std::max({most, prev.side, prev.up, q.side, q.up});
        prev = q;
    }
    return [=](V3 p) {
        // Well outside its box, how far that is will do.
        float bx = std::max({lo.x - p.x, p.x - hi.x, 0.f}), by = std::max({lo.y - p.y, p.y - hi.y, 0.f}), bz = std::max({lo.z - p.z, p.z - hi.z, 0.f});
        float box = std::sqrt(bx * bx + by * by + bz * bz) - most;
        if (box > 0.12f) return box;
        float best = 1e9f;
        for (const Seg &s : segs) {
            V3 q = p - s.a;
            float t = clamp01(dot(q, s.d) / s.ll);
            q = q - s.d * t;
            float rs = mixf(s.s0, s.s1, t), ru = mixf(s.u0, s.u1, t), m = std::min(rs, ru);
            float a = dot(q, s.side) / rs, b = dot(q, s.upv) / ru, c = dot(q, s.ax) / m;
            float e = std::sqrt(a * a + b * b + c * c);
            // Close to true distance both near the skin and far from it.
            float g = std::sqrt(a * a / (rs * rs) + b * b / (ru * ru) + c * c / (m * m));
            best = std::min(best, g > 1e-6f ? e * (e - 1) / g : -m);
        }
        return best;
    };
}

std::function<float(V3)> ballField(V3 at, V3 r, V3 turn)
{
    float cx = std::cos(turn.x * 0.0174533f), sx = std::sin(turn.x * 0.0174533f), cy = std::cos(turn.y * 0.0174533f),
          sy = std::sin(turn.y * 0.0174533f), cz = std::cos(turn.z * 0.0174533f), sz = std::sin(turn.z * 0.0174533f);
    return [=](V3 p) {
        V3 q = p - at;
        q = {q.x * cz + q.y * sz, -q.x * sz + q.y * cz, q.z};
        q = {q.x * cy - q.z * sy, q.y, q.x * sy + q.z * cy};
        q = {q.x, q.y * cx + q.z * sx, -q.y * sx + q.z * cx};
        float e = std::sqrt(q.x * q.x / (r.x * r.x) + q.y * q.y / (r.y * r.y) + q.z * q.z / (r.z * r.z));
        float g = std::sqrt(q.x * q.x / std::pow(r.x, 4.f) + q.y * q.y / std::pow(r.y, 4.f) + q.z * q.z / std::pow(r.z, 4.f));
        return g > 1e-6f ? e * (e - 1) / g : -std::min({r.x, r.y, r.z});
    };
}

/* Into the frame of a thing at `at`, turned as ballField turns. */
static std::function<V3(V3)> into(V3 at, V3 turn)
{
    const float k = 0.0174533f;
    const float cx = std::cos(turn.x * k), sx = std::sin(turn.x * k), cy = std::cos(turn.y * k), sy = std::sin(turn.y * k),
                cz = std::cos(turn.z * k), sz = std::sin(turn.z * k);
    return [=](V3 p) {
        V3 q = p - at;
        q = {q.x * cz + q.y * sz, -q.x * sz + q.y * cz, q.z};
        q = {q.x * cy - q.z * sy, q.y, q.x * sy + q.z * cy};
        return V3{q.x, q.y * cx + q.z * sx, -q.y * sx + q.z * cx};
    };
}

std::function<float(V3)> boxField(V3 at, V3 h, float r, V3 turn)
{
    auto to = into(at, turn);
    return [=](V3 p) {
        V3 q = to(p), d{std::fabs(q.x) - h.x + r, std::fabs(q.y) - h.y + r, std::fabs(q.z) - h.z + r};
        return len({std::max(d.x, 0.f), std::max(d.y, 0.f), std::max(d.z, 0.f)}) + std::min(0.f, std::max({d.x, d.y, d.z})) - r;
    };
}

std::function<float(V3)> ringField(V3 at, float radius, float thick, V3 turn)
{
    auto to = into(at, turn);
    return [=](V3 p) { V3 q = to(p); return std::hypot(std::hypot(q.x, q.y) - radius, q.z) - thick; };
}

std::function<float(V3)> drumField(V3 at, float radius, float half, float r, V3 turn)
{
    auto to = into(at, turn);
    return [=](V3 p) {
        V3 q = to(p);
        float a = std::hypot(q.x, q.y) - radius + r, b = std::fabs(q.z) - half + r;
        return std::hypot(std::max(a, 0.f), std::max(b, 0.f)) + std::min(0.f, std::max(a, b)) - r;
    };
}

std::function<float(V3)> lumpy(std::function<float(V3)> d, float size, float depth, int octaves)
{
    return [=](V3 p) {
        float v = d(p);
        return v > 4 * depth + 0.05f ? v - depth : v + depth * (1 - 2 * fbm3(p * (1 / size), octaves));
    };
}

int Sculpt::bone(const char *n, const char *parent, V3 at, V3 end)
{
    int up = -1;
    for (size_t i = 0; i < bones.size(); i++) if (bones[i].name == parent) up = (int)i;
    bones.push_back({n, up, at, end});
    return (int)bones.size() - 1;
}

void Sculpt::both(const char *n, const char *parent, V3 at, V3 end)
{
    std::string up = parent;
    bool sided = false;
    for (auto &b : bones) sided |= b.name == up + "L";
    bone((std::string(n) + "L").c_str(), (sided ? up + "L" : up).c_str(), at, end);
    at.x = -at.x; end.x = -end.x;
    bone((std::string(n) + "R").c_str(), (sided ? up + "R" : up).c_str(), at, end);
}

Part &Sculpt::add(const char *n, std::function<float(V3)> d, float melt, unsigned colour, const char *on)
{
    Part p{d, melt, false, false, {}, {}, rgb(colour)};
    std::istringstream in(on);
    for (std::string w; in >> w;) {
        int l = -1, r = -1;
        for (size_t i = 0; i < bones.size(); i++) {
            if (bones[i].name == w) l = r = (int)i;
            if (bones[i].name == w + "L") l = (int)i;
            if (bones[i].name == w + "R") r = (int)i;
        }
        if (l < 0) { fprintf(stderr, "%s: no bone %s\n", n, w.c_str()); exit(1); }
        p.bones.push_back(l); p.bonesR.push_back(r);
    }
    names.push_back({n, (int)parts.size()});
    parts.push_back(p);
    return parts.back();
}

Part &Sculpt::loft(const char *n, std::vector<Ring> r, float melt, unsigned c, const char *on, V3 up)
{
    return add(n, loftField(r, up), melt, c, on);
}
Part &Sculpt::ball(const char *n, V3 at, V3 r, float melt, unsigned c, const char *on, V3 turn)
{
    return add(n, ballField(at, r, turn), melt, c, on);
}

static float partAt(const Part &q, V3 p) { if (q.both) p.x = std::fabs(p.x); return q.dist(p); }

static float smin(float a, float b, float k)
{
    if (k <= 0) return std::min(a, b);
    float h = std::max(0.f, k - std::fabs(a - b)) / k;
    return std::min(a, b) - h * h * k * 0.25f;
}

float Sculpt::field(V3 p) const
{
    float d = 1e3f;
    for (const Part &q : parts)
        d = q.cut ? -smin(-d, partAt(q, p), q.melt) : smin(d, partAt(q, p), q.melt);
    return d;
}

V3 Sculpt::normal(V3 p) const
{
    const float e = 0.0015f;
    return unit({field({p.x + e, p.y, p.z}) - field({p.x - e, p.y, p.z}), field({p.x, p.y + e, p.z}) - field({p.x, p.y - e, p.z}),
                 field({p.x, p.y, p.z + e}) - field({p.x, p.y, p.z - e})});
}

template <class F> static void parallel(int n, F f)
{
    unsigned k = std::max(1u, std::min(4u, std::thread::hardware_concurrency()));
    std::vector<std::thread> t;
    for (unsigned w = 0; w < k; w++) t.emplace_back([=] { for (int i = (int)w; i < n; i += (int)k) f(i); });
    for (auto &x : t) x.join();
}

/* ─── Skinning the clay: surface nets, then thinning ────────────────────── */

struct Tri { int v[3]; };
struct Mesh { std::vector<V3> v; std::vector<Tri> t; };

static Mesh skin(const Sculpt &s)
{
    // The clay's extent, found on a coarse grid.
    V3 lo{9, 9, 9}, hi{-9, -9, -9};
    const float c0 = 0.03f;
    const int N = 152;
    std::vector<std::array<V3, 2>> ext(N, {lo, hi});
    parallel(N, [&](int i) {
        for (int j = 0; j < N; j++) for (int k = 0; k < N; k++) {
            V3 p{(i - N / 2) * c0, (j - N / 2) * c0, (k - 45) * c0};
            if (s.field(p) < c0) {
                ext[i][0] = {std::min(ext[i][0].x, p.x), std::min(ext[i][0].y, p.y), std::min(ext[i][0].z, p.z)};
                ext[i][1] = {std::max(ext[i][1].x, p.x), std::max(ext[i][1].y, p.y), std::max(ext[i][1].z, p.z)};
            }
        }
    });
    for (auto &e : ext) {
        lo = {std::min(lo.x, e[0].x), std::min(lo.y, e[0].y), std::min(lo.z, e[0].z)};
        hi = {std::max(hi.x, e[1].x), std::max(hi.y, e[1].y), std::max(hi.z, e[1].z)};
    }
    lo = lo - V3{2 * c0, 2 * c0, 2 * c0}; hi = hi + V3{2 * c0, 2 * c0, 2 * c0};
    const float c = s.cell;
    const int nx = (int)((hi.x - lo.x) / c) + 2, ny = (int)((hi.y - lo.y) / c) + 2, nz = (int)((hi.z - lo.z) / c) + 2;
    std::vector<float> f((size_t)nx * ny * nz);
    auto at = [&](int i, int j, int k) -> float & { return f[((size_t)i * ny + j) * nz + k]; };
    parallel(nx, [&](int i) {
        for (int j = 0; j < ny; j++) for (int k = 0; k < nz; k++) {
            float d = s.field({lo.x + i * c, lo.y + j * c, lo.z + k * c});
            at(i, j, k) = d;
            int skip = (int)(d / c * 0.5f) - 2;          // far from the skin: stride over it
            for (; skip > 0 && k + 1 < nz; skip--) at(i, j, ++k) = d;
        }
    });
    Mesh m;
    std::vector<int> id((size_t)nx * ny * nz, -1);
    for (int i = 0; i + 1 < nx; i++) for (int j = 0; j + 1 < ny; j++) for (int k = 0; k + 1 < nz; k++) {
        int mask = 0;
        float v[8];
        for (int q = 0; q < 8; q++) { v[q] = at(i + (q & 1), j + ((q >> 1) & 1), k + (q >> 2)); mask |= (v[q] < 0) << q; }
        if (mask == 0 || mask == 255) continue;
        V3 sum; int n = 0;
        for (int a = 0; a < 8; a++) for (int bit = 1; bit < 8; bit <<= 1) {
            int b = a | bit;
            if (b == a || (v[a] < 0) == (v[b] < 0)) continue;
            float t = v[a] / (v[a] - v[b]);
            V3 pa{(float)(a & 1), (float)((a >> 1) & 1), (float)(a >> 2)}, pb{(float)(b & 1), (float)((b >> 1) & 1), (float)(b >> 2)};
            sum = sum + mix(pa, pb, t); n++;
        }
        V3 p = sum * (1.f / n);
        id[((size_t)i * ny + j) * nz + k] = (int)m.v.size();
        m.v.push_back({lo.x + (i + p.x) * c, lo.y + (j + p.y) * c, lo.z + (k + p.z) * c});
    }
    auto cellId = [&](int i, int j, int k) { return id[((size_t)i * ny + j) * nz + k]; };
    for (int i = 1; i + 1 < nx; i++) for (int j = 1; j + 1 < ny; j++) for (int k = 1; k + 1 < nz; k++) {
        bool in = at(i, j, k) < 0;
        for (int ax = 0; ax < 3; ax++) {
            bool in2 = at(i + (ax == 0), j + (ax == 1), k + (ax == 2)) < 0;
            if (in == in2) continue;
            int q[4];
            for (int e = 0; e < 4; e++) {
                int du = (e == 1 || e == 2), dv = e >= 2;
                q[e] = ax == 0 ? cellId(i, j - 1 + du, k - 1 + dv) : ax == 1 ? cellId(i - 1 + dv, j, k - 1 + du) : cellId(i - 1 + du, j - 1 + dv, k);
            }
            if (!in) std::swap(q[1], q[3]);
            m.t.push_back({{q[0], q[1], q[2]}}); m.t.push_back({{q[0], q[2], q[3]}});
        }
    }
    parallel((int)m.v.size(), [&](int i) {                // onto the skin exactly
        for (int r = 0; r < 3; r++) { float d = s.field(m.v[i]); m.v[i] = m.v[i] - s.normal(m.v[i]) * std::max(-c, std::min(c, d * 0.8f)); }
    });
    return m;
}

struct Quadric {
    double a[10] = {};
    void plane(V3 n, double d, double w)
    {
        double q[4] = {n.x, n.y, n.z, d};
        for (int i = 0, k = 0; i < 4; i++) for (int j = i; j < 4; j++) a[k++] += w * q[i] * q[j];
    }
    void add(const Quadric &o) { for (int i = 0; i < 10; i++) a[i] += o.a[i]; }
    double at(V3 p) const
    {
        double x = p.x, y = p.y, z = p.z;
        return a[0] * x * x + 2 * a[1] * x * y + 2 * a[2] * x * z + 2 * a[3] * x + a[4] * y * y + 2 * a[5] * y * z + 2 * a[6] * y + a[7] * z * z + 2 * a[8] * z + a[9];
    }
};

static Mesh thin(const Mesh &in, int want, const std::function<float(V3)> &finer)
{
    Mesh m = in;
    std::vector<Quadric> q(m.v.size());
    std::vector<std::set<int>> around(m.v.size());
    std::vector<char> dead(m.t.size(), 0);
    std::vector<int> stamp(m.v.size(), 0);
    for (size_t i = 0; i < m.t.size(); i++) {
        V3 a = m.v[m.t[i].v[0]], b = m.v[m.t[i].v[1]], c = m.v[m.t[i].v[2]], n = cross(b - a, c - a);
        float area = len(n); n = unit(n);
        double w = area * finer((a + b + c) * (1 / 3.f));
        for (int k : m.t[i].v) { q[k].plane(n, -dot(n, a), w); around[k].insert((int)i); }
    }
    struct Edge { double cost; int a, b, sa, sb; V3 to; bool operator<(const Edge &o) const { return cost > o.cost; } };
    std::priority_queue<Edge> heap;
    auto push = [&](int a, int b) {
        Quadric s = q[a]; s.add(q[b]);
        V3 best = m.v[a]; double c = 1e30;
        for (float t : {0.f, 0.25f, 0.5f, 0.75f, 1.f}) { V3 p = mix(m.v[a], m.v[b], t); double e = s.at(p); if (e < c) { c = e; best = p; } }
        V3 d = m.v[a] - m.v[b];
        c += 1e-7 * dot(d, d) * finer(best);              // flat places: even triangles
        heap.push({c, a, b, stamp[a], stamp[b], best});
    };
    for (auto &t : m.t) for (int k = 0; k < 3; k++) if (t.v[k] < t.v[(k + 1) % 3]) push(t.v[k], t.v[(k + 1) % 3]);
    int left = (int)m.t.size();
    while (left > want && !heap.empty()) {
        Edge e = heap.top(); heap.pop();
        if (e.sa != stamp[e.a] || e.sb != stamp[e.b]) continue;
        // Manifold: the two may share just the two corners across their edge.
        std::set<int> na, nb, shared;
        for (int t : around[e.a]) for (int k : m.t[t].v) na.insert(k);
        for (int t : around[e.b]) for (int k : m.t[t].v) nb.insert(k);
        for (int k : na) if (nb.count(k) && k != e.a && k != e.b) shared.insert(k);
        if (shared.size() != 2) continue;
        bool flips = false;
        for (int end : {e.a, e.b}) for (int t : around[end]) {
            Tri tr = m.t[t];
            bool ha = false, hb = false;
            for (int k : tr.v) { ha |= k == e.a; hb |= k == e.b; }
            if (ha && hb) continue;
            V3 p[3], r[3];
            for (int k = 0; k < 3; k++) { p[k] = m.v[tr.v[k]]; r[k] = tr.v[k] == end ? e.to : p[k]; }
            V3 n0 = cross(p[1] - p[0], p[2] - p[0]), n1 = cross(r[1] - r[0], r[2] - r[0]);
            if (dot(unit(n0), unit(n1)) < 0.3f) flips = true;
        }
        if (flips) continue;
        m.v[e.a] = e.to; q[e.a].add(q[e.b]);
        for (int t : std::set<int>(around[e.b])) {
            bool ha = false;
            for (int k : m.t[t].v) ha |= k == e.a;
            if (ha) { dead[t] = 1; left--; for (int k : m.t[t].v) around[k].erase(t); }
            else { for (int &k : m.t[t].v) if (k == e.b) k = e.a; around[e.a].insert(t); }
        }
        around[e.b].clear(); stamp[e.b] = -1; stamp[e.a]++;
        std::set<int> ring;
        for (int t : around[e.a]) for (int k : m.t[t].v) if (k != e.a) ring.insert(k);
        for (int k : ring) push(e.a, k);
    }
    Mesh out;
    std::vector<int> to(m.v.size(), -1);
    for (size_t i = 0; i < m.t.size(); i++) if (!dead[i]) {
        Tri t = m.t[i];
        for (int &k : t.v) { if (to[k] < 0) { to[k] = (int)out.v.size(); out.v.push_back(m.v[k]); } k = to[k]; }
        out.t.push_back(t);
    }
    return out;
}

/* ─── Unwrapping: charts of like-facing triangles, laid flat and packed ─── */

struct UV { float u, v; };

static std::vector<std::array<UV, 3>> unwrap(const Mesh &m, int size, int tall, std::vector<int> &chart)
{
    std::map<std::pair<int, int>, std::vector<int>> edges;
    std::vector<V3> n(m.t.size());
    std::vector<float> area(m.t.size());
    for (size_t i = 0; i < m.t.size(); i++) {
        const int *v = m.t[i].v;
        V3 c = cross(m.v[v[1]] - m.v[v[0]], m.v[v[2]] - m.v[v[0]]);
        area[i] = len(c); n[i] = unit(c);
        for (int k = 0; k < 3; k++) edges[std::minmax(v[k], v[(k + 1) % 3])].push_back((int)i);
    }
    chart.assign(m.t.size(), -1);
    std::vector<int> order(m.t.size());
    for (size_t i = 0; i < order.size(); i++) order[i] = (int)i;
    std::sort(order.begin(), order.end(), [&](int a, int b) { return area[a] > area[b]; });
    std::vector<V3> facing;
    for (int seed : order) {
        if (chart[seed] >= 0) continue;
        int c = (int)facing.size();
        // Grown twice: the first go finds the way the chart faces.
        V3 way = n[seed];
        std::vector<int> got;
        for (int pass = 0; pass < 2; pass++) {
            for (int t : got) chart[t] = -1;
            got.clear();
            // Laid flat, no part of a chart may lie on another: the arm on the breast.
            V3 ax = std::fabs(way.z) < 0.9f ? unit(cross({0, 0, 1}, way)) : V3{1, 0, 0}, bx = cross(way, ax);
            std::set<std::pair<int, int>> used;
            auto claims = [&](int t) {
                float x[3], y[3];
                for (int k = 0; k < 3; k++) { x[k] = dot(m.v[m.t[t].v[k]], ax) * 500; y[k] = dot(m.v[m.t[t].v[k]], bx) * 500; }
                float ar = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]);
                std::vector<std::pair<int, int>> cells;
                if (std::fabs(ar) < 1e-6f) return true;
                for (int v = (int)std::floor(std::min({y[0], y[1], y[2]})); v <= std::max({y[0], y[1], y[2]}); v++)
                    for (int u = (int)std::floor(std::min({x[0], x[1], x[2]})); u <= std::max({x[0], x[1], x[2]}); u++) {
                        float px = u + .5f, py = v + .5f;
                        float b = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) / ar;
                        float g = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) / ar;
                        if (b <= 0 || g <= 0 || b + g >= 1) continue;
                        if (used.count({u, v})) return false;
                        cells.push_back({u, v});
                    }
                used.insert(cells.begin(), cells.end());
                return true;
            };
            claims(seed);
            std::queue<int> open; open.push(seed); chart[seed] = c;
            V3 sum;
            while (!open.empty()) {
                int t = open.front(); open.pop(); got.push_back(t); sum = sum + n[t] * area[t];
                for (int k = 0; k < 3; k++) for (int o : edges[std::minmax(m.t[t].v[k], m.t[t].v[(k + 1) % 3])])
                    if (chart[o] < 0 && dot(n[o], way) > 0.45f && claims(o)) { chart[o] = c; open.push(o); }
            }
            if (pass == 0 && dot(unit(sum), n[seed]) > 0.5f) way = unit(sum);
        }
        facing.push_back(way);
    }
    int charts = (int)facing.size();
    std::vector<std::array<UV, 3>> uv(m.t.size());
    std::vector<UV> lo(charts, {1e9f, 1e9f}), hi(charts, {-1e9f, -1e9f});
    for (size_t i = 0; i < m.t.size(); i++) {
        V3 w = facing[chart[i]], a = std::fabs(w.z) < 0.9f ? unit(cross({0, 0, 1}, w)) : V3{1, 0, 0}, b = cross(w, a);
        a = cross(b, w);
        for (int k = 0; k < 3; k++) {
            V3 p = m.v[m.t[i].v[k]];
            uv[i][k] = {dot(p, a), -dot(p, b)};
            UV &l = lo[chart[i]], &h = hi[chart[i]];
            l = {std::min(l.u, uv[i][k].u), std::min(l.v, uv[i][k].v)}; h = {std::max(h.u, uv[i][k].u), std::max(h.v, uv[i][k].v)};
        }
    }
    std::vector<int> by(charts);
    for (int i = 0; i < charts; i++) by[i] = i;
    std::sort(by.begin(), by.end(), [&](int a, int b) { return hi[a].v - lo[a].v > hi[b].v - lo[b].v; });
    const float pad = 3;
    std::vector<UV> org(charts);
    auto pack = [&](float k) {
        float x = pad, y = pad, row = 0;
        for (int c : by) {
            float w = (hi[c].u - lo[c].u) * k, h = (hi[c].v - lo[c].v) * k;
            if (x + w + pad > size) { x = pad; y += row + 2 * pad; row = 0; }
            if (x + w + pad > size || y + h + pad > tall) return false;
            org[c] = {x, y}; x += w + 2 * pad; row = std::max(row, h);
        }
        return true;
    };
    float a = 10, b = 20000;
    for (int i = 0; i < 40; i++) { float k = (a + b) / 2; (pack(k) ? a : b) = k; }
    pack(a);
    for (size_t i = 0; i < m.t.size(); i++) for (auto &t : uv[i]) {
        int c = chart[i];
        t = {(org[c].u + (t.u - lo[c].u) * a) / size, (org[c].v + (t.v - lo[c].v) * a) / size};
    }
    fprintf(stderr, "  %d charts, %.0f texels a unit\n", charts, a);
    return uv;
}

/* ─── Eyes ──────────────────────────────────────────────────────────────── */

struct Extra { V3 p, n; UV uv; int bone; };

/* The eyes' triangles, and their tiles in the strip along the texture's
 * bottom: two for each eye, the ball seen from in front and the lid. */
static void addEyes(const Sculpt &s, std::vector<Extra> &out, std::vector<V3> &pix)
{
    const int T = s.texture, S = T / 8;
    auto boneOf = [&](const std::string &n) { for (size_t i = 0; i < s.bones.size(); i++) if (s.bones[i].name == n) return (int)i; return 0; };
    for (size_t e = 0; e < s.eyes.size(); e++) {
        const Eye &eye = s.eyes[e];
        const int tx = (int)e * 2 * S, ty = T - S;
        for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
            float u = (x + .5f) / S * 2 - 1, v = (y + .5f) / S * 2 - 1, r = std::hypot(u, v), k = r / eye.irisSize;
            V3 c = rgb(eye.white) * (1 - .35f * smooth(.55f, 1.f, r));
            float ang = std::atan2(v, u);
            V3 iris = rgb(eye.iris) * (.62f + .55f * smooth(-.5f, .8f, v) + .30f * noise3({ang * 9, r * 3, 7}));
            iris = iris * (1 - .75f * smooth(.80f, 1.f, k));
            float pup = std::hypot(u / eye.pupilWide, v / eye.pupilHigh) / eye.irisSize;
            iris = mix({.03f, .02f, .03f}, iris, smooth(.92f, 1.08f, pup));
            c = mix(iris, c, smooth(.97f, 1.04f, k));
            c = mix(c, {1, 1, 1}, smooth(.21f, .16f, std::hypot(u + .24f, v + .30f)));
            c = mix(c, {1, 1, 1}, .55f * smooth(.12f, .07f, std::hypot(u - .26f, v - .30f)));
            pix[(size_t)(ty + y) * T + tx + x] = c;
            float edge = smooth(.80f, .90f, (y + .5f) / S);   // the lash line
            V3 lid = rgb(eye.skin) * (.85f + .2f * noise3({x * .2f, y * .05f, 1}));
            pix[(size_t)(ty + y) * T + tx + S + x] = mix(lid, {.10f, .05f, .04f}, edge);
        }
        for (int side : {1, -1}) {
            V3 fwd = unit(eye.look), right = unit(cross(fwd, {0, 0, 1})), up = cross(right, fwd);
            auto place = [&](V3 d, float r) { V3 p = eye.at + d * r; p.x *= side; return p; };
            auto dir = [&](V3 d) { d.x *= side; return d; };
            auto quad = [&](Extra a, Extra b, Extra c, Extra d) {
                for (Extra *q : {&a, &b, &c, &a, &c, &d}) out.push_back(*q);
            };
            int ball = boneOf(eye.bone + (boneOf(eye.bone + "L") ? side > 0 ? "L" : "R" : ""));
            int lid = boneOf(eye.lid + (side > 0 ? "L" : "R"));
            const int R = 4, N = 12;
            auto pt = [&](int i, int j) {
                float th = 1.75f * i / R, ph = 6.2831853f * j / N;
                V3 d = fwd * std::cos(th) + (right * std::cos(ph) + up * std::sin(ph)) * std::sin(th);
                float k = std::min(1.f, std::sin(std::min(th, 1.5708f))) * .97f;
                UV uv{(tx + S * (.5f + .5f * k * std::cos(ph))) / T, (ty + S * (.5f - .5f * k * std::sin(ph))) / T};
                return Extra{place(d, eye.r), dir(d), uv, ball};
            };
            for (int i = 0; i < R; i++) for (int j = 0; j < N; j++) quad(pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1));
            const int A = 4, B = 6;
            auto lp = [&](int i, int j) {                 // i from the back over the top to the edge, j across
                float th = mixf(150, eye.open, (float)i / A) * .0174533f, ph = mixf(-1.35f, 1.35f, (float)j / B);
                V3 d = (fwd * std::cos(th) + up * std::sin(th)) * std::cos(ph) + right * std::sin(ph);
                UV uv{(tx + S + S * (.05f + .9f * j / B)) / T, (ty + S * (.04f + .92f * i / A)) / T};
                return Extra{place(d, eye.r * (i == A ? 1.075f : 1.06f)), dir(d), uv, lid};
            };
            for (int i = 0; i < A; i++) for (int j = 0; j < B; j++) quad(lp(i, j), lp(i + 1, j), lp(i + 1, j + 1), lp(i, j + 1));
        }
    }
    // Wind every triangle about its normals.
    for (size_t i = 0; i < out.size(); i += 3)
        if (dot(cross(out[i + 1].p - out[i].p, out[i + 2].p - out[i].p), out[i].n + out[i + 1].n + out[i + 2].n) < 0) std::swap(out[i + 1], out[i + 2]);
}

/* ─── Baking ────────────────────────────────────────────────────────────── */

static float toSegment(V3 p, V3 a, V3 b)
{
    V3 d = b - a, q = p - a;
    return len(q - d * clamp01(dot(q, d) / std::max(1e-9f, dot(d, d))));
}

bool Sculpt::bake(const std::string &dir) const
{
    Mesh fine = skin(*this);
    Mesh m = thin(fine, triangles, finer);
    fprintf(stderr, "%s: %zu triangles thinned to %zu\n", name.c_str(), fine.t.size(), m.t.size());
    std::vector<int> chart;
    const int strip = eyes.empty() ? 0 : texture / 8;   // the bottom of the texture: the eyes' tiles
    auto uv = unwrap(m, texture, texture - strip, chart);

    // The texture: every texel's own point on the clay, coloured and shaded.
    const int T = texture;
    std::vector<V3> pix((size_t)T * T);
    std::vector<char> got((size_t)T * T, 0);
    parallel((int)m.t.size(), [&](int i) {
        V3 p[3]; float x[3], y[3];
        for (int k = 0; k < 3; k++) { p[k] = m.v[m.t[i].v[k]]; x[k] = uv[i][k].u * T; y[k] = uv[i][k].v * T; }
        float ar = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]);
        if (std::fabs(ar) < 1e-9f) return;
        int x0 = std::max(0, (int)std::min({x[0], x[1], x[2]}) - 1), x1 = std::min(T - 1, (int)std::max({x[0], x[1], x[2]}) + 1);
        int y0 = std::max(0, (int)std::min({y[0], y[1], y[2]}) - 1), y1 = std::min(T - 1, (int)std::max({y[0], y[1], y[2]}) + 1);
        for (int v = y0; v <= y1; v++) for (int u = x0; u <= x1; u++) {
            float px = u + 0.5f, py = v + 0.5f;
            float b = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) / ar;
            float c = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) / ar, a = 1 - b - c;
            float out = std::max({-a, -b, -c, 0.f}) * std::sqrt(std::fabs(ar));
            if (out > 1.0f) continue;                     // a texel over the edge, for the filter
            size_t o = (size_t)v * T + u;
            if (out > 0 && got[o]) continue;
            V3 q = p[0] * a + p[1] * b + p[2] * c;
            for (int r = 0; r < 2; r++) q = q - normal(q) * std::max(-0.02f, std::min(0.02f, field(q)));
            Spot s;
            s.p = q; s.n = normal(q);
            V3 col; float tot = 0;
            for (const Part &pt : parts) if (!pt.cut) {
                float w = std::exp(-std::max(0.f, partAt(pt, q)) / std::max(0.0025f, pt.melt * 0.22f));
                col = col + pt.colour * w; tot += w;
            }
            s.colour = tot > 0 ? col * (1 / tot) : V3{1, 0, 1};
            s.near = [this, q](const char *n) { float d = 1e3f; for (auto &e : names) if (e.first == n) d = std::min(d, partAt(parts[e.second], q)); return d; };
            V3 k = paint(s);
            float shade = 0;                              // how shut in the point is
            for (int r = 1; r <= 4; r++) { float h = hollow * r / 4; shade += std::max(0.f, h - field(q + s.n * h)) / h; }
            float light = (1 - 0.62f * shade / 4) * (0.94f + 0.10f * s.n.z);
            pix[o] = k * light;
            got[o] = out > 0 ? 2 : 1;
        }
    });
    for (int r = 0; r < 4; r++) {                         // spread past the charts' edges
        auto g = got; auto c = pix;
        for (int y = 0; y < T; y++) for (int x = 0; x < T; x++) if (!g[(size_t)y * T + x]) {
            V3 s; int n = 0;
            for (int d = 0; d < 9; d++) { int u = x + d % 3 - 1, v = y + d / 3 - 1; if (u >= 0 && v >= 0 && u < T && v < T && g[(size_t)v * T + u]) { s = s + c[(size_t)v * T + u]; n++; } }
            if (n) { pix[(size_t)y * T + x] = s * (1.f / n); got[(size_t)y * T + x] = 3; }
        }
    }

    std::vector<Extra> extra;
    addEyes(*this, extra, pix);

    FILE *f = fopen((dir + "/" + name + ".ppm").c_str(), "wb");
    if (!f) { perror(dir.c_str()); return false; }
    fprintf(f, "P6 %d %d 255\n", T, T);
    for (V3 c : pix) for (int k = 0; k < 3; k++) fputc((int)(255 * clamp01(c[k]) + 0.5f), f);
    fclose(f);

    // The mesh, as text: bones, vertices with their weights, triangles.
    f = fopen((dir + "/" + name + ".txt").c_str(), "w");
    for (auto &b : bones) fprintf(f, "bone %s %d %.4f %.4f %.4f\n", b.name.c_str(), b.parent, b.at.x, b.at.y, b.at.z);
    for (V3 p : m.v) {
        V3 n = normal(p);
        std::map<int, float> w;
        for (const Part &pt : parts) if (!pt.cut) {
            float d = partAt(pt, p), infl = std::exp(-std::max(0.f, d) / std::max(0.004f, pt.melt * 0.30f));
            const auto &on = pt.both && p.x < 0 ? pt.bonesR : pt.bones;
            float tot = 0; std::vector<float> each;
            for (int b : on) { float r = 1 / (toSegment(p, bones[b].at, bones[b].end) + 0.004f); r = r * r * r * r; each.push_back(r); tot += r; }
            for (size_t i = 0; i < on.size(); i++) w[on[i]] += infl * each[i] / tot;
        }
        std::vector<std::pair<float, int>> top;
        for (auto &e : w) top.push_back({e.second, e.first});
        std::sort(top.rbegin(), top.rend());
        top.resize(std::min<size_t>(4, top.size()));
        float tot = 0; for (auto &e : top) tot += e.first;
        fprintf(f, "v %.4f %.4f %.4f %.3f %.3f %.3f", p.x, p.y, p.z, n.x, n.y, n.z);
        for (auto &e : top) if (e.first / tot > 0.02f) fprintf(f, " %d:%.2f", e.second, e.first / tot);
        fputc('\n', f);
    }
    for (const Extra &e : extra)
        fprintf(f, "v %.4f %.4f %.4f %.3f %.3f %.3f %d:1.00\n", e.p.x, e.p.y, e.p.z, e.n.x, e.n.y, e.n.z, e.bone);
    for (size_t i = 0; i < extra.size(); i += 3) {
        fprintf(f, "t");
        for (size_t k = i; k < i + 3; k++) fprintf(f, " %zu %.4f %.4f", m.v.size() + k, extra[k].uv.u, extra[k].uv.v);
        fputc('\n', f);
    }
    for (size_t i = 0; i < m.t.size(); i++) {
        fprintf(f, "t");
        for (int k = 0; k < 3; k++) fprintf(f, " %d %.4f %.4f", m.t[i].v[k], uv[i][k].u, uv[i][k].v);
        fputc('\n', f);
    }
    fclose(f);
    return true;
}
