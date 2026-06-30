"""Generate paper/result plots from solver CSV logs.

The root plotter reads the current experiment logs from each solver directory
and writes generated figures under plots/. Use ALL_LOGS/plot.py for archived
results that are not part of the live run pipeline.
"""

import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, FixedLocator, LogLocator, LogFormatterMathtext
# Headless output plus Type 42 fonts keeps generated PDFs IEEE-friendly.
matplotlib.use('Agg')
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt
import os
import argparse
import ast
import json
import sys
from collections import Counter, deque

# Shared typography controls for every plot family.
PLOT_TEXT_WEIGHT = 549
SMALL_BASELINE_AXIS_LABEL_FONTSIZE = 50
SMALL_BASELINE_TICK_FONTSIZE = 45
SMALL_BASELINE_LEGEND_FONTSIZE = 30
SMALL_ABLATION_AXIS_LABEL_FONTSIZE = 14
SMALL_ABLATION_TICK_FONTSIZE = 13
SMALL_ABLATION_LEGEND_FONTSIZE = 13
LARGE_COMPARISON_AXIS_LABEL_FONTSIZE = 14
LARGE_COMPARISON_TICK_FONTSIZE = 15
LARGE_COMPARISON_LEGEND_FONTSIZE = 13
LARGE_ABLATION_AXIS_LABEL_FONTSIZE = 50
LARGE_ABLATION_TICK_FONTSIZE = 43
LARGE_ABLATION_LEGEND_FONTSIZE = 27
LARGE_ABLATION_CLEAR_LEGEND_FONTSIZE = 40
LARGE_ABLATION_CLEAR_LEGEND_SCALE = LARGE_ABLATION_CLEAR_LEGEND_FONTSIZE / LARGE_ABLATION_LEGEND_FONTSIZE
LARGE_BUMP_AXIS_LABEL_FONTSIZE = 50
LARGE_BUMP_TICK_FONTSIZE = 45
LARGE_BUMP_LEGEND_FONTSIZE = 27
sns.set_theme(style="white", rc={"axes.grid": False, "font.weight": PLOT_TEXT_WEIGHT, "axes.labelweight": PLOT_TEXT_WEIGHT})

def apply_legend_text_weight(legend):
    """Apply the shared text weight to one Matplotlib legend."""
    if legend is None:
        return
    for text in legend.get_texts():
        text.set_fontweight(PLOT_TEXT_WEIGHT)
    legend.get_title().set_fontweight(PLOT_TEXT_WEIGHT)

def apply_axis_and_legend_text_weight(fig):
    """Apply the shared text weight to axis labels, tick labels, and legends."""
    for ax in fig.axes:
        ax.xaxis.label.set_fontweight(PLOT_TEXT_WEIGHT)
        ax.yaxis.label.set_fontweight(PLOT_TEXT_WEIGHT)
        for tick_label in ax.get_xticklabels() + ax.get_yticklabels():
            tick_label.set_fontweight(PLOT_TEXT_WEIGHT)
        apply_legend_text_weight(ax.get_legend())
    for legend in fig.legends:
        apply_legend_text_weight(legend)

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DATA_ROOT = ROOT_DIR
PLOTS_DIR = os.path.join(ROOT_DIR, "plots")
MDPIBT_LARGE_DIR = os.path.join(ROOT_DIR, "MDPIBT_bigagents")
# Root plot.py reads live logs produced by the solver directories, not ALL_LOGS.
MDPIBT_SMALL_LOG_DIR = os.path.join(ROOT_DIR, "MD-PIBT", "logs")
EPIBT_SMALL_LOG_DIR = os.path.join(ROOT_DIR, "EPIBT", "logs")
PIBT_SMALL_LOG_DIR = os.path.join(ROOT_DIR, "PIBT", "logs")
MDPIBT_LARGE_LOG_DIR = os.path.join(MDPIBT_LARGE_DIR, "logs")
MDPIBT_SMALL_RESULTS_CSV = os.path.join(MDPIBT_SMALL_LOG_DIR, "MDPIBT_results.csv")
MDPIBT_SMALL_ABLATION_CSV = MDPIBT_SMALL_RESULTS_CSV
EPIBT_SMALL_RESULTS_CSV = os.path.join(EPIBT_SMALL_LOG_DIR, "EPIBT_results.csv")
PIBT_SMALL_RESULTS_CSV = os.path.join(PIBT_SMALL_LOG_DIR, "PIBT_results.csv")
MDPIBT_LARGE_RESULTS_CSV = os.path.join(MDPIBT_LARGE_LOG_DIR, "bumpstats.csv")
EPIBT_LARGE_RESULTS_CSV = os.path.join(MDPIBT_LARGE_LOG_DIR, "BIGEPIBT_results.csv")
MAPS_DIR = os.path.join(ROOT_DIR, "maps")
SMALL_DATA_DIR = os.path.join(MAPS_DIR, "small")
SMALL_MAP_DIR = os.path.join(SMALL_DATA_DIR, "maps")
LARGE_DATA_DIR = os.path.join(MAPS_DIR, "large")
LARGE_MAP_DIR = os.path.join(LARGE_DATA_DIR, "maps")
SMALL_SCEN_DIR = os.path.join(SMALL_DATA_DIR, "mapf-scen-random")
LARGE_SCEN_DIR = os.path.join(LARGE_DATA_DIR, "scens")

SMALL_BASELINE_TARGET_LB_MAPS = [
    "Paris_1_256",
    "room-64-64-8",
    "warehouse-10-20-10-2-1",
    "random-32-32-20"
]

SMALL_BASELINE_CACHE_FILE = "bfs_path_cache.json"

class SmallBaselineLowerBoundCalculator:
    """Resolve small-agent map/scenario files and cache lower-bound BFS costs."""

    def __init__(self):
        self.map_cache = {}
        self.missing_files_warned = set()

        self.scen_cache = {}
        if os.path.exists(SMALL_BASELINE_CACHE_FILE):
            try:
                with open(SMALL_BASELINE_CACHE_FILE, 'r') as f:
                    self.scen_cache = json.load(f)
                print(f" Loaded {len(self.scen_cache)} cached scenarios from {SMALL_BASELINE_CACHE_FILE}")
            except Exception as e:
                print(f" Failed to load disk cache: {e}. Starting fresh.")

    def save_cache_to_disk(self):
        try:
            with open(SMALL_BASELINE_CACHE_FILE, 'w') as f:
                json.dump(self.scen_cache, f)
            print(f" Saved updated cache to {SMALL_BASELINE_CACHE_FILE}")
        except Exception as e:
            print(f" Could not save cache to disk: {e}")

    def resolve_map_path(self, map_val):
        if os.path.exists(map_val): return map_val
        project_map = os.path.join(PROJECT_DATA_ROOT, map_val)
        if os.path.exists(project_map): return project_map
        mdpibt_map = os.path.join(PROJECT_DATA_ROOT, "MD-PIBT", map_val)
        if os.path.exists(mdpibt_map): return mdpibt_map

        map_name = os.path.basename(str(map_val))
        search_dirs = [SMALL_MAP_DIR]
        for d in search_dirs:
            candidate = os.path.join(d, map_name)
            if os.path.exists(candidate): return candidate
        return None

    def resolve_scen_path(self, scen_val):
        if os.path.exists(scen_val): return scen_val
        project_scen = os.path.join(PROJECT_DATA_ROOT, scen_val)
        if os.path.exists(project_scen): return project_scen
        mdpibt_scen = os.path.join(PROJECT_DATA_ROOT, "MD-PIBT", scen_val)
        if os.path.exists(mdpibt_scen): return mdpibt_scen

        scen_name = os.path.basename(str(scen_val))
        search_dirs = [
            SMALL_SCEN_DIR,
            os.path.join(PROJECT_DATA_ROOT, "maps", "small", "mapf-scen"),
        ]
        for d in search_dirs:
            candidate = os.path.join(d, scen_name)
            if os.path.exists(candidate): return candidate
        return None

    def load_map(self, map_file_raw):
        map_file = self.resolve_map_path(map_file_raw)
        if not map_file:
            if map_file_raw not in self.missing_files_warned:
                print(f" ERROR: Map file not found. Looked for: {map_file_raw}")
                self.missing_files_warned.add(map_file_raw)
            return None

        if map_file in self.map_cache: return self.map_cache[map_file]

        grid = []
        with open(map_file, 'r') as f:
            in_map = False
            for line in f:
                line = line.strip()
                if line == 'map':
                    in_map = True
                    continue
                if in_map:
                    grid.append([c not in ['@', 'O', 'T'] for c in line])
        self.map_cache[map_file] = grid
        return grid

    def get_shortest_path_bfs(self, grid, start, goal):
        if start == goal: return 0
        height, width = len(grid), len(grid[0])
        queue = deque([(start, 0)])
        visited = set([start])

        while queue:
            current, dist = queue.popleft()
            if current == goal: return dist

            cx, cy = current
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < width and 0 <= ny < height and grid[ny][nx] and (nx, ny) not in visited:
                    visited.add((nx, ny))
                    queue.append(((nx, ny), dist + 1))
        return float('inf')

    def load_scen(self, scen_file_raw, map_file_raw):
        scen_file = self.resolve_scen_path(scen_file_raw)
        if not scen_file:
            if scen_file_raw not in self.missing_files_warned:
                print(f" ERROR: Scenario file not found. Looked for: {scen_file_raw}")
                self.missing_files_warned.add(scen_file_raw)
            return []

        scen_key = os.path.basename(scen_file)
        if scen_key in self.scen_cache: return self.scen_cache[scen_key]

        grid = self.load_map(map_file_raw)
        if not grid: return []

        print(f"      [Cache Miss] Running BFS for {scen_key}...")
        paths = []
        with open(scen_file, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 8 and parts[0] != 'version':
                    sx, sy = int(parts[4]), int(parts[5])
                    gx, gy = int(parts[6]), int(parts[7])
                    paths.append(self.get_shortest_path_bfs(grid, (sx, sy), (gx, gy)))

        self.scen_cache[scen_key] = paths
        return paths

    def fetch_lbs_for_row(self, row):
        scen_file = row.get('scenFile')
        agent_num = int(row.get('agentNum', 0))
        if pd.isna(scen_file): return np.nan, np.nan

        scen_key = os.path.basename(str(scen_file))
        paths = self.scen_cache.get(scen_key, [])
        if not paths or len(paths) < agent_num: return np.nan, np.nan

        active_paths = paths[:agent_num]
        return sum(active_paths), max(active_paths)

small_baseline_lb_calc = SmallBaselineLowerBoundCalculator()

def small_baseline_precompute_and_populate_lower_bounds(df):
    """Attach sum-of-costs and makespan lower bounds to small-agent rows."""
    if df is None or df.empty: return df
    if 'scenFile' not in df.columns or 'mapFile' not in df.columns:
        print(" Warning: Missing mapFile or scenFile columns.")
        df['soc_lb'] = np.nan
        df['makespan_lb'] = np.nan
        return df

    df['clean_map_name'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))
    # Lower-bound BFS is expensive enough that we only compute it for plotted maps.
    target_rows = df[df['clean_map_name'].isin(SMALL_BASELINE_TARGET_LB_MAPS)]
    unique_scenarios = target_rows[['mapFile', 'scenFile']].drop_duplicates()

    print(f"\n PHASE 0: Pre-computing BFS Shortest Paths for {len(unique_scenarios)} unique scenarios...")
    initial_cache_size = len(small_baseline_lb_calc.scen_cache)
    for _, row in unique_scenarios.iterrows():
        small_baseline_lb_calc.load_scen(row['scenFile'], row['mapFile'])

    if len(small_baseline_lb_calc.scen_cache) > initial_cache_size:
        small_baseline_lb_calc.save_cache_to_disk()

    print("    -> Mapping computed bounds back to rows...")
    df[['soc_lb', 'makespan_lb']] = df.apply(lambda row: pd.Series(small_baseline_lb_calc.fetch_lbs_for_row(row)), axis=1)
    df = df.drop(columns=['clean_map_name'])
    return df

def small_baseline_sanitize_ablation_csv(csv_path):
    """Read MDPIBT small-agent rows and coerce types used by baseline plots."""
    if not os.path.exists(csv_path):
        print(f" File not found: {csv_path}")
        return None

    print(f" PHASE 1: Sanitizing Ablation Data from {csv_path}...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
    initial_len = len(df)

    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0: df = df[~header_mask]

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    numeric_cols = ['agentNum', 'window_size', 'max_replans', 'commit_steps', 'max_bump_agents', 'total_cost', 'makespan', 'runtime']
    for col in numeric_cols:
        if col in df.columns: df[col] = pd.to_numeric(df[col], errors='coerce')

    df = df.dropna(subset=['agentNum', 'window_size', 'success', 'mapFile'])
    df['map_name'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))
    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)

    if 'parent_selection_strat' in df.columns:
        df['parent_selection_strat'] = df['parent_selection_strat'].astype(str).str.replace('.0', '', regex=False).str.zfill(2)

    if 'allow_replan_l2h' in df.columns:
        df['allow_replan_l2h'] = df['allow_replan_l2h'].astype(str).str.strip().str.lower().map({
            'true': True, '1': True, '1.0': True, 'yes': True, 'false': False, '0': False, '0.0': False, 'no': False
        })

    df = small_baseline_precompute_and_populate_lower_bounds(df)
    print(f" Ablation Sanitization Complete. Retained {len(df)}/{initial_len} valid rows.\n")
    return df

def small_baseline_load_and_sanitize_epibt(csv_path, target_map):
    if not os.path.exists(csv_path): return None
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
    df = df.rename(columns={'cost': 'total_cost'})
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0: df = df[~header_mask]

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1, 'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    numeric_cols = ['agentNum', 'window_size', 'success', 'total_cost', 'makespan', 'runtime']
    for col in numeric_cols:
        if col in df.columns: df[col] = pd.to_numeric(df[col], errors='coerce')

    df = df.dropna(subset=['agentNum', 'success', 'window_size', 'mapFile'])
    df['map_name'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))
    df = df[df['map_name'] == target_map]
    if df.empty: return None

    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)
    df = small_baseline_precompute_and_populate_lower_bounds(df)
    return df

def small_baseline_load_and_sanitize_pibt(csv_path, target_map):
    if not os.path.exists(csv_path): return None
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0: df = df[~header_mask]

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1, 'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    numeric_cols = ['agentNum', 'success', 'total_cost', 'makespan', 'runtime']
    for col in numeric_cols:
        if col in df.columns: df[col] = pd.to_numeric(df[col], errors='coerce')

    df = df.dropna(subset=['agentNum', 'success'])
    if 'mapFile' in df.columns:
        df['map_name'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))
        df = df[df['map_name'] == target_map]

    if df.empty: return None
    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)
    df = small_baseline_precompute_and_populate_lower_bounds(df)
    return df

def small_baseline_extract_champion_runs(df, group_cols, target_scen_count, separate_by_window=True):
    """Select the best complete configuration per agent count."""
    if df.empty: return pd.DataFrame(), pd.DataFrame()
    # Require a full scenario set so partially completed batches do not win by accident.
    df_all = df.groupby(['agentNum', 'window_size'] + group_cols, as_index=False).agg(success=('success', 'mean'), run_count=('success', 'count'))
    df_all = df_all[df_all['run_count'] == target_scen_count]

    agg_dict = {'total_cost': 'mean', 'makespan': 'mean', 'runtime': 'mean'}
    if 'soc_lb' in df.columns:
        agg_dict['soc_lb'] = 'mean'
        agg_dict['makespan_lb'] = 'mean'

    df_succ = df[df['success'] == 1].groupby(['agentNum', 'window_size'] + group_cols, as_index=False).agg(agg_dict)

    if 'total_cost' in df_succ.columns and 'soc_lb' in df_succ.columns:
        df_succ['cost_ratio'] = df_succ['total_cost'] / df_succ['soc_lb'].replace(0, np.nan)
    else: df_succ['cost_ratio'] = np.nan

    if 'makespan' in df_succ.columns and 'makespan_lb' in df_succ.columns:
        df_succ['makespan_ratio'] = df_succ['makespan'] / df_succ['makespan_lb'].replace(0, np.nan)
    else: df_succ['makespan_ratio'] = np.nan

    df_agg = pd.merge(df_all, df_succ, on=['agentNum', 'window_size'] + group_cols, how='left')
    # Ranking prefers success first, then lower cost/makespan ratios, then runtime.
    df_sorted = df_agg.sort_values(by=['agentNum', 'success', 'cost_ratio', 'makespan_ratio', 'runtime'], ascending=[True, False, True, True, True])
    group_keys = ['agentNum', 'window_size'] if separate_by_window else ['agentNum']
    best_df = df_sorted.groupby(group_keys).first().reset_index()
    merged_df = pd.merge(df, best_df[['agentNum', 'window_size'] + group_cols], on=['agentNum', 'window_size'] + group_cols, how='inner')
    return merged_df, best_df

def small_baseline_print_configs(title, summary_df, config_cols, target_scen_count):
    print(f"\n {title} ({target_scen_count}/{target_scen_count} Scenarios)")
    print("-" * 140)
    for _, row in summary_df.iterrows():
        cost_str = f"{row['cost_ratio']:.3f}" if pd.notna(row['cost_ratio']) else "N/A"
        span_str = f"{row['makespan_ratio']:.3f}" if pd.notna(row['makespan_ratio']) else "N/A"
        time_str = f"{row['runtime']:.2f}s" if pd.notna(row['runtime']) else "N/A"
        cfg_str = ", ".join([f"{c}={row[c]}" for c in config_cols if c in row])
        print(f"Agt: {int(row['agentNum']):<4} | w={int(row['window_size'])} | Succ: {row['success']*100:>5.1f}% | Cost/LB: {cost_str:>6} | Span/LB: {span_str:>6} | Time: {time_str:>7} || {cfg_str}")

def small_baseline_analyze_and_plot(ablation_df, epibt_df, pibt_df, map_name, outdir, target_scen_count=25):
    """Build the small-agent baseline comparison dataframe and plot it."""
    print(f" Analyzing Champions and Plotting for Map: {map_name}...")
    config_cols = ['max_replans', 'commit_steps', 'max_bump_agents', 'find_path_strat', 'allow_replan_l2h', 'parent_selection_strat']
    dfs_to_concat = []

    raw_best_mdpibt, best_mdpibt_summary = small_baseline_extract_champion_runs(ablation_df, config_cols, target_scen_count, separate_by_window=False)
    if not raw_best_mdpibt.empty:
        small_baseline_print_configs("Best Overall MD-PIBT Configurations", best_mdpibt_summary, config_cols, target_scen_count)
        raw_best_mdpibt['Algorithm'] = 'Best MD-PIBT'
        raw_best_mdpibt['Window Size'] = raw_best_mdpibt['window_size'].apply(lambda w: f"w={int(w)}")
        dfs_to_concat.append(raw_best_mdpibt)

    ablation_df_w34 = ablation_df[ablation_df['window_size'].isin([3, 4])].copy()
    epibt_mask = (ablation_df_w34['commit_steps'] == 1) & (ablation_df_w34['max_bump_agents'] == 1) & (ablation_df_w34['find_path_strat'] == 'EPIBT') & (ablation_df_w34['allow_replan_l2h'] == False)
    raw_epibt_config, _ = small_baseline_extract_champion_runs(ablation_df_w34[epibt_mask], config_cols, target_scen_count, separate_by_window=True)
    if not raw_epibt_config.empty:
        raw_epibt_config['Algorithm'] = 'MD-PIBT (Replicate EPIBT)'
        raw_epibt_config['Window Size'] = raw_epibt_config['window_size'].apply(lambda w: f"w={int(w)}")
        dfs_to_concat.append(raw_epibt_config)

    if epibt_df is not None:
        raw_base_epibt, _ = small_baseline_extract_champion_runs(epibt_df[epibt_df['window_size'].isin([3, 4])], ['revisitLimit'], target_scen_count, separate_by_window=True)
        if not raw_base_epibt.empty:
            raw_base_epibt['Algorithm'] = 'EPIBT'
            raw_base_epibt['Window Size'] = raw_base_epibt['window_size'].apply(lambda w: f"w={int(w)}")
            dfs_to_concat.append(raw_base_epibt)

    if pibt_df is not None:
        pibt_df['Algorithm'] = 'PIBT'
        pibt_df['Window Size'] = 'Standard'
        dfs_to_concat.append(pibt_df)

    if not dfs_to_concat: return
    combined_raw_df = pd.concat(dfs_to_concat, ignore_index=True)
    if 'soc_lb' in combined_raw_df.columns: combined_raw_df['cost_ratio'] = combined_raw_df['total_cost'] / combined_raw_df['soc_lb'].replace(0, np.nan)
    if 'makespan_lb' in combined_raw_df.columns: combined_raw_df['makespan_ratio'] = combined_raw_df['makespan'] / combined_raw_df['makespan_lb'].replace(0, np.nan)

    mask_failed = combined_raw_df['success'] == 0
    for col in ['total_cost', 'makespan', 'cost_ratio', 'makespan_ratio', 'runtime']:
        if col in combined_raw_df.columns: combined_raw_df.loc[mask_failed, col] = np.nan

    def make_plot_label(row):
        algo = row['Algorithm']
        if algo == 'PIBT': return 'PIBT'
        elif algo == 'Best MD-PIBT': return 'Best MD-PIBT'
        elif algo == 'MD-PIBT (Replicate EPIBT)': return f"MD-PIBT ({row['Window Size']}, Replicate EPIBT)"
        else: return f"{algo} ({row['Window Size']}, h=1)"

    combined_raw_df['Plot_Label'] = combined_raw_df.apply(make_plot_label, axis=1)

    metrics = [
        ('success', 'Success Rate', 'success'),
        ('cost_ratio', 'Sum-of-Costs / LB', 'avg_cost_per_agent'),
        ('makespan_ratio', 'Makespan / LB', 'makespan'),
        ('runtime', 'Runtime (s)', 'runtime')
    ]

    palette = {'Best MD-PIBT': '#0984e3', 'MD-PIBT (w=3, Replicate EPIBT)': '#00cec9', 'MD-PIBT (w=4, Replicate EPIBT)': '#27ae60', 'EPIBT (w=3, h=1)': '#000000', 'EPIBT (w=4, h=1)': '#7f8c8d', 'PIBT': '#d9534f'}
    markers = {'Best MD-PIBT': '*', 'MD-PIBT (w=3, Replicate EPIBT)': 'o', 'MD-PIBT (w=4, Replicate EPIBT)': 'o', 'EPIBT (w=3, h=1)': 's', 'EPIBT (w=4, h=1)': 's', 'PIBT': '^'}
    color_to_size = {'#0984e3': 35, '#00cec9': 20, '#27ae60': 30, '#000000': 20, '#7f8c8d': 30, '#d9534f': 20}
    color_to_zorder = {'#0984e3': 30, '#00cec9': 20, '#27ae60': 15, '#000000': 10, '#7f8c8d': 5, '#d9534f': 2}

    plot_label_order = [lbl for lbl in palette.keys() if lbl in combined_raw_df['Plot_Label'].unique()]
    os.makedirs(outdir, exist_ok=True)

    for col, ylabel, file_suffix in metrics:
        if col in combined_raw_df.columns and not combined_raw_df[col].dropna().empty:
            fig, ax = plt.subplots(figsize=(12, 7))
            sns.lineplot(data=combined_raw_df, x='agentNum', y=col, hue='Plot_Label', style='Plot_Label', ax=ax, linewidth=3.5, markersize=16, palette=palette, hue_order=plot_label_order, style_order=plot_label_order, markers=markers, dashes=False, errorbar=None if col == 'success' else ('ci', 95))

            for line in ax.lines:
                line_color = matplotlib.colors.to_hex(line.get_color())
                line.set_markerfacecolor('white')
                line.set_markeredgecolor(line_color)
                line.set_markeredgewidth(3.0)
                if line_color in color_to_size: line.set_markersize(color_to_size[line_color])
                if line_color in color_to_zorder: line.set_zorder(color_to_zorder[line_color])

            ax.set_xlabel('Number of Agents', fontsize=SMALL_BASELINE_AXIS_LABEL_FONTSIZE, labelpad=0)
            ax.set_ylabel(ylabel, fontsize=SMALL_BASELINE_AXIS_LABEL_FONTSIZE, labelpad=0)
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))

            if col in ['cost_ratio', 'makespan_ratio']:
                ax.set_ylim(bottom=1.0)
                curr_max = combined_raw_df[col].max()
                ylim_top = max(curr_max * 1.1, 1.2) if not pd.isna(curr_max) else 1.5
                ax.set_ylim(1.0, ylim_top)

                locator = MaxNLocator(nbins=5, steps=[1, 2, 5, 10])
                default_ticks = locator.tick_values(1.0, ylim_top)
                new_ticks = np.unique(np.insert(default_ticks, 0, 1.0))
                new_ticks = new_ticks[(new_ticks >= 1.0) & (new_ticks <= ylim_top)]
                ax.yaxis.set_major_locator(FixedLocator(new_ticks))
            else:
                ax.set_ylim(bottom=0)
                ax.yaxis.set_major_locator(MaxNLocator(nbins=5))

            if col == 'success': ax.set_ylim(-0.05, 1.05)

            ax.tick_params(axis='both', which='major', labelsize=SMALL_BASELINE_TICK_FONTSIZE)
            if ax.get_legend(): ax.get_legend().remove()
            plt.tight_layout()

            out_filename = os.path.join(outdir, f'{map_name}_{file_suffix}.pdf')
            if os.path.exists(out_filename): os.remove(out_filename)
            apply_axis_and_legend_text_weight(fig)
            plt.savefig(out_filename, format='pdf', dpi=300, bbox_inches='tight')
            plt.close(fig)
            print(f" Saved {out_filename}")

def small_baseline_create_universal_legend(outdir="."):
    print("\n Generating universal standalone legend...")
    legend_fig, legend_ax = plt.subplots(figsize=(42, 2.5))
    legend_ax.axis('off')
    palette = {'Best MD-PIBT': '#0984e3', 'MD-PIBT (w=3, Replicate EPIBT)': '#00cec9', 'MD-PIBT (w=4, Replicate EPIBT)': '#27ae60', 'EPIBT (w=3, h=1)': '#000000', 'EPIBT (w=4, h=1)': '#7f8c8d', 'PIBT': '#d9534f'}
    markers = {'Best MD-PIBT': '*', 'MD-PIBT (w=3, Replicate EPIBT)': 'o', 'MD-PIBT (w=4, Replicate EPIBT)': 'o', 'EPIBT (w=3, h=1)': 's', 'EPIBT (w=4, h=1)': 's', 'PIBT': '^'}
    enumerated_combos = ['Best MD-PIBT', 'MD-PIBT (w=3, Replicate EPIBT)', 'MD-PIBT (w=4, Replicate EPIBT)', 'EPIBT (w=3, h=1)', 'EPIBT (w=4, h=1)', 'PIBT']
    handles = [Line2D([0], [0], color=palette[lbl], lw=2.5, marker=markers[lbl], markerfacecolor='white', markeredgewidth=3, markersize=35 if lbl == 'Best MD-PIBT' else 20, label=lbl) for lbl in enumerated_combos]
    leg = legend_ax.legend(handles=handles, loc='center', ncol=6, frameon=True, fontsize=SMALL_BASELINE_LEGEND_FONTSIZE, handlelength=3.5, columnspacing=1)
    apply_legend_text_weight(leg)
    os.makedirs(outdir, exist_ok=True)
    legend_fig.canvas.draw()
    bbox = leg.get_window_extent().transformed(legend_fig.dpi_scale_trans.inverted())
    legend_fig.savefig(os.path.join(outdir, 'Universal_Algorithm_Legend.pdf'), format='pdf', dpi=300, bbox_inches=bbox, pad_inches=0.0)
    plt.close(legend_fig)



def sanitize_ablation_csv(csv_path):
    """Phase 1: Strict Data Sanitization for the Ablation Grid Search."""
    if not os.path.exists(csv_path):
        print(f" File not found: {csv_path}")
        return None

    print(f" PHASE 1: Sanitizing Ablation Data from {csv_path}...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
    initial_len = len(df)
    
    # Remove duplicate headers
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    # Map boolean success strings
    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Force strict numerical types
    numeric_cols = [
        'agentNum', 'window_size', 'max_replans', 'commit_steps', 
        'max_bump_agents', 'total_cost', 'makespan', 
        'runtime', 'avg_wait_prop', 'max_active_forced_wait_prop'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Drop garbage
    df = df.dropna(subset=['agentNum', 'window_size', 'success', 'mapFile'])
    
    # Extract clean map name from mapFile path
    df['map_name'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))

    # Final type casting
    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)
    
    if 'parent_selection_strat' in df.columns:
        df['parent_selection_strat'] = df['parent_selection_strat'].astype(str).str.replace('.0', '', regex=False).str.zfill(2)
        
    if 'allow_replan_l2h' in df.columns:
        df['allow_replan_l2h'] = df['allow_replan_l2h'].astype(str).str.strip().str.lower().map({
            'true': True, '1': True, '1.0': True, 'yes': True,
            'false': False, '0': False, '0.0': False, 'no': False
        })

    print(f" Ablation Sanitization Complete. Retained {len(df)}/{initial_len} valid rows.\n")
    return df

def load_and_sanitize_epibt(csv_path, target_map, w_filters, rl_filters):
    """Loads and standardizes the baseline EPIBT data to match the ablation schema."""
    if not os.path.exists(csv_path):
        print(f" Baseline EPIBT file not found: {csv_path}. Proceeding without it.")
        return None

    print(f" Loading Baseline EPIBT Data from {csv_path}...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
    
    # Standardize column names
    rename_map = {
        'cost': 'total_cost',
        'max_revisit_overflow_prop': 'max_active_forced_wait_prop'
    }
    df = df.rename(columns=rename_map)

    # Clean duplicates and cast booleans
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Include revisitLimit in numerical casting
    numeric_cols = [
        'agentNum', 'window_size', 'success', 'total_cost', 
        'makespan', 'runtime', 'avg_wait_prop', 'max_active_forced_wait_prop', 'revisitLimit'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Drop garbage and require mapFile
    df = df.dropna(subset=['agentNum', 'success', 'window_size', 'mapFile'])
    
    # Extract clean map name from mapFile path
    df['map_name'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))

    # Filter to the specific target map
    df = df[df['map_name'] == target_map]
    
    if df.empty:
        print(f" No baseline EPIBT data found for map '{target_map}' in {csv_path}.")
        return None

    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)

    pre_filter_len = len(df)
    
    # Apply EPIBT specific filters
    if w_filters:
        df = df[df['window_size'].isin(w_filters)]
        
    if rl_filters:
        if 'revisitLimit' in df.columns:
            df = df[df['revisitLimit'].isin(rl_filters)]
        else:
            print(" 'revisitLimit' column not found in EPIBT CSV. Ignoring this filter.")

    print(f" EPIBT Sanitization Complete for '{target_map}'. Retained {len(df)}/{pre_filter_len} valid rows.\n")
    return df

def load_and_sanitize_pibt(csv_path, target_map):
    """Loads and standardizes the standard PIBT data to match the metrics schema."""
    if not os.path.exists(csv_path):
        print(f" PIBT file not found: {csv_path}. Proceeding without it.")
        return None

    print(f" Loading PIBT Data from {csv_path}...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)

    # Clean duplicates and cast booleans
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Numerical casting 
    numeric_cols = [
        'agentNum', 'success', 'total_cost', 'makespan', 'runtime', 'avg_wait_prop'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Drop garbage
    df = df.dropna(subset=['agentNum', 'success'])
    
    # Extract clean map name from mapFile path if available
    if 'mapFile' in df.columns:
        df['map_name'] = df['mapFile'].apply(lambda x: os.path.basename(str(x)).replace('.map', ''))
        df = df[df['map_name'] == target_map]

    if df.empty:
        print(f" No PIBT data found for map '{target_map}' in {csv_path}.")
        return None

    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)

    print(f" PIBT Sanitization Complete for '{target_map}'. Retained {len(df)} valid rows.\n")
    return df

def load_and_sanitize_pbs(csv_path, target_map):
    """Loads and standardizes the PBS data to match the metrics schema."""
    if not os.path.exists(csv_path):
        print(f" PBS file not found: {csv_path}. Proceeding without it.")
        return None

    print(f" Loading PBS Data from {csv_path}...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)
    
    # Standardize column names (map_name,scen_name,pct,num_agents,cost,success)
    rename_map = {
        'num_agents': 'agentNum',
        'cost': 'total_cost'
    }
    df = df.rename(columns=rename_map)

    # Clean duplicates and cast booleans
    if 'agentNum' in df.columns:
        header_mask = df['agentNum'].str.strip() == 'num_agents'
        if header_mask.sum() > 0:
            df = df[~header_mask]

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Numerical casting
    numeric_cols = [
        'agentNum', 'success', 'total_cost'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Drop garbage
    df = df.dropna(subset=['agentNum', 'success'])
    
    # Clean map name
    if 'map_name' in df.columns:
        df['map_name'] = df['map_name'].apply(lambda x: str(x).replace('.map', ''))
        df = df[df['map_name'] == target_map]

    if df.empty:
        print(f" No PBS data found for map '{target_map}' in {csv_path}.")
        return None

    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)

    print(f" PBS Sanitization Complete for '{target_map}'. Retained {len(df)} valid rows.\n")
    return df

def analyze_and_plot(ablation_df, epibt_df, pibt_df, pbs_df, map_name, epibt_label, target_scen_count=25, output_dir=os.path.join(PLOTS_DIR, "small", "comparison")):
    """Phase 2: Aggregation, Tie-Breaking, Merging, and Plotting into Individual PDFs"""
    print(f" PHASE 2: Analyzing Champions and Comparing for Map: {map_name}...")
    
    config_cols = [
        'window_size', 'max_replans', 'commit_steps', 
        'max_bump_agents', 'find_path_strat', 
        'allow_replan_l2h', 'parent_selection_strat'
    ]

    df_all_abl = ablation_df.groupby(['agentNum'] + config_cols, as_index=False).agg(
        success=('success', 'mean'),
        run_count=('success', 'count'), 
        avg_wait_prop=('avg_wait_prop', 'mean'),
        max_active_forced_wait_prop=('max_active_forced_wait_prop', 'mean')
    )
    
    # Filter for full scenario completion
    initial_config_count = len(df_all_abl)
    df_all_abl = df_all_abl[df_all_abl['run_count'] == target_scen_count]
    if initial_config_count - len(df_all_abl) > 0:
        print(f" MDPIBT: Filtered out {initial_config_count - len(df_all_abl)} configurations lacking exactly {target_scen_count} runs.")
        
    # Calculate costs AND RUNTIME for successful runs only
    df_succ_abl = ablation_df[ablation_df['success'] == 1].groupby(['agentNum'] + config_cols, as_index=False).agg({
        'total_cost': 'mean', 'makespan': 'mean', 'runtime': 'mean'
    })
    df_succ_abl['avg_cost_per_agent'] = df_succ_abl['total_cost'] / df_succ_abl['agentNum']
    
    df_agg_abl = pd.merge(df_all_abl, df_succ_abl, on=['agentNum'] + config_cols, how='left')

    df_sorted_abl = df_agg_abl.sort_values(
        by=['agentNum', 'success', 'avg_cost_per_agent', 'makespan', 'runtime'], 
        ascending=[True, False, True, True, True]
    )
    best_abl_df = df_sorted_abl.groupby('agentNum').first().reset_index()

    print(f"\n Champion MDPIBT Configurations per Agent Count ({target_scen_count}/{target_scen_count} Scenarios)")
    print("-" * 140)
    for _, row in best_abl_df.iterrows():
        cost_str = f"{row['avg_cost_per_agent']:.2f}" if pd.notna(row['avg_cost_per_agent']) else "N/A"
        time_str = f"{row['runtime']:.2f}s" if pd.notna(row['runtime']) else "N/A"
        span_str = f"{row['makespan']:.1f}" if pd.notna(row['makespan']) else "N/A"
        
        print(f"Agents: {int(row['agentNum']):<4} | Success: {row['success']*100:>5.1f}% | Avg Cost/Agt: {cost_str:>7} | Span: {span_str:>5} | Time: {time_str:>7} | "
              f"W={int(row['window_size'])}, R={int(row['max_replans'])}, B={int(row['max_bump_agents'])}, "
              f"C={int(row['commit_steps'])}, Strat={row['find_path_strat']}, P={row['parent_selection_strat']}, "
              f"L2H={row['allow_replan_l2h']}")

    if epibt_df is not None and not epibt_df.empty:
        epibt_config_cols = ['window_size']
        if 'revisitLimit' in epibt_df.columns:
            epibt_config_cols.append('revisitLimit')

        df_all_epi = epibt_df.groupby(['agentNum'] + epibt_config_cols, as_index=False).agg(
            success=('success', 'mean'),
            run_count=('success', 'count'),
            avg_wait_prop=('avg_wait_prop', 'mean'),
            max_active_forced_wait_prop=('max_active_forced_wait_prop', 'mean')
        )
        
        # Filter for full scenario completion
        initial_epi_count = len(df_all_epi)
        df_all_epi = df_all_epi[df_all_epi['run_count'] == target_scen_count]
        if initial_epi_count - len(df_all_epi) > 0:
            print(f" EPIBT: Filtered out {initial_epi_count - len(df_all_epi)} configurations lacking exactly {target_scen_count} runs.")

        # Calculate costs AND RUNTIME for successful runs only
        df_succ_epi = epibt_df[epibt_df['success'] == 1].groupby(['agentNum'] + epibt_config_cols, as_index=False).agg({
            'total_cost': 'mean', 'makespan': 'mean', 'runtime': 'mean'
        })
        df_succ_epi['avg_cost_per_agent'] = df_succ_epi['total_cost'] / df_succ_epi['agentNum']
        
        df_agg_epi = pd.merge(df_all_epi, df_succ_epi, on=['agentNum'] + epibt_config_cols, how='left')

        df_sorted_epi = df_agg_epi.sort_values(
            by=['agentNum', 'success', 'avg_cost_per_agent', 'makespan', 'runtime'], 
            ascending=[True, False, True, True, True]
        )
        best_epi_df = df_sorted_epi.groupby('agentNum').first().reset_index()

        print(f"\n Champion EPIBT Configurations per Agent Count ({target_scen_count}/{target_scen_count} Scenarios)")
        print("-" * 140)
        for _, row in best_epi_df.iterrows():
            cost_str = f"{row['avg_cost_per_agent']:.2f}" if pd.notna(row['avg_cost_per_agent']) else "N/A"
            time_str = f"{row['runtime']:.2f}s" if pd.notna(row['runtime']) else "N/A"
            span_str = f"{row['makespan']:.1f}" if pd.notna(row['makespan']) else "N/A"
            rl_str = f", RL={int(row['revisitLimit'])}" if 'revisitLimit' in row and pd.notna(row['revisitLimit']) else ""
            
            print(f"Agents: {int(row['agentNum']):<4} | Success: {row['success']*100:>5.1f}% | Avg Cost/Agt: {cost_str:>7} | Span: {span_str:>5} | Time: {time_str:>7} | "
                  f"W={int(row['window_size'])}{rl_str}")

    best_configs_keys = best_abl_df[['agentNum'] + config_cols]
    raw_champion_runs = pd.merge(ablation_df, best_configs_keys, on=['agentNum'] + config_cols, how='inner')
    
    # Dynamic Label Generator
    raw_champion_runs['Algorithm'] = raw_champion_runs['window_size'].apply(lambda w: f"Best MDPIBT Config (W={int(w)})")
    
    dfs_to_concat = [raw_champion_runs]

    if epibt_df is not None and not epibt_df.empty:
        best_epi_keys = best_epi_df[['agentNum'] + epibt_config_cols]
        raw_epibt_runs = pd.merge(epibt_df, best_epi_keys, on=['agentNum'] + epibt_config_cols, how='inner')
        raw_epibt_runs['Algorithm'] = epibt_label
        dfs_to_concat.append(raw_epibt_runs)

    if pibt_df is not None and not pibt_df.empty:
        pibt_runs = pibt_df.copy()
        pibt_runs['Algorithm'] = 'PIBT'
        dfs_to_concat.append(pibt_runs)

    if pbs_df is not None and not pbs_df.empty:
        pbs_runs = pbs_df.copy()
        pbs_runs['Algorithm'] = 'PBS'
        dfs_to_concat.append(pbs_runs)

    combined_raw_df = pd.concat(dfs_to_concat, ignore_index=True)

    # Calculate avg cost per agent on the raw data
    combined_raw_df['avg_cost_per_agent'] = combined_raw_df['total_cost'] / combined_raw_df['agentNum']

    # Mask failed runs with NaN for cost, makespan, AND runtime so they don't drag down the CI math
    mask_failed = combined_raw_df['success'] == 0
    cols_to_mask = ['total_cost', 'makespan', 'avg_cost_per_agent', 'runtime']
    for col in cols_to_mask:
        if col in combined_raw_df.columns:
            combined_raw_df.loc[mask_failed, col] = np.nan

    
    metrics = [
        ('success', 'Success Rate'),
        ('avg_cost_per_agent', 'Avg Cost / Agent'),
        ('makespan', 'Makespan'),
        ('runtime', 'Runtime (s)')
    ]
    
    agent_ticks = sorted(combined_raw_df['agentNum'].unique())

    # Dynamically determine palette based on number of algorithms
    unique_algs = combined_raw_df['Algorithm'].unique()
    default_colors = ['#2b5c8f', '#d9534f', '#5cb85c', '#9b59b6', '#f39c12', '#00cec9']
    palette = {alg: default_colors[i % len(default_colors)] for i, alg in enumerate(unique_algs)}
    os.makedirs(output_dir, exist_ok=True)

    for col, ylabel in metrics:
        if col in combined_raw_df.columns and not combined_raw_df[col].dropna().empty:
            
            # Create a separate, large figure for each metric
            fig, ax = plt.subplots(figsize=(12, 9))
            
            sns.lineplot(
                data=combined_raw_df, x='agentNum', y=col, hue='Algorithm', style='Algorithm',
                ax=ax, markers=True, dashes=False, linewidth=4.0, markersize=14,
                errorbar=('ci', 95), 
                palette=palette
            )
            
            #  Massively Scaled Fonts, No Title
            ax.set_ylabel(ylabel, fontsize=32, labelpad=15)
            ax.set_xlabel('Number of Agents', fontsize=32, labelpad=15)
            
            ax.set_xticks(agent_ticks)
            ax.set_xticklabels(agent_ticks, rotation=45, fontsize=26)
            ax.tick_params(axis='y', labelsize=26)
            
            ax.set_ylim(bottom=0)
            
            if col == 'success':
                ax.set_ylim(-0.05, 1.05)
                
            # Disable legend on the individual plots
            if ax.get_legend():
                ax.get_legend().remove()

            plt.tight_layout()

            # Save the individual figure
            out_filename = os.path.join(output_dir, f'{map_name}_{col}.pdf')
            apply_axis_and_legend_text_weight(fig)
            plt.savefig(out_filename, format='pdf', dpi=300, bbox_inches='tight')
            plt.close(fig)
            print(f" Saved {out_filename}")

    print(" Generating universal standalone legend...")
    
    # Calculate grid size roughly based on number of entries
    num_algs = len(unique_algs)
    ncol = num_algs if num_algs <= 4 else 4
    
    legend_fig, legend_ax = plt.subplots(figsize=(ncol * 4.0, 1.5))
    legend_ax.axis('off')
    
    handles = []
    
    for alg in unique_algs:
        c = palette[alg]
        handles.append(Line2D([0], [0], color=c, lw=4, marker='o', markersize=14, label=alg))

    leg = legend_ax.legend(
        handles=handles,
        loc='center',
        ncol=ncol,
        frameon=True, 
        fontsize=24, 
        handlelength=2.5,
        columnspacing=1.5
    )

    legend_filename = os.path.join(output_dir, f'{map_name}_Legend.pdf')
    apply_legend_text_weight(leg)
    legend_fig.savefig(legend_filename, format='pdf', dpi=300, bbox_inches='tight')
    plt.close(legend_fig)
    print(f" Standalone legend saved to {legend_filename}")


LARGE_MAP_CONFIGS = {
    "maze-128-128-10": {"increment": 104, "max_agents": 1040},
    "empty-64-64": {"increment": 104, "max_agents": 1040},
    "random-128-128": {"increment": 106, "max_agents": 1060},
    "room-128-128": {"increment": 106, "max_agents": 1060}
}

def parse_large_map_file(map_file):
    with open(map_file, 'r') as f:
        lines = f.readlines()
    map_lines = [line.strip() for line in lines if line.strip() and not line.startswith(('type', 'height', 'width', 'map'))]
    height = len(map_lines)
    width = len(map_lines[0])
    grid_map = np.zeros((height, width), dtype=int)
    for i, line in enumerate(map_lines):
        for j, char in enumerate(line):
            if char in ['@', 'O', 'T', 'W']:
                grid_map[i, j] = 1
    return grid_map

def inflate_large_map(grid_map, agent_size):
    if agent_size == 1:
        return grid_map
    H, W = grid_map.shape
    inflated_map = np.zeros_like(grid_map)
    for r in range(H):
        for c in range(W):
            if r + agent_size > H or c + agent_size > W:
                inflated_map[r, c] = 1
                continue
            if np.sum(grid_map[r:r+agent_size, c:c+agent_size]) > 0:
                inflated_map[r, c] = 1
    return inflated_map

def parse_large_scene(scen_file):
    start_locations, goal_locations, agent_sizes = [], [], []
    with open(scen_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('version') or not line:
                continue
            tokens = line.split('\t')
            if len(tokens) >= 9:
                start_locations.append((int(tokens[5]), int(tokens[4])))
                goal_locations.append((int(tokens[7]), int(tokens[6])))
                sz = int(tokens[9]) if len(tokens) >= 10 else 1
                agent_sizes.append(sz)
    return start_locations, goal_locations, agent_sizes

def compute_large_shortest_path_length(inflated_map, start, goal):
    if start == goal: return 0
    H, W = inflated_map.shape
    queue = deque([(start[0], start[1], 0)])
    visited = set([start])
    directions = [(0, 1), (1, 0), (-1, 0), (0, -1)]
    while queue:
        r, c, dist = queue.popleft()
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if (nr, nc) == goal:
                return dist + 1
            if 0 <= nr < H and 0 <= nc < W and (nr, nc) not in visited and inflated_map[nr, nc] == 0:
                visited.add((nr, nc))
                queue.append((nr, nc, dist + 1))
    return -1

def calculate_large_lower_bounds(map_dir=None, scen_dir=None, output_file=None):
    map_dir = map_dir or LARGE_MAP_DIR
    scen_dir = scen_dir or LARGE_SCEN_DIR
    output_file = output_file or os.path.join(MDPIBT_LARGE_DIR, "lower_bounds.json")
    output_data = {}

    for map_name, config in LARGE_MAP_CONFIGS.items():
        print(f"\nProcessing Map: {map_name}")
        map_file = os.path.join(map_dir, f"{map_name}.map")

        if not os.path.exists(map_file):
            print(f"  [!] Map file not found: {map_file}. Skipping.")
            continue

        grid_map = parse_large_map_file(map_file)
        output_data[map_name] = {}

        possible_scen_files = [
            os.path.join(scen_dir, f"{map_name}-random_1.scen"),
            os.path.join(scen_dir, f"{map_name}-even_1.scen"),
            os.path.join(scen_dir, f"{map_name}.scen")
        ]

        scen_file = next((f for f in possible_scen_files if os.path.exists(f)), None)

        if not scen_file:
            print(f"  [!] Scen file not found for {map_name}. Skipping.")
            continue

        starts, goals, sizes = parse_large_scene(scen_file)
        unique_sizes = set(sizes)
        inflated_maps = {sz: inflate_large_map(grid_map, sz) for sz in unique_sizes}

        all_sp_lengths = []
        for i in range(len(starts)):
            sz = sizes[i]
            sp_len = compute_large_shortest_path_length(inflated_maps[sz], starts[i], goals[i])
            all_sp_lengths.append(sp_len)

        increment = config["increment"]
        max_agents = min(config["max_agents"], len(starts))

        for agent_count in range(increment, max_agents + 1, increment):
            if agent_count not in output_data[map_name]:
                output_data[map_name][agent_count] = {}

            slice_lengths = all_sp_lengths[:agent_count]
            valid_lengths = [l for l in slice_lengths if l >= 0]

            output_data[map_name][agent_count]["0"] = {
                "cost_lb": int(sum(valid_lengths)),
                "makespan_lb": int(max(valid_lengths)) if valid_lengths else 0
            }

        print(f"  Processed {max_agents} agents for Seed 0.")

    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=4)
    print(f"\n Successfully saved to {output_file}")

def small_ablation_sanitize_csv(csv_path, ablate_col):
    """Loads and standardizes the ablation data."""
    if not os.path.exists(csv_path):
        print(f" File not found: {csv_path}")
        return pd.DataFrame()

    print(f" Loading data from {csv_path} and ablating on '{ablate_col}'...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)

    # Strip any accidental whitespace from column headers
    df.columns = df.columns.str.strip()

    # Remove duplicate headers
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    # Map boolean success strings
    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Force strict numerical types
    numeric_cols = [
        'agentNum', 'window_size', 'max_replans', 'commit_steps', 'max_bump_agents',
        'total_cost', 'makespan', 'runtime', 'avg_wait_prop', 'max_active_forced_wait_prop'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Drop invalid rows for the specific ablation target
    df = df.dropna(subset=['agentNum', ablate_col, 'success'])

    # Final casting
    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)

    # Calculate Average Cost Per Agent
    if 'total_cost' in df.columns and 'agentNum' in df.columns:
        df['avg_cost_per_agent'] = df['total_cost'] / df['agentNum']

    print(f" Data loaded successfully. Retained {len(df)} valid rows.\n")
    return df

def small_ablation_load_epibt_baseline(csv_path, fallback_dir, target_window_size):
    """Loads and standardizes the EPIBT baseline data."""
    if not os.path.exists(csv_path):
        # Try looking in the same folder as the main CSV
        alt_path = os.path.join(fallback_dir, os.path.basename(csv_path))
        if os.path.exists(alt_path):
            print(f"ℹ Found EPIBT baseline in alternative path: {alt_path}")
            csv_path = alt_path
        else:
            print(f" Baseline file not found: {csv_path} or {alt_path}. Proceeding without baseline.")
            return pd.DataFrame()

    print(f" Loading EPIBT baseline from {csv_path} for Window Size {target_window_size}...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)

    # Strip whitespace from columns
    df.columns = df.columns.str.strip()

    # Remove duplicate headers
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    # Standardize column name for cost
    if 'cost' in df.columns and 'total_cost' not in df.columns:
        df.rename(columns={'cost': 'total_cost'}, inplace=True)

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    numeric_cols = [
        'agentNum', 'window_size', 'total_cost', 'makespan', 'runtime', 'avg_wait_prop', 'max_active_forced_wait_prop'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Drop invalid rows before filtering window
    df = df.dropna(subset=['agentNum', 'success', 'window_size'])

    # Filter for the target window size
    df = df[df['window_size'] == target_window_size]

    if df.empty:
        print(f" EPIBT data loaded, but NO rows match window_size == {target_window_size}.\n")
        return pd.DataFrame()

    # Final casting
    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)

    # Calculate Average Cost Per Agent
    if 'total_cost' in df.columns and 'agentNum' in df.columns:
        df['avg_cost_per_agent'] = df['total_cost'] / df['agentNum']

    print(f" Baseline loaded successfully. Retained {len(df)} valid rows for Window Size {target_window_size}.\n")
    return df

def small_ablation_plot(df, df_baseline, ablate_col, target_window_size=3, output_dir=os.path.join(PLOTS_DIR, "small", "ablation")):
    """Generates a 2x3 grid plotting the ablation metrics with EPIBT baseline."""

    # Filter for the specific window size
    plot_df = df[df['window_size'] == target_window_size].copy()

    if plot_df.empty:
        print(f" No MD-PIBT data found for Window Size {target_window_size}. Skipping plot.")
        return

    # Determine legend prefix based on what we are ablating
    prefix = "Val="
    if ablate_col == 'max_replans':
        prefix = "R="
    elif ablate_col == 'commit_steps':
        prefix = "C="
    elif ablate_col == 'max_bump_agents':
        prefix = "B="

    # Treat the ablation column as an ordered categorical variable
    ablate_levels = sorted(plot_df[ablate_col].unique())
    cat_col_name = f'Algorithm_Config'

    plot_df[cat_col_name] = plot_df[ablate_col].apply(lambda x: f"MD-PIBT ({prefix}{int(x)})")

    md_pibt_categories = [f"MD-PIBT ({prefix}{int(val)})" for val in ablate_levels]
    categories = list(md_pibt_categories)

    # Reversed Rainbow palette for ablation levels
    palette_colors = list(sns.color_palette("rainbow_r", len(ablate_levels)))

    # Incorporate EPIBT baseline if available
    if df_baseline is not None and not df_baseline.empty:
        print(f" Merging {len(df_baseline)} EPIBT baseline rows into the plot dataframe.")
        baseline_copy = df_baseline.copy()
        baseline_copy[cat_col_name] = 'EPIBT'

        # Merge MD-PIBT and EPIBT for plotting
        plot_df = pd.concat([plot_df, baseline_copy], ignore_index=True)

        # Add EPIBT to categories and palette (Black color for EPIBT)
        categories = ['EPIBT'] + categories
        palette_colors = ['#000000'] + palette_colors

    plot_df[cat_col_name] = pd.Categorical(plot_df[cat_col_name], categories=categories, ordered=True)

    # Set up styling dictionaries for Seaborn
    palette_dict = {cat: color for cat, color in zip(categories, palette_colors)}
    dashes_dict = {cat: (1, 0) for cat in categories} # (1, 0) forces solid lines
    if 'EPIBT' in categories:
        dashes_dict['EPIBT'] = (4, 2) # Make the baseline line dashed

    # Set up the 2x3 figure
    fig, axes = plt.subplots(2, 3, figsize=(22, 12))
    fig.suptitle(f'MD-PIBT {ablate_col} Ablation (Window Size = {target_window_size})', fontsize=18, fontweight='bold')

    metrics = [
        ('success', 'Success Rate', 'Success Rate (All Runs)', axes[0, 0]),
        ('avg_cost_per_agent', 'Avg Cost / Agent', 'Avg Cost Per Agent (Success Only)', axes[0, 1]),
        ('makespan', 'Makespan', 'Makespan (Success Only)', axes[0, 2]),
        ('runtime', 'Runtime (s)', 'Runtime (Success Only)', axes[1, 0]),
        ('avg_wait_prop', 'Proportion', 'Avg Traffic Wait Prop (All Runs)', axes[1, 1]),
        ('max_active_forced_wait_prop', 'Proportion', 'Max Forced Wait Prop (All Runs)', axes[1, 2])
    ]

    agent_ticks = sorted(plot_df['agentNum'].unique())

    for col, ylabel, title, ax in metrics:

        # Isolate successful runs for cost, makespan, and runtime
        plot_data = plot_df
        if col in ['avg_cost_per_agent', 'makespan', 'runtime']:
            plot_data = plot_df[plot_df['success'] == 1]

        if col in plot_data.columns and not plot_data[col].dropna().empty:
            sns.lineplot(
                data=plot_data,
                x='agentNum',
                y=col,
                hue=cat_col_name,
                style=cat_col_name,
                ax=ax,
                markers=True,
                dashes=dashes_dict,
                linewidth=2.5,
                markersize=8,
                palette=palette_dict,
                errorbar=None  # No Confidence Intervals
            )

            ax.set_title(title, fontsize=14)
            ax.set_ylabel(ylabel, fontsize=SMALL_ABLATION_AXIS_LABEL_FONTSIZE)
            ax.set_xlabel('Number of Agents', fontsize=SMALL_ABLATION_AXIS_LABEL_FONTSIZE)

            # Use matplotlib default ticks if there are too many weird agent numbers from EPIBT maps
            if len(agent_ticks) > 15:
                ax.xaxis.set_major_locator(plt.MaxNLocator(10))
            else:
                ax.set_xticks(agent_ticks)
                ax.set_xticklabels(agent_ticks, rotation=45, fontsize=SMALL_ABLATION_TICK_FONTSIZE)
            ax.tick_params(axis='both', labelsize=SMALL_ABLATION_TICK_FONTSIZE)

            # Enforce 0 to 1 scaling for prop/success rates
            if 'prop' in col or col == 'success':
                ax.set_ylim(-0.05, 1.05)
            else:
                ax.set_ylim(bottom=0)

            # Keep legend only on the first plot to avoid clutter
            if ax == axes[0,0]:
                ax.legend(title='Algorithm / Config', fontsize=SMALL_ABLATION_LEGEND_FONTSIZE, title_fontsize=SMALL_ABLATION_LEGEND_FONTSIZE, loc='best')
            else:
                if ax.get_legend():
                    ax.get_legend().remove()
        else:
            ax.text(0.5, 0.5, f"Data Missing for\n{title}", ha='center', va='center', transform=ax.transAxes)
            ax.set_title(title)

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])

    os.makedirs(output_dir, exist_ok=True)
    out_file = os.path.join(output_dir, f'Ablation_{ablate_col}_W{target_window_size}.png')
    apply_axis_and_legend_text_weight(fig)
    plt.savefig(out_file, dpi=300)
    print(f" Plot saved successfully to {out_file}")

BIG_AGENT_MAP_CONFIGS = {
    "maze-128-128-10": {"small": 100, "large": 4, "large_size": "5x5", "increment": 104},
    "empty-64-64": {"small": 100, "large": 4, "large_size": "5x5", "increment": 104},
    "random-128-128": {"small": 100, "large": 6, "large_size": "4x4", "increment": 106},
    "room-128-128": {"small": 100, "large": 6, "large_size": "4x4", "increment": 106}
}

def large_comparison_sanitize_mdpibt_csv(csv_path, target_map, target_scen_count=10):
    """Read large-agent MDPIBT rows and keep complete comparison configurations."""
    if not os.path.exists(csv_path):
        print(f" File not found: {csv_path}")
        return pd.DataFrame()

    print(f" Sanitizing MDPIBT Data from {csv_path} for map '{target_map}'...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)

    # Remove duplicate headers
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    # Map boolean success strings
    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Clean up map names
    if 'mapFile' in df.columns:
        df['map_name'] = df['mapFile'].apply(lambda x: str(x).replace('\\', '/').split('/')[-1].replace('.map', ''))

    # Force strict numerical types
    numeric_cols = [
        'agentNum', 'max_bump_agents', 'window_size', 'total_cost', 'makespan',
        'runtime', 'avg_wait_prop', 'max_active_forced_wait_prop'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Calculate Average Cost Per Agent
    if 'total_cost' in df.columns and 'agentNum' in df.columns:
        df['avg_cost_per_agent'] = df['total_cost'] / df['agentNum']

    # Standardize wait metric column
    if 'max_active_forced_wait_prop' in df.columns:
        df['max_special_wait_prop'] = df['max_active_forced_wait_prop']

    # Drop garbage
    df = df.dropna(subset=['agentNum', 'max_bump_agents', 'success', 'map_name'])

    df['agentNum'] = df['agentNum'].astype(int)
    df['max_bump_agents'] = df['max_bump_agents'].astype(int)
    df['success'] = df['success'].astype(int)

    # Comparison plots show the restricted baseline-vs-best bump settings.
    df = df[df['map_name'] == target_map]
    df = df[df['max_bump_agents'].isin([1, 1000])]
    if df.empty:
        print(f" No MDPIBT data found for map '{target_map}' in {csv_path} after filtering.\n")
        return pd.DataFrame()

    # Create unified Algorithm Variant column, tagging window_size == 4
    def get_mdpibt_variant(row):
        b_val = int(row['max_bump_agents'])
        if pd.notna(row.get('window_size')) and row['window_size'] == 4:
            return f"MDPIBT (B={b_val}, W=4)"
        return f"MDPIBT (B={b_val})"

    df['Variant'] = df.apply(get_mdpibt_variant, axis=1)

    # Keep only completed density/configuration cells for fair curves.
    pre_filter_len = len(df)
    run_counts = df.groupby(['agentNum', 'Variant']).size().reset_index(name='run_count')
    valid_configs = run_counts[run_counts['run_count'] == target_scen_count][['agentNum', 'Variant']]
    df = pd.merge(df, valid_configs, on=['agentNum', 'Variant'], how='inner')

    print(f" MDPIBT filter complete: Retained {len(df)}/{pre_filter_len} rows (Strictly {target_scen_count} runs per configuration).\n")

    return df

def large_comparison_sanitize_epibt_csv(csv_path, target_map, target_scen_count=10):
    """Read large-agent EPIBT rows and keep complete comparison configurations."""
    if not os.path.exists(csv_path):
        print(f" File not found: {csv_path}")
        return pd.DataFrame()

    print(f" Sanitizing EPIBT Data from {csv_path} for map '{target_map}'...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)

    # Remove duplicate headers
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    # Map boolean success strings
    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Clean up map names
    if 'mapFile' in df.columns:
        df['map_name'] = df['mapFile'].apply(lambda x: str(x).replace('\\', '/').split('/')[-1].replace('.map', ''))

    # Force strict numerical types
    numeric_cols = [
        'agentNum', 'window_size', 'cost', 'makespan', 'runtime',
        'avg_wait_prop', 'max_revisit_overflow_prop'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Calculate Average Cost Per Agent (EPIBT uses 'cost' instead of 'total_cost')
    if 'cost' in df.columns and 'agentNum' in df.columns:
        df['avg_cost_per_agent'] = df['cost'] / df['agentNum']

    # Standardize wait metric column
    if 'max_revisit_overflow_prop' in df.columns:
        df['max_special_wait_prop'] = df['max_revisit_overflow_prop']

    # Drop garbage
    df = df.dropna(subset=['agentNum', 'success', 'map_name'])

    df['agentNum'] = df['agentNum'].astype(int)
    df['success'] = df['success'].astype(int)

    # STRICT FILTER: Only keep the target map
    df = df[df['map_name'] == target_map]
    if df.empty:
        print(f" No EPIBT data found for map '{target_map}' in {csv_path} after filtering.\n")
        return pd.DataFrame()

    # Create unified Algorithm Variant column, tagging window_size == 4
    def get_epibt_variant(row):
        if pd.notna(row.get('window_size')) and row['window_size'] == 4:
            return "EPIBT (W=4)"
        return "EPIBT"

    df['Variant'] = df.apply(get_epibt_variant, axis=1)

    # Keep only completed density/configuration cells for fair curves.
    pre_filter_len = len(df)
    run_counts = df.groupby(['agentNum', 'Variant']).size().reset_index(name='run_count')
    valid_configs = run_counts[run_counts['run_count'] == target_scen_count][['agentNum', 'Variant']]
    df = pd.merge(df, valid_configs, on=['agentNum', 'Variant'], how='inner')

    print(f" EPIBT filter complete: Retained {len(df)}/{pre_filter_len} rows (Strictly {target_scen_count} runs per configuration).\n")

    return df

def large_comparison_get_agent_metrics(row):
    """Dynamically calculates the (Small, Large) agent tuple based on map config."""
    map_name = row['map_name']
    config = BIG_AGENT_MAP_CONFIGS.get(map_name)

    agent_num = int(row['agentNum'])
    increment = config['increment']

    # Calculate how many "blocks" of agents this row represents
    mult = agent_num // increment if agent_num % increment == 0 else round(agent_num / increment)

    large = config['large'] * mult
    small = config['small'] * mult

    if mult == 0:
        small = agent_num
        large = 0

    return pd.Series({'step_mult': mult, 'x_tuple': f"({small}, {large})"})

def large_comparison_analyze_and_plot(df, target_map, ci_val, outdir):
    """Phase 2: Plotting all Variants on specific map"""
    print(f" PHASE 2: Plotting MDPIBT vs EPIBT for {target_map}...")

    config = BIG_AGENT_MAP_CONFIGS[target_map]
    large_agent_size = config['large_size']

    # Get the X-axis tuples
    df[['step_mult', 'x_tuple']] = df.apply(large_comparison_get_agent_metrics, axis=1)

    # Create a strict ordering for the X-axis so strings sort cleanly
    tuple_order = df.sort_values(by=['step_mult', 'x_tuple'])['x_tuple'].unique()
    df['x_tuple'] = pd.Categorical(df['x_tuple'], categories=tuple_order, ordered=True)

    # Plotting
    fig, axes = plt.subplots(2, 3, figsize=(20, 12))

    ci_text = f"(CI: {ci_val}%)" if ci_val > 0 else "(No CI)"
    fig.suptitle(f'{target_map}: MDPIBT vs EPIBT Comparison {ci_text}', fontsize=18, fontweight='bold')

    metrics = [
        ('success', 'Success Rate', 'Success Rate (All Runs)'),
        ('avg_cost_per_agent', 'Avg Cost / Agent', 'Avg Cost Per Agent (Success Only)'),
        ('makespan', 'Makespan', 'Makespan (Success Only)'),
        ('runtime', 'Runtime (s)', 'Runtime (Success Only)'),
        ('avg_wait_prop', 'Proportion', 'Avg Traffic Wait Proportion'),
        ('max_special_wait_prop', 'Proportion', 'Max Forced/Revisit Wait Prop')
    ]

    # Define colours and styles for consistency, factoring in W=4 variants
    palette = {
        'MDPIBT (B=1)': '#1f77b4',
        'MDPIBT (B=1, W=4)': '#1f77b4',
        'MDPIBT (B=1000)': 'red',
        'MDPIBT (B=1000, W=4)': 'red',
        'EPIBT': 'green',
        'EPIBT (W=4)': 'green'
    }
    line_markers = {
        'MDPIBT (B=1)': '*',
        'MDPIBT (B=1, W=4)': 's',       # Square for W=4
        'MDPIBT (B=1000)': '*',
        'MDPIBT (B=1000, W=4)': 's',    # Square for W=4
        'EPIBT': 'o',
        'EPIBT (W=4)': 'D'               # Diamond for EPIBT W=4
    }
    line_dashes = {
        'MDPIBT (B=1)': (1, 0),         # Solid
        'MDPIBT (B=1, W=4)': (2, 2),    # Dashed for W=4
        'MDPIBT (B=1000)': (1, 0),      # Solid
        'MDPIBT (B=1000, W=4)': (2, 2), # Dashed for W=4
        'EPIBT': (2, 2),                 # Baseline EPIBT Dashed
        'EPIBT (W=4)': (4, 1)            # Dense Dash for EPIBT W=4
    }

    # Determine the error bar setting based on the toggle
    errorbar_setting = ('ci', ci_val) if ci_val > 0 else None

    for i, (col, ylabel, title) in enumerate(metrics):
        ax = axes.flatten()[i]

        # Isolate successful runs for metrics that require it
        plot_df = df
        if col in ['avg_cost_per_agent', 'makespan', 'runtime']:
            plot_df = df[df['success'] == 1]

        if col in plot_df.columns and not plot_df[col].isna().all():
            sns.lineplot(
                data=plot_df, x='x_tuple', y=col, hue='Variant', style='Variant',
                ax=ax, linewidth=2.5,
                markersize=12,          # Sized down slightly to accommodate chunkier shapes
                palette=palette,
                markers=line_markers,
                dashes=line_dashes,
                errorbar=errorbar_setting
            )

            for line in ax.lines:
                line_color = line.get_color()
                line.set_markerfacecolor('white')
                line.set_markeredgecolor(line_color)
                line.set_markeredgewidth(2.5)
                line.set_alpha(1.0)

            ax.set_title(title, fontsize=14)
            ax.set_ylabel(ylabel, fontsize=LARGE_COMPARISON_AXIS_LABEL_FONTSIZE)
            ax.set_xlabel(f'Agents (1x1, {large_agent_size})', fontsize=LARGE_COMPARISON_AXIS_LABEL_FONTSIZE)
            ax.tick_params(axis='x', labelsize=LARGE_COMPARISON_TICK_FONTSIZE, rotation=45)
            ax.tick_params(axis='y', labelsize=LARGE_COMPARISON_TICK_FONTSIZE)

            if 'prop' in col or col == 'success':
                ax.set_ylim(-0.05, 1.05)

            if i == 0:
                ax.legend(title='Algorithm Variant', fontsize=LARGE_COMPARISON_LEGEND_FONTSIZE, title_fontsize=LARGE_COMPARISON_LEGEND_FONTSIZE, loc='best')

                if ax.get_legend():
                    for line in ax.get_legend().get_lines():
                        line_color = line.get_color()
                        line.set_markerfacecolor('white')
                        line.set_markeredgecolor(line_color)
                        line.set_markeredgewidth(2.5)
                        line.set_alpha(1.0)
                        line.set_markersize(8)
            else:
                if ax.get_legend():
                    ax.get_legend().remove()
        else:
            ax.text(0.5, 0.5, f"Data Missing", ha='center', va='center')
            ax.set_title(title)

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])

    # Ensure the output directory exists
    os.makedirs(outdir, exist_ok=True)

    # Save the output file to the specified directory
    output_filename = os.path.join(outdir, f'{target_map}_MDPIBT_vs_epibt.png')
    apply_axis_and_legend_text_weight(fig)
    plt.savefig(output_filename, dpi=300)
    print(f"\n Plot saved successfully to {output_filename}")

def load_large_precalculated_lower_bounds():
    # Load the Precalculated Lower Bounds
    lower_bounds_path = os.path.join(MDPIBT_LARGE_DIR, 'lower_bounds.json')
    try:
        with open(lower_bounds_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(" Warning: lower_bounds.json not found. Normalization will default to 1.")
        return {}

def large_ablation_get_lower_bounds(row, precalculated_lower_bounds):
    """Helper to fetch the precalculated lower bounds for a specific run."""
    m = row['map_name']
    a = str(int(row['agentNum']))
    s = "0" # Hardcoded to "0" since there is no seed column in your CSV

    try:
        cost_lb = precalculated_lower_bounds[m][a][s]['cost_lb']
        makespan_lb = precalculated_lower_bounds[m][a][s]['makespan_lb']
    except KeyError:
        cost_lb = 1
        makespan_lb = 1

    return pd.Series({'cost_lb': cost_lb, 'makespan_lb': makespan_lb})

def large_ablation_sanitize_mdpibt_csv(csv_path, target_map, target_scen_count=10):
    """Read large-agent MDPIBT rows and keep complete ablation configurations."""
    if not os.path.exists(csv_path):
        print(f" File not found: {csv_path}")
        return pd.DataFrame()

    print(f" Sanitizing MD-PIBT Ablation Data from {csv_path} for map '{target_map}'...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)

    # Remove duplicate headers
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    # Map boolean success strings
    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Clean up map names
    if 'mapFile' in df.columns:
        df['map_name'] = df['mapFile'].apply(lambda x: str(x).replace('\\', '/').split('/')[-1].replace('.map', ''))

    # Force strict numerical types
    numeric_cols = [
        'agentNum', 'max_bump_agents', 'window_size', 'total_cost', 'makespan',
        'runtime', 'avg_wait_prop', 'max_active_forced_wait_prop'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Calculate Average Cost Per Agent
    if 'total_cost' in df.columns and 'agentNum' in df.columns:
        df['avg_cost_per_agent'] = df['total_cost'] / df['agentNum']

    # Standardize wait metric column
    if 'max_active_forced_wait_prop' in df.columns:
        df['max_special_wait_prop'] = df['max_active_forced_wait_prop']

    # Drop garbage
    df = df.dropna(subset=['agentNum', 'max_bump_agents', 'window_size', 'success', 'map_name'])

    df['agentNum'] = df['agentNum'].astype(int)
    df['max_bump_agents'] = df['max_bump_agents'].astype(int)
    df['window_size'] = df['window_size'].astype(int)
    df['success'] = df['success'].astype(int)

    # Full ablation plots compare selected window sizes across the chosen C values.
    df = df[df['map_name'] == target_map]
    df = df[df['window_size'].isin([3, 4])]
    df = df[df['max_bump_agents'].isin([1, 2, 4, 8, 1000])]

    # Create unified Algorithm Variant column
    df['Variant'] = df['max_bump_agents'].apply(lambda b: r"MD-PIBT (C=$\infty$)" if int(b) >= 1000 else f"MD-PIBT (C={b})")

    # Format Window Size for Plotting
    df['Window Size'] = pd.Categorical(
        df['window_size'].apply(lambda w: f"w={int(w)}"),
        categories=["w=3", "w=4"],
        ordered=True
    )

    # Combine Variant and Window Size into a single unique configuration string
    df['Config'] = df['Variant'].astype(str) + " " + df['Window Size'].astype(str)

    # Keep only completed density/configuration cells for fair curves.
    pre_filter_len = len(df)
    run_counts = df.groupby(['agentNum', 'window_size', 'Variant']).size().reset_index(name='run_count')
    valid_configs = run_counts[run_counts['run_count'] == target_scen_count][['agentNum', 'window_size', 'Variant']]
    df = pd.merge(df, valid_configs, on=['agentNum', 'window_size', 'Variant'], how='inner')

    print(f" MD-PIBT filter complete for {target_map}: Retained {len(df)}/{pre_filter_len} rows.")

    return df

def large_ablation_sanitize_epibt_csv(csv_path, target_map, target_scen_count=10):
    """Read large-agent EPIBT rows and align columns with MDPIBT ablation data."""
    if not os.path.exists(csv_path):
        print(f" File not found: {csv_path}")
        return pd.DataFrame()

    print(f" Sanitizing EPIBT Data from {csv_path} for map '{target_map}'...")
    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python', quoting=3)

    # Remove duplicate headers
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    # Map boolean success strings
    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({
            'true': 1, '1': 1, '1.0': 1, 'yes': 1,
            'false': 0, '0': 0, '0.0': 0, 'no': 0
        })

    # Clean up map names
    if 'mapFile' in df.columns:
        df['map_name'] = df['mapFile'].apply(lambda x: str(x).replace('\\', '/').split('/')[-1].replace('.map', ''))

    # Rename 'cost' to 'total_cost' to align with MD-PIBT formats
    if 'cost' in df.columns and 'total_cost' not in df.columns:
        df.rename(columns={'cost': 'total_cost'}, inplace=True)

    # Force strict numerical types
    numeric_cols = ['agentNum', 'window_size', 'total_cost', 'makespan', 'runtime']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Calculate Average Cost Per Agent
    if 'total_cost' in df.columns and 'agentNum' in df.columns:
        df['avg_cost_per_agent'] = df['total_cost'] / df['agentNum']

    # Drop garbage
    df = df.dropna(subset=['agentNum', 'window_size', 'success', 'map_name'])

    df['agentNum'] = df['agentNum'].astype(int)
    df['window_size'] = df['window_size'].astype(int)
    df['success'] = df['success'].astype(int)

    # STRICT FILTER: Target Map, Window Sizes (3, 4)
    df = df[df['map_name'] == target_map]
    df = df[df['window_size'].isin([3, 4])]

    # Set Variant for EPIBT
    df['Variant'] = "EPIBT"

    # Format Window Size for Plotting
    df['Window Size'] = pd.Categorical(
        df['window_size'].apply(lambda w: f"w={int(w)}"),
        categories=["w=3", "w=4"],
        ordered=True
    )

    # Combine Variant and Window Size into a single unique configuration string
    df['Config'] = df['Variant'].astype(str) + " " + df['Window Size'].astype(str)

    # STRICT FILTER: Only keep configurations that have completed exactly `target_scen_count` scenarios
    pre_filter_len = len(df)
    run_counts = df.groupby(['agentNum', 'window_size', 'Variant']).size().reset_index(name='run_count')
    valid_configs = run_counts[run_counts['run_count'] == target_scen_count][['agentNum', 'window_size', 'Variant']]
    df = pd.merge(df, valid_configs, on=['agentNum', 'window_size', 'Variant'], how='inner')

    print(f" EPIBT filter complete for {target_map}: Retained {len(df)}/{pre_filter_len} rows.")

    return df

def large_ablation_get_agent_metrics(row):
    """Dynamically calculates the (Small, Large) agent tuple based on map config."""
    map_name = row['map_name']
    config = BIG_AGENT_MAP_CONFIGS.get(map_name)

    agent_num = int(row['agentNum'])
    increment = config['increment']

    mult = agent_num // increment if agent_num % increment == 0 else round(agent_num / increment)

    large = config['large'] * mult
    small = config['small'] * mult

    if mult == 0:
        small = agent_num
        large = 0

    return pd.Series({'step_mult': mult, 'x_tuple': f"({small}, {large})"})

def large_ablation_analyze_and_plot_combined(df, target_map, ci_val, outdir):
    print(f" PHASE 2: Plotting Combined w=3 & w=4 Ablation for {target_map}...")

    precalculated_lower_bounds = load_large_precalculated_lower_bounds()
    df[['step_mult', 'x_tuple']] = df.apply(large_ablation_get_agent_metrics, axis=1)

    df[['cost_lb', 'makespan_lb']] = df.apply(lambda row: large_ablation_get_lower_bounds(row, precalculated_lower_bounds), axis=1)
    df['normalized_cost'] = df['total_cost'] / df['cost_lb']
    df['normalized_makespan'] = df['makespan'] / df['makespan_lb']

    tuple_order = df.sort_values(by=['step_mult', 'x_tuple'])['x_tuple'].unique()
    df['x_tuple'] = pd.Categorical(df['x_tuple'], categories=tuple_order, ordered=True)

    # Master Order for configurations
    config_order = [
        'EPIBT w=3', 'EPIBT w=4',
        'MD-PIBT (C=1) w=3', 'MD-PIBT (C=1) w=4',
        'MD-PIBT (C=2) w=3', 'MD-PIBT (C=2) w=4',
        'MD-PIBT (C=4) w=3', 'MD-PIBT (C=4) w=4',
        'MD-PIBT (C=8) w=3', 'MD-PIBT (C=8) w=4',
        r'MD-PIBT (C=$\infty$) w=3', r'MD-PIBT (C=$\infty$) w=4'
    ]
    df['Config'] = pd.Categorical(df['Config'], categories=config_order, ordered=True)

    palette = {
        'EPIBT w=3': '#000000', 'EPIBT w=4': '#8a8a8a',
        'MD-PIBT (C=1) w=3': '#e66100', 'MD-PIBT (C=1) w=4': '#ffb000',
        'MD-PIBT (C=2) w=3': '#8c0000', 'MD-PIBT (C=2) w=4': '#ff3333',
        'MD-PIBT (C=4) w=3': '#004d00', 'MD-PIBT (C=4) w=4': '#00ff00',
        'MD-PIBT (C=8) w=3': '#000080', 'MD-PIBT (C=8) w=4': '#33ccff',
        r'MD-PIBT (C=$\infty$) w=3': '#4b0082', r'MD-PIBT (C=$\infty$) w=4': '#ff00ff',
    }

    markers = {
        'EPIBT w=3': 's', 'EPIBT w=4': 's',
        'MD-PIBT (C=1) w=3': 'P', 'MD-PIBT (C=1) w=4': 'P',
        'MD-PIBT (C=2) w=3': 'o', 'MD-PIBT (C=2) w=4': 'o',
        'MD-PIBT (C=4) w=3': '^', 'MD-PIBT (C=4) w=4': '^',
        'MD-PIBT (C=8) w=3': 'D', 'MD-PIBT (C=8) w=4': 'D',
        r'MD-PIBT (C=$\infty$) w=3': 'v', r'MD-PIBT (C=$\infty$) w=4': 'v',
    }

    available_configs = [c for c in config_order if c in df['Config'].unique()]

    metrics = [
        ('success', 'Success Rate'),
        ('normalized_cost', 'Sum-of-Costs / LB'),
        ('normalized_makespan', 'Makespan / LB'),
        ('runtime', 'Runtime (s)')
    ]

    os.makedirs(outdir, exist_ok=True)

    x_col = 'x_tuple'

    for col, ylabel in metrics:
        plot_df = df

        if col in ['normalized_cost', 'normalized_makespan', 'runtime']:
            plot_df = df[df['success'] == 1]

        if col in plot_df.columns and not plot_df[col].isna().all():
            fig, ax = plt.subplots(figsize=(12, 7))

            if col == 'success':
                current_ci = None
            else:
                current_ci = ('ci', 95) if ci_val <= 0 else ('ci', ci_val)

            sns.lineplot(
                data=plot_df, x=x_col, y=col, hue='Config', style='Config',
                ax=ax,
                linewidth=3.5,
                palette=palette,
                hue_order=available_configs,
                style_order=available_configs,
                markers=markers,
                dashes=False,
                errorbar=current_ci,
                zorder=2
            )

            for i, line in enumerate(ax.lines):
                if i < len(available_configs):
                    config_name = available_configs[i]
                    is_w4 = 'w=4' in config_name

                    line_color = line.get_color()
                    line.set_markerfacecolor('white')
                    line.set_markeredgecolor(line_color)
                    line.set_markeredgewidth(3.5)

                    line.set_zorder(3 if is_w4 else 4)
                    line.set_markersize(40 if is_w4 else 26)

            ax.set_ylabel(ylabel, fontsize=LARGE_ABLATION_AXIS_LABEL_FONTSIZE, labelpad=0)
            ax.set_xlabel('Number of Agents', fontsize=LARGE_ABLATION_AXIS_LABEL_FONTSIZE, labelpad=0)
            ax.tick_params(axis='y', which='major', labelsize=LARGE_ABLATION_TICK_FONTSIZE)

            ax.tick_params(axis='x', which='major', labelsize=LARGE_ABLATION_TICK_FONTSIZE, rotation=0)

            if target_map == "random-128-128":
                for label in ax.xaxis.get_ticklabels():
                    text = label.get_text()
                    try:
                        small_count = int(text.strip('()').split(',')[0])
                        if small_count % 200 != 0 or small_count == 0:
                            label.set_visible(False)
                    except ValueError:
                        pass
            else:
                for i, label in enumerate(ax.xaxis.get_ticklabels()):
                    if i % 2 != 0:
                        label.set_visible(False)

            if col == 'success':
                ax.set_ylim(-0.05, 1.05)
            elif col in ['normalized_cost', 'normalized_makespan']:
                ax.set_ylim(bottom=1.0)
                # Force 1.0 to visually appear as a tick mark if matplotlib skips it
                ticks = list(ax.get_yticks())
                if 1.0 not in ticks:
                    ticks.append(1.0)
                    # Filter out ticks that might be generated below 1.0 due to padding
                    ticks = [t for t in ticks if t >= 1.0]
                    ax.set_yticks(sorted(list(set(ticks))))

            if ax.get_legend():
                ax.get_legend().remove()

            plt.tight_layout()

            filename_suffix = col
            if col == 'normalized_cost':
                filename_suffix = 'avg_cost_per_agent'
            elif col == 'normalized_makespan':
                filename_suffix = 'makespan'

            main_filename = os.path.join(outdir, f'{target_map}_ablation_{filename_suffix}.pdf')
            apply_axis_and_legend_text_weight(fig)
            plt.savefig(main_filename, format='pdf', dpi=300, bbox_inches='tight')
            plt.close(fig)
            print(f" Saved plot to {main_filename}")

def large_ablation_clear_analyze_and_plot_combined(df, target_map, ci_val, outdir):
    """Plot only EPIBT and the C=infinity MDPIBT settings for the reduced view."""
    print(f" PHASE 2: Plotting Clear Combined w=3 & w=4 Ablation for {target_map}...")

    precalculated_lower_bounds = load_large_precalculated_lower_bounds()
    df[['step_mult', 'x_tuple']] = df.apply(large_ablation_get_agent_metrics, axis=1)

    df[['cost_lb', 'makespan_lb']] = df.apply(lambda row: large_ablation_get_lower_bounds(row, precalculated_lower_bounds), axis=1)
    df['normalized_cost'] = df['total_cost'] / df['cost_lb']
    df['normalized_makespan'] = df['makespan'] / df['makespan_lb']

    tuple_order = df.sort_values(by=['step_mult', 'x_tuple'])['x_tuple'].unique()
    df['x_tuple'] = pd.Categorical(df['x_tuple'], categories=tuple_order, ordered=True)

    config_order = [
        'EPIBT w=3', 'EPIBT w=4',
        r'MD-PIBT (C=$\infty$) w=3', r'MD-PIBT (C=$\infty$) w=4'
    ]
    # The reduced figure is for the main comparison; the full ablation remains elsewhere.
    df = df[df['Config'].isin(config_order)].copy()
    df['Config'] = pd.Categorical(df['Config'], categories=config_order, ordered=True)

    palette = {
        'EPIBT w=3': '#000000', 'EPIBT w=4': '#8a8a8a',
        r'MD-PIBT (C=$\infty$) w=3': '#4b0082', r'MD-PIBT (C=$\infty$) w=4': '#ff00ff',
    }

    markers = {
        'EPIBT w=3': 's', 'EPIBT w=4': 's',
        r'MD-PIBT (C=$\infty$) w=3': 'v', r'MD-PIBT (C=$\infty$) w=4': 'v',
    }

    available_configs = [c for c in config_order if c in df['Config'].unique()]

    metrics = [
        ('success', 'Success Rate'),
        ('normalized_cost', 'Sum-of-Costs / LB'),
        ('normalized_makespan', 'Makespan / LB'),
        ('runtime', 'Runtime (s)')
    ]

    os.makedirs(outdir, exist_ok=True)
    x_col = 'x_tuple'

    for col, ylabel in metrics:
        plot_df = df

        if col in ['normalized_cost', 'normalized_makespan', 'runtime']:
            plot_df = df[df['success'] == 1]

        if col in plot_df.columns and not plot_df[col].isna().all():
            fig, ax = plt.subplots(figsize=(12, 7))

            if col == 'success':
                current_ci = None
            else:
                current_ci = ('ci', 95) if ci_val <= 0 else ('ci', ci_val)

            sns.lineplot(
                data=plot_df, x=x_col, y=col, hue='Config', style='Config',
                ax=ax,
                linewidth=3.5,
                palette=palette,
                hue_order=available_configs,
                style_order=available_configs,
                markers=markers,
                dashes=False,
                errorbar=current_ci,
                zorder=2
            )

            for i, line in enumerate(ax.lines):
                if i < len(available_configs):
                    config_name = available_configs[i]
                    is_w4 = 'w=4' in config_name

                    line_color = line.get_color()
                    line.set_markerfacecolor('white')
                    line.set_markeredgecolor(line_color)
                    line.set_markeredgewidth(3.5)

                    line.set_zorder(3 if is_w4 else 4)
                    line.set_markersize(40 if is_w4 else 26)

            ax.set_ylabel(ylabel, fontsize=LARGE_ABLATION_AXIS_LABEL_FONTSIZE, labelpad=0)
            ax.set_xlabel('Number of Agents', fontsize=LARGE_ABLATION_AXIS_LABEL_FONTSIZE, labelpad=0)
            ax.tick_params(axis='y', which='major', labelsize=LARGE_ABLATION_TICK_FONTSIZE)
            ax.tick_params(axis='x', which='major', labelsize=LARGE_ABLATION_TICK_FONTSIZE, rotation=0)

            if target_map == "random-128-128":
                for label in ax.xaxis.get_ticklabels():
                    text = label.get_text()
                    try:
                        small_count = int(text.strip('()').split(',')[0])
                        if small_count % 200 != 0 or small_count == 0:
                            label.set_visible(False)
                    except ValueError:
                        pass
            else:
                for i, label in enumerate(ax.xaxis.get_ticklabels()):
                    if i % 2 != 0:
                        label.set_visible(False)

            if col == 'success':
                ax.set_ylim(-0.05, 1.05)
            elif col in ['normalized_cost', 'normalized_makespan']:
                ax.set_ylim(bottom=1.0)
                ticks = list(ax.get_yticks())
                if 1.0 not in ticks:
                    ticks.append(1.0)
                    ticks = [t for t in ticks if t >= 1.0]
                    ax.set_yticks(sorted(list(set(ticks))))

            if ax.get_legend():
                ax.get_legend().remove()

            plt.tight_layout()

            filename_suffix = col
            if col == 'normalized_cost':
                filename_suffix = 'avg_cost_per_agent'
            elif col == 'normalized_makespan':
                filename_suffix = 'makespan'

            main_filename = os.path.join(outdir, f'{target_map}_ablation_{filename_suffix}_reduced.pdf')
            apply_axis_and_legend_text_weight(fig)
            plt.savefig(main_filename, format='pdf', dpi=300, bbox_inches='tight')
            plt.close(fig)
            print(f" Saved plot to {main_filename}")

def large_ablation_create_universal_legend(outdir):
    print(" Generating universal standalone legend...")

    legend_fig, legend_ax = plt.subplots(figsize=(36, 5))
    legend_ax.axis('off')

    variant_order = ['EPIBT', 'MD-PIBT (C=1)', 'MD-PIBT (C=2)', 'MD-PIBT (C=4)', 'MD-PIBT (C=8)', r'MD-PIBT (C=$\infty$)']

    palette = {
        'EPIBT w=3': '#000000', 'EPIBT w=4': '#8a8a8a',
        'MD-PIBT (C=1) w=3': '#e66100', 'MD-PIBT (C=1) w=4': '#ffb000',
        'MD-PIBT (C=2) w=3': '#8c0000', 'MD-PIBT (C=2) w=4': '#ff3333',
        'MD-PIBT (C=4) w=3': '#004d00', 'MD-PIBT (C=4) w=4': '#00ff00',
        'MD-PIBT (C=8) w=3': '#000080', 'MD-PIBT (C=8) w=4': '#33ccff',
        r'MD-PIBT (C=$\infty$) w=3': '#4b0082', r'MD-PIBT (C=$\infty$) w=4': '#ff00ff',
    }

    markers = {
        'EPIBT w=3': 's', 'EPIBT w=4': 's',
        'MD-PIBT (C=1) w=3': 'P', 'MD-PIBT (C=1) w=4': 'P',
        'MD-PIBT (C=2) w=3': 'o', 'MD-PIBT (C=2) w=4': 'o',
        'MD-PIBT (C=4) w=3': '^', 'MD-PIBT (C=4) w=4': '^',
        'MD-PIBT (C=8) w=3': 'D', 'MD-PIBT (C=8) w=4': 'D',
        r'MD-PIBT (C=$\infty$) w=3': 'v', r'MD-PIBT (C=$\infty$) w=4': 'v',
    }

    handles = []

    for v in variant_order:
        for w_val in ['w=3', 'w=4']:
            config_name = f"{v} {w_val}"
            c = palette[config_name]
            marker = markers[config_name]

            ms = 20 if w_val == 'w=4' else 14

            w_num = w_val.replace('w=', '')

            if v == 'EPIBT':
                label_text = f"EPIBT (w={w_num})"
            else:
                c_val = v.split('=')[1].replace(')', '')
                label_text = f"MD-PIBT (w={w_num}, C={c_val})"

            handles.append(Line2D(
                [0], [0],
                color=c,
                lw=3.5,
                linestyle='-',
                marker=marker,
                markerfacecolor='white',
                markeredgewidth=3,
                markersize=ms,
                label=label_text
            ))

    leg = legend_ax.legend(
        handles=handles,
        loc='center',
        ncol=len(variant_order),
        frameon=True,
        fontsize=LARGE_ABLATION_LEGEND_FONTSIZE,
        handlelength=3.5,
        columnspacing=1.5
    )

    os.makedirs(outdir, exist_ok=True)
    legend_filename = os.path.join(outdir, 'Universal_Combined_Ablation_Legend.pdf')

    apply_legend_text_weight(leg)
    legend_fig.canvas.draw()
    bbox = leg.get_window_extent().transformed(legend_fig.dpi_scale_trans.inverted())

    legend_fig.savefig(legend_filename, format='pdf', dpi=300, bbox_inches=bbox, pad_inches=0.0)
    plt.close(legend_fig)
    print(f" Universal legend saved to {legend_filename}")

LARGE_ABLATION_CLEAR_CONFIGS = [
    'EPIBT w=3',
    'EPIBT w=4',
    r'MD-PIBT (C=$\infty$) w=3',
    r'MD-PIBT (C=$\infty$) w=4'
]

def large_ablation_create_clear_legend(outdir):
    print(" Generating clear standalone legend...")

    legend_fig, legend_ax = plt.subplots(figsize=(24, 5))
    legend_ax.axis('off')

    palette = {
        'EPIBT w=3': '#000000',
        'EPIBT w=4': '#8a8a8a',
        r'MD-PIBT (C=$\infty$) w=3': '#4b0082',
        r'MD-PIBT (C=$\infty$) w=4': '#ff00ff',
    }

    markers = {
        'EPIBT w=3': 's',
        'EPIBT w=4': 's',
        r'MD-PIBT (C=$\infty$) w=3': 'v',
        r'MD-PIBT (C=$\infty$) w=4': 'v',
    }

    handles = []

    for config_name in LARGE_ABLATION_CLEAR_CONFIGS:
        w_val = 'w=4' if 'w=4' in config_name else 'w=3'
        ms = (20 if w_val == 'w=4' else 14) * LARGE_ABLATION_CLEAR_LEGEND_SCALE
        if config_name.startswith('EPIBT'):
            label_text = f"EPIBT ({w_val})"
        else:
            label_text = f"MD-PIBT ({w_val}, C=$\\infty$)"

        handles.append(Line2D(
            [0], [0],
            color=palette[config_name],
            lw=3.5 * LARGE_ABLATION_CLEAR_LEGEND_SCALE,
            linestyle='-',
            marker=markers[config_name],
            markerfacecolor='white',
            markeredgewidth=3 * LARGE_ABLATION_CLEAR_LEGEND_SCALE,
            markersize=ms,
            label=label_text
        ))

    leg = legend_ax.legend(
        handles=handles,
        loc='center',
        ncol=len(LARGE_ABLATION_CLEAR_CONFIGS),
        frameon=True,
        fontsize=LARGE_ABLATION_CLEAR_LEGEND_FONTSIZE,
        handlelength=3.5 * LARGE_ABLATION_CLEAR_LEGEND_SCALE,
        columnspacing=1.5 * LARGE_ABLATION_CLEAR_LEGEND_SCALE
    )

    os.makedirs(outdir, exist_ok=True)
    legend_filename = os.path.join(outdir, 'Universal_Combined_Ablation_Legend_reduced.pdf')

    apply_legend_text_weight(leg)
    legend_fig.canvas.draw()
    bbox = leg.get_window_extent().transformed(legend_fig.dpi_scale_trans.inverted())

    legend_fig.savefig(legend_filename, format='pdf', dpi=300, bbox_inches=bbox, pad_inches=0.0)
    plt.close(legend_fig)
    print(f" Clear universal legend saved to {legend_filename}")

LARGE_BUMP_MAP_CONFIGS = {
    "maze-128-128-10": {"increment": 104, "L_base": 4},
    "empty-64-64": {"increment": 104, "L_base": 4},
    "random-128-128": {"increment": 106, "L_base": 6},
    "room-128-128": {"increment": 106, "L_base": 6}
}

def large_bumps_get_density_mult(row):
    """Returns the integer multiplier (1, 2, 3...)"""
    map_name = row['map_name']
    agent_num = row['agentNum']
    if map_name in LARGE_BUMP_MAP_CONFIGS:
        inc = LARGE_BUMP_MAP_CONFIGS[map_name]['increment']
        return max(1, int(round(agent_num / inc)))
    return 1

def large_bumps_plot_bump_distributions_by_density(csv_path, outdir):
    if not os.path.exists(csv_path):
        print(f" Error: File not found at {csv_path}")
        return

    df = pd.read_csv(csv_path, dtype=str, on_bad_lines='skip', engine='python')
    header_mask = df['agentNum'].str.strip() == 'agentNum'
    if header_mask.sum() > 0:
        df = df[~header_mask]

    df['map_name'] = df['mapFile'].apply(lambda x: str(x).replace('\\', '/').split('/')[-1].replace('.map', ''))
    df['agentNum'] = pd.to_numeric(df['agentNum'], errors='coerce').fillna(0).astype(int)

    if 'success' in df.columns:
        df['success'] = df['success'].astype(str).str.strip().str.lower().map({'true': 1, '1': 1, 'false': 0, '0': 0})
        df = df[df['success'] == 1]

    df['Multiplier'] = df.apply(large_bumps_get_density_mult, axis=1)

    aggregated_data = []
    for (map_name, w_size, mult), group in df.groupby(['map_name', 'window_size', 'Multiplier']):
        total_bumps_counter = Counter()
        for stat_str in group['bump_stats']:
            if pd.isna(stat_str): continue
            try:
                stat_dict = ast.literal_eval(stat_str.strip().strip('"').strip("'"))
                total_bumps_counter.update(stat_dict)
            except: continue

        total_sum = sum(total_bumps_counter.values())
        if total_sum > 0:
            for bump_count, freq in total_bumps_counter.items():
                aggregated_data.append({
                    'Map Name': map_name,
                    'Window Size': f"W={w_size}",
                    'Multiplier': mult,
                    'Bump Count': int(bump_count),
                    'Relative Frequency': freq / total_sum
                })

    plot_df = pd.DataFrame(aggregated_data)
    if plot_df.empty:
        print(" No bump distribution data found.")
        return

    colors = ["#e41a1c", "#ff7f00", "#d4a017", "#4daf4a", "#377eb8", "#984ea3"]
    markers_list = ["o", "s", "^", "D", "v", "p"]

    os.makedirs(outdir, exist_ok=True)

    for (map_name, w_size), group_df in plot_df.groupby(['Map Name', 'Window Size']):
        safe_w_size = w_size.replace(" ", "").replace("=", "")
        fig, ax = plt.subplots(figsize=(12, 6))

        present_mults = sorted(group_df['Multiplier'].unique())

        sns.lineplot(
            data=group_df, x='Bump Count', y='Relative Frequency', hue='Multiplier', style='Multiplier',
            hue_order=present_mults, style_order=present_mults,
            palette=colors[:len(present_mults)],
            markers=markers_list[:len(present_mults)],
            linewidth=3.5, markersize=26, dashes=False, ax=ax
        )

        for line in ax.lines:
            line_color = matplotlib.colors.to_hex(line.get_color())
            line.set_markerfacecolor('white')
            line.set_markeredgecolor(line_color)
            line.set_markeredgewidth(3.5)
            line.set_zorder(10)

        ax.set_yscale('log')
        ax.set_ylim(top=1.0)
        ax.yaxis.set_major_locator(LogLocator(base=10.0, subs=(1.0,), numticks=10))
        ax.yaxis.set_major_formatter(LogFormatterMathtext())

        ax.set_xlabel("No of Dependencies", fontsize=LARGE_BUMP_AXIS_LABEL_FONTSIZE, labelpad=0)
        ax.set_ylabel("Relative Freq", fontsize=LARGE_BUMP_AXIS_LABEL_FONTSIZE, labelpad=0)

        ax.tick_params(axis='both', which='major', labelsize=LARGE_BUMP_TICK_FONTSIZE)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))

        if ax.get_legend(): ax.get_legend().remove()

        plt.tight_layout()
        apply_axis_and_legend_text_weight(fig)
        plt.savefig(os.path.join(outdir, f"bump_dist_{map_name}_{safe_w_size}.pdf"), format='pdf', bbox_inches='tight', pad_inches=0.1)
        plt.close(fig)

    unique_mults = sorted(plot_df['Multiplier'].unique())
    legend_fig, legend_ax = plt.subplots(figsize=(len(unique_mults) * 4.5, 3.5))
    legend_ax.axis('off')

    legend_handles = []

    for i, m in enumerate(unique_mults):
        label_text = (
            f"S = {100*m}\n"
            f"L = {4*m} (Maze/Empty)\n"
            f"L = {6*m} (Rand/Room)"
        )

        legend_handles.append(Line2D([0], [0], color=colors[i], lw=4.0,
                                     marker=markers_list[i], markersize=26,
                                     markerfacecolor='white', markeredgecolor=colors[i],
                                     markeredgewidth=3.5, label=label_text))

    # Legend formatting to match previous scripts
    leg = legend_ax.legend(
        handles=legend_handles,
        loc='center',
        ncol=len(unique_mults),
        frameon=True,
        fontsize=LARGE_BUMP_LEGEND_FONTSIZE,
        handlelength=3.5,
        columnspacing=1.5,
        labelspacing=1.2
    )

    legend_filename = os.path.join(outdir, 'bump_distributions_legend.pdf')

    # Calculate exact legend bounds to strip all whitespace
    apply_legend_text_weight(leg)
    legend_fig.canvas.draw()
    bbox = leg.get_window_extent().transformed(legend_fig.dpi_scale_trans.inverted())

    legend_fig.savefig(legend_filename, format='pdf', dpi=300, bbox_inches=bbox, pad_inches=0.0)
    plt.close(legend_fig)
    print(" All plots and bigger universal legend saved.")

def normalize_passthrough(args):
    if args and args[0] == "--":
        return args[1:]
    return args

def run_small_baseline(args):
    """Generate small-agent MDPIBT/EPIBT/PIBT lower-bound comparison plots."""
    parser = argparse.ArgumentParser(description="Plot MD-PIBT Baseline Comparisons")
    parser.add_argument("--maps", nargs="+", type=str, default=SMALL_BASELINE_TARGET_LB_MAPS)
    parser.add_argument("--ablation_csv", type=str, default=MDPIBT_SMALL_RESULTS_CSV)
    parser.add_argument("--epibt_csv", type=str, default=EPIBT_SMALL_RESULTS_CSV)
    parser.add_argument("--pibt_csv", type=str, default=PIBT_SMALL_RESULTS_CSV)
    parser.add_argument("--scens", type=int, default=25)
    parser.add_argument("--outdir", type=str, default=os.path.join(PLOTS_DIR, "small", "baseline"))
    parsed = parser.parse_args(normalize_passthrough(args))

    ablation_df = small_baseline_sanitize_ablation_csv(parsed.ablation_csv)
    if ablation_df is not None:
        for target_map in parsed.maps:
            map_ablation_df = ablation_df[ablation_df['map_name'] == target_map].copy()
            if map_ablation_df.empty: continue
            epibt_df = small_baseline_load_and_sanitize_epibt(parsed.epibt_csv, target_map)
            pibt_df = small_baseline_load_and_sanitize_pibt(parsed.pibt_csv, target_map)
            small_baseline_analyze_and_plot(map_ablation_df, epibt_df, pibt_df, target_map, parsed.outdir, target_scen_count=parsed.scens)
        small_baseline_create_universal_legend(parsed.outdir)

def run_small_ablation(args):
    """Generate the small-agent MDPIBT ablation grid for one parameter."""
    parser = argparse.ArgumentParser(description="Plot MD-PIBT Ablations")
    parser.add_argument("--csv", type=str, default=MDPIBT_SMALL_ABLATION_CSV, help="Path to the ablation CSV file")
    parser.add_argument("--epibt_csv", type=str, default=EPIBT_SMALL_RESULTS_CSV, help="Path to the EPIBT baseline CSV file")
    parser.add_argument("--ablate", type=str, default="max_replans", choices=["max_replans", "commit_steps", "max_bump_agents"], help="Which parameter to ablate")
    parser.add_argument("--window_size", type=int, default=3, help="Specific window size to isolate for the plot")
    parser.add_argument("--outdir", type=str, default=os.path.join(PLOTS_DIR, "small", "ablation"), help="Output directory for the plot")
    parsed = parser.parse_args(normalize_passthrough(args))

    df_main = small_ablation_sanitize_csv(parsed.csv, parsed.ablate)

    fallback_dir = os.path.dirname(parsed.csv) if os.path.dirname(parsed.csv) else "."
    df_epibt = small_ablation_load_epibt_baseline(parsed.epibt_csv, fallback_dir, target_window_size=parsed.window_size)

    if not df_main.empty:
        small_ablation_plot(df_main, df_epibt, ablate_col=parsed.ablate, target_window_size=parsed.window_size, output_dir=parsed.outdir)

def run_large_comparison(args):
    """Generate large-agent MDPIBT vs EPIBT comparison plots."""
    parser = argparse.ArgumentParser(description="Plot MDPIBT vs EPIBT Benchmark Results")
    parser.add_argument("--maps", nargs="+", type=str, default=list(BIG_AGENT_MAP_CONFIGS.keys()), help="List of maps to parse and plot. Defaults to all maps.")
    parser.add_argument("--mdpibt_csv", type=str, default=MDPIBT_LARGE_RESULTS_CSV, help="Path to the MDPIBT results CSV file.")
    parser.add_argument("--epibt_csv", type=str, default=EPIBT_LARGE_RESULTS_CSV, help="Path to the EPIBT results CSV file.")
    parser.add_argument("--ci", type=int, default=0, help="Confidence interval percentage (e.g., 95). Set to 0 to hide error bands.")
    parser.add_argument("--outdir", type=str, default=os.path.join(PLOTS_DIR, "large", "comparison"), help="Directory to save the generated plot images.")
    parsed = parser.parse_args(normalize_passthrough(args))

    for target_map in parsed.maps:
        if target_map not in BIG_AGENT_MAP_CONFIGS:
            print(f" Skipping unknown map: {target_map}. Valid options are: {list(BIG_AGENT_MAP_CONFIGS.keys())}")
            continue

        print(f"\n{'='*50}\nProcessing Map: {target_map}\n{'='*50}")

        mdpibt_df = large_comparison_sanitize_mdpibt_csv(parsed.mdpibt_csv, target_map, target_scen_count=10)
        epibt_df = large_comparison_sanitize_epibt_csv(parsed.epibt_csv, target_map, target_scen_count=10)

        # Combine the dataframes together
        combined_df = pd.concat([mdpibt_df, epibt_df], ignore_index=True)

        if not combined_df.empty:
            large_comparison_analyze_and_plot(combined_df, target_map, parsed.ci, parsed.outdir)
        else:
            print(f" Could not proceed with plotting. No valid data found for {target_map}.")

def run_large_ablation(args):
    """Generate full large-agent ablation plots and their standalone legend."""
    parser = argparse.ArgumentParser(description="Plot MD-PIBT and EPIBT Ablation Benchmark Results")
    parser.add_argument("--maps", nargs="+", type=str, default=["random-128-128", "empty-64-64", "maze-128-128-10", "room-128-128"])
    parser.add_argument("--csv", type=str, default=MDPIBT_LARGE_RESULTS_CSV)
    parser.add_argument("--csv2", type=str, default=EPIBT_LARGE_RESULTS_CSV, help="Path to EPIBT results CSV")
    parser.add_argument("--ci", type=int, default=0)
    parser.add_argument("--scens", type=int, default=10)
    parser.add_argument("--outdir", type=str, default=os.path.join(PLOTS_DIR, "large", "ablation"))
    parsed = parser.parse_args(normalize_passthrough(args))

    for target_map in parsed.maps:
        if target_map not in BIG_AGENT_MAP_CONFIGS:
            continue

        md_pibt_df = large_ablation_sanitize_mdpibt_csv(parsed.csv, target_map, target_scen_count=parsed.scens)
        epibt_df = large_ablation_sanitize_epibt_csv(parsed.csv2, target_map, target_scen_count=parsed.scens)

        # Concat datasets
        combined_df = pd.concat([md_pibt_df, epibt_df], ignore_index=True)

        if not combined_df.empty:
            large_ablation_analyze_and_plot_combined(combined_df, target_map, parsed.ci, parsed.outdir)

    large_ablation_create_universal_legend(parsed.outdir)

def run_large_ablation_clear(args):
    """Generate the reduced large-agent ablation plots for the main-paper view."""
    parser = argparse.ArgumentParser(description="Plot clear MD-PIBT vs EPIBT large-agent ablation results")
    parser.add_argument("--maps", nargs="+", type=str, default=["random-128-128", "empty-64-64", "maze-128-128-10", "room-128-128"])
    parser.add_argument("--csv", type=str, default=MDPIBT_LARGE_RESULTS_CSV)
    parser.add_argument("--csv2", type=str, default=EPIBT_LARGE_RESULTS_CSV, help="Path to EPIBT results CSV")
    parser.add_argument("--ci", type=int, default=0)
    parser.add_argument("--scens", type=int, default=10)
    parser.add_argument("--outdir", type=str, default=os.path.join(PLOTS_DIR, "large", "ablation_clear"))
    parsed = parser.parse_args(normalize_passthrough(args))

    for target_map in parsed.maps:
        if target_map not in BIG_AGENT_MAP_CONFIGS:
            continue

        md_pibt_df = large_ablation_sanitize_mdpibt_csv(parsed.csv, target_map, target_scen_count=parsed.scens)
        epibt_df = large_ablation_sanitize_epibt_csv(parsed.csv2, target_map, target_scen_count=parsed.scens)

        combined_df = pd.concat([md_pibt_df, epibt_df], ignore_index=True)

        if not combined_df.empty:
            large_ablation_clear_analyze_and_plot_combined(combined_df, target_map, parsed.ci, parsed.outdir)
        else:
            print(f" No EPIBT/C=inf clear ablation data found for {target_map}.")

    large_ablation_create_clear_legend(parsed.outdir)

def run_large_bumps(args):
    """Generate large-agent bump-count distribution plots."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=str, default=MDPIBT_LARGE_RESULTS_CSV)
    parser.add_argument("--outdir", type=str, default=os.path.join(PLOTS_DIR, "large", "bump_distributions"))
    parsed = parser.parse_args(normalize_passthrough(args))
    large_bumps_plot_bump_distributions_by_density(parsed.csv, parsed.outdir)

def run_small_comparison():
    """Generate the configured small-agent comparison plot."""

    #  CONFIGURATION PARAMETERS
    
    target_map = "room-64-64-8" 
    
    # File Paths 
    ablation_path = MDPIBT_SMALL_RESULTS_CSV
    epibt_path = EPIBT_SMALL_RESULTS_CSV
    pibt_path = PIBT_SMALL_RESULTS_CSV
    pbs_path = "pbs/results.csv"
    output_dir = os.path.join(PLOTS_DIR, "small", "comparison")
    
    # MDPIBT FILTERS (Leave list empty [] to allow ALL values)
    filter_window_sizes = [1]
    filter_max_replans = []
    filter_commit_steps = []              
    filter_max_bump_agents = []
    filter_find_path_strats = []
    filter_parent_selection_strats = []
    filter_allow_replan_l2h = []
    
    # EPIBT BASELINE FILTERS (Leave list empty [] to allow ALL values)
    epibt_filter_window_sizes = [3]
    epibt_filter_revisit_limits = []
    

    ablation_df = sanitize_ablation_csv(ablation_path)
    
    if ablation_df is not None and not ablation_df.empty:
        map_ablation_df = ablation_df[ablation_df['map_name'] == target_map].copy()
        
        # Apply MDPIBT Filters Dynamically
        if filter_window_sizes:
            map_ablation_df = map_ablation_df[map_ablation_df['window_size'].isin(filter_window_sizes)]
        if filter_max_replans:
            map_ablation_df = map_ablation_df[map_ablation_df['max_replans'].isin(filter_max_replans)]
        if filter_commit_steps:
            map_ablation_df = map_ablation_df[map_ablation_df['commit_steps'].isin(filter_commit_steps)]
        if filter_max_bump_agents:
            map_ablation_df = map_ablation_df[map_ablation_df['max_bump_agents'].isin(filter_max_bump_agents)]
        if filter_find_path_strats:
            map_ablation_df = map_ablation_df[map_ablation_df['find_path_strat'].isin(filter_find_path_strats)]
        if filter_parent_selection_strats:
            p_strats = [str(x).replace('.0', '').zfill(2) for x in filter_parent_selection_strats]
            map_ablation_df = map_ablation_df[map_ablation_df['parent_selection_strat'].isin(p_strats)]
        if filter_allow_replan_l2h:
            map_ablation_df = map_ablation_df[map_ablation_df['allow_replan_l2h'].isin(filter_allow_replan_l2h)]
            
        if map_ablation_df.empty:
            print(f" Error: No data found for map '{target_map}' after applying your MDPIBT configuration filters.")
        else:
            # Build dynamic EPIBT label for the graph
            base_label = "Baseline EPIBT"
            label_parts = []
            if epibt_filter_window_sizes:
                label_parts.append(f"W={','.join(map(str, epibt_filter_window_sizes))}")
            if epibt_filter_revisit_limits:
                label_parts.append(f"RL={','.join(map(str, epibt_filter_revisit_limits))}")
                
            if label_parts:
                base_label += f" ({', '.join(label_parts)})"
            
            # Load additional data
            epibt_df = load_and_sanitize_epibt(epibt_path, target_map, epibt_filter_window_sizes, epibt_filter_revisit_limits)
            pibt_df = load_and_sanitize_pibt(pibt_path, target_map)
            pbs_df = load_and_sanitize_pbs(pbs_path, target_map)  
            
            # Load and plot, passing the target_map
            analyze_and_plot(map_ablation_df, epibt_df, pibt_df, pbs_df, target_map, epibt_label=base_label, output_dir=output_dir)
    else:
        print("Could not proceed with plotting because the ablation data is empty or missing.")

def run_all_plots():
    """Run every plotting entry point except lower-bound calculation."""
    run_small_baseline([])
    run_small_comparison()
    run_small_ablation([])
    run_large_comparison([])
    run_large_ablation([])
    run_large_ablation_clear([])
    run_large_bumps([])

def main():
    """Parse plot subcommands and dispatch to the selected plot family."""
    parser = argparse.ArgumentParser(description="Plot MDPIBT, EPIBT, and PIBT results")
    subparsers = parser.add_subparsers(dest="command")

    small_baseline_parser = subparsers.add_parser("small-baseline", help="Run the small-agent lower-bound baseline plot")
    small_baseline_parser.add_argument("plot_args", nargs=argparse.REMAINDER)

    subparsers.add_parser("small-comparison", help="Run the small-agent comparison plot")

    small_ablation_parser = subparsers.add_parser("small-ablation", help="Run the small-agent ablation plot")
    small_ablation_parser.add_argument("plot_args", nargs=argparse.REMAINDER)

    large_comparison_parser = subparsers.add_parser("large-comparison", help="Run the large-agent MDPIBT/EPIBT comparison plot")
    large_comparison_parser.add_argument("plot_args", nargs=argparse.REMAINDER)

    large_ablation_parser = subparsers.add_parser("large-ablation", help="Run the large-agent ablation plots")
    large_ablation_parser.add_argument("plot_args", nargs=argparse.REMAINDER)

    large_ablation_clear_parser = subparsers.add_parser("large-ablation-clear", help="Run the clear large-agent ablation plots")
    large_ablation_clear_parser.add_argument("plot_args", nargs=argparse.REMAINDER)

    large_bumps_parser = subparsers.add_parser("large-bumps", help="Run the large-agent bump distribution plots")
    large_bumps_parser.add_argument("plot_args", nargs=argparse.REMAINDER)

    subparsers.add_parser("all", help="Run all plotting entry points")

    lb_parser = subparsers.add_parser("calculate-lb", help="Calculate large-agent lower bounds")
    lb_parser.add_argument("--map_dir", type=str, default=LARGE_MAP_DIR)
    lb_parser.add_argument("--scen_dir", type=str, default=LARGE_SCEN_DIR)
    lb_parser.add_argument("--output", type=str, default=os.path.join(MDPIBT_LARGE_DIR, "lower_bounds.json"))

    if len(sys.argv) == 1:
        run_small_comparison()
        return

    args = parser.parse_args()
    if args.command == "small-baseline":
        run_small_baseline(args.plot_args)
    elif args.command == "small-comparison":
        run_small_comparison()
    elif args.command == "small-ablation":
        run_small_ablation(args.plot_args)
    elif args.command == "large-comparison":
        run_large_comparison(args.plot_args)
    elif args.command == "large-ablation":
        run_large_ablation(args.plot_args)
    elif args.command == "large-ablation-clear":
        run_large_ablation_clear(args.plot_args)
    elif args.command == "large-bumps":
        run_large_bumps(args.plot_args)
    elif args.command == "all":
        run_all_plots()
    elif args.command == "calculate-lb":
        calculate_large_lower_bounds(args.map_dir, args.scen_dir, args.output)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
