#!/bin/bash
# Runs scenarios on the Next: test/run.sh NAME... The README has what each checks.
cd "$(dirname "$0")/.." || exit 1
: "${HOTL_DSK:?set HOTL_DSK to the disk image of the original}"
: "${HOTL_RUNS:?set HOTL_RUNS to a folder for the results}"
: "${PINESY_HARNESS:?set PINESY_HARNESS to the folder of pinesy-harness}"
: "${PINESY_HARNESS_IMAGES:?set PINESY_HARNESS_IMAGES to a folder for the clones of the SD card}"
TYPE=${BUILD_TYPE:-release}
OUT=$PWD/build/$TYPE
export HOTL_DSK HOTL_NEX=$OUT/HeroesOfTheLance.nex HOTL_MAP=$OUT/tmp/HeroesOfTheLance.map
export HOTL_GFX=$PWD/gfx HOTL_TEST=$PWD/test
IMAGES=$PINESY_HARNESS_IMAGES
bad=0 pids=
# A plan is play.lua's: { seconds in the game, keys, pokes }
declare_plan() {
    case $1 in
    walk) PLAN='{ {1,"P"},{4,""},{5,"O"},{7,""},{8,"PQ"},{10,""} }';;
    order) PLAN='{ {1,"S"},{1.3,""},{3,"K"},{3.2,""},{5,"P"},{5.1,""},{6,"A"},{6.1,""},{8,"K"},{8.2,""},{10,"P"},{10.1,""},{12,"K"},{12.2,""} }';;
    hz60) export HOTL_HZ=60; declare_plan walk;;
    fight) PLAN='{ {0.5,"",function(T) T.stand(44) end},{1.2,"P"},{12,""} }';;
    shoot) PLAN='{ {0.5,"",function(T) T.stand(60) T.poke("order",0,5) T.poke("order",4,1) end},{1.2,"K"},{2,"KP"},{12,""} }';;
    door) PLAN='{ {0.5,"",function(T) T.stand(8) end},{1.2,"Q"},{4,""},{5,"P"},{9,""} }';;
    menu) PLAN='{ {1,"S"},{1.3,""},{2,"A"},{2.1,""},{2.6,"A"},{2.7,""},{3.2,"K"},{3.4,""},{5,"K"},{5.2,""},{7,"Q"},{7.1,""},{7.6,"Q"},{7.7,""},{8.2,"Q"},{8.3,""},{9,"K"},{9.2,""},{11,"P"},{13,""} }';;
    # these restore a saved game first: up three times to the line, then fire
    dragon) SAVE='40 8 55' PLAN="{ $RESTORE {9.4,\"\",function(T) T.poke([[heroes]],28,6) T.poke([[heroes]],29,250) end},{11,\"K\"},{12,\"KP\"},{14,\"\"} }";;
    busy) SAVE='40 8 52' PLAN="{ $RESTORE {9.4,\"\",function(T) for i=0,7 do T.poke([[heroes]],43*i+4,4) end end},{10,\"PQ\"},{12.2,\"O\"},{15,\"PQ\"},{17,\"K\"},{17.5,\"KP\"},{21,\"OQ\"},{22,\"PQ\"},{24,\"O\"},{26,\"PQ\"},{28,\"\"} }";;
    lost) SAVE='40 8 56 weak' PLAN="{ $RESTORE {11,\"\"} }";;
    disks) SAVE='19 7 20 disks' PLAN="{ $RESTORE {11,\"S\"},{11.3,\"\"},{12,\"A\"},{12.1,\"\"},{12.6,\"A\"},{12.7,\"\"},{13.2,\"A\"},{13.3,\"\"},{13.8,\"A\"},{13.9,\"\"},{14.5,\"K\"},{14.7,\"\"},{16,\"K\"},{16.2,\"\"} }";;
    esac
}
RESTORE='{1,"S"},{1.3,""},{2,"Q"},{2.1,""},{2.6,"Q"},{2.7,""},{4,"K"},{4.2,""},{6,"K"},{6.2,""},{8,"Q"},{8.1,""},{9,"K"},{9.2,""},'
one() {
    export PINESY_HARNESS_IMAGES=$IMAGES/$1 PINESY_HARNESS_RUNS=$HOTL_RUNS/$1
    local PLAN= SAVE= scn=$1
    declare_plan "$1"
    if [ -n "$PLAN" ]; then
        scn=play
        export HOTL_PLAN=$PLAN
        if [ -n "$SAVE" ]; then
            scn=saved
            export HOTL_SAVE=$PINESY_HARNESS_RUNS/game.sav
            mkdir -p "$PINESY_HARNESS_RUNS"
            python3 test/make_save.py "$HOTL_SAVE" $SAVE || return 1
        fi
        export PINESY_HARNESS_PROBE=$PWD/test/play.lua
    fi
    [ -f "test/$1.lua" ] && export PINESY_HARNESS_PROBE=$PWD/test/$1.lua
    mkdir -p "$PINESY_HARNESS_RUNS"
    "$PINESY_HARNESS/run.py" "$PWD/test/scenarios/$scn.scn" > "$PINESY_HARNESS_RUNS/log" 2>&1
    local r=$?
    [ -n "$PLAN" ] && { python3 -B test/plans.py "$1" "$PINESY_HARNESS_RUNS/play.txt" || r=1; }
    [ -f "test/$1.py" ] && { python3 -B "test/$1.py" "$PINESY_HARNESS_RUNS/$scn/latest" || r=1; }
    # a fault in a probe leaves the run without its checks
    grep -q "LUA ERROR" "$PINESY_HARNESS_RUNS/$scn/latest/mame.log" && r=1
    [ $r = 0 ] && echo "$1: pass" || echo "$1: FAIL, $PINESY_HARNESS_RUNS/log"
    return $r
}
# at the same time: each has its own card
for n; do one "$n" & pids="$pids $!"; done
for p in $pids; do wait "$p" || bad=1; done
exit $bad
