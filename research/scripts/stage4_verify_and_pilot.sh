#!/usr/bin/env bash
# Stage 4 final: (1) copy-equivalence on final code, (2) controlled single-seed pilot (NOT the comparison study).
set -u
source "$(dirname "$0")/configs.sh"
cd $RESEARCH
O=results/verify_selective_copy; rm -rf $O
V="orig=--algo,original sel_none=--algo,selective,--restore,none origC=--algo,original,--tiebreak,controlled cacheC=--algo,selective,--restore,none,--cache,true,--tiebreak,controlled"
bash scripts/run_variants.sh $O "$BASELINE17" 1 0 $V
bash scripts/run_variants.sh $O/b1000 "$B1000SET" 1000 0 $V
for d in $O $O/b1000; do
  $PY tools/compare_paths.py $d orig sel_none $d/eq_orig_vs_sel_none.json
  $PY tools/compare_paths.py $d origC cacheC $d/eq_origC_vs_cacheC.json
done
P=results/pilot_controlled_b1000_seed0; rm -rf $P
bash scripts/run_variants.sh $P "$B1000SET" 1000 0 \
  origC=--algo,original,--tiebreak,controlled \
  cacheC=--algo,selective,--restore,none,--cache,true,--tiebreak,controlled \
  cascadeC=--algo,selective,--restore,cascade,--tiebreak,controlled \
  cascadeCacheC=--algo,selective,--restore,cascade,--cache,true,--tiebreak,controlled \
  independentC=--algo,selective,--restore,independent,--tiebreak,controlled
echo "valid solutions: $(cat $O/parts/*.valid.json $O/b1000/parts/*.valid.json $P/parts/*.valid.json | grep -c '"valid": true') / $(ls $O/parts/*.valid.json $O/b1000/parts/*.valid.json $P/parts/*.valid.json | wc -l)"
echo "runs with errors: $(grep -L '"error": null' $O/parts/*.jsonl $O/b1000/parts/*.jsonl $P/parts/*.jsonl | wc -l)"
