#!/usr/bin/env python3
"""check_puzzles.py -- show that every free level can be finished, and how hard
it is.

    python3 tools/check_puzzles.py                 # every level
    python3 tools/check_puzzles.py Crumble Wheels  # some, by their file name
    python3 tools/check_puzzles.py --maps          # solve only; no game needed

Each map (tools/freeassets/levels.py) is solved (freeassets/solver.py), then
its solution is played in the game itself: game/ must hold the generated
assets.  The solver sees no foes, so a level that has them is played by the
bot instead.  The columns:

    steps  moves on the way that cannot be taken back (a drop, a switch, a
           bomb, a falling slab): how much there is to work out
    keys   steps and turns of the whole solution
    traps  of the positions there are, the share the exit is out of reach from
    luck   how often someone who takes any way on at random gets through

A foe has to be able to do what its type does (freeassets/foecheck.py), and a
bonus level's life has to be within reach.  A race (a map with clocks) must also take longer than its limit, or the clocks
would be no use.
"""
import argparse
import concurrent.futures
import os
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot"))
import backtest  # noqa: E402
from freeassets import foecheck, levels, solver  # noqa: E402

FOES = "CTGARHUWKMNO"
FOE_SHARE = 0.85         # a foe must find its way at least this often; a maze like Dust2 costs it a little
CLOCK = "+"


def solve(job):
    name, text = job
    began = time.time()
    try:
        if levels.is_bonus(name):
            text = text.replace("L", "*")       # its life must be there for the taking
        cells, gems = levels.compile_map(text)
        need = gems - levels.SPARE.get(name, 0) - sum(text.count(c) for c in "GR")
        lv = solver.Level(cells, need, "U" in text)
        r = lv.solve()
        idle = ["%s at (%d,%d) is lost %d%% of the time" % (what, at[0], at[1], 100 - 100 * share)
                for at, what, share in foecheck.report(cells, lv.everywhere(), lv.exit) if share < FOE_SHARE]
        if idle:
            return name, None, "", "foes: " + "; ".join(idle)
        script = r.script() if r.solved else ""
    except AssertionError as e:
        return name, None, "", "map: %s" % e
    keys = len(script.split(";")) if script else 0
    line = "steps %2d  keys %3d  positions %5d  traps %3d%%  luck %3d%%  (%.1f s)" % (
        len(r.path), keys, r.states, 100 * r.dead // r.states, round(100 * r.luck), time.time() - began)
    return name, r.solved, script, line + ("" if r.whole else "  search cut short")


def play(job):
    index, world, name, text, script, out = job
    foes = any(c in FOES.replace("U", "") for c in text)      # a guard stands still: its solution bombs it
    policy = "plan" if foes or not script else "moves:" + script
    r = backtest.play((os.path.join(backtest.REPO, "build", "OpenRoo"), os.path.join(out, name), index,
                       "%s\\%s" % (world, name), 12345, policy, {}, 60, False, False, None))
    return name, "bot" if policy == "plan" else "solution", r


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("levels", nargs="*")
    ap.add_argument("--maps", action="store_true", help="solve only")
    ap.add_argument("-j", "--jobs", type=int, default=3)
    args = ap.parse_args()
    every = [(w, n, t) for w, ls in levels.LEVELS.items() for n, _, _, t in ls]
    wanted = [(i, w, n, t) for i, (w, n, t) in enumerate(every) if not args.levels or n in args.levels]
    limits = {n: limit for ls in levels.LEVELS.values() for n, _, limit, t in ls if CLOCK in t}
    bad = 0
    with concurrent.futures.ProcessPoolExecutor(args.jobs) as pool:
        solved = {}
        for name, ok, script, line in pool.map(solve, [(n, t) for _, _, n, t in wanted]):
            print("%-12s %-8s %s" % (name, "solved" if ok else "UNSOLVED", line), flush=True)
            solved[name] = script
            bad += not ok
        if not args.maps:
            out = tempfile.mkdtemp(prefix="puzzles-")
            jobs = [(i, w, n, t, solved[n], out) for i, w, n, t in wanted]
            for name, how, r in pool.map(play, jobs):
                seconds = r.get("game_ms", r.get("elapsed_ms", 0)) / 1000
                fine = r.get("outcome") == "complete" and seconds > limits.get(name, 0)
                bad += not fine
                print("%-12s played by the %s: %s, %.0f s%s" % (
                    name, how, r.get("outcome"), seconds, " of %d and the clocks'" % limits[name] if name in limits and fine else "" if fine else "  " + str(r)[:400]), flush=True)
            shutil.rmtree(out) if not bad else print("logs in", out)
    return bad != 0


if __name__ == "__main__":
    sys.exit(main())
