/* sculpt <dir> [name...] -- bakes the sculpts (all, or those named). */
#include "sculpt.h"
#include <cstdio>
#include <cstring>

Sculpt roo(), beetle(), toad(), crawler(), golem(), rover(), turret();
Sculpt oak(), fir(), bush(), windmill(), islet(), crag(), mushrooms(), asteroid();
Sculpt fern(), slabs(), deck();
Sculpt menhir(), fallen(), column(), idol(), cart(), spire(), buggy(), rocket(), crane();
Sculpt wall(), window(), doors(), crate(), car(), palm(), tower(), signa(), signb();

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "sculpt <dir> [name...]\n"); return 2; }
    Sculpt (*const all[])() = {roo, beetle, toad, crawler, golem, rover, turret, oak, fir, bush, windmill, islet, crag, mushrooms, asteroid, fern, slabs, deck,
                                    menhir, fallen, column, idol, cart, spire, buggy, rocket, crane,
                                    wall, window, doors, crate, car, palm, tower, signa, signb};
    for (auto make : all) {
        Sculpt s = make();
        bool wanted = argc == 2;
        for (int i = 2; i < argc; i++) wanted |= s.name == argv[i];
        if (wanted && !s.bake(argv[1])) return 1;
    }
    return 0;
}
