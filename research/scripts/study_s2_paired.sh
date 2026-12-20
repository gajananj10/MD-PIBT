#!/usr/bin/env bash
# S2: paired-window lock-step analysis (all 4 planners on identical window inputs).
# Drivers: orig (trajectory of the original) and restore (trajectory of the selective method).
set -u; source "$(dirname "$0")/study_config.sh"
job() {
  IFS='|' read B drv cfg seed <<< "$1"; IFS=: read map s n <<< "$cfg"
  O=$STUDY/s2_b$B; tag=drv-${drv}__${map}_s${s}_n${n}_b${B}_seed${seed}
  [ -f $O/summ/$tag.jsonl ] && return 0
  mkdir -p $O/windows $O/summ $O/logs $O/paths
  $PY -B $RESEARCH/src/paired_windows.py --driver $drv --tag $tag --mapFile $MAPS/maps/$map.map \
    --scenFile $MAPS/mapf-scen-random/$map-random-$s.scen --agentNum $n --seed $seed --max_bump_agents $B \
    --outWindowsCSV $O/windows/$tag.csv.gz --outSummaryJSONL $O/summ/$tag.jsonl \
    --outputPathsFile $O/paths/$tag.npy > $O/logs/$tag.log 2>&1
  $PY -I $RESEARCH/tools/validate_solution.py $O/paths/$tag.npy --mapFile $MAPS/maps/$map.map \
    --scenFile $MAPS/mapf-scen-random/$map-random-$s.scen --json > $O/summ/$tag.valid.json
  sha256sum $O/paths/$tag.npy | cut -d' ' -f1 > $O/summ/$tag.sha256; rm -f $O/paths/$tag.npy
}
export -f job; export PY RESEARCH MAPS STUDY
JOBS=()
for B in $SETTINGS; do for drv in orig restore; do for c in $S2_CONFIGS; do for sd in $S2_SEEDS; do
  [ "$B" = 1 ] && [ "$drv" = restore ] && continue   # B=1: one driver suffices (see report)
  JOBS+=("$B|$drv|$c|$sd"); done; done; done; done
printf '%s\n' "${JOBS[@]}" | xargs -P ${WORKERS:-4} -I{} bash -c 'job "{}"'
