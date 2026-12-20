# Controlled comparison study: single source of truth for all study scripts.
source "$(dirname "${BASH_SOURCE[0]}")/configs.sh"
STUDY=$RESEARCH/results/study
# map:scen:N -- identical grid for the standard (B=1) and multi-dependency (B=1000) settings
DENSITIES="random-32-32-20:100 random-32-32-20:150 random-32-32-20:200 random-32-32-20:250 warehouse-10-20-10-2-1:100 warehouse-10-20-10-2-1:150 warehouse-10-20-10-2-1:200 room-64-64-8:100 room-64-64-8:200 room-64-64-8:300"
expand() { local scens=$1 out=""; for d in $DENSITIES; do m=${d%%:*}; n=${d##*:}; for s in $scens; do out="$out $m:$s:$n"; done; done; echo $out; }
S1_CONFIGS=$(expand "1 2 3 4 5"); S1_SEEDS="0 1"
S2_CONFIGS=$(expand "1 2 3");     S2_SEEDS="0"
S3_CONFIGS=$(expand "1");         S3_SEEDS="0"; S3_REPS=3
SETTINGS="1 1000"   # max_bump_agents: standard (README default) and multi-dependency stress setting
# all variants use the controlled tie-break (identical tie-breaking for every algorithm)
VARIANTS="orig=--algo,original,--tiebreak,controlled cache=--algo,selective,--restore,none,--cache,true,--tiebreak,controlled restore=--algo,selective,--restore,cascade,--tiebreak,controlled combo=--algo,selective,--restore,cascade,--cache,true,--tiebreak,controlled"
