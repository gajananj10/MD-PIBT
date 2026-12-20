#!/usr/bin/env bash
# Stage 4a: instrumented original must reproduce the unmodified baseline's full path arrays.
set -u
source "$(dirname "$0")/configs.sh"
OUT=$RESEARCH/results/verify_instrumented
rm -rf "$OUT"; mkdir -p "$OUT/paths" "$OUT/logs"
job() {
  IFS=: read map s n <<< "$1"
  tag=${map}_s${s}_n${n}_seed0
  $PY -B $RESEARCH/src/run_experiment.py --algo original --tiebreak global --tag $tag \
    --metricsJSONL $OUT/metrics_$tag.jsonl --mapFile $MAPS/maps/$map.map \
    --scenFile $MAPS/mapf-scen-random/$map-random-$s.scen --agentNum $n --seed 0 $COMMON \
    --outputCSVFile $OUT/upstream_rows.csv --outputPathsFile $OUT/paths/$tag.npy > $OUT/logs/$tag.log 2>&1
}
export -f job; export PY RESEARCH MAPS COMMON OUT
echo $BASELINE17 | tr ' ' '\n' | xargs -P 4 -I{} bash -c 'job {}'
cat $OUT/metrics_*.jsonl > $OUT/metrics.jsonl && rm $OUT/metrics_*.jsonl
$PY - "$OUT" "$RESEARCH/results/baseline/paths" <<'PYEOF'
import sys, os, numpy as np, json
out, base = sys.argv[1], sys.argv[2]
rows = []
for f in sorted(os.listdir(base)):
    a = np.load(os.path.join(base, f)); b = np.load(os.path.join(out, "paths", f))
    rows.append({"config": f[:-4], "shape_base": list(a.shape), "shape_instr": list(b.shape),
                 "identical": bool(a.shape == b.shape and np.array_equal(a, b)), "dtype_equal": a.dtype == b.dtype})
json.dump(rows, open(os.path.join(out, "path_equality.json"), "w"), indent=1)
n = sum(r["identical"] for r in rows)
print(f"full path arrays identical: {n}/{len(rows)}")
for r in rows:
    if not r["identical"]: print("MISMATCH", r)
PYEOF
