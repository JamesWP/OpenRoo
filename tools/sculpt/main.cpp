/* sculpt <dir> [name...] -- bakes the sculpts (all, or those named). */
#include "sculpt.h"
#include <cstdio>
#include <cstring>

Sculpt roo(), beetle(), toad(), crawler(), golem(), rover(), turret();
Sculpt oak(), fir(), bush(), windmill(), islet(), crag(), mushrooms(), asteroid();
Sculpt fern(), slabs(), deck();

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "sculpt <dir> [name...]\n"); return 2; }
    Sculpt (*const all[])() = {roo, beetle, toad, crawler, golem, rover, turret, oak, fir, bush, windmill, islet, crag, mushrooms, asteroid, fern, slabs, deck};
    for (auto make : all) {
        Sculpt s = make();
        bool wanted = argc == 2;
        for (int i = 2; i < argc; i++) wanted |= s.name == argv[i];
        if (wanted && !s.bake(argv[1])) return 1;
    }
    return 0;
}
