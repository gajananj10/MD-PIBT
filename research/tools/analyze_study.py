"""Analysis of the controlled comparison study (S1 outcomes, S2 paired windows, S3 serial timing).

Outputs (results/study/analysis/):
  s1_runs.csv                 one row per S1 run (raw, incl. crashed runs)
  s1_summary.csv              per setting x variant: success, validity, liveness failures, effort sums
  s1_by_density.csv           per setting x map x N x variant: success count
  s1_paired_outcomes.csv      per setting x variant: paired (same config) flowtime/makespan ratios + Wilcoxon
  s2_run_level.csv            per run (setting, driver, config) x variant: summed per-window effort and quality
  s2_paired_effects.csv       per setting x driver x variant: geometric-mean ratio vs orig on identical inputs,
                              bootstrap 95% CI over runs, share of windows with a different plan
  s2_windows_by_activity.csv  effort ratio split by windows where restoration acted vs did not
  s3_timing.csv               per setting x config x variant: median / min / max over repetitions
  s3_paired_runtime.csv       per setting x variant: geometric-mean runtime ratio vs orig + bootstrap CI
  s3_determinism.csv          solution hash agreement between S3 (uninstrumented) and S1 (instrumented)
  figures/*.png
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats as sst

STUDY = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "results", "study")
OUT = os.path.join(STUDY, "analysis"); FIG = os.path.join(OUT, "figures")
os.makedirs(FIG, exist_ok=True)
VARS = ["orig", "cache", "restore", "combo"]
V1 = ["restore_v1", "combo_v1"]  # archived cascade policy (R0-R4), see formal doc §6
LABEL = {"orig": "Original", "cache": "Cache only", "restore": "Restoration only (rooted)",
         "combo": "Restoration (rooted) + cache", "restore_v1": "Restoration v1 (cascade)",
         "combo_v1": "Restoration v1 (cascade) + cache"}
COLOR = {"orig": "#257de0", "cache": "#f47230", "restore": "#00b894", "combo": "#f2a600"}  # validated default slots 1-4
SETTING = {1: "standard (max_bump_agents=1)", 1000: "multi-dependency stress (max_bump_agents=1000)"}
RNG = np.random.default_rng(12345)
lines = []


def say(s=""):
    print(s); lines.append(s)


def boot_gmean_ci(x, n=5000):
    x = np.log(np.asarray(x, float)); x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    bs = RNG.choice(x, (n, len(x))).mean(axis=1)
    return float(np.exp(x.mean())), float(np.exp(np.quantile(bs, .025))), float(np.exp(np.quantile(bs, .975)))


def cfg_of(tag):
    v, c = tag.split("__", 1)
    return v, c


# ------------------------------------------------------------------ S1
def load_s1():
    rows = []
    for B in (1, 1000):
        files = [(f, "") for f in glob.glob(os.path.join(STUDY, f"s1_b{B}", "parts", "*.jsonl"))]
        files += [(f, "_v1") for f in glob.glob(os.path.join(STUDY, f"s1_b{B}_v1cascade", "parts", "*.jsonl"))]
        for f, suffix in files:
            r = json.loads(open(f).readline()); r["setting"] = B
            r["variant"], r["config"] = cfg_of(r["tag"]); r["variant"] += suffix
            base = f[:-6]
            txt = open(base + ".valid.json").read().strip() if os.path.exists(base + ".valid.json") else ""
            r["crashed"] = bool(r.get("error")) or not txt
            if r["crashed"]:
                r.update(valid=None, success=False)
            else:
                v = json.loads(txt)
                r.update(valid=v["valid"], vertex_conflicts=v["vertex_conflicts"], edge_conflicts=v["edge_conflicts"],
                         illegal_moves=v["illegal_moves"])
            r["sha256"] = open(base + ".sha256").read().strip() if os.path.exists(base + ".sha256") else None
            rows.append(r)
    d = pd.DataFrame(rows)
    d[["mapname", "rest"]] = d.config.str.extract(r"^(.*)_s(\d+_n\d+_b\d+_seed\d+)$")
    d["N"] = d.config.str.extract(r"_n(\d+)_").astype(int)
    d["key"] = d.config.str.replace(r"_b\d+_", "_", regex=True)
    return d


EFFORT = ["fbp_calls", "candidate_evals", "candidate_list_builds", "candidate_list_rebuilds", "cache_hits",
          "replan_requests", "fallbacks", "invalidated_agents", "invalidated_planned", "stashed", "preserved_plans",
          "restore_checks", "collision_checks_total", "windows", "restored_not_in_queue",
          "restored_without_hard_parent", "restore_R5_not_queued", "restore_R1_reservation_conflict",
          "restore_R4_parent_not_planned", "restore_R2_protected_safe_path", "restore_R3_bump_bound"]


def analyze_s1(d):
    say("## S1 end-to-end outcomes (independent trajectories; controlled tie-break; 4 runs in parallel)\n")
    for c in EFFORT:
        if c not in d:
            d[c] = 0
    d[EFFORT] = d[EFFORT].fillna(0)
    g = d.groupby(["setting", "variant"])
    s = pd.DataFrame({
        "runs": g.size(), "completed": g.apply(lambda x: int((~x.crashed).sum())),
        "liveness_failures": g.crashed.sum(), "valid": g.apply(lambda x: int((x.valid == True).sum())),
        "invalid": g.apply(lambda x: int((x.valid == False).sum())),
        "success": g.success.sum(), **{c: g[c].sum() for c in EFFORT}})
    s.to_csv(os.path.join(OUT, "s1_summary.csv"))
    say(s[["runs", "completed", "liveness_failures", "valid", "invalid", "success", "replan_requests",
           "invalidated_planned", "stashed", "preserved_plans", "candidate_list_builds", "candidate_evals"]].to_markdown())
    say("\nRestoration outcomes (sums; v1 runs that crashed report counters only up to the crash):\n")
    say(s[["stashed", "preserved_plans", "restored_not_in_queue", "restore_R1_reservation_conflict",
           "restore_R4_parent_not_planned", "restore_R5_not_queued", "restore_R2_protected_safe_path",
           "restore_R3_bump_bound"]].to_markdown())
    bd = d.groupby(["setting", "mapname", "N", "variant"]).success.sum().unstack("variant").reindex(columns=VARS + V1)
    bd.to_csv(os.path.join(OUT, "s1_by_density.csv"))
    say("\nSuccess count per density (10 runs each = 5 scenarios x 2 seeds):\n")
    say(bd.to_markdown())
    # paired outcome comparison (same config; trajectories may differ)
    rows = []
    for B in (1, 1000):
        x = d[(d.setting == B) & ~d.crashed]
        piv = x.pivot_table(index="key", columns="variant", values=["flowtime", "makespan", "success", "sha256"],
                            aggfunc="first")
        for v in VARS[1:] + V1:
            if ("flowtime", v) not in piv:
                continue
            ok = piv[("flowtime", v)].notna() & piv[("flowtime", "orig")].notna()
            same = (piv[("sha256", v)] == piv[("sha256", "orig")])[ok]
            r = {"setting": B, "variant": v, "paired_configs": int(ok.sum()),
                 "identical_solution_to_orig": int(same.sum())}
            for m in ("flowtime", "makespan"):
                a, b = piv[(m, "orig")][ok].astype(float), piv[(m, v)][ok].astype(float)
                gm, lo, hi = boot_gmean_ci(b / a)
                diff = (b - a)
                p = sst.wilcoxon(diff).pvalue if (diff != 0).sum() > 0 else 1.0
                r.update({f"{m}_gmean_ratio": gm, f"{m}_ci_lo": lo, f"{m}_ci_hi": hi,
                          f"{m}_better": int((diff < 0).sum()), f"{m}_worse": int((diff > 0).sum()),
                          f"{m}_wilcoxon_p": p})
            sa, sb = piv[("success", "orig")][ok].astype(bool), piv[("success", v)][ok].astype(bool)
            r["success_only_variant"] = int((sb & ~sa).sum()); r["success_only_orig"] = int((sa & ~sb).sum())
            r["success_mcnemar_exact_p"] = (sst.binomtest(r["success_only_variant"], r["success_only_variant"] +
                                            r["success_only_orig"]).pvalue
                                            if r["success_only_variant"] + r["success_only_orig"] > 0 else 1.0)
            rows.append(r)
    po = pd.DataFrame(rows)
    po.to_csv(os.path.join(OUT, "s1_paired_outcomes.csv"), index=False)
    say("\nPaired outcome comparison vs original (same map/scenario/N/seed; ratios are geometric means, 95% bootstrap CI over configs):\n")
    say(po.round(4).to_markdown(index=False))
    return d


# ------------------------------------------------------------------ S2
def load_s2(suffix=""):
    runs = []
    for B in (1, 1000):
        for f in glob.glob(os.path.join(STUDY, f"s2_b{B}{suffix}", "summ", "*.jsonl")):
            s = json.loads(open(f).readline()); s["setting"] = B
            base = f[:-6]
            txt = open(base + ".valid.json").read().strip() if os.path.exists(base + ".valid.json") else ""
            s["valid"] = json.loads(txt)["valid"] if txt else None
            wf = os.path.join(STUDY, f"s2_b{B}{suffix}", "windows", s["tag"] + ".csv.gz")
            w = pd.read_csv(wf) if os.path.exists(wf) else None
            runs.append((s, w))
    return runs


S2M = ["fbp_calls", "candidate_evals", "candidate_list_builds", "collision_checks_total", "replan_requests",
       "invalidated_planned", "preserved_plans", "t_window", "h_end", "n_progress", "n_forced"]


def analyze_s2(runs, label=""):
    say(f"\n## S2 paired-window analysis{label} (all variants plan from the identical window input; driver commits)\n")
    rl = []
    act = []
    sanity = []
    for s, w in runs:
        if w is None:
            continue
        w["error"] = w["error"].fillna("")
        for v in VARS:
            x = w[w.variant == v]
            r = {"setting": s["setting"], "driver": s["driver"], "tag": s["tag"], "variant": v,
                 "run_error": s.get("error"), "valid": s.get("valid"), "windows": len(x),
                 "windows_with_liveness_error": int((x.error != "").sum()),
                 "windows_plan_differs_from_orig": int((~x.same_plan_as_orig.astype(bool)).sum())}
            r.update({m: x[m].sum() for m in S2M})
            rl.append(r)
        sanity.append(int((~w[w.variant == "cache"].same_plan_as_orig.astype(bool)).sum()))
        # split windows by whether restoration acted (preserved_plans>0 in the restore variant)
        piv = w.pivot_table(index="window", columns="variant", values=["candidate_evals", "candidate_list_builds",
                                                                         "preserved_plans", "t_window"], aggfunc="first")
        acted = piv[("preserved_plans", "restore")] > 0
        for flag in (True, False):
            sub = piv[acted == flag]
            act.append({"setting": s["setting"], "driver": s["driver"], "tag": s["tag"], "restoration_acted": flag,
                        "windows": len(sub),
                        **{f"{m}_{v}": sub[(m, v)].sum() for m in ("candidate_evals", "candidate_list_builds", "t_window")
                           for v in ("orig", "restore")}})
    sfx = "_v1cascade" if label else ""
    rl = pd.DataFrame(rl); rl.to_csv(os.path.join(OUT, f"s2_run_level{sfx}.csv"), index=False)
    say("Driver runs: " + ", ".join(f"B={B} driver={d}: {len(g)} runs, liveness errors {int(g.run_error.notna().sum())}, "
                                    f"invalid {int((g.valid == False).sum())}"
                                    for (B, d), g in rl[rl.variant == "orig"].groupby(["setting", "driver"])) + "\n")
    say(f"Harness sanity: windows where cache-only differs from original on identical input: {sum(sanity)} "
        f"(must be 0; cache is behaviour-identical under controlled tie-break).\n")
    eff = []
    for (B, drv), g in rl.groupby(["setting", "driver"]):
        base = g[g.variant == "orig"].set_index("tag")
        for v in VARS[1:]:
            x = g[g.variant == v].set_index("tag")
            r = {"setting": B, "driver": drv, "variant": v, "runs": len(x),
                 "windows": int(x.windows.sum()), "windows_plan_differs": int(x.windows_plan_differs_from_orig.sum()),
                 "windows_liveness_error": int(x.windows_with_liveness_error.sum()),
                 "preserved_plans": int(x.preserved_plans.sum())}
            for m in ("candidate_evals", "candidate_list_builds", "fbp_calls", "collision_checks_total", "t_window"):
                gm, lo, hi = boot_gmean_ci(x[m] / base.loc[x.index, m])
                r.update({f"{m}_ratio": gm, f"{m}_lo": lo, f"{m}_hi": hi})
            dh = x.h_end - base.loc[x.index, "h_end"]
            r["h_end_sum_diff"] = int(dh.sum()); r["h_end_runs_better"] = int((dh < 0).sum())
            r["h_end_runs_worse"] = int((dh > 0).sum())
            r["n_forced_diff"] = int((x.n_forced - base.loc[x.index, "n_forced"]).sum())
            eff.append(r)
    eff = pd.DataFrame(eff); eff.to_csv(os.path.join(OUT, f"s2_paired_effects{sfx}.csv"), index=False)
    say("Per-run summed effort on identical window inputs, ratio vs original (geometric mean over runs, 95% bootstrap CI). "
        "t_window is in-process wall time measured while S2 ran 4 processes in parallel (indicative only):\n")
    cols = ["setting", "driver", "variant", "runs", "windows", "windows_plan_differs", "windows_liveness_error",
            "preserved_plans", "candidate_evals_ratio", "candidate_evals_lo", "candidate_evals_hi",
            "candidate_list_builds_ratio", "candidate_list_builds_lo", "candidate_list_builds_hi",
            "fbp_calls_ratio", "t_window_ratio", "t_window_lo", "t_window_hi",
            "h_end_sum_diff", "h_end_runs_better", "h_end_runs_worse", "n_forced_diff"]
    say(eff[cols].round(4).to_markdown(index=False))
    act = pd.DataFrame(act); act.to_csv(os.path.join(OUT, f"s2_windows_by_activity{sfx}.csv"), index=False)
    a = act.groupby(["setting", "driver", "restoration_acted"]).sum(numeric_only=True)
    for m in ("candidate_evals", "candidate_list_builds", "t_window"):
        a[f"{m}_ratio(restore/orig)"] = a[f"{m}_restore"] / a[f"{m}_orig"]
    say("\nEffort split by windows where restoration acted (pooled sums):\n")
    say(a[["windows"] + [c for c in a.columns if c.endswith(")")]].round(4).to_markdown())
    return eff, rl


# ------------------------------------------------------------------ S3
def analyze_s3(s1):
    say("\n## S3 serial runtime (uninstrumented, 3 repetitions, rotated variant order)\n")
    rows = []
    for f in glob.glob(os.path.join(STUDY, "s3_timing", "parts", "*.jsonl")):
        r = json.loads(open(f).readline())
        v, rest = r["tag"].split("__", 1); cfg, rep = rest.rsplit("__rep", 1)
        r.update(variant=v, config=cfg, rep=int(rep), setting=int(r["max_bump_agents"]))
        sh = f[:-6] + ".sha256"
        r["sha256"] = open(sh).read().strip() if os.path.exists(sh) else None
        rows.append(r)
    if not rows:
        say("(no S3 data)"); return None
    t = pd.DataFrame(rows)
    t["crashed"] = t.error.notna()
    agg = t[~t.crashed].groupby(["setting", "config", "variant"]).agg(
        reps=("rep", "size"), t_median=("t_simulate", "median"), t_min=("t_simulate", "min"),
        t_max=("t_simulate", "max"), cpu_median=("cpu_simulate", "median"),
        hashes=("sha256", "nunique")).reset_index()
    agg["rep_spread_pct"] = 100 * (agg.t_max - agg.t_min) / agg.t_median
    agg.to_csv(os.path.join(OUT, "s3_timing.csv"), index=False)
    say(f"S3 runs: {len(t)}, crashed: {int(t.crashed.sum())}; max within-config repetition spread (max-min)/median: "
        f"{agg.rep_spread_pct.max():.1f}% (median {agg.rep_spread_pct.median():.1f}%); configs whose repetitions "
        f"produced >1 distinct solution: {int((agg.hashes > 1).sum())}\n")
    # determinism vs S1 (instrumented, parallel)
    s1h = s1.set_index(s1.variant + "__" + s1.config)["sha256"]
    t["s1_sha"] = (t.variant + "__" + t.config).map(s1h)
    det = t.dropna(subset=["sha256", "s1_sha"])
    dd = pd.DataFrame([{"compared": len(det), "identical": int((det.sha256 == det.s1_sha).sum())}])
    dd.to_csv(os.path.join(OUT, "s3_determinism.csv"), index=False)
    say(f"Determinism: S3 (uninstrumented, serial) solution == S1 (instrumented, parallel) solution in "
        f"{dd.identical[0]}/{dd.compared[0]} runs.\n")
    out = []
    for B, g in agg.groupby("setting"):
        piv = g.pivot(index="config", columns="variant", values="t_median")
        cpiv = g.pivot(index="config", columns="variant", values="cpu_median")
        for v in VARS[1:]:
            if v not in piv:
                continue
            ok = piv[v].notna() & piv["orig"].notna()
            gm, lo, hi = boot_gmean_ci(piv[v][ok] / piv["orig"][ok])
            cg, clo, chi = boot_gmean_ci(cpiv[v][ok] / cpiv["orig"][ok])
            same = []
            for c in piv.index[ok]:
                h = g[(g.config == c)].set_index("variant")
                same.append(t[(t.config == c) & (t.variant == v)].sha256.iloc[0] ==
                            t[(t.config == c) & (t.variant == "orig")].sha256.iloc[0])
            out.append({"setting": B, "variant": v, "configs": int(ok.sum()),
                        "configs_identical_solution": int(sum(same)),
                        "wall_ratio": gm, "wall_lo": lo, "wall_hi": hi,
                        "cpu_ratio": cg, "cpu_lo": clo, "cpu_hi": chi,
                        "configs_faster": int((piv[v][ok] < piv["orig"][ok]).sum()),
                        "wilcoxon_p": sst.wilcoxon(np.log(piv[v][ok] / piv["orig"][ok])).pvalue if ok.sum() > 0 else np.nan})
    out = pd.DataFrame(out); out.to_csv(os.path.join(OUT, "s3_paired_runtime.csv"), index=False)
    say("Runtime ratio vs original (median of 3 reps per config; geometric mean over configs; 95% bootstrap CI):\n")
    say(out.round(4).to_markdown(index=False))
    return out


# ------------------------------------------------------------------ figures
def figures(eff, s3):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#9c9c9c", "axes.labelcolor": "#333333", "xtick.color": "#555555",
                         "ytick.color": "#555555"})

    def dotplot(ax, rows, metric, title):
        ys, labels = [], []
        for i, (lab, v, r) in enumerate(rows):
            m, lo, hi = r[f"{metric}_ratio"], r[f"{metric}_lo"], r[f"{metric}_hi"]
            ax.plot([lo, hi], [i, i], color=COLOR[v], lw=2, solid_capstyle="round")
            ax.plot(m, i, "o", ms=8, color=COLOR[v], mec="white", mew=2)
            ax.text(hi, i, f"  {m:.3f}", fontsize=8, color="#333333", ha="left", va="center")
            labels.append(lab)
        ax.axvline(1.0, color="#9c9c9c", lw=1, ls="--")
        lo_all = min([r[f"{metric}_lo"] for _, _, r in rows] + [1.0]); hi_all = max([r[f"{metric}_hi"] for _, _, r in rows] + [1.0])
        pad = (hi_all - lo_all) * 0.08 + 1e-3
        ax.set_xlim(lo_all - pad, hi_all + pad * 2.5)
        ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels); ax.invert_yaxis()
        ax.set_title(title, fontsize=10, loc="left"); ax.grid(axis="x", color="#eeeeee")

    if eff is not None and len(eff):
        for B in sorted(eff.setting.unique()):
            e = eff[eff.setting == B]
            fig, axes = plt.subplots(1, 3, figsize=(13, 0.55 * max(3, len(e)) + 1.6), sharey=True)
            rows = [(f"{LABEL[r['variant']]}\n(driver: {LABEL[r['driver']].split(' (')[0]})", r["variant"], r)
                    for r in e.to_dict("records")]
            for ax, (m, t) in zip(axes, [("candidate_evals", "Candidate evaluations"),
                                         ("candidate_list_builds", "Candidate-list builds"),
                                         ("t_window", "Window wall time (parallel load; indicative)")]):
                dotplot(ax, rows, m, t)
                ax.set_xlabel("ratio vs original (1 = no change)")
            fig.suptitle(f"S2 paired-window effort on identical window inputs, {SETTING[B]} "
                         "(geometric mean over runs, 95% bootstrap CI)", x=0.01, ha="left", fontsize=11)
            fig.tight_layout(); fig.savefig(os.path.join(FIG, f"s2_paired_effort_b{B}.png"), dpi=150); plt.close(fig)
    if s3 is not None and len(s3):
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.2), sharey=True)
        for ax, B in zip(axes, sorted(s3.setting.unique())):
            e = s3[s3.setting == B]
            rows = [(LABEL[r["variant"]], r["variant"], {"x_ratio": r["wall_ratio"], "x_lo": r["wall_lo"], "x_hi": r["wall_hi"]})
                    for _, r in e.iterrows()]
            dotplot(ax, rows, "x", SETTING[B]); ax.set_xlabel("serial wall-time ratio vs original (1 = no change)")
        fig.suptitle("S3 end-to-end runtime (serial, median of 3 repetitions, 95% bootstrap CI over configurations)",
                     x=0.01, ha="left", fontsize=11)
        fig.tight_layout(); fig.savefig(os.path.join(FIG, "s3_runtime.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    s1 = load_s1(); s1 = analyze_s1(s1); s1.to_csv(os.path.join(OUT, "s1_runs.csv"), index=False)
    eff = None
    runs = load_s2()
    if runs:
        eff, _ = analyze_s2(runs)
    runs1 = load_s2("_v1cascade")
    if runs1:
        analyze_s2(runs1, label=" -- ARCHIVED v1 cascade policy (R0-R4)")
    s3 = analyze_s3(s1)
    figures(eff, s3)
    open(os.path.join(OUT, "analysis_output.md"), "w").write("\n".join(lines) + "\n")
