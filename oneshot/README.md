# MDPIBT

Experiments for multi-agent path finding with MD-PIBT, EPIBT, and PIBT.

## Layout

- `batch_runner.py`: root batch runner for all experiment modes
- `plot.py`: root plotting script for current run logs
- `visualize_path.py`: path animation helper
- `MD-PIBT/MDPIBT.py`: small-agent MDPIBT
- `EPIBT/epibt.py`: small-agent EPIBT
- `PIBT/PIBT.py`: small-agent PIBT
- `MDPIBT_bigagents/`: large-agent MDPIBT and EPIBT
- `maps/small/maps/`, `maps/small/mapf-scen-random/`: small-agent inputs
- `maps/large/maps/`, `maps/large/scens/`: large-agent inputs

Generated logs, plots, heuristics, path files, and archives such as `ALL_LOGS/` are ignored by git.

## Batch Runs

Run from the repository root:

```bash
python -B batch_runner.py MODE --maxSteps VALUE [options]
```

Modes:

- `MDPIBT_SMALL`
- `MDPIBT_LARGE`
- `EPIBT_SMALL`
- `EPIBT_LARGE`
- `PIBT_SMALL`

Useful options:

- `--maps map1 map2`: run selected maps only
- `--num_scens N`: number of scenarios per map
- `--workers N`: parallel batch workers
- `--timeLimit SECONDS`: per-run time limit
- `--outputCSV NAME`: output CSV name inside the solver's `logs/` folder

Examples:

```bash
python -B batch_runner.py MDPIBT_SMALL --maxSteps 2x --maps room-64-64-8 --num_scens 3
python -B batch_runner.py MDPIBT_LARGE --maxSteps 10x --maps empty-64-64 room-128-128
python -B batch_runner.py EPIBT_SMALL --maxSteps 2x --maps den312d
python -B batch_runner.py PIBT_SMALL --maxSteps 2x --maps random-32-32-20
```

## Direct Runs

Direct scripts run one map/scenario/agent-count combination. Run them from their own folder so `logs/` and `heuristics/` are written in the expected place.

Small MDPIBT:

```bash
cd MD-PIBT
python -B MDPIBT.py \
  --mapFile ../maps/small/maps/room-64-64-8.map \
  --scenFile ../maps/small/mapf-scen-random/room-64-64-8-random-1.scen \
  --agentNum 100 \
  --maxSteps 2x \
  --timeLimit 12000 \
  --outputCSVFile logs/MDPIBT_results.csv \
  --window_size 3 \
  --max_replans 100 \
  --commit_steps 1 \
  --max_bump_agents 1 \
  --find_path_strat EPIBT \
  --allow_replan_l2h true \
  --parent_selection_strat 10
cd ..
```

Large MDPIBT:

```bash
cd MDPIBT_bigagents
python -B multi_size_MDPIBT.py \
  --mapFile ../maps/large/maps/room-128-128.map \
  --scenFile ../maps/large/scens/room-128-128-random_1.scen \
  --agentNum 106 \
  --maxSteps 10x \
  --timeLimit 6000 \
  --outputCSVFile logs/bumpstats.csv \
  --window_size 3 \
  --max_replans 100 \
  --commit_steps 1 \
  --max_bump_agents 1000 \
  --find_path_strat EPIBT \
  --allow_replan_l2h true \
  --parent_selection_strat 10
cd ..
```

Small EPIBT:

```bash
cd EPIBT
python -B epibt.py \
  --mapFile ../maps/small/maps/room-64-64-8.map \
  --scenFile ../maps/small/mapf-scen-random/room-64-64-8-random-1.scen \
  --agentNum 100 \
  --maxSteps 2x \
  --timeLimit 12000 \
  --outputCSVFile logs/EPIBT_results.csv \
  --window_size 3 \
  --revisitLimit 100
cd ..
```

Small PIBT:

```bash
cd PIBT
python -B PIBT.py \
  --mapFile ../maps/small/maps/room-64-64-8.map \
  --scenFile ../maps/small/mapf-scen-random/room-64-64-8-random-1.scen \
  --agentNum 100 \
  --maxSteps 2x \
  --timeLimit 12000 \
  --outputCSVFile logs/PIBT_results.csv
cd ..
```

## Plotting

Root `plot.py` reads the current logs from each solver directory and writes figures under `plots/`.

```bash
python -B plot.py small-baseline
python -B plot.py small-ablation
python -B plot.py large-comparison
python -B plot.py large-ablation
python -B plot.py large-ablation-clear
python -B plot.py large-bumps
python -B plot.py all
```

Large lower bounds can be regenerated with:

```bash
python -B plot.py calculate-lb
```

## Visualizing Paths

Pass a saved `.npy` path file to the root visualizer.

```bash
python -B visualize_path.py MD-PIBT/paths.npy \
  --mapFile maps/small/maps/room-64-64-8.map \
  --scenFile maps/small/mapf-scen-random/room-64-64-8-random-1.scen \
  --outputGif MD-PIBT/animation.gif
```

For large agents, add `--agentMode large`.
