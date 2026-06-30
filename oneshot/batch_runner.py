"""Batch orchestration for MDPIBT, EPIBT, and PIBT experiments.

The runner builds concrete child-process commands from shared experiment
settings, skips rows already present in logs, and dispatches independent
map/configuration batches in parallel.
"""

import argparse
import ast
import concurrent.futures
from collections import defaultdict
import itertools
import os
import random
import re
import subprocess
import sys

import pandas as pd

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# Small-agent runs sweep ten density levels up to this per-map cap.
SMALL_MAPS_TO_MAX_AGENTS = {
    "Paris_1_256": 1000,
    "random-32-32-20": 409,
    "random-32-32-10": 461,
    "den520d": 1000,
    "den312d": 1000,
    "empty-32-32": 511,
    "empty-48-48": 1000,
    "ht_chantry": 1000,
    "random-64-64-10": 1000,
    "random-64-64-20": 1000,
    "room-64-64-8": 1000,
    "warehouse-10-20-10-2-1": 500,
    "warehouse-20-40-10-2-2": 1000,
    "maze-128-128-2": 1000,
}

# Default map subsets for each mode. Use --maps to narrow a run without editing code.
MDPIBT_SMALL_MAPS = [
    "warehouse-10-20-10-2-1",
    "random-32-32-20",
    "den312d",
    "room-64-64-8",
]

# MAP CONFIG for multi-size agent experiments
# base_small/base_large describe one scenario "scale" in the large-agent files.
# Increments: empty/maze = 104 agents per scale | random/room = 106 agents per scale.
LARGE_MAP_CONFIGS = {
    "empty-64-64":     {"base_small": 100, "base_large": 4},
    "maze-128-128-10": {"base_small": 100, "base_large": 4},
    "random-128-128" : {"base_small": 100, "base_large": 6},
    "room-128-128"   : {"base_small": 100, "base_large": 6}
}

MDPIBT_LARGE_MAPS = [
    "empty-64-64",
    "maze-128-128-10",
    "random-128-128",
    "room-128-128",
]

EPIBT_SMALL_MAPS = [
    "warehouse-10-20-10-2-1",
    "den312d",
    "room-64-64-8",
]

EPIBT_LARGE_MAPS = MDPIBT_LARGE_MAPS.copy()
PIBT_SMALL_MAPS = MDPIBT_SMALL_MAPS.copy()

# MDPIBT grid values are combined as a Cartesian product in build_mdpibt_config_grid().
# Parent strategy strings encode which parent to retry in the two fallback branches.
MDPIBT_WINDOW_SIZES = [1, 2, 3, 4]
MDPIBT_MAX_REPLANS = [10, 100, 1000]
MDPIBT_MAX_BUMP_AGENTS = [1, 1000]
MDPIBT_COMMIT_STEP_STRATEGIES = ["1", "window_size"]
MDPIBT_FIND_PATH_STRATS = ["PIBT", "EPIBT"]
MDPIBT_PARENT_SELECTION_STRATS = ["00", "01", "10", "11", "20", "21"]
MDPIBT_ALLOW_REPLAN_L2H = [True, False]

MAP_ROOT = os.path.join(ROOT_DIR, "maps")
SMALL_MAP_DIR = os.path.join(MAP_ROOT, "small", "maps")
LARGE_MAP_DIR = os.path.join(MAP_ROOT, "large", "maps")
SMALL_SCEN_SUBDIR = os.path.join("small", "mapf-scen-random")
LARGE_SCEN_SUBDIR = os.path.join("large", "scens")

# Per-mode child script locations and default sweep settings.
MODE_DEFAULTS = {
    "MDPIBT_SMALL": {
        "cwd": os.path.join(ROOT_DIR, "MD-PIBT"),
        "script": "MDPIBT.py",
        "num_scens": 25,
        "timeLimit": 12000,
        "outputCSV": "MDPIBT_results.csv",
        "workers": 1,
    },
    "MDPIBT_LARGE": {
        "cwd": os.path.join(ROOT_DIR, "MDPIBT_bigagents"),
        "script": "multi_size_MDPIBT.py",
        "num_scens": 10,
        "timeLimit": 6000,
        "outputCSV": "bumpstats.csv",
        "workers": 1,
    },
    "EPIBT_SMALL": {
        "cwd": os.path.join(ROOT_DIR, "EPIBT"),
        "script": "epibt.py",
        "num_scens": 25,
        "timeLimit": 12000,
        "outputCSV": "EPIBT_results.csv",
        "workers": 1,
    },
    "EPIBT_LARGE": {
        "cwd": os.path.join(ROOT_DIR, "MDPIBT_bigagents"),
        "script": "epibt_multi_size.py",
        "num_scens": 10,
        "timeLimit": 6000,
        "outputCSV": "BIGEPIBT_results.csv",
        "workers": 1,
    },
    "PIBT_SMALL": {
        "cwd": os.path.join(ROOT_DIR, "PIBT"),
        "script": "PIBT.py",
        "num_scens": 25,
        "timeLimit": 12000,
        "outputCSV": "PIBT_results.csv",
        "workers": 1,
    },
}

def helper_create_scens(num_scens, map_name, data_path):
    """Build MovingAI-style random scenario paths for small-agent experiments."""
    scen_map_name = map_name
    if map_name == "random_32_32_20":
        scen_map_name = "random-32-32-20"
    elif map_name == "random_32_32_10":
        scen_map_name = "random-32-32-10"

    scen_folder = os.path.join(data_path, SMALL_SCEN_SUBDIR)
    scens = []
    for i in range(1, num_scens + 1):
        scen_path = os.path.join(scen_folder, f"{scen_map_name}-random-{i}.scen")
        scens.append(scen_path)
    return scens

def get_large_agent_numbers(map_name):
    """Return the large-agent density sweep implied by LARGE_MAP_CONFIGS."""
    cfg = LARGE_MAP_CONFIGS[map_name]
    base_total = cfg["base_small"] + cfg["base_large"]
    # Scale from 1x to 6x
    return [base_total * scale for scale in range(1, 7)]

def get_small_agent_numbers(map_name):
    """Return ten roughly even agent-count checkpoints for a small-agent map."""
    max_agents = SMALL_MAPS_TO_MAX_AGENTS[map_name]
    increment = max(1, max_agents // 10)
    return list(range(increment, max_agents + 1, increment))

def get_large_scen_paths(data_path, map_name, num_scens):
    """Build custom large-agent scenario paths."""
    scen_folder = os.path.join(data_path, LARGE_SCEN_SUBDIR)
    return [os.path.join(scen_folder, f"{map_name}-random_{i}.scen") for i in range(1, num_scens + 1)]

def get_map_file_path(map_name, large_mode=False):
    """Resolve a configured map name to the root maps/ directory layout."""
    map_dir = LARGE_MAP_DIR if large_mode else SMALL_MAP_DIR
    return os.path.join(map_dir, f"{map_name}.map")

def bool_from_csv(value):
    """Normalize bool-like CSV values written by different solver scripts."""
    return str(value).strip().lower().replace("'", "").replace('"', "") in ("1", "1.0", "true", "t", "yes")

def clean_int(value):
    """Parse integer-like CSV values that may have been serialized as floats."""
    return int(float(str(value).replace("'", "").replace('"', "").strip()))

def parse_map_names(raw_maps):
    """Accept either '--maps a b' or '--maps a,b' syntax."""
    if not raw_maps:
        return None

    maps = []
    for raw_map in raw_maps:
        maps.extend(map_name.strip() for map_name in raw_map.split(",") if map_name.strip())
    return maps

def select_target_maps(args, default_maps, known_maps, mode_name):
    """Resolve requested maps and fail early on names missing from the mode config."""
    target_maps = parse_map_names(getattr(args, "maps", None)) or default_maps
    unknown_maps = [map_name for map_name in target_maps if map_name not in known_maps]
    if unknown_maps:
        raise ValueError(
            f"Unknown map(s) for {mode_name}: {', '.join(unknown_maps)}. "
            f"Add custom maps to the mode's map config before running them."
        )
    return target_maps

def build_mdpibt_config_grid():
    """Return every MDPIBT hyperparameter combination to schedule."""
    return list(itertools.product(
        MDPIBT_WINDOW_SIZES,
        MDPIBT_MAX_REPLANS,
        MDPIBT_MAX_BUMP_AGENTS,
        MDPIBT_COMMIT_STEP_STRATEGIES,
        MDPIBT_FIND_PATH_STRATS,
        MDPIBT_PARENT_SELECTION_STRATS,
        MDPIBT_ALLOW_REPLAN_L2H,
    ))

def rank_mdpibt_configurations(csv_path):
    """Print quick MDPIBT success/cost rankings after a batch finishes."""
    print("\n" + "="*50)
    print("--- Final Rankings ---")
    print("="*50)

    if not os.path.exists(csv_path):
        print("CSV file not found. Cannot rank.")
        return

    try:
        df = pd.read_csv(csv_path, on_bad_lines='skip', engine='python')
    except Exception:
        try:
            df = pd.read_csv(csv_path, on_bad_lines='skip', engine='python', quoting=3)
        except Exception as e:
            print(f"Could not read CSV for ranking: {e}")
            return

    config_cols = [
        'window_size', 'max_replans', 'commit_steps', 'max_bump_agents',
        'find_path_strat', 'parent_selection_strat', 'allow_replan_l2h'
    ]

    missing_cols = [col for col in config_cols if col not in df.columns]
    if missing_cols:
        print(f"Cannot rank. Missing columns in CSV: {missing_cols}")
        return

    df['success'] = pd.to_numeric(df['success'], errors='coerce')
    success_df = df.groupby(config_cols)['success'].mean().reset_index()
    success_df = success_df.sort_values(by='success', ascending=False)

    print("\nTop 5 Configurations by Success Rate:")
    print("-" * 50)
    print(success_df.head(5).to_string(index=False))

    df_success = df[df['success'] == 1].copy()
    if len(df_success) > 0 and 'total_cost' in df_success.columns:
        df_success['total_cost'] = pd.to_numeric(df_success['total_cost'], errors='coerce')
        df_success['agentNum'] = pd.to_numeric(df_success['agentNum'], errors='coerce')
        df_success['cost_per_agent'] = df_success['total_cost'] / df_success['agentNum']
        cost_df = df_success.groupby(config_cols)['cost_per_agent'].mean().reset_index()
        cost_df = cost_df.sort_values(by='cost_per_agent', ascending=True)

        print("\nTop 5 Configurations by Avg Cost per Agent (Successful runs only):")
        print("-" * 50)
        print(cost_df.head(5).to_string(index=False))

def rank_epibt_configurations(csv_path):
    """Print quick EPIBT success/cost rankings after a batch finishes."""
    print("\n" + "="*50)
    print("--- Final Rankings ---")
    print("="*50)

    if not os.path.exists(csv_path):
        print("CSV file not found. Cannot rank.")
        return

    try:
        df = pd.read_csv(csv_path, on_bad_lines='skip', engine='python', quoting=3)
    except Exception as e:
        print(f"Could not read CSV for ranking: {e}")
        return

    config_cols = ['window_size', 'revisitLimit']

    missing_cols = [col for col in config_cols if col not in df.columns]
    if missing_cols:
        print(f"Cannot rank. Missing columns in CSV: {missing_cols}")
        return

    df['success'] = pd.to_numeric(df['success'].replace({'True': 1, 'False': 0, 'true': 1, 'false': 0}), errors='coerce')
    success_df = df.groupby(config_cols)['success'].mean().reset_index()
    success_df = success_df.sort_values(by='success', ascending=False)

    print("\nTop 5 Configurations by Success Rate:")
    print("-" * 50)
    print(success_df.head(5).to_string(index=False))

    df_success = df[df['success'] == 1].copy()
    if len(df_success) > 0 and 'cost' in df_success.columns:
        df_success['cost'] = pd.to_numeric(df_success['cost'], errors='coerce')
        df_success['agentNum'] = pd.to_numeric(df_success['agentNum'], errors='coerce')
        df_success['cost_per_agent'] = df_success['cost'] / df_success['agentNum']
        cost_df = df_success.groupby(config_cols)['cost_per_agent'].mean().reset_index()
        cost_df = cost_df.sort_values(by='cost_per_agent', ascending=True)

        print("\nTop 5 Configurations by Avg Cost per Agent (Successful runs only):")
        print("-" * 50)
        print(cost_df.head(5).to_string(index=False))

def summarize_pibt_baseline(csv_path):
    """Print a compact success-rate table for the PIBT baseline."""
    print("\n" + "="*50)
    print("--- Baseline PIBT Results ---")
    print("="*50)

    if not os.path.exists(csv_path):
        print("CSV file not found. Cannot summarize.")
        return

    try:
        df = pd.read_csv(csv_path, on_bad_lines='skip', engine='python', quoting=3)
    except Exception as e:
        print(f"Could not read CSV for summary: {e}")
        return

    missing_cols = [col for col in ['mapFile', 'agentNum', 'success'] if col not in df.columns]
    if missing_cols:
        print(f"Cannot summarize. Missing columns in CSV: {missing_cols}")
        return

    df['success'] = pd.to_numeric(df['success'], errors='coerce')
    df['agentNum'] = pd.to_numeric(df['agentNum'], errors='coerce')

    # Extract map name from path for cleaner output
    df['map_clean'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))

    success_df = df.groupby(['map_clean', 'agentNum'])['success'].mean().reset_index()

    print("\nSuccess Rate by Map and Agent Count:")
    print("-" * 50)
    print(success_df.to_string(index=False))

def build_command(script, runner_args, map_file, scen, agent_num):
    """Convert shared runner args into the child script's CLI call."""
    # Use the current interpreter so child runs inherit the active environment.
    command = [sys.executable, script]
    for key, value in runner_args.items():
        # dataPath is only used by this runner to build concrete map/scen paths.
        if key == "dataPath":
            continue
        command.append(f"--{key}={value}")
    command.append(f"--mapFile={map_file}")
    command.append(f"--scenFile={scen}")
    command.append(f"--agentNum={agent_num}")
    return command

def execute_mdpibt_config_batch(task_args):
    """Run one map/configuration pair across increasing agent counts."""
    runner_args, script, cwd, map_name, agent_numbers, scens, history, large_mode = task_args

    w = runner_args['window_size']
    r = runner_args['max_replans']
    c = runner_args['commit_steps']
    b = runner_args['max_bump_agents']
    strat = runner_args['find_path_strat']
    p_strat = runner_args['parent_selection_strat']
    l2h = runner_args['allow_replan_l2h']

    full_config_str = f"W={w}, R={r}, C={c}, B={b}, Strat={strat}, P={p_strat}, L2H={l2h}"

    for agent_num in agent_numbers:
        num_success = 0
        num_to_run_total = len(scens)

        for scen in scens:
            # History is keyed by exact agent count and scenario, so interrupted batches resume cheaply.
            if agent_num in history and scen in history[agent_num]:
                if history[agent_num][scen]:
                    num_success += 1
                continue

            # Child scripts receive concrete paths; only this runner knows the shared maps layout.
            map_file_path = get_map_file_path(map_name, large_mode=large_mode)
            command = build_command(script, runner_args, map_file_path, scen, agent_num)

            try:
                # capture_output=True intercepts stdout to check for success silently
                result = subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True)

                if "Success: True" in result.stdout:
                    num_success += 1

            except subprocess.CalledProcessError as e:
                print(f"Task Failed: {' '.join(command)}\nError Output:\n{e.stderr}")

        # Stop climbing density once this configuration clearly fails on the current level.
        if num_success < num_to_run_total / 4.0:
            print(f" [EARLY TERMINATION] Map: {map_name} | Config: [{full_config_str}] | Failed at {agent_num} agents ({num_success}/{num_to_run_total} successes). Skipping higher agent counts.")
            break
        else:
            print(f" [PASSED] Map: {map_name} | Config: [{full_config_str}] | Survived {agent_num} agents ({num_success}/{num_to_run_total}). Scaling up...")

def execute_mdpibt_bumpstats_config_batch(task_args):
    """Run a large-agent MDPIBT batch while preserving aggregate bump statistics."""
    runner_args, script, cwd, map_name, agent_numbers, scens, history = task_args

    w = runner_args['window_size']
    r = runner_args['max_replans']
    c = runner_args['commit_steps']
    b = runner_args['max_bump_agents']
    strat = runner_args['find_path_strat']
    p_strat = runner_args['parent_selection_strat']
    l2h = runner_args['allow_replan_l2h']

    full_config_str = f"W={w}, R={r}, C={c}, B={b}, Strat={strat}, P={p_strat}, L2H={l2h}"

    for agent_num in agent_numbers:
        num_success = 0
        num_to_run_total = len(scens)
        aggregated_bumps = defaultdict(int)

        for scen in scens:
            # Large-agent CSV history stores scenario basenames for bump-stat rows.
            scen_base = os.path.basename(scen)

            # Reuse previous success and bump counts before launching missing scenarios.
            if agent_num in history and scen_base in history[agent_num]:
                if history[agent_num][scen_base]['success']:
                    num_success += 1
                # Aggregate historical bumps loaded from CSV
                for bumps, count in history[agent_num][scen_base].get('bumps', {}).items():
                    aggregated_bumps[bumps] += count
                continue

            # Bump stats are printed by the child script, then folded into one per-batch summary.
            map_file_path = get_map_file_path(map_name, large_mode=True)
            command = build_command(script, runner_args, map_file_path, scen, agent_num)

            try:
                result = subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True)

                if "Success: True" in result.stdout:
                    num_success += 1

                bump_match = re.search(r"Bump Statistics \(Bumps : Count\) -> (\{.*\})", result.stdout)
                if bump_match:
                    try:
                        bump_dict = ast.literal_eval(bump_match.group(1))
                        for k, v in bump_dict.items():
                            aggregated_bumps[k] += v
                    except Exception:
                        pass

            except subprocess.CalledProcessError as e:
                print(f"Task Failed: {' '.join(command)}\nError Output:\n{e.stderr}")

        # Format the aggregated dictionary for clean logging
        bump_str = f" | Aggregated Bumps: {dict(aggregated_bumps)}" if aggregated_bumps else ""

        if num_success < num_to_run_total / 4.0:
            print(f" [EARLY TERMINATION] Map: {map_name} | Config: [{full_config_str}] | Failed at {agent_num} agents ({num_success}/{num_to_run_total} successes){bump_str}. Skipping higher agent counts.")
            break
        else:
            print(f" [PASSED] Map: {map_name} | Config: [{full_config_str}] | Survived {agent_num} agents ({num_success}/{num_to_run_total}){bump_str}. Scaling up...")

def execute_epibt_config_batch(task_args):
    """Run one EPIBT map/configuration pair across increasing agent counts."""
    runner_args, script, cwd, map_name, agent_numbers, scens, history, large_mode = task_args

    w = runner_args['window_size']
    revisit_limit = runner_args['revisitLimit']

    full_config_str = f"W={w}, RevisitLimit={revisit_limit}"

    for agent_num in agent_numbers:
        num_success = 0
        num_to_run_total = len(scens)

        for scen in scens:
            if agent_num in history and scen in history[agent_num]:
                if history[agent_num][scen]:
                    num_success += 1
                continue

            map_file_path = get_map_file_path(map_name, large_mode=large_mode)
            command = build_command(script, runner_args, map_file_path, scen, agent_num)

            try:
                # capture_output=True intercepts stdout to check for success silently
                result = subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True)

                if "Success: True" in result.stdout or "Success=True" in result.stdout:
                    num_success += 1

            except subprocess.CalledProcessError as e:
                print(f"Task Failed: {' '.join(command)}\nError Output:\n{e.stderr}")

        if num_success < num_to_run_total / 4.0:
            print(f" [EARLY TERMINATION] Map: {map_name} | Config: [{full_config_str}] | Failed at {agent_num} agents ({num_success}/{num_to_run_total} successes). Skipping higher agent counts.")
            break
        else:
            print(f" [PASSED] Map: {map_name} | Config: [{full_config_str}] | Survived {agent_num} agents ({num_success}/{num_to_run_total}). Scaling up...")

def execute_pibt_baseline_batch(task_args):
    """Run the PIBT baseline across increasing agent counts for one map."""
    runner_args, script, cwd, map_name, agent_numbers, scens, history = task_args

    for agent_num in agent_numbers:
        num_success = 0
        num_to_run_total = len(scens)

        for scen in scens:
            if agent_num in history and scen in history[agent_num]:
                if history[agent_num][scen]:
                    num_success += 1
                continue

            command = [
                sys.executable, script,
                f"--mapFile={get_map_file_path(map_name, large_mode=False)}",
                f"--scenFile={scen}",
                f"--agentNum={agent_num}",
                f"--maxSteps={runner_args['maxSteps']}",
                f"--timeLimit={runner_args['timeLimit']}",
                f"--outputCSVFile={runner_args['outputCSVFile']}",
            ]

            try:
                result = subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True)

                if "Success: True" in result.stdout:
                    num_success += 1

            except subprocess.CalledProcessError as e:
                print(f"Task Failed: {' '.join(command)}\nError Output:\n{e.stderr}")

        if num_success < num_to_run_total / 4.0:
            print(f" [EARLY TERMINATION] Map: {map_name} | PIBT Baseline | Failed at {agent_num} agents ({num_success}/{num_to_run_total} successes). Skipping higher agent counts.")
            break
        else:
            print(f" [PASSED] Map: {map_name} | PIBT Baseline | Survived {agent_num} agents ({num_success}/{num_to_run_total}). Scaling up...")

def load_mdpibt_history(csv_path, bumpstats=False):
    """Load prior MDPIBT runs into the nested lookup used for resume/skip logic."""
    history_dict = {}
    if not os.path.exists(csv_path) or os.path.getsize(csv_path) <= 0:
        return history_dict

    try:
        read_kwargs = {"dtype": str, "on_bad_lines": "skip", "engine": "python"}
        if not bumpstats:
            read_kwargs["quoting"] = 3
        df = pd.read_csv(csv_path, **read_kwargs)
        df = df.dropna(subset=['mapFile', 'scenFile', 'agentNum', 'window_size', 'success'])

        loaded_rows = 0
        for _, row in df.iterrows():
            try:
                # Normalized scenario and map paths
                map_base = os.path.basename(str(row['mapFile'])).replace('.map', '')
                scen_key = os.path.basename(str(row['scenFile'])).strip() if bumpstats else str(row['scenFile']).strip()
                l2h_bool = bool_from_csv(row['allow_replan_l2h'])
                agent_num = clean_int(row['agentNum'])
                is_success = bool_from_csv(row['success'])

                # The config signature must match the exact parameters scheduled below.
                sig = (
                    clean_int(row['window_size']),
                    clean_int(row['max_replans']),
                    clean_int(row['commit_steps']),
                    clean_int(row['max_bump_agents']),
                    str(row['find_path_strat']).replace("'", "").replace('"', "").strip(),
                    str(row['parent_selection_strat']).replace("'", "").replace('"', "").replace('.0', '').zfill(2),
                    l2h_bool
                )

                if sig not in history_dict: history_dict[sig] = {}
                if map_base not in history_dict[sig]: history_dict[sig][map_base] = {}
                if agent_num not in history_dict[sig][map_base]: history_dict[sig][map_base][agent_num] = {}

                if bumpstats:
                    # Store success status and bump counts so skipped large runs still contribute.
                    history_dict[sig][map_base][agent_num][scen_key] = {
                        'success': is_success,
                        'bumps': {}
                    }
                    if 'bump_stats' in row and pd.notna(row['bump_stats']):
                        try:
                            clean_bump_str = str(row['bump_stats']).replace('""', '"')
                            history_dict[sig][map_base][agent_num][scen_key]['bumps'] = ast.literal_eval(clean_bump_str)
                        except (ValueError, SyntaxError):
                            pass
                else:
                    history_dict[sig][map_base][agent_num][scen_key] = is_success
                loaded_rows += 1

            except (ValueError, TypeError) as e:
                if bumpstats:
                    print(f"Skipping unparseable row in CSV. Error: {e}")
                continue
        if bumpstats:
            print(f"Successfully loaded {loaded_rows} historical runs from CSV.")
        else:
            print(f"Loaded historical runs from CSV.")
    except Exception as e:
        print(f"Warning: Could not parse existing CSV properly. Error: {e}")
    return history_dict

def load_epibt_history(csv_path):
    """Load prior EPIBT runs into the nested lookup used for resume/skip logic."""
    history_dict = {}
    if not os.path.exists(csv_path) or os.path.getsize(csv_path) <= 0:
        return history_dict

    try:
        df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
        df = df.dropna(subset=['mapFile', 'scenFile', 'agentNum', 'window_size', 'success'])

        for _, row in df.iterrows():
            try:
                map_base = os.path.basename(str(row['mapFile'])).replace('.map', '')
                agent_num = int(float(row['agentNum']))
                scen = str(row['scenFile']).strip()
                is_success = bool_from_csv(row['success'])

                sig = (
                    int(float(row['window_size'])),
                    int(float(row.get('revisitLimit', 100)))
                )

                if sig not in history_dict: history_dict[sig] = {}
                if map_base not in history_dict[sig]: history_dict[sig][map_base] = {}
                if agent_num not in history_dict[sig][map_base]: history_dict[sig][map_base][agent_num] = {}

                history_dict[sig][map_base][agent_num][scen] = is_success

            except (ValueError, TypeError):
                continue
        print(f"Loaded historical runs from CSV.")
    except Exception as e:
        print(f"Warning: Could not parse existing CSV properly. Error: {e}")
    return history_dict

def load_pibt_history(csv_path):
    """Load prior PIBT baseline runs into the nested lookup used for resume/skip logic."""
    history_dict = {}
    if not os.path.exists(csv_path) or os.path.getsize(csv_path) <= 0:
        return history_dict

    try:
        df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
        df = df.dropna(subset=['mapFile', 'scenFile', 'agentNum', 'success'])

        for _, row in df.iterrows():
            try:
                map_base = os.path.basename(str(row['mapFile'])).replace('.map', '')
                agent_num = int(float(row['agentNum']))
                scen = str(row['scenFile']).strip()
                is_success = bool_from_csv(row['success'])

                if map_base not in history_dict: history_dict[map_base] = {}
                if agent_num not in history_dict[map_base]: history_dict[map_base][agent_num] = {}

                history_dict[map_base][agent_num][scen] = is_success

            except (ValueError, TypeError):
                continue
        print(f"Loaded historical runs from CSV.")
    except Exception as e:
        print(f"Warning: Could not parse existing CSV properly. Error: {e}")
    return history_dict

def run_tasks(tasks_to_run, workers, executor_fn):
    """Shuffle and dispatch independent map/configuration batches."""
    print(f"Found {len(tasks_to_run)} configuration batches to execute.")

    if tasks_to_run:
        random.shuffle(tasks_to_run) # Shuffles maps/configs so workers don't all hit the hardest ones at once

        print(f"Starting ProcessPoolExecutor with {workers} workers...")
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as executor:
            list(executor.map(executor_fn, tasks_to_run))

    print("\nAll tasks completed.")

def run_mdpibt(args, large_mode=False):
    """Build and execute the MDPIBT grid for either small-agent or large-agent mode."""
    mode_config = MODE_DEFAULTS[args.mode]
    bumpstats = large_mode
    # outputCSVFile is passed relative to the child cwd, but history loading uses the full path.
    total_output_csv_path = os.path.join(args.logPath, args.outputCSV)
    os.makedirs(os.path.join(mode_config["cwd"], args.logPath), exist_ok=True)

    tasks_to_run = []
    executed_configs = set()
    history_dict = {}

    print("Scanning configuration grid and parsing previous results...")
    history_dict = load_mdpibt_history(os.path.join(mode_config["cwd"], total_output_csv_path), bumpstats=bumpstats)

    if large_mode:
        target_maps = select_target_maps(args, MDPIBT_LARGE_MAPS, LARGE_MAP_CONFIGS, args.mode)
        agent_numbers_for_map = get_large_agent_numbers
        scens_for_map = get_large_scen_paths
    else:
        target_maps = select_target_maps(args, MDPIBT_SMALL_MAPS, SMALL_MAPS_TO_MAX_AGENTS, args.mode)
        agent_numbers_for_map = get_small_agent_numbers
        scens_for_map = lambda data_path, map_name, num_scens: helper_create_scens(num_scens, map_name, data_path)

    # One tuple represents a full algorithm setting; maps/scenarios are layered on below.
    config_tuples = build_mdpibt_config_grid()

    for map_name in target_maps:
        scens = scens_for_map(args.dataPath, map_name, args.num_scens)
        agent_numbers = agent_numbers_for_map(map_name)

        for w, r, b, c_strat, strat, p_strat, l2h in config_tuples:
            c = 1 if c_strat == '1' else w

            # config_signature is used to lookup historical data in the CSV
            config_signature = (w, r, c, b, strat, p_strat, l2h)

            # task_signature is used to prevent duplicate executions across map/config combos
            task_signature = (map_name, w, r, c, b, strat, p_strat, l2h)

            if task_signature in executed_configs:
                continue

            executed_configs.add(task_signature)

            runner_args = {
                # These keys are translated directly into --key=value flags by build_command().
                "maxSteps": args.maxSteps,
                "timeLimit": args.timeLimit,
                "outputCSVFile": total_output_csv_path,
                "dataPath": args.dataPath,
                "window_size": w,
                "max_replans": r,
                "commit_steps": c,
                "max_bump_agents": b,
                "find_path_strat": strat,
                "parent_selection_strat": p_strat,
                "allow_replan_l2h": l2h
            }

            specific_history = history_dict.get(config_signature, {}).get(map_name, {})
            if bumpstats:
                tasks_to_run.append((runner_args, mode_config["script"], mode_config["cwd"], map_name, agent_numbers, scens, specific_history))
            else:
                tasks_to_run.append((runner_args, mode_config["script"], mode_config["cwd"], map_name, agent_numbers, scens, specific_history, large_mode))

    if bumpstats:
        run_tasks(tasks_to_run, args.workers, execute_mdpibt_bumpstats_config_batch)
    else:
        run_tasks(tasks_to_run, args.workers, execute_mdpibt_config_batch)
    rank_mdpibt_configurations(os.path.join(mode_config["cwd"], total_output_csv_path))

def run_epibt(args, large_mode=False):
    """Build and execute the EPIBT grid for either small-agent or large-agent mode."""
    mode_config = MODE_DEFAULTS[args.mode]
    # outputCSVFile is relative to the solver cwd; os.path.join below is only for local history reads.
    total_output_csv_path = os.path.join(args.logPath, args.outputCSV)
    os.makedirs(os.path.join(mode_config["cwd"], args.logPath), exist_ok=True)

    tasks_to_run = []
    executed_configs = set()

    print("Scanning configuration grid and parsing previous results...")
    history_dict = load_epibt_history(os.path.join(mode_config["cwd"], total_output_csv_path))

    if large_mode:
        target_maps = select_target_maps(args, EPIBT_LARGE_MAPS, LARGE_MAP_CONFIGS, args.mode)
        window_sizes = [3]
        revisit_limits = [100]
        agent_numbers_for_map = get_large_agent_numbers
        scens_for_map = get_large_scen_paths
    else:
        target_maps = select_target_maps(args, EPIBT_SMALL_MAPS, SMALL_MAPS_TO_MAX_AGENTS, args.mode)
        window_sizes = [3, 4]
        revisit_limits = [100]
        agent_numbers_for_map = get_small_agent_numbers
        scens_for_map = lambda data_path, map_name, num_scens: helper_create_scens(num_scens, map_name, data_path)

    for map_name in target_maps:
        scens = scens_for_map(args.dataPath, map_name, args.num_scens)
        agent_numbers = agent_numbers_for_map(map_name)

        for w, revisit_limit in itertools.product(window_sizes, revisit_limits):

            config_signature = (w, revisit_limit)
            task_signature = (map_name, w, revisit_limit) # Includes mapName to prevent cross-map skipping

            if task_signature in executed_configs:
                continue

            executed_configs.add(task_signature)

            runner_args = {
                "maxSteps": args.maxSteps,
                "timeLimit": args.timeLimit,
                "outputCSVFile": total_output_csv_path,
                "dataPath": args.dataPath,
                "window_size": w,
                "revisitLimit": revisit_limit
            }

            specific_history = history_dict.get(config_signature, {}).get(map_name, {})
            tasks_to_run.append((runner_args, mode_config["script"], mode_config["cwd"], map_name, agent_numbers, scens, specific_history, large_mode))

    run_tasks(tasks_to_run, args.workers, execute_epibt_config_batch)
    rank_epibt_configurations(os.path.join(mode_config["cwd"], total_output_csv_path))

def run_pibt(args):
    """Run the PIBT baseline over the selected small-agent maps."""
    mode_config = MODE_DEFAULTS[args.mode]
    # PIBT has no hyperparameter grid, so each task is one map across the agent sweep.
    total_output_csv_path = os.path.join(args.logPath, args.outputCSV)
    os.makedirs(os.path.join(mode_config["cwd"], args.logPath), exist_ok=True)

    target_maps = select_target_maps(args, PIBT_SMALL_MAPS, SMALL_MAPS_TO_MAX_AGENTS, args.mode)

    tasks_to_run = []

    print("Parsing previous results...")
    history_dict = load_pibt_history(os.path.join(mode_config["cwd"], total_output_csv_path))

    for map_name in target_maps:
        scens = helper_create_scens(args.num_scens, map_name, args.dataPath)
        agent_numbers = get_small_agent_numbers(map_name)

        pibt_args = {
            "maxSteps": args.maxSteps,
            "timeLimit": args.timeLimit,
            "outputCSVFile": total_output_csv_path,
            "dataPath": args.dataPath,
        }

        specific_history = history_dict.get(map_name, {})
        tasks_to_run.append((pibt_args, mode_config["script"], mode_config["cwd"], map_name, agent_numbers, scens, specific_history))

    print(f"Found {len(tasks_to_run)} map batches to execute.")

    if tasks_to_run:
        # Shuffle for even worker load if running multiple maps
        random.shuffle(tasks_to_run)

        print(f"Starting ProcessPoolExecutor with {args.workers} workers...")
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as executor:
            list(executor.map(execute_pibt_baseline_batch, tasks_to_run))

    print("\nAll tasks completed.")
    summarize_pibt_baseline(os.path.join(mode_config["cwd"], total_output_csv_path))

def apply_mode_defaults(args):
    """Fill omitted CLI values with the defaults for the selected runner mode."""
    defaults = MODE_DEFAULTS[args.mode]
    if args.num_scens is None:
        args.num_scens = defaults["num_scens"]
    if args.timeLimit is None:
        args.timeLimit = defaults["timeLimit"]
    if args.outputCSV is None:
        args.outputCSV = defaults["outputCSV"]
    if args.workers is None:
        args.workers = defaults["workers"]
    return args

def main():
    """Parse CLI arguments and dispatch the selected experiment family."""
    parser = argparse.ArgumentParser(description="Global batch runner for MDPIBT, EPIBT, and PIBT experiments.")
    parser.add_argument(
        "mode",
        choices=MODE_DEFAULTS.keys(),
        help="Runner mode: MDPIBT_SMALL, MDPIBT_LARGE, EPIBT_SMALL, EPIBT_LARGE, or PIBT_SMALL.",
    )
    parser.add_argument("--maps", nargs="+", help="Optional map names to run. Accepts space-separated or comma-separated names.")
    parser.add_argument("--dataPath", help="path to root benchmark dataset folder", type=str, default=MAP_ROOT)
    parser.add_argument("--num_scens", help="number of scenarios to run", type=int, default=None)
    parser.add_argument('--maxSteps', type=str, help="int or [int]x", required=True)
    parser.add_argument('--timeLimit', type=int, help="Time limit (s)", default=None)
    parser.add_argument("--logPath", help="path to log folder", type=str, default="logs/")
    parser.add_argument("--outputCSV", help="outputCSV name (e.g. results.csv)", type=str, default=None)
    parser.add_argument("--workers", help="Max parallel experiments to run at once", type=int, default=None)
    args = apply_mode_defaults(parser.parse_args())

    if args.num_scens > 25:
        raise ValueError("num_scens should be less than or equal to 25")

    if args.mode == "MDPIBT_SMALL":
        run_mdpibt(args, large_mode=False)
    elif args.mode == "MDPIBT_LARGE":
        run_mdpibt(args, large_mode=True)
    elif args.mode == "EPIBT_SMALL":
        run_epibt(args, large_mode=False)
    elif args.mode == "EPIBT_LARGE":
        run_epibt(args, large_mode=True)
    elif args.mode == "PIBT_SMALL":
        run_pibt(args)

if __name__ == "__main__":
    main()
