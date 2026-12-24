/* The moves policy: plays a list of moves worked out beforehand, one at a time
 * from rest, to show that a level's solution (tools/freeassets/solver.py) is
 * one in the game itself.
 *
 * KAROO_BOT="moves:s2,4,1;b3,4,1;..." -- a letter, a direction (tile.h) and
 * the cell the player is at when it is done:
 *   s  a step that way, and wherever it carries the player on to
 *   r  stay on a platform until it is over the cell
 *   b  a bomb dropped facing that way
 *   w  wait until no bomb is left
 *   g  a step off an edge with a paraglider, steered to the cell
 * A step onto or off a lift or a platform waits until it is there. */
#pragma once

#include <vector>
#include "policy.h"

namespace bot {

class ReplayMoves : public Policy {
public:
    /* False from ok() if the list cannot be read. */
    explicit ReplayMoves(const std::string &list);
    bool ok() const { return ok_; }
    unsigned act(const BotView &view) override;
    std::string note() const override;

private:
    struct Item {
        char kind;
        int  dir, u, v;
    };
    bool ready(const BotView &view, const Item &m) const;
    std::vector<Item> items_;
    size_t at_ = 0;
    bool   ok_ = true;
    bool   pressed_ = false;  // the move under way has been asked for
    int    still_ = 0;        // ticks at rest
    int    bombs_ = 0;        // carried as a drop was asked for
};

}  // namespace bot
