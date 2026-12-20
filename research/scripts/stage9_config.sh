# Stage 9 diagnostics: single source of truth for both investigations.
source "$(dirname "${BASH_SOURCE[0]}")/study_config.sh"   # PY, RESEARCH, MAPS, DENSITIES (Stage 7 grid)
S9=$RESEARCH/results/stage9
LMAPS=$RESEARCH/../oneshot/maps/large
BUMPS="1 2 4 8 16 1000"            # realistic values + the Stage 7 stress value for reference
# small agents: Stage 7 S1 grid (10 map/density points x scenarios 1-5), seed 0
SMALL_CONFIGS=$(expand "1 2 3 4 5")
SMALL_COMMON="--maxSteps 2x --timeLimit 600 --window_size 3 --max_replans 100 --commit_steps 1 --find_path_strat EPIBT --allow_replan_l2h true --parent_selection_strat 10"
# large agents: upstream MDPIBT_LARGE maps; scale 1 and 2 of batch_runner's agent sweep; scenarios 1-3, seed 0
LARGE_CONFIGS=""
for m in empty-64-64:104 maze-128-128-10:104 random-128-128:106 room-128-128:106; do
  map=${m%%:*}; base=${m##*:}
  for n in $base $((2*base)); do for s in 1 2 3; do LARGE_CONFIGS="$LARGE_CONFIGS $map:$s:$n"; done; done
done
# timeLimit is set far above observed runtimes so that no run is cut by wall time (which would make
# runs depend on machine load); the 10x step cap (upstream README setting) ends every large run.
LARGE_COMMON="--maxSteps 10x --timeLimit 6000 --window_size 3 --max_replans 100 --commit_steps 1 --find_path_strat EPIBT --allow_replan_l2h true --parent_selection_strat 10"
