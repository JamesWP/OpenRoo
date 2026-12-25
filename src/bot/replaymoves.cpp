#include "replaymoves.h"
#include <stdio.h>
#include "tile.h"

namespace bot {

namespace {
const int DU[5] = {0, 0, 1, 0, -1}, DV[5] = {0, -1, 0, 1, 0};
const int REST_TICKS = 3, RETRY_TICKS = 30;
}  // namespace

ReplayMoves::ReplayMoves(const std::string &list)
{
    for (size_t at = 0; at < list.size();) {
        size_t end = list.find(';', at);
        if (end == std::string::npos)
            end = list.size();
        Item m;
        if (sscanf(list.substr(at, end - at).c_str(), "%c%d,%d,%d", &m.kind, &m.dir, &m.u, &m.v) != 4 ||
            m.dir < 0 || m.dir > 4)
            ok_ = false;
        else
            items_.push_back(m);
        at = end + 1;
    }
}

std::string ReplayMoves::note() const
{
    if (at_ >= items_.size())
        return "every move made";
    char s[96];
    const Item &m = items_[at_];
    snprintf(s, sizeof(s), "at move %zu of %zu: %c%d to (%d,%d)", at_ + 1, items_.size(), m.kind, m.dir, m.u, m.v);
    return s;
}

/* Whether the ground a step makes for is there: a lift or a platform comes
 * and goes, a fallen slab comes back. */
bool ReplayMoves::ready(const BotView &view, const Item &m) const
{
    const PlayerView &p = view.player;
    const int u = p.u + DU[m.dir], v = p.v + DV[m.dir];
    if (!view.inside(u, v))
        return false;
    const Cell &here = view.cell(p.u, p.v), &to = view.cell(u, v);
    auto lift = [&](int cu, int cv) {
        for (const LiftView &l : view.lifts)
            if (l.u == cu && l.v == cv)
                return &l;
        return (const LiftView *)nullptr;
    };
    // From solid ground, a slab on its way down or gone is waited for.
    if (here.kind != TILE_FALLING)
        for (const FallingView &f : view.fallings)
            if (f.u == u && f.v == v && (f.armed || f.fallen))
                return m.kind == 'g' && f.fallen;  // a glide can go down the hole
    if (const LiftView *l = lift(u, v))
        return l->state == 0 && to.height == p.h && view.now - l->phaseStart < 1000.0;
    if (const LiftView *l = lift(p.u, p.v))
        return l->state == 0 && (to.kind == TILE_EMPTY || (p.h >= to.height && p.h - to.height < 3) ||
                                 to.height > p.h + 1) && view.now - l->phaseStart < 1000.0 && to.height <= p.h;
    if (here.track || to.track)
        for (const PlatformView &pl : view.platforms) {
            const int cu = pl.alongU ? (pl.atLimit ? pl.limit : pl.originU) : pl.originU;
            const int cv = pl.alongU ? pl.originV : (pl.atLimit ? pl.limit : pl.originV);
            const bool mine = (cu == u && cv == v) || (cu == p.u && cv == p.v);
            if (mine)
                return pl.state == 0 && view.now - pl.phaseStart < 1100.0;
        }
    return m.kind == 'g' || (to.kind != TILE_EMPTY && !here.track && !to.track) || (here.track && to.kind != TILE_EMPTY);
}

unsigned ReplayMoves::act(const BotView &view)
{
    const PlayerView &p = view.player;
    still_ = p.atRest() && !p.teleport && p.stuckSince == 0 ? still_ + 1 : 0;
    if (at_ >= items_.size())
        return 0;
    const Item &m = items_[at_];
    const bool there = p.u == m.u && p.v == m.v;
    if (m.kind == 'r') {
        if (there && p.atRest())
            at_++;
        return 0;
    }
    if (m.kind == 'w') {
        if (view.bombs.empty())
            at_++;
        return 0;
    }
    if (m.kind == 'b') {
        if (pressed_ && p.bombs < bombs_) {
            pressed_ = false;
            at_++;
            return 0;
        }
        if (still_ < REST_TICKS)
            return 0;
        if (p.facing == m.dir) {
            pressed_ = true;
            bombs_ = p.bombs;
            still_ = 0;
            return PRESS_BOMB;
        }
        still_ = 0;
        return (m.dir - p.facing + 4) % 4 == 3 ? PRESS_LEFT : PRESS_RIGHT;
    }
    if (m.kind == 'g' && pressed_ && p.gliding) {
        // Steered over the cell, then left to sink onto it.
        if (p.moving || there)
            return 0;
        const int dir = p.v != m.v ? (m.v > p.v ? 3 : 1) : (m.u > p.u ? 2 : 4);
        const int turn = (dir - p.facing + 4) % 4;
        return turn == 0 ? PRESS_FORWARD : turn == 2 ? PRESS_BACK : turn == 3 ? PRESS_LEFT : PRESS_RIGHT;
    }
    if (pressed_ && there && still_ >= REST_TICKS) {
        pressed_ = false;
        at_++;
        return act(view);
    }
    if (still_ < (pressed_ ? RETRY_TICKS : 1) || !ready(view, m))
        return 0;
    const int turn = (m.dir - p.facing + 4) % 4;
    if (turn == 0 || turn == 2) {
        pressed_ = true;
        still_ = 0;
        return turn == 0 ? PRESS_FORWARD : PRESS_BACK;
    }
    still_ = 0;
    return turn == 3 ? PRESS_LEFT : PRESS_RIGHT;
}

}  // namespace bot
