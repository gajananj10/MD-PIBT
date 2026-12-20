"""Aggregate run_variants.sh output (parts/*.jsonl + *.valid.json) into CSV tables.
usage: aggregate.py OUTDIR REF_VARIANT"""
import glob, json, os, sys
import pandas as pd
out, ref = sys.argv[1], sys.argv[2]
rows = []
for f in glob.glob(os.path.join(out, "parts", "*.jsonl")):
    r = json.loads(open(f).readline())
    r["variant"], r["config"] = r["tag"].split("__", 1)
    txt = open(f[:-6] + ".valid.json").read().strip()
    if r.get("error") or not txt:  # crashed run: no solution file; counted as failure, excluded from paired ratios
        r.update(crashed=True, valid=None, success=False)
    else:
        v = json.loads(txt)
        r.update(crashed=False, valid=v["valid"], vertex_conflicts=v["vertex_conflicts"], edge_conflicts=v["edge_conflicts"])
    rows.append(r)
d = pd.DataFrame(rows)
d.to_csv(os.path.join(out, "raw_runs.csv"), index=False)
crash = d.groupby("variant")["crashed"].sum()
d = d[~d.crashed].fillna(0)
cols = ["success", "valid", "flowtime", "makespan", "agents_at_goal", "forced_wait_agent_windows", "fallbacks",
        "replan_requests", "invalidated_agents", "invalidated_planned", "preserved_plans", "stashed",
        "candidate_list_builds", "candidate_list_rebuilds", "cache_hits", "candidate_evals", "bump_checks",
        "restore_checks", "collision_checks_total", "fbp_calls", "cleanup_node_ops",
        "t_enumerate", "t_find_best_path", "t_restore", "t_winPIBTPro"]
cols = [c for c in cols if c in d]
summary = d.groupby("variant")[cols].agg(["sum"]).droplevel(1, axis=1)
summary["success_completed"] = d.groupby("variant")["success"].sum()
summary["n_completed"] = d.groupby("variant").size()
summary["n_crashed"] = crash
summary["n_valid"] = d.groupby("variant")["valid"].sum()
summary.to_csv(os.path.join(out, "summary_by_variant.csv"))
# paired ratios vs reference (same config)
piv = d.pivot_table(index="config", columns="variant", values=["t_winPIBTPro", "fbp_calls", "candidate_evals",
                    "candidate_list_builds", "flowtime", "makespan"], aggfunc="first")
rat = {}
for m in ["t_winPIBTPro", "fbp_calls", "candidate_evals", "candidate_list_builds", "flowtime", "makespan"]:
    for v in d.variant.unique():
        if v != ref:
            rat[(m, v)] = (piv[(m, v)] / piv[(m, ref)])
rat = pd.DataFrame(rat)
rat.to_csv(os.path.join(out, "paired_ratios_vs_" + ref + ".csv"))
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print(summary.T.to_string())
print("\nGeometric-mean paired ratio vs", ref)
import numpy as np
print(np.exp(np.log(rat.astype(float)).mean()).unstack().to_string())
