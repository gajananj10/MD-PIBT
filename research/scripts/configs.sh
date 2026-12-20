# Shared experiment definitions. Upstream README "Small MDPIBT" settings.
PY=${PY:-/home/user/venv-mdpibt/bin/python}
RESEARCH=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
MAPS=$RESEARCH/../oneshot/maps/small
COMMON="--maxSteps 2x --timeLimit 600 --window_size 3 --max_replans 100 --commit_steps 1 --max_bump_agents 1 --find_path_strat EPIBT --allow_replan_l2h true --parent_selection_strat 10"
# the 17 baseline configurations (map scen N seed); the last is the repeat
BASELINE17="random-32-32-20:1:50 random-32-32-20:2:50 random-32-32-20:3:50 random-32-32-20:1:100 random-32-32-20:2:100 random-32-32-20:3:100 random-32-32-20:1:150 random-32-32-20:2:150 random-32-32-20:3:150 random-32-32-20:1:200 random-32-32-20:2:200 random-32-32-20:3:200 warehouse-10-20-10-2-1:1:100 warehouse-10-20-10-2-1:2:100 warehouse-10-20-10-2-1:1:200 warehouse-10-20-10-2-1:2:200"
# Multi-dependency probe set (B=1000), where invalidation of planned plans actually occurs
B1000SET="random-32-32-20:1:150 random-32-32-20:1:200 random-32-32-20:2:200 random-32-32-20:3:200 warehouse-10-20-10-2-1:1:100 warehouse-10-20-10-2-1:1:200 random-32-32-20:2:150 random-32-32-20:3:150"
