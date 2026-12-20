#!/usr/bin/env bash
# Last large/parent configuration: run B=1000,16,8,4 here (in parallel) while the main loop runs B=1 then B=2.
# Placeholders make the main loop skip these tags; the job body is the unmodified 'one' from stage9_run.sh
# minus its skip-if-exists line. Each real result replaces its placeholder via mv at the end of 'one'.
set -u
cd /home/user/MD-PIBT/research/scripts
source ./stage9_config.sh
SOLVER=large; INV=parent; OUT=$S9/parent/large; COMMON=$LARGE_COMMON
eval "$(sed -n '/^one() {/,/^}/p' stage9_run.sh | grep -v 'parts/$tag.jsonl" ] && return 0')"
for B in 1000 16 8 4; do touch $OUT/parts/large__maze-128-128-10_s2_n208_b${B}_seed0.jsonl; done
for B in 1000 16 8 4; do one maze-128-128-10:2:208 $B & done
wait
