#!/usr/bin/env bash
# Baseline runs of the UNMODIFIED oneshot/MD-PIBT/MDPIBT.py.
# Parameters follow oneshot/README.md "Small MDPIBT" direct-run example,
# except timeLimit (600 s) and explicit seed. Each run's paths are then
# checked by the independent validator.
set -u
PY=${PY:-/home/user/venv-mdpibt/bin/python}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
OUT=$REPO/research/results/baseline
mkdir -p "$OUT/paths" "$OUT/logs"
CSV=$OUT/baseline_original.csv
VAL=$OUT/baseline_validation.jsonl
cd "$REPO/oneshot/MD-PIBT"
run() { # map scen_idx N seed
  local map=$1 s=$2 n=$3 seed=$4
  local tag=${map}_s${s}_n${n}_seed${seed}
  local mf=../maps/small/maps/$map.map sf=../maps/small/mapf-scen-random/$map-random-$s.scen
  "$PY" -B MDPIBT.py --mapFile $mf --scenFile $sf --agentNum $n --maxSteps 2x \
    --seed $seed --timeLimit 600 --outputCSVFile "$CSV" --outputPathsFile "$OUT/paths/$tag.npy" \
    --window_size 3 --max_replans 100 --commit_steps 1 --max_bump_agents 1 \
    --find_path_strat EPIBT --allow_replan_l2h true --parent_selection_strat 10 \
    > "$OUT/logs/$tag.log" 2>&1
  echo "exit=$?" >> "$OUT/logs/$tag.log"
  printf '{"tag":"%s","result":%s}\n' "$tag" \
    "$("$PY" -I "$REPO/research/tools/validate_solution.py" "$OUT/paths/$tag.npy" --mapFile $mf --scenFile $sf --json)" >> "$VAL"
  grep -E "^Success" "$OUT/logs/$tag.log" | sed "s/^/$tag: /"
}
for n in 50 100 150 200; do for s in 1 2 3; do run random-32-32-20 $s $n 0; done; done
for n in 100 200; do for s in 1 2; do run warehouse-10-20-10-2-1 $s $n 0; done; done
# determinism check: repeat one config
run random-32-32-20 1 150 0
