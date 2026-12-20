#!/usr/bin/env bash
# usage: run_variants.sh OUTDIR "CONFIGS" BUMP SEEDS VARIANT...
#   VARIANT = name=extra-args-with-commas, e.g. "sel_none=--algo,selective,--restore,none"
set -u
source "$(dirname "$0")/configs.sh"
OUT=$1; CONFIGS=$2; BUMP=$3; SEEDS=$4; shift 4
KEEP_PATHS=${KEEP_PATHS:-1}
mkdir -p "$OUT/paths" "$OUT/logs" "$OUT/parts"
C=${COMMON/--max_bump_agents 1/--max_bump_agents $BUMP}
JOBS=()
for v in "$@"; do for cfg in $CONFIGS; do for seed in $SEEDS; do JOBS+=("$v|$cfg|$seed"); done; done; done
job() {
  IFS='|' read v cfg seed <<< "$1"; name=${v%%=*}; extra=${v#*=}; extra=${extra//,/ }
  IFS=: read map s n <<< "$cfg"
  tag=${name}__${map}_s${s}_n${n}_b${BUMP}_seed${seed}
  [ -f "$OUT/parts/$tag.jsonl" ] && return 0
  $PY -B $RESEARCH/src/run_experiment.py $extra --tag $tag --metricsJSONL $OUT/parts/$tag.jsonl \
    --mapFile $MAPS/maps/$map.map --scenFile $MAPS/mapf-scen-random/$map-random-$s.scen \
    --agentNum $n --seed $seed $C --outputCSVFile $OUT/upstream_rows.csv \
    --outputPathsFile $OUT/paths/$tag.npy > $OUT/logs/$tag.log 2>&1
  $PY -I $RESEARCH/tools/validate_solution.py $OUT/paths/$tag.npy --mapFile $MAPS/maps/$map.map \
    --scenFile $MAPS/mapf-scen-random/$map-random-$s.scen --json > $OUT/parts/$tag.valid.json
  [ -f "$OUT/paths/$tag.npy" ] && sha256sum "$OUT/paths/$tag.npy" | cut -d' ' -f1 > $OUT/parts/$tag.sha256
  if [ "${KEEP_PATHS:-1}" = "0" ]; then rm -f "$OUT/paths/$tag.npy"; fi
}
export -f job; export PY RESEARCH MAPS C OUT BUMP KEEP_PATHS
printf '%s\n' "${JOBS[@]}" | xargs -P ${WORKERS:-4} -I{} bash -c 'job "{}"'
