#!/bin/bash
# Compares the rules and the sound with the original: test/rules/run.sh [GAMES].
cd "$(dirname "$0")/../.." || exit 1
: "${PLUS3_ROMS:?set PLUS3_ROMS to a folder with plus3-0.rom to plus3-3.rom}"
: "${Z80_CORE:?set Z80_CORE to a clone of https://github.com/superzazu/z80}"
games=${1:-120}
mkdir -p build/rules
cc -O2 -w -shared -fPIC -I"$Z80_CORE" -o build/rules/p3.so test/rules/p3.c &&
cc -std=c99 -O1 -Wall -Wextra -Wno-void-pointer-to-int-cast -shared -fPIC -o build/rules/rules.so src/rules/*.c test/rules/host.c &&
cc -O2 -w -shared -fPIC -I"$Z80_CORE" -o build/rules/next.so test/rules/next.c &&
cc -std=c99 -Wall -Wextra -shared -fPIC -o build/rules/sound.so src/music/player.c test/rules/sound_host.c || exit 1
[ -f build/rules/play.st ] || python3 -B test/rules/start.py || exit 1
bad=0
python3 -B test/rules/many.py 0 "$games" 200 walk || bad=1
python3 -B test/rules/many.py 0 $((games / 2)) 30 menu || bad=1
python3 -B test/rules/sound.py || bad=1
# the same with the rules as zsdcc compiled them
for type in debug release; do
    export HOTL_NEX=build/$type/HeroesOfTheLance.nex HOTL_MAP=build/$type/tmp/HeroesOfTheLance.map
    [ -f $HOTL_NEX ] || continue
    echo "$type build:"
    python3 -B test/rules/many.py 0 "$games" 200 walk || bad=1
    python3 -B test/rules/many.py 0 $((games / 2)) 30 menu || bad=1
    echo "places to look at:"
    python3 -B test/rules/stale_hl.py $HOTL_NEX $HOTL_MAP
done
exit $bad
