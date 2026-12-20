#!/usr/bin/env bash
# S3: runtime. SERIAL (one process at a time, nothing else scheduled by this study), uninstrumented,
# S3_REPS repetitions, variant order rotated per repetition. Solutions are hashed and compared with S1.
set -u; source "$(dirname "$0")/study_config.sh"
O=$STUDY/s3_timing; mkdir -p $O/logs $O/parts
names=(); for v in $VARIANTS; do names+=("$v"); done
for B in $SETTINGS; do C=${COMMON/--max_bump_agents 1/--max_bump_agents $B}
for rep in $(seq 1 $S3_REPS); do for cfg in $S3_CONFIGS; do for seed in $S3_SEEDS; do
  IFS=: read map s n <<< "$cfg"
  k=$(( (rep - 1) % ${#names[@]} )); order=("${names[@]:$k}" "${names[@]:0:$k}")
  for v in "${order[@]}"; do
    name=${v%%=*}; extra=${v#*=}; extra=${extra//,/ }
    tag=${name}__${map}_s${s}_n${n}_b${B}_seed${seed}__rep$rep
    [ -f $O/parts/$tag.jsonl ] && continue
    $PY -B $RESEARCH/src/run_experiment.py $extra --no-instrument --tag $tag --metricsJSONL $O/parts/$tag.jsonl \
      --mapFile $MAPS/maps/$map.map --scenFile $MAPS/mapf-scen-random/$map-random-$s.scen --agentNum $n \
      --seed $seed $C --outputCSVFile $O/upstream_rows.csv --outputPathsFile $RESEARCH/work/s3.npy > $O/logs/$tag.log 2>&1
    sha256sum $RESEARCH/work/s3.npy | cut -d' ' -f1 > $O/parts/$tag.sha256; rm -f $RESEARCH/work/s3.npy
  done; done; done; done; done
