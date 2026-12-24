/* RenderDevice: everything but creation (createdevice.cpp), the shaders
 * (shaders.cpp) and textures (devicetexture.cpp).
 *
 * The setters only record the game's state in PipelineState and mark a group
 * of it dirty (glnative_internal.h); a draw then brings OpenGL up to date with what is
 * dirty, uploads the transforms and the lighting if they changed, and issues
 * the draw.  Direct3D 6 had a viewport whose clip volume put the y axis at
 * +-aspect, which the projection compensates for when it is uploaded.
 *
 * Every method that reaches OpenGL checks `active` first: a headless
 * RenderDevice has no context (glnative_internal.h).
 *
 * KAROO_RENDER_FX=nodraw: every draw returns success without reaching
 * OpenGL.  A headless replay sets it: draws are pure output that
 * nothing in the simulation reads back. */

#include "glnative_internal.h"
#include "sysdev.h"
#include <stdio.h>
#include "image.h"
#include "logger.h"
#include "prof.h"
#include <math.h>
#include <string.h>
#include <strings.h>

static windev::Window *g_window;

void gl_set_window(windev::Window *window)
{
    g_window = window;
}

bool gl_usable()
{
    return g_window != NULL && g_window->hasGLContext();
}

bool gl_fx_nodraw(void)
{
    static int cached = -1;
    if (cached < 0) {
        char buf[16];
        cached = sysdev::getEnv("KAROO_RENDER_FX", buf, sizeof(buf))
                 && strcasecmp(buf, "nodraw") == 0;
        if (cached)
            g_logger.write("renderdevice: draw FX mode = nodraw\n");
    }
    return cached != 0;
}

// ── The backend's names for the game's vocabulary ──

static GLenum gl_prim(Prim p)
{
    switch (p) {
    case Prim::PointList:     return GL_POINTS;
    case Prim::LineList:      return GL_LINES;
    case Prim::LineStrip:     return GL_LINE_STRIP;
    case Prim::TriangleList:  return GL_TRIANGLES;
    case Prim::TriangleStrip: return GL_TRIANGLE_STRIP;
    case Prim::TriangleFan:   return GL_TRIANGLE_FAN;
    }
    return GL_TRIANGLES;
}

/* The vertices that make up at least one primitive of `p`. */
static bool prim_complete(Prim p, uint32_t count)
{
    switch (p) {
    case Prim::PointList:     return count >= 1;
    case Prim::LineList:      return count >= 2;
    case Prim::LineStrip:     return count >= 2;
    case Prim::TriangleList:  return count >= 3;
    case Prim::TriangleStrip:
    case Prim::TriangleFan:   return count >= 3;
    }
    return false;
}

/* Where each format keeps its attributes.  A offset of -1 is "absent": the
 * attribute then takes the default the draw sets for it. */
struct VertexLayout {
    uint32_t stride;
    int posComponents;  // 4 for Screen's x, y, z, 1/w
    int normal, color, specular, uv;
};

static const VertexLayout &vertex_layout(VertexFormat f)
{
    static const VertexLayout screen   = { 32, 4, -1, 16, 20, 24 };
    static const VertexLayout lit      = { 32, 3, -1, 16, 20, 24 };  // skips the reserved word
    static const VertexLayout normal2  = { 40, 3, 12, -1, -1, 24 };
    static const VertexLayout diffuse1 = { 24, 3, -1, 12, -1, 16 };
    static const VertexLayout diffuse2 = { 32, 3, -1, 12, -1, 16 };
    switch (f) {
    case VertexFormat::Screen:   return screen;
    case VertexFormat::Lit:      return lit;
    case VertexFormat::Normal2:  return normal2;
    case VertexFormat::Diffuse1: return diffuse1;
    case VertexFormat::Diffuse2: return diffuse2;
    }
    return screen;
}

static_assert(sizeof(ScreenVertex) == 32 && sizeof(LitVertex) == 32 &&
              sizeof(Diffuse1Vertex) == 24, "the layouts above are the game's");

// ── State ──

static GLenum gl_blend_factor(BlendFactor f)
{
    switch (f) {
    case BlendFactor::Zero:            return GL_ZERO;
    case BlendFactor::One:             return GL_ONE;
    case BlendFactor::SrcColor:        return GL_SRC_COLOR;
    case BlendFactor::InvSrcColor:     return GL_ONE_MINUS_SRC_COLOR;
    case BlendFactor::SrcAlpha:        return GL_SRC_ALPHA;
    case BlendFactor::InvSrcAlpha:     return GL_ONE_MINUS_SRC_ALPHA;
    case BlendFactor::DestAlpha:       return GL_DST_ALPHA;
    case BlendFactor::InvDestAlpha:    return GL_ONE_MINUS_DST_ALPHA;
    case BlendFactor::DestColor:       return GL_DST_COLOR;
    case BlendFactor::InvDestColor:    return GL_ONE_MINUS_DST_COLOR;
    case BlendFactor::SrcAlphaSat:     return GL_SRC_ALPHA_SATURATE;
    case BlendFactor::BothInvSrcAlpha: return GL_ONE_MINUS_SRC_ALPHA;
    }
    return GL_ONE;
}

static GLenum gl_compare(CompareFunc f)
{
    switch (f) {
    case CompareFunc::Never:        return GL_NEVER;
    case CompareFunc::Less:         return GL_LESS;
    case CompareFunc::Equal:        return GL_EQUAL;
    case CompareFunc::LessEqual:    return GL_LEQUAL;
    case CompareFunc::Greater:      return GL_GREATER;
    case CompareFunc::NotEqual:     return GL_NOTEQUAL;
    case CompareFunc::GreaterEqual: return GL_GEQUAL;
    case CompareFunc::Always:       return GL_ALWAYS;
    }
    return GL_ALWAYS;
}

static GLenum gl_stencil_op(StencilOp o)
{
    switch (o) {
    case StencilOp::Keep:    return GL_KEEP;
    case StencilOp::Zero:    return GL_ZERO;
    case StencilOp::Replace: return GL_REPLACE;
    case StencilOp::IncrSat: return GL_INCR;
    case StencilOp::DecrSat: return GL_DECR;
    case StencilOp::Invert:  return GL_INVERT;
    case StencilOp::Incr:    return GL_INCR_WRAP;
    case StencilOp::Decr:    return GL_DECR_WRAP;
    }
    return GL_KEEP;
}

static GLint gl_filter(Filter f)
{
    return f == Filter::Nearest ? GL_NEAREST : GL_LINEAR;
}

static GLint gl_address(AddressMode a)
{
    switch (a) {
    case AddressMode::Wrap:   return GL_REPEAT;
    case AddressMode::Mirror: return GL_MIRRORED_REPEAT;
    case AddressMode::Clamp:  return GL_CLAMP_TO_EDGE;
    case AddressMode::Border: return GL_CLAMP_TO_BORDER;
    }
    return GL_REPEAT;
}

/* The pair of factors a BlendState means.  BothInvSrcAlpha as the source
 * stands for (InvSrcAlpha, SrcAlpha), and the destination set with it
 * replaces the second; as the destination it sets both. */
static void blend_factors(const BlendState &b, GLenum *src, GLenum *dst)
{
    *src = gl_blend_factor(b.src);
    *dst = gl_blend_factor(b.dst);
    if (b.dst == BlendFactor::BothInvSrcAlpha) {
        *src = GL_ONE_MINUS_SRC_ALPHA;
        *dst = GL_SRC_ALPHA;
    }
}

/* Brings OpenGL's fixed state up to date with what the game has set since
 * the last draw. */
static void flush_pipeline(GLRenderDevice::Native *n, const PipelineState &st)
{
    const uint32_t dirty = n->dirty & ~GLDirty::Scene;
    if (dirty & GLDirty::Blend) {
        if (st.blend.enable) {
            GLenum src, dst;
            blend_factors(st.blend, &src, &dst);
            gl.Enable(GL_BLEND);
            gl.BlendFunc(src, dst);
        } else {
            gl.Disable(GL_BLEND);
        }
    }
    if (dirty & GLDirty::Depth) {
        if (st.depth.test)
            gl.Enable(GL_DEPTH_TEST);
        else
            gl.Disable(GL_DEPTH_TEST);
        gl.DepthMask(st.depth.write ? GL_TRUE : GL_FALSE);
    }
    if (dirty & GLDirty::Stencil) {
        const StencilState &s = st.stencil;
        if (s.enable) {
            gl.Enable(GL_STENCIL_TEST);
            gl.StencilFunc(gl_compare(s.func), s.ref, 0xFF);
            gl.StencilOp(gl_stencil_op(s.fail), gl_stencil_op(s.zfail), gl_stencil_op(s.pass));
        } else {
            gl.Disable(GL_STENCIL_TEST);
        }
    }
    if (dirty & GLDirty::Raster) {
        // Front faces are the counter-clockwise ones, so culling the front
        // culls what Direct3D calls CCW.
        if (st.raster.cull == CullMode::None) {
            gl.Disable(GL_CULL_FACE);
        } else {
            gl.Enable(GL_CULL_FACE);
            gl.CullFace(st.raster.cull == CullMode::CCW ? GL_FRONT : GL_BACK);
        }
    }
    if (dirty & GLDirty::Sampler) {
        const SamplerState &s = st.samplers[0];
        static const float border[4] = { 0, 0, 0, 0 };
        gl.SamplerParameteri(n->sampler, GL_TEXTURE_MAG_FILTER, gl_filter(s.mag));
        gl.SamplerParameteri(n->sampler, GL_TEXTURE_MIN_FILTER, gl_filter(s.min));
        gl.SamplerParameteri(n->sampler, GL_TEXTURE_WRAP_S, gl_address(s.u));
        gl.SamplerParameteri(n->sampler, GL_TEXTURE_WRAP_T, gl_address(s.v));
        gl.SamplerParameterfv(n->sampler, GL_TEXTURE_BORDER_COLOR, border);
    }
    if (dirty & GLDirty::Texture)
        gl.BindTexture(GL_TEXTURE_2D, st.bound[0] ? static_cast<const GLTexture *>(st.bound[0])->texture : 0);
    if (dirty & GLDirty::Viewport)
        gl.Viewport((GLint)n->vpX, (GLint)n->vpY, (GLsizei)n->vpW, (GLsizei)n->vpH);
    if (dirty & (GLDirty::Scissor | GLDirty::Viewport)) {
        const ScissorState &s = st.scissor;
        if (s.enable) {
            // The rectangle is in display-mode pixels with the origin at the
            // top left; the viewport is some scale of that, and OpenGL
            // counts rows from the bottom.
            const double sx = (double)n->vpW / (double)n->modeW;
            const double sy = (double)n->vpH / (double)n->modeH;
            const int x0 = (int)floor(s.x * sx + 0.5), x1 = (int)floor((s.x + s.width) * sx + 0.5);
            const int y0 = (int)floor(s.y * sy + 0.5), y1 = (int)floor((s.y + s.height) * sy + 0.5);
            gl.Enable(GL_SCISSOR_TEST);
            gl.Scissor((GLint)n->vpX + x0, (GLint)(n->vpY + n->vpH) - y1,
                       (GLsizei)(x1 > x0 ? x1 - x0 : 0), (GLsizei)(y1 > y0 ? y1 - y0 : 0));
        } else {
            gl.Disable(GL_SCISSOR_TEST);
        }
    }
    n->dirty &= GLDirty::Scene;
}

// ── Matrices ──

/* The cofactors c[3*row + col] and the determinant of the upper 3x3 of a
 * row-major 4x4. */
static void cofactors(const float *m, double c[9], double *det)
{
    const double a00 = m[0], a01 = m[1], a02 = m[2];
    const double a10 = m[4], a11 = m[5], a12 = m[6];
    const double a20 = m[8], a21 = m[9], a22 = m[10];
    c[0] = a11 * a22 - a12 * a21;
    c[1] = -(a10 * a22 - a12 * a20);
    c[2] = a10 * a21 - a11 * a20;
    c[3] = -(a01 * a22 - a02 * a21);
    c[4] = a00 * a22 - a02 * a20;
    c[5] = -(a00 * a21 - a01 * a20);
    c[6] = a01 * a12 - a02 * a11;
    c[7] = -(a00 * a12 - a02 * a10);
    c[8] = a00 * a11 - a01 * a10;
    *det = a00 * c[0] + a01 * c[1] + a02 * c[2];
}

/* The matrix the world's normals are carried by: the inverse transpose of its
 * upper 3x3, which is the cofactor matrix over the determinant.  The shader
 * normalises, so only its direction matters. */
static Mat4 normal_matrix(const Mat4 &world)
{
    double c[9], det;
    cofactors(world.m, c, &det);
    Mat4 out = PipelineState::identity();
    if (fabs(det) < 1e-12)
        return out;
    for (int r = 0; r < 3; r++)
        for (int col = 0; col < 3; col++)
            out.m[r * 4 + col] = (float)(c[r * 3 + col] / det);
    return out;
}

/* Where the camera is in world space: the point the view matrix sends to the
 * origin. */
static void eye_position(const Mat4 &view, float eye[3])
{
    double c[9], det;
    cofactors(view.m, c, &det);
    eye[0] = eye[1] = eye[2] = 0.0f;
    if (fabs(det) < 1e-12)
        return;
    for (int j = 0; j < 3; j++) {
        double e = 0.0;
        for (int i = 0; i < 3; i++)
            e -= view.m[12 + i] * c[j * 3 + i] / det;
        eye[j] = (float)e;
    }
}

static void copy_color(float out[4], const ColorF &c)
{
    out[0] = c.r; out[1] = c.g; out[2] = c.b; out[3] = c.a;
}

static void unpack_rgb(float out[4], uint32_t rgb)
{
    out[0] = (float)((rgb >> 16) & 255) / 255.0f;
    out[1] = (float)((rgb >> 8) & 255) / 255.0f;
    out[2] = (float)(rgb & 255) / 255.0f;
    out[3] = 1.0f;
}

/* Direct3D 6's viewport put the clip volume's y axis at +-aspect; the
 * projection takes up the difference by scaling its y column.  `aspect` is
 * the display's width over its height. */
static void upload_scene(GLRenderDevice::Native *n, const PipelineState &st, float aspect)
{
    SceneBlock b = {};
    memcpy(b.view, st.view.m, sizeof(b.view));
    memcpy(b.proj, st.projection.m, sizeof(b.proj));
    for (int row = 0; row < 4; row++)
        b.proj[row * 4 + 1] *= aspect;
    b.eye[0] = n->eye[0]; b.eye[1] = n->eye[1]; b.eye[2] = n->eye[2];

    if (st.lightSet) {
        const Vec3 &d = st.light.direction;
        const float len = sqrtf(d.x * d.x + d.y * d.y + d.z * d.z);
        if (len > 0.0f) {
            b.lightDir[0] = d.x / len; b.lightDir[1] = d.y / len; b.lightDir[2] = d.z / len;
        }
        copy_color(b.lightDiffuse, st.light.color);
        copy_color(b.lightSpecular, st.light.color);
    }
    unpack_rgb(b.ambient, st.ambient);

    unpack_rgb(b.fogColor, st.fog.color);
    b.fog[0] = st.fog.start;
    b.fog[1] = st.fog.end;
    b.fog[2] = st.fog.density;
    b.fog[3] = st.fog.enable ? (float)st.fog.mode : 0.0f;  // None is 0

    b.target[0] = 1.0f / (float)n->modeW;
    b.target[1] = -1.0f / (float)n->modeH;
    b.target[2] = (float)n->modeW;
    b.target[3] = (float)n->modeH;

    gl.BindBuffer(GL_UNIFORM_BUFFER, n->sceneUbo);
    gl.BufferSubData(GL_UNIFORM_BUFFER, 0, sizeof(b), &b);
    n->dirty &= ~GLDirty::Scene;
}

/* What this draw needs that the program's uniforms hold: the world matrix,
 * the material and which of the program's paths to take. */
static void upload_draw(GLRenderDevice::Native *n, const PipelineState &st,
                        VertexFormat format, uint32_t flags)
{
    DrawBlock b = {};
    const bool screen = format == VertexFormat::Screen;
    // What has normals is lit, and what has not is not: NoLight turns it off
    // for a mesh the game lit itself.
    const bool lit = format == VertexFormat::Normal2 && !(flags & DrawFlag::NoLight);

    memcpy(b.world, st.world.m, sizeof(b.world));
    memcpy(b.normal, n->normalMatrix.m, sizeof(b.normal));
    copy_color(b.matDiffuse, st.material.diffuse);
    copy_color(b.matAmbient, st.material.ambient);
    copy_color(b.matSpecular, st.material.specular);
    b.matSpecular[3] = st.material.power;
    copy_color(b.matEmissive, st.material.emissive);

    const UVTransform id;
    const UVTransform &uv = screen ? id : st.uvTransform[0];
    b.uv[0] = uv.scaleU; b.uv[1] = uv.scaleV; b.uv[2] = uv.offsetU; b.uv[3] = uv.offsetV;

    b.flags[0] = screen ? 1.0f : 0.0f;
    b.flags[1] = lit ? 1.0f : 0.0f;
    b.flags[2] = st.specular ? 1.0f : 0.0f;
    // The texture modulates the vertex colour; its alpha replaces the
    // vertex's if it has one.  With no texture the vertex colour is the
    // colour.
    const GLTexture *tex = static_cast<const GLTexture *>(st.bound[0]);
    b.flags[3] = tex ? (tex->alpha ? 2.0f : 1.0f) : 0.0f;
    // Straight alpha that writes depth: its clear pixels would hide whatever
    // is drawn behind them later.
    if (tex && tex->alpha && st.depth.write && st.blend.enable &&
        st.blend.src == BlendFactor::SrcAlpha && st.blend.dst == BlendFactor::InvSrcAlpha)
        b.flags[3] = 3.0f;

    if (n->lastDrawValid && memcmp(&b, &n->lastDraw, sizeof(b)) == 0)
        return;
    n->lastDraw = b;
    n->lastDrawValid = true;
    gl.BindBuffer(GL_UNIFORM_BUFFER, n->drawUbo);
    // Fresh storage for each draw (orphaned), not a glBufferSubData: a driver
    // may wait for every queued draw still reading the block before writing
    // into it.  macOS's OpenGL (over Metal) does, which made the opaque pass
    // take 20-35 ms a frame on an M1 instead of ~1 ms.
    gl.BufferData(GL_UNIFORM_BUFFER, sizeof(b), &b, GL_STREAM_DRAW);
}

/* Points the program's attributes at `count` vertices of `format` in
 * `buffer`, starting `offset` bytes in. */
static void bind_vertices(GLRenderDevice::Native *n, VertexFormat format,
                          GLuint buffer, size_t offset)
{
    const VertexLayout &l = vertex_layout(format);
    gl.BindBuffer(GL_ARRAY_BUFFER, buffer);
    const GLsizei stride = (GLsizei)l.stride;
    auto at = [&](int off) { return (const void *)(offset + (size_t)off); };

    gl.EnableVertexAttribArray(0);
    gl.VertexAttribPointer(0, l.posComponents, GL_FLOAT, GL_FALSE, stride, at(0));

    // An attribute a format lacks keeps the value it would have had under
    // fixed-function: a white diffuse, and no specular.
    if (l.normal >= 0) {
        gl.EnableVertexAttribArray(1);
        gl.VertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, at(l.normal));
    } else {
        gl.DisableVertexAttribArray(1);
        gl.VertexAttrib4f(1, 0.0f, 0.0f, 1.0f, 0.0f);
    }
    // D3DCOLORs are 0xAARRGGBB: bytes B, G, R, A.  OpenGL ES has no BGRA
    // attribute format, so the shader swizzles them back.
    if (l.color >= 0) {
        gl.EnableVertexAttribArray(2);
        gl.VertexAttribPointer(2, 4, GL_UNSIGNED_BYTE, GL_TRUE, stride, at(l.color));
    } else {
        gl.DisableVertexAttribArray(2);
        gl.VertexAttrib4f(2, 1.0f, 1.0f, 1.0f, 1.0f);
    }
    if (l.specular >= 0) {
        gl.EnableVertexAttribArray(3);
        gl.VertexAttribPointer(3, 4, GL_UNSIGNED_BYTE, GL_TRUE, stride, at(l.specular));
    } else {
        gl.DisableVertexAttribArray(3);
        gl.VertexAttrib4f(3, 0.0f, 0.0f, 0.0f, 0.0f);
    }
    gl.EnableVertexAttribArray(4);
    gl.VertexAttribPointer(4, 2, GL_FLOAT, GL_FALSE, stride, at(l.uv));
    (void)n;
}

// ── Lifetime ──

GLRenderDevice::GLRenderDevice()
    : native_(new Native()), mode_(NULL)
{
    lastError_[0] = '\0';
}

GLRenderDevice::~GLRenderDevice()
{
    Release();
    delete native_;
}

void GLRenderDevice::Release()
{
    Native *n = native_;
    if (n->image)
        DestroyTexture(n->image);
    if (n->active && gl_usable()) {
        gl.DeleteBuffers(1, &n->stream);
        gl.DeleteBuffers(1, &n->indexStream);
        gl.DeleteBuffers(1, &n->sceneUbo);
        gl.DeleteBuffers(1, &n->drawUbo);
        gl.DeleteSamplers(1, &n->sampler);
        gl.DeleteVertexArrays(1, &n->vao);
        gl.DeleteProgram(n->program);
        gl_release_particle_objects(n);
        gl_release_shard_objects(n);
        n->window->destroyGLContext();
    }
    *n = Native();
    gl_set_window(NULL);

    state_ = PipelineState();

    modes_.clear();
    mode_ = NULL;
}

// ── Display ──

bool GLRenderDevice::hasStencil() const
{
    return native_->stencil;
}

// ── Frames ──

void GLRenderDevice::Clear(uint32_t flags)
{
    Native *n = native_;
    if (!n->active)
        return;
    // A clear is of the whole target: the overlay's last scissor must not
    // reach it.
    gl.Disable(GL_SCISSOR_TEST);
    n->dirty |= GLDirty::Scissor;
    GLbitfield bits = 0;
    if (flags & ClearFlag::Color)
        bits |= GL_COLOR_BUFFER_BIT;
    if (flags & ClearFlag::Depth) {
        bits |= GL_DEPTH_BUFFER_BIT | (n->stencil ? GL_STENCIL_BUFFER_BIT : 0);
        gl.DepthMask(GL_TRUE);  // a clear ignores the game's depth write
        n->dirty |= GLDirty::Depth;
    }
    if (bits)
        gl.Clear(bits);
}

bool GLRenderDevice::BeginFrame()
{
    return true;
}

void GLRenderDevice::EndFrame()
{
}

/* KAROO_SCREENSHOT=<prefix> with KAROO_SCREENSHOT_FRAMES=<n>[,<n>...]: writes
 * the back buffer of the n-th presented frames, just before they are shown,
 * to <prefix>-<n>.ppm (a diagnostic: to see what the backend drew without a
 * screen grab, which the display server may not give). */
static void capture_frame(GLRenderDevice::Native *n, unsigned frame)
{
    static char prefix[400], frames[8192];
    static int enabled = -1;
    if (enabled < 0) {
        enabled = sysdev::getEnv("KAROO_SCREENSHOT", prefix, sizeof(prefix))
                  && sysdev::getEnv("KAROO_SCREENSHOT_FRAMES", frames, sizeof(frames));
    }
    if (!enabled)
        return;
    // `frames` is a comma-separated list: frame is wanted if it is in it.
    bool wanted = false;
    for (const char *p = frames; *p;) {
        char *end;
        const unsigned long n = strtoul(p, &end, 10);
        if (end == p)
            break;
        wanted = wanted || n == frame;
        p = *end == ',' ? end + 1 : end;
    }
    if (!wanted)
        return;

    const unsigned w = n->vpX + n->vpW, h = n->vpY + n->vpH;
    // RGBA is the one format OpenGL ES always reads back; the alpha is dropped.
    std::vector<uint8_t> rgba((size_t)w * h * 4), rgb((size_t)w * h * 3);
    gl.PixelStorei(GL_PACK_ALIGNMENT, 1);
    gl.ReadPixels(0, 0, (GLsizei)w, (GLsizei)h, GL_RGBA, GL_UNSIGNED_BYTE, rgba.data());
    for (size_t i = 0; i < (size_t)w * h; i++)
        memcpy(&rgb[i * 3], &rgba[i * 4], 3);
    char path[460];
    snprintf(path, sizeof(path), "%s-%u.ppm", prefix, frame);
    if (FILE *f = fopen(sysdev::nativePath(path).c_str(), "wb")) {
        fprintf(f, "P6\n%u %u\n255\n", w, h);
        for (unsigned y = h; y-- > 0;)  // OpenGL's first row is the bottom one
            fwrite(&rgb[(size_t)y * w * 3], 1, (size_t)w * 3, f);
        fclose(f);
        g_logger.write("renderdevice: wrote %s\n", path);
    }
}

void GLRenderDevice::SetOverlay(OverlayFn fn)
{
    native_->overlay = fn;
}

unsigned GLRenderDevice::overlayWidth() const  { return native_->winW; }
unsigned GLRenderDevice::overlayHeight() const { return native_->winH; }

void GLRenderDevice::Present()
{
    Native *n = native_;
    if (!n->active)
        return;
    // The game draws only inside the viewport, so the bars around it keep
    // whatever was last there (the overlay's last frame): clear them black.
    if (n->vpW < n->winW || n->vpH < n->winH) {
        const struct { unsigned x, y, w, h; } bars[4] = {
            { 0, 0, n->vpX, n->winH },                                       // left
            { n->vpX + n->vpW, 0, n->winW - n->vpX - n->vpW, n->winH },      // right
            { n->vpX, 0, n->vpW, n->vpY },                                   // bottom
            { n->vpX, n->vpY + n->vpH, n->vpW, n->winH - n->vpY - n->vpH },  // top
        };
        gl.Enable(GL_SCISSOR_TEST);
        for (const auto &b : bars)
            if (b.w && b.h) {
                gl.Scissor((GLint)b.x, (GLint)b.y, (GLsizei)b.w, (GLsizei)b.h);
                gl.Clear(GL_COLOR_BUFFER_BIT);
            }
        n->dirty |= GLDirty::Scissor;
    }
    if (n->overlay) {
        const PipelineState saved = state_;
        // The overlay draws at the window's native resolution: the viewport
        // and the pixel space of Screen vertices are the whole window.
        const unsigned vx = n->vpX, vy = n->vpY, vw = n->vpW, vh = n->vpH;
        const unsigned mw = n->modeW, mh = n->modeH;
        n->vpX = n->vpY = 0;
        n->vpW = n->modeW = n->winW;
        n->vpH = n->modeH = n->winH;
        n->dirty |= GLDirty::Viewport | GLDirty::Scene | GLDirty::Scissor;
        const bool drew = n->overlay(*this);
        n->vpX = vx; n->vpY = vy; n->vpW = vw; n->vpH = vh;
        n->modeW = mw; n->modeH = mh;
        n->dirty |= GLDirty::Viewport | GLDirty::Scene | GLDirty::Scissor;
        if (drew) {
            SetBlend(saved.blend);
            SetDepth(saved.depth);
            SetStencil(saved.stencil);
            SetRaster(saved.raster);
            SetScissor(saved.scissor);
            SetSampler(0, saved.samplers[0]);
            SetTexture(0, saved.bound[0]);
        }
    }
    capture_frame(n, ++n->presented);
    {
        PROF_SCOPE("swap");
        n->window->swapBuffers();
    }
}

// ── State ──

void GLRenderDevice::SetBlend(const BlendState &s)
{
    state_.blend = s;
    native_->dirty |= GLDirty::Blend;
}

void GLRenderDevice::SetDepth(const DepthState &s)
{
    state_.depth = s;
    native_->dirty |= GLDirty::Depth;
}

void GLRenderDevice::SetStencil(const StencilState &s)
{
    state_.stencil = s;
    native_->dirty |= GLDirty::Stencil;
}

void GLRenderDevice::SetRaster(const RasterState &s)
{
    state_.raster = s;
    native_->dirty |= GLDirty::Raster;
}

void GLRenderDevice::SetScissor(const ScissorState &s)
{
    state_.scissor = s;
    native_->dirty |= GLDirty::Scissor;
}

void GLRenderDevice::SetFog(const FogState &s)
{
    state_.fog = s;
    native_->dirty |= GLDirty::Scene;
}

void GLRenderDevice::SetSampler(int stage, const SamplerState &s)
{
    if (stage < 0 || stage >= 2)
        return;
    state_.samplers[stage] = s;
    if (stage == 0)
        native_->dirty |= GLDirty::Sampler;
}

void GLRenderDevice::SetSamplerAddress(int stage, AddressMode u, AddressMode v)
{
    if (stage < 0 || stage >= 2)
        return;
    SamplerState s = state_.samplers[stage];
    s.u = u;
    s.v = v;
    SetSampler(stage, s);
}

void GLRenderDevice::SetUVTransform(int stage, const UVTransform &t)
{
    if (stage < 0 || stage >= 2)
        return;
    state_.uvTransform[stage] = t;
}

void GLRenderDevice::SetTexture(int stage, const DeviceTexture *tex)
{
    if (stage < 0 || stage >= 2)
        return;
    state_.bound[stage] = tex;
    if (stage == 0)
        native_->dirty |= GLDirty::Texture;
}

void GLRenderDevice::SetSpecular(bool on)
{
    state_.specular = on;
}

void GLRenderDevice::SetAmbientLight(uint32_t rgb)
{
    state_.ambient = rgb;
    native_->dirty |= GLDirty::Scene;
}

void GLRenderDevice::SetMaterial(const Material &m)
{
    state_.material = m;
    state_.materialSet = true;
}

void GLRenderDevice::SetDirectionalLight(const DirectionalLight &l)
{
    state_.light = l;
    state_.lightSet = true;
    native_->dirty |= GLDirty::Scene;
}

void GLRenderDevice::SetWorld(const Mat4 &m)
{
    state_.world = m;
    native_->normalMatrix = normal_matrix(m);
}

void GLRenderDevice::SetView(const Mat4 &m)
{
    state_.view = m;
    eye_position(m, native_->eye);
    native_->dirty |= GLDirty::Scene;
}

void GLRenderDevice::SetProjection(const Mat4 &m)
{
    state_.projection = m;
    native_->dirty |= GLDirty::Scene;
}

// ── Vertex buffers ──

VertexBuffer *GLRenderDevice::CreateVertexBuffer(VertexFormat format, uint32_t count,
                                               BufferUsage usage, const void *data)
{
    Native *n = native_;
    if (count == 0)
        return NULL;
    GLVertexBuffer *vb = new GLVertexBuffer();
    vb->format = format;
    vb->usage  = usage;
    vb->count  = count;
    vb->stride = vertex_layout(format).stride;
    if (n->active) {
        gl.GenBuffers(1, &vb->buffer);
        gl.BindBuffer(GL_ARRAY_BUFFER, vb->buffer);
        gl.BufferData(GL_ARRAY_BUFFER, (GLsizeiptr)count * vb->stride, data,
                      usage == BufferUsage::Dynamic ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW);
    }
    return vb;
}

bool GLRenderDevice::UpdateVertexBuffer(VertexBuffer *buf, uint32_t first,
                                      const void *verts, uint32_t count)
{
    GLVertexBuffer *vb = static_cast<GLVertexBuffer *>(buf);
    if (!vb || vb->usage != BufferUsage::Dynamic || first > vb->count ||
        count > vb->count - first)
        return false;
    if (vb->buffer && count > 0) {
        gl.BindBuffer(GL_ARRAY_BUFFER, vb->buffer);
        gl.BufferSubData(GL_ARRAY_BUFFER, (GLintptr)first * vb->stride,
                         (GLsizeiptr)count * vb->stride, verts);
    }
    return true;
}

GLVertexBuffer::~GLVertexBuffer()
{
    if (buffer && gl_usable())
        gl.DeleteBuffers(1, &buffer);
}

// ── Drawing ──

void gl_prepare_draw(GLRenderDevice::Native *n, const PipelineState &st, float aspect,
                     VertexFormat format, uint32_t flags)
{
    flush_pipeline(n, st);
    if (n->dirty & GLDirty::Scene)
        upload_scene(n, st, aspect);
    upload_draw(n, st, format, flags);
}

/* Issues the draw of `count` vertices in `buffer` from `offset` bytes. */
static void submit(GLRenderDevice::Native *n, const PipelineState &st, float aspect,
                   Prim prim, VertexFormat format, GLuint buffer, size_t offset,
                   uint32_t count, uint32_t flags, size_t indexOffset = 0,
                   bool indexed = false)
{
    gl_prepare_draw(n, st, aspect, format, flags);
    bind_vertices(n, format, buffer, offset);
    if (indexed)
        gl.DrawElements(gl_prim(prim), (GLsizei)count, GL_UNSIGNED_SHORT,
                        (const void *)indexOffset);
    else
        gl.DrawArrays(gl_prim(prim), 0, (GLsizei)count);
}

/* Writes `bytes` to the stream buffer, which is orphaned and started again
 * when it is full; `offset` is where they landed.
 *
 * Only ever appended to between orphanings, so the write cannot touch what a
 * queued draw still reads: it is mapped unsynchronised.  glBufferSubData
 * here would make a tiled GPU's driver (Mali) copy the whole buffer on every
 * draw the frame has queued from it -- two seconds a frame on the RG35XX. */
static bool stream_write(GLenum target, GLuint buffer, size_t size, size_t *used,
                         const void *data, size_t bytes, size_t *offset)
{
    if (bytes > size)
        return false;
    size_t at = (*used + 31) & ~(size_t)31;
    gl.BindBuffer(target, buffer);
    if (at + bytes > size) {
        gl.BufferData(target, (GLsizeiptr)size, NULL, GL_STREAM_DRAW);
        at = 0;
    }
    void *p = gl.MapBufferRange(target, (GLintptr)at, (GLsizeiptr)bytes,
                                GL_MAP_WRITE_BIT | GL_MAP_INVALIDATE_RANGE_BIT
                                | GL_MAP_UNSYNCHRONIZED_BIT);
    if (!p)
        return false;
    memcpy(p, data, bytes);
    gl.UnmapBuffer(target);
    *used = at + bytes;
    *offset = at;
    return true;
}

bool GLRenderDevice::Draw(Prim prim, VertexFormat format, const void *verts,
                        uint32_t count, uint32_t flags)
{
    Native *n = native_;
    if (!n->active || gl_fx_nodraw())
        return true;
    if (!prim_complete(prim, count))
        return false;
    if (gl_trace_enabled())
        gl_trace_draw(state_, prim, format, verts, count, flags);
    size_t offset;
    if (!stream_write(GL_ARRAY_BUFFER, n->stream, n->streamSize, &n->streamUsed, verts,
                      (size_t)count * vertex_layout(format).stride, &offset))
        return false;
    submit(n, state_, (float)((double)mode_->dwWidth / (double)mode_->dwHeight),
           prim, format, n->stream, offset, count, flags);
    return true;
}

bool GLRenderDevice::DrawIndexed(Prim prim, VertexFormat format, const void *verts,
                               uint32_t vertexCount, const uint16_t *indices,
                               uint32_t indexCount, uint32_t flags)
{
    Native *n = native_;
    if (!n->active || gl_fx_nodraw())
        return true;
    if (!prim_complete(prim, indexCount))
        return false;
    for (uint32_t i = 0; i < indexCount; i++)
        if (indices[i] >= vertexCount)
            return false;
    if (gl_trace_enabled()) {
        // The vertices in the order the draw takes them.
        const uint32_t stride = vertex_layout(format).stride;
        std::vector<uint8_t> bytes((size_t)indexCount * stride);
        for (uint32_t i = 0; i < indexCount; i++)
            memcpy(&bytes[(size_t)i * stride], (const uint8_t *)verts + (size_t)indices[i] * stride,
                   stride);
        gl_trace_draw(state_, prim, format, bytes.data(), indexCount, flags);
    }
    size_t vertexOffset, indexOffset;
    if (!stream_write(GL_ARRAY_BUFFER, n->stream, n->streamSize, &n->streamUsed, verts,
                      (size_t)vertexCount * vertex_layout(format).stride, &vertexOffset) ||
        !stream_write(GL_ELEMENT_ARRAY_BUFFER, n->indexStream, n->indexStreamSize,
                      &n->indexStreamUsed, indices, (size_t)indexCount * sizeof(uint16_t),
                      &indexOffset))
        return false;
    submit(n, state_, (float)((double)mode_->dwWidth / (double)mode_->dwHeight),
           prim, format, n->stream, vertexOffset, indexCount, flags, indexOffset, true);
    return true;
}

bool GLRenderDevice::DrawBuffer(Prim prim, const VertexBuffer *buf, uint32_t first,
                              uint32_t count, uint32_t flags)
{
    const GLVertexBuffer *vb = static_cast<const GLVertexBuffer *>(buf);
    Native *n = native_;
    if (!n->active || gl_fx_nodraw())
        return true;
    if (!vb || !prim_complete(prim, count) || first > vb->count || count > vb->count - first)
        return false;
    if (gl_trace_enabled()) {
        // What the buffer holds, not what the game meant to put in it.
        std::vector<uint8_t> bytes((size_t)count * vb->stride);
        gl.BindBuffer(GL_ARRAY_BUFFER, vb->buffer);
        if (const void *p = gl.MapBufferRange(GL_ARRAY_BUFFER, (GLintptr)first * vb->stride,
                                              (GLsizeiptr)bytes.size(), GL_MAP_READ_BIT)) {
            memcpy(bytes.data(), p, bytes.size());
            gl.UnmapBuffer(GL_ARRAY_BUFFER);
        }
        gl_trace_draw(state_, prim, vb->format, bytes.data(), count, flags);
    }
    submit(n, state_, (float)((double)mode_->dwWidth / (double)mode_->dwHeight),
           prim, vb->format, vb->buffer, (size_t)first * vb->stride, count, flags);
    return true;
}

void GLRenderDevice::LogState(const char *tag)
{
    if (!native_->active) {
        g_logger.write("%s: headless, no device state\n", tag);
        return;
    }
    const PipelineState &s = state_;
    g_logger.write("%s: blend %d src %d dst %d, depth test %d write %d, stencil %d, "
                   "cull %d\n", tag, s.blend.enable, (int)s.blend.src, (int)s.blend.dst,
                   s.depth.test, s.depth.write, s.stencil.enable, (int)s.raster.cull);
    g_logger.write("%s: fog %d mode %d, specular %d, ambient %06X, texture %p\n", tag,
                   s.fog.enable, (int)s.fog.mode, s.specular, (unsigned)s.ambient,
                   (const void *)s.bound[0]);
    g_logger.write("%s: GL error %04X\n", tag, (unsigned)gl.GetError());
}
