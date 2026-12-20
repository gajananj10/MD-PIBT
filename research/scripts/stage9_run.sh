#!/usr/bin/env bash
# usage: stage9_run.sh SOLVER INVESTIGATION   (SOLVER small|large; INVESTIGATION none|waste|parent)
# One run per (config, bump). Each run: solve with exactly one investigation attached, validate the
# solution independently, store sha256 of the solution, delete the solution array, keep raw events.
set -u
source "$(dirname "$0")/stage9_config.sh"
SOLVER=$1; INV=$2
OUT=$S9/${INV/none/plain}/$SOLVER
mkdir -p $OUT/parts $OUT/events $OUT/logs $OUT/tmp
if [ $SOLVER = small ]; then CONFIGS=$SMALL_CONFIGS; COMMON=$SMALL_COMMON; else CONFIGS=$LARGE_CONFIGS; COMMON=$LARGE_COMMON; fi
# one job per configuration; its bump values run serially in one private workdir, so the upstream
# heuristic cache (heuristics/*.npz, written by main()) is never written by two processes at once.
JOBS=(); for cfg in $CONFIGS; do JOBS+=("$cfg"); done
job() { for B in $BUMPS; do one "$1" $B; done; }
one() {
  IFS=: read map s n <<< "$1"; B=$2
  tag=${SOLVER}__${map}_s${s}_n${n}_b${B}_seed0
  [ -f "$OUT/parts/$tag.jsonl" ] && return 0
  if [ $SOLVER = small ]; then mp=$MAPS/maps/$map.map; sc=$MAPS/mapf-scen-random/$map-random-$s.scen; V=validate_solution.py
  else mp=$LMAPS/maps/$map.map; sc=$LMAPS/scens/$map-random_$s.scen; V=validate_large.py; fi
  ev=""; [ $INV != none ] && ev="--eventsOut $OUT/events/$tag.jsonl.gz"
  $PY -B $RESEARCH/src/run_diagnostics.py --solver $SOLVER --investigation $INV --tag $tag \
    --metricsJSONL $OUT/tmp/$tag.jsonl $ev --mapFile $mp --scenFile $sc --agentNum $n --seed 0 \
    --max_bump_agents $B $COMMON --outputCSVFile $OUT/upstream_rows.csv --outputPathsFile $OUT/tmp/$tag.npy \
    --workdir $RESEARCH/work/s9/$INV/${SOLVER}_${map}_s${s}_n${n} > $OUT/logs/$tag.log 2>&1
  $PY -I $RESEARCH/tools/$V $OUT/tmp/$tag.npy --mapFile $mp --scenFile $sc --json > $OUT/parts/$tag.valid.json 2>&1
  sha256sum "$OUT/tmp/$tag.npy" | cut -d' ' -f1 > $OUT/parts/$tag.sha256
  rm -f $OUT/tmp/$tag.npy
  mv $OUT/tmp/$tag.jsonl $OUT/parts/$tag.jsonl
}
export -f job one; export BUMPS; export PY RESEARCH MAPS LMAPS OUT SOLVER INV COMMON
printf '%s\n' "${JOBS[@]}" | xargs -P ${WORKERS:-4} -I{} bash -c 'job "{}"'
