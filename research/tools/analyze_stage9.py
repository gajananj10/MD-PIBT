"""Stage 9 analysis: verification, Investigation 1 (waste), Investigation 2 (parent selection).

Reads results/stage9/{plain,waste,parent}/{small,large}/parts/*.{jsonl,sha256,valid.json} and the raw
event logs; writes CSV tables and analysis_output.md to results/stage9/analysis/.
The two investigations are analysed independently (separate tables and sections).
Ratios are ratio-of-sums over configurations; 95% CIs by a cluster bootstrap over configurations.
"""
import glob
import gzip
import json
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
S9 = os.path.join(R, "results", "stage9")
OUT = os.path.join(S9, "analysis")
S1 = os.path.join(R, "results", "study")
RNG = np.random.default_rng(12345)


def load(inv, solver):
    rows = []
    for f in sorted(glob.glob(os.path.join(S9, inv, solver, "parts", "*.jsonl"))):
        r = json.loads(open(f).readline())
        base = f[:-6]
        r["sha"] = open(base + ".sha256").read().strip() if os.path.exists(base + ".sha256") else None
        try:
            r["valid"] = json.load(open(base + ".valid.json"))["valid"]
        except Exception:
            r["valid"] = None
        r["cfg"] = r["tag"].rsplit("_b", 1)[0]
        rows.append(r)
    return pd.DataFrame(rows)


def ratio_ci(df, num, den, n=2000):
    """Ratio of sums with a bootstrap CI over rows (configurations)."""
    a, b = df[num].fillna(0).to_numpy(float), df[den].fillna(0).to_numpy(float)
    if b.sum() == 0:
        return np.nan, np.nan, np.nan
    est = a.sum() / b.sum()
    idx = RNG.integers(0, len(a), size=(n, len(a)))
    sa, sb = a[idx].sum(1), b[idx].sum(1)
    ok = sb > 0
    lo, hi = np.percentile(sa[ok] / sb[ok], [2.5, 97.5]) if ok.any() else (np.nan, np.nan)
    return est, lo, hi


def fmt(e, lo, hi, pct=True):
    if np.isnan(e):
        return "n/a"
    k = 100 if pct else 1
    return f"{k*e:.1f}% [{k*lo:.1f}, {k*hi:.1f}]" if pct else f"{e:.3f} [{lo:.3f}, {hi:.3f}]"


def col(df, c):
    return df[c].fillna(0) if c in df else pd.Series(0, index=df.index)


# ---------------------------------------------------------------------------------------------
def verification(md):
    md.append("## 0. Verification (observation-only, validity)\n")
    rows = []
    for solver in ("small", "large"):
        P, W, Q = load("plain", solver), load("waste", solver), load("parent", solver)
        if P.empty:
            continue
        m = P[["tag", "sha", "valid", "error", "max_bump_agents", "success"]].rename(
            columns={"sha": "sha_plain", "valid": "valid_plain", "error": "err_plain", "success": "succ_plain"})
        for name, D in (("waste", W), ("parent", Q)):
            if not D.empty:
                m = m.merge(D[["tag", "sha", "valid", "error"]].rename(
                    columns={"sha": f"sha_{name}", "valid": f"valid_{name}", "error": f"err_{name}"}), on="tag", how="left")
        if solver == "small":
            def s1(tag, B):
                t = tag.replace("small__", "orig__")
                p = os.path.join(S1, f"s1_b{B}", "parts", t + ".sha256")
                return open(p).read().strip() if os.path.exists(p) else None
            m["sha_s1"] = [s1(t, B) for t, B in zip(m.tag, m.max_bump_agents)]
        for B, g in m.groupby("max_bump_agents"):
            r = {"solver": solver, "B": B, "runs_plain": len(g),
                 "errors_plain": int(g.err_plain.notna().sum()),
                 "waste==plain": f"{int((g.sha_waste == g.sha_plain).sum())}/{int(g.sha_waste.notna().sum())}" if "sha_waste" in g else "-",
                 "parent==plain": f"{int((g.sha_parent == g.sha_plain).sum())}/{int(g.sha_parent.notna().sum())}" if "sha_parent" in g else "-",
                 "valid(all modes)": f"{int(sum((g[c] == True).sum() for c in g if c.startswith('valid_')))}/"
                                     f"{int(sum(g[c].notna().sum() for c in g if c.startswith('valid_')))}",
                 "success_plain": f"{int(g.succ_plain.sum())}/{len(g)}"}
            if solver == "small" and B in (1, 1000):
                k = g.sha_s1.notna()
                r["plain==Stage7 S1 orig"] = f"{int((g.sha_s1[k] == g.sha_plain[k]).sum())}/{int(k.sum())}"
            rows.append(r)
    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(OUT, "verification.csv"), index=False)
    md.append(T.to_markdown(index=False) + "\n")
    return T


# ---------------------------------------------------------------------------------------------
def waste(md):
    md.append("## 1. Investigation 1: plan-invalidation waste\n")
    tabs = []
    for solver in ("small", "large"):
        D = load("waste", solver)
        if D.empty:
            continue
        D = D[D.error.isna()].copy()
        D["acc_redo_evals"] = col(D, "redo_evals__replanned_same__acc") + col(D, "redo_evals__replanned_diff__acc")
        D["acc_redo_builds"] = col(D, "redo_builds__replanned_same__acc") + col(D, "redo_builds__replanned_diff__acc")
        D["all_redo_evals"] = sum(col(D, c) for c in D.columns if c.startswith("redo_evals__"))
        D["all_redo_builds"] = sum(col(D, c) for c in D.columns if c.startswith("redo_builds__"))
        D["disc_evals_all"] = col(D, "disc_evals_planned") + col(D, "disc_evals_trigger") + col(D, "disc_evals_other")
        D["rescan_reusable_all"] = sum(col(D, f"rescan_evals_reusable__{k}") for k in ("trigger", "planned", "other"))
        D["rescan_evals_all"] = sum(col(D, f"rescan_evals__{k}") for k in ("trigger", "planned", "other"))
        D["rescan_builds_all"] = sum(col(D, f"rescan_calls__{k}") for k in ("trigger", "planned", "other"))
        D["agent_windows"] = D.windows * D.agentNum
        D["acc_known"] = col(D, "outcome_replanned_same__acc") + col(D, "outcome_replanned_diff__acc")
        D["replanned"] = col(D, "outcome_replanned_same") + col(D, "outcome_replanned_diff")
        D["t_total_inner"] = col(D, "t_enum_inner") + col(D, "t_fbp_inner")
        rows = []
        for B, g in D.groupby("max_bump_agents"):
            r = {"solver": solver, "B": B, "runs": len(g), "success": int(g.success.sum()),
                 "windows": int(g.windows.sum()),
                 "clear events / 1k agent-windows": 1000 * g.clear_events.sum() / g.agent_windows.sum(),
                 "invalidated desc.": int(g.inv_desc.sum()),
                 "  of which planned": int(col(g, "inv_desc_planned").sum()),
                 "  of which failing agent": int(col(g, "inv_desc_trigger").sum()),
                 "planned inval. / 1k agent-windows": 1000 * col(g, "inv_desc_planned").sum() / g.agent_windows.sum(),
                 "lists discarded": int(col(g, "disc_lists").sum()),
                 "disc. evals (planned) % evals": fmt(*ratio_ci(g, "disc_evals_planned", "evals_total")),
                 "disc. evals (failing agent) % evals": fmt(*ratio_ci(g, "disc_evals_trigger", "evals_total")),
                 "disc. evals (all) % evals": fmt(*ratio_ci(g, "disc_evals_all", "evals_total")),
                 "planned: re-planned / acceptable-at-replan / same path": (
                     f"{int(g.replanned.sum())} / {int(g.acc_known.sum())} / "
                     f"{int(col(g, 'outcome_replanned_same').sum())}"),
                 "planned: forced / unreplanned / reinvalidated": (
                     f"{int(col(g, 'outcome_forced').sum())} / {int(col(g, 'outcome_unreplanned').sum())} / "
                     f"{int(col(g, 'outcome_reinvalidated').sum())}"),
                 "REUSE-A plan reuse evals % evals": fmt(*ratio_ci(g, "acc_redo_evals", "evals_total")),
                 "REUSE-A plan reuse builds % builds": fmt(*ratio_ci(g, "acc_redo_builds", "builds_total")),
                 "upper bound all redo evals % evals": fmt(*ratio_ci(g, "all_redo_evals", "evals_total")),
                 "rescan evals % evals": fmt(*ratio_ci(g, "rescan_evals_all", "evals_total")),
                 "REUSE-B memo-rejected evals % evals": fmt(*ratio_ci(g, "rescan_reusable_all", "evals_total")),
                 "  REUSE-B failing agent only": fmt(*ratio_ci(g, "rescan_evals_reusable__trigger", "evals_total")),
                 "rescan list rebuilds % builds": fmt(*ratio_ci(g, "rescan_builds_all", "builds_total")),
                 "list changed on rebuild": int(sum(col(g, f"rescan_list_changed__{k}").sum() for k in ("trigger", "planned", "other"))),
                 "enum time share (indicative)": fmt(*ratio_ci(g, "t_enum_inner", "t_total_inner")),
                 "sanity: memo-rejected but accepted": int(col(g, "sanity_memo_rejected_but_accepted").sum()),
                 "sanity: desc still planned": int(col(g, "sanity_desc_still_planned").sum())}
            rows.append(r)
        T = pd.DataFrame(rows)
        tabs.append(T)
        D.to_csv(os.path.join(OUT, f"waste_{solver}_runs.csv"), index=False)
        md.append(f"### {solver} agents\n")
        md.append(T.set_index(["solver", "B"]).T.to_markdown() + "\n")
    if tabs:
        pd.concat(tabs).to_csv(os.path.join(OUT, "waste_summary.csv"), index=False)


# ---------------------------------------------------------------------------------------------
def chains_from_events(solver):
    """P(next attempt of the same agent fails | flag of the failure event) from raw chain records."""
    acc = defaultdict(lambda: [0, 0])  # (B, key) -> [followed by failure, followed by success]
    for f in glob.glob(os.path.join(S9, "parent", solver, "events", "*.jsonl.gz")):
        tag = os.path.basename(f)[:-len(".jsonl.gz")]
        if not os.path.exists(os.path.join(S9, "parent", solver, "parts", tag + ".jsonl")):
            continue  # run not finished
        B = int(f.split("_b")[-1].split("_")[0])
        with gzip.open(f, "rt") as fh:
            for line in fh:
                ch = json.loads(line)
                if ch.get("k") != "chain":
                    continue
                ev = ch["events"]
                for i, e in enumerate(ev):
                    if i + 1 < len(ev):
                        nxt = 0
                    elif ch["end"] == "planned":
                        nxt = 1
                    else:
                        continue
                    for key in ("sel_unl_clear", "sel_unl_path"):
                        if e.get(key) is None:
                            continue
                        acc[(B, f"{'multi' if e['multi'] else 'single'}:{key}={e[key]}")][nxt] += 1
    rows = [{"solver": solver, "B": B, "group": k, "next_fails": v[0], "next_succeeds": v[1],
             "P(next fails)": v[0] / max(1, v[0] + v[1])} for (B, k), v in sorted(acc.items())]
    return pd.DataFrame(rows)


def parent(md):
    md.append("## 2. Investigation 2: parent-selection attribution\n")
    tabs, chtabs = [], []
    for solver in ("small", "large"):
        D = load("parent", solver)
        if D.empty:
            continue
        D = D[D.error.isna()].copy()
        for c in ("multi_events", "multi_S_events", "single_events"):
            D[c] = col(D, c)
        rows = []
        for B, g in D.groupby("max_bump_agents"):
            def rr(n, d):
                return fmt(*ratio_ci(g.assign(_n=col(g, n), _d=col(g, d)), "_n", "_d"))
            npar = {k: int(col(g, k).sum()) for k in ("npar_1", "npar_2", "npar_3", "npar_4+")}
            r = {"solver": solver, "B": B, "runs": len(g),
                 "failed attempts": int(col(g, "fail_events").sum()),
                 "  replan / fallback": f"{int(col(g, 'fail_replan').sum())} / {int(col(g, 'fail_fallback').sum())}",
                 "parents 1/2/3/4+": "/".join(str(v) for v in npar.values()),
                 "multi-parent share": rr("multi_events", "fail_events"),
                 "selection prediction ok / mismatch": f"{int(col(g, 'selection_prediction_ok').sum())} / {int(col(g, 'selection_prediction_mismatch').sum())}",
                 "exhausted (no candidate scanned)": int(col(g, "exhausted_events").sum()),
                 "rej. by parent path % scanned": rr("rej_parent", "cand_scanned"),
                 "rej. non-parent planned only %": rr("rej_nonparent_only", "cand_scanned"),
                 "rej. protected safe path only %": rr("rej_temp_only", "cand_scanned"),
                 "rej. mixed non-parent %": rr("rej_mixed", "cand_scanned"),
                 "rej. bump bound %": rr("rej_bump", "cand_scanned"),
                 "single: selected involved": rr("single_sel_involved", "single_S_events"),
                 "single: no parent involved": rr("single_no_parent_involved", "single_S_events"),
                 "multi: selected involved": rr("multi_sel_involved", "multi_S_events"),
                 "multi: another involved": rr("multi_other_involved", "multi_S_events"),
                 "multi M1: sel not involved, other involved": rr("multi_M1_sel_not_other_yes", "multi_S_events"),
                 "multi: no parent involved": rr("multi_no_parent_involved", "multi_S_events"),
                 "multi: selected sole blocker": rr("multi_sel_sole", "multi_S_events"),
                 "multi Msole: sel never sole, other sole": rr("multi_Msole_sel_not_other_yes", "multi_S_events"),
                 "multi: unlock_clear(sel)": rr("multi_sel_unlock_clear", "multi_events"),
                 "multi: unlock_clear(other)": rr("multi_other_unlock_clear", "multi_events"),
                 "multi M2clear: sel no, other yes": rr("multi_M2clear_sel_no_other_yes", "multi_events"),
                 "  other parent is ancestor of selected": rr("multi_other_is_ancestor_of_sel", "multi_events"),
                 "  M2clear via non-ancestor parent": rr("multi_M2clear_nonancestor", "multi_events"),
                 "multi: unlock_path(sel)": rr("multi_sel_unlock_path", "multi_events"),
                 "multi M2path: sel no, other yes": rr("multi_M2path_sel_no_other_yes", "multi_events"),
                 "multi: no parent unlocks (path)": rr("multi_none_unlock_path", "multi_events"),
                 "chains (failure sequences)": int(col(g, "chains").sum()),
                 "  mean failures / chain": col(g, "chain_failures").sum() / max(1, col(g, "chains").sum()),
                 "  first multi M2clear: mean failures": col(g, "chain_first_multi_m2_failures").sum() / max(1, col(g, "chain_first_multi_m2").sum()),
                 "  first multi no-M2clear: mean failures": col(g, "chain_first_multi_nom2_failures").sum() / max(1, col(g, "chain_first_multi_nom2").sum()),
                 "  first multi M2clear: n chains": int(col(g, "chain_first_multi_m2").sum()),
                 "  excess failures in M2clear-first chains % all failures (confounded)": (
                     100 * col(g, "chain_first_multi_m2").sum()
                     * max(0.0, col(g, "chain_first_multi_m2_failures").sum() / max(1, col(g, "chain_first_multi_m2").sum())
                           - col(g, "chain_first_multi_nom2_failures").sum() / max(1, col(g, "chain_first_multi_nom2").sum()))
                     / max(1, col(g, "fail_events").sum())),
                 "  first multi no-M2clear: n chains": int(col(g, "chain_first_multi_nom2").sum())}
            rows.append(r)
        T = pd.DataFrame(rows)
        tabs.append(T)
        D.to_csv(os.path.join(OUT, f"parent_{solver}_runs.csv"), index=False)
        md.append(f"### {solver} agents\n")
        md.append(T.set_index(["solver", "B"]).T.to_markdown() + "\n")
        C = chains_from_events(solver)
        if not C.empty:
            chtabs.append(C)
            md.append(f"#### {solver}: does the next attempt of the same agent fail? (from raw chain events)\n")
            md.append(C.to_markdown(index=False, floatfmt=".3f") + "\n")
    if tabs:
        pd.concat(tabs).to_csv(os.path.join(OUT, "parent_summary.csv"), index=False)
    if chtabs:
        pd.concat(chtabs).to_csv(os.path.join(OUT, "parent_next_attempt.csv"), index=False)


def main():
    os.makedirs(OUT, exist_ok=True)
    md = ["# Stage 9 analysis output (generated by tools/analyze_stage9.py)\n"]
    verification(md)
    waste(md)
    parent(md)
    open(os.path.join(OUT, "analysis_output.md"), "w").write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__" and "--figures" not in sys.argv and "--per-map" not in sys.argv:
    sys.exit(main())


def figures():
    """Two summary figures from the summary CSVs (ratio-of-sums point estimates)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fd = os.path.join(OUT, "figures")
    os.makedirs(fd, exist_ok=True)

    def pe(s):
        try:
            return float(str(s).split("%")[0])
        except ValueError:
            return np.nan
    W = pd.read_csv(os.path.join(OUT, "waste_summary.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    series = [("REUSE-A plan reuse evals % evals", "A: restore invalidated plans", "#2a6fb0"),
              ("REUSE-B memo-rejected evals % evals", "B: skip provably still-rejected candidates", "#d9822b"),
              ("disc. evals (all) % evals", "evaluations on discarded lists", "#888888")]
    for ax, solver in zip(axes, ("small", "large")):
        g = W[W.solver == solver]
        x = [str(b) for b in g.B]
        for colname, lab, c in series:
            ax.plot(x, [pe(v) for v in g[colname]], marker="o", color=c, label=lab)
        ax.set_title(f"{solver} agents")
        ax.set_xlabel("max_bump_agents")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("% of all candidate evaluations")
    axes[1].legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.01, 1))
    fig.tight_layout()
    fig.savefig(os.path.join(fd, "waste_vs_bump.png"), dpi=150)
    P = pd.read_csv(os.path.join(OUT, "parent_summary.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    series = [("multi-parent share", "failures with >=2 parents (% of failures)", "#555555"),
              ("multi M1: sel not involved, other involved", "M1 observed involvement (% multi)", "#2a6fb0"),
              ("  M2clear via non-ancestor parent", "M2 clear, non-ancestor (% multi)", "#d9822b"),
              ("multi M2path: sel no, other yes", "M2 path-only (% multi)", "#7a4fb0")]
    for ax, solver in zip(axes, ("small", "large")):
        g = P[P.solver == solver]
        x = [str(b) for b in g.B]
        for colname, lab, c in series:
            ax.plot(x, [pe(v) for v in g[colname]], marker="o", color=c, label=lab)
        ax.set_title(f"{solver} agents")
        ax.set_xlabel("max_bump_agents")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("%")
    axes[1].legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.01, 1))
    fig.tight_layout()
    fig.savefig(os.path.join(fd, "parent_vs_bump.png"), dpi=150)


if __name__ == "__main__" and "--figures" in sys.argv:
    figures()


def per_map():
    """Per-map pooled and per-configuration distribution of REUSE-A/REUSE-B (from the *_runs.csv files)."""
    rows = []
    for solver in ("small", "large"):
        D = pd.read_csv(os.path.join(OUT, f"waste_{solver}_runs.csv"))
        D["reuseB_pct"] = 100 * D.rescan_reusable_all / D.evals_total
        D["reuseA_pct"] = 100 * D.acc_redo_evals / D.evals_total
        for (m, b), g in D.groupby(["map", "max_bump_agents"]):
            rows.append({"solver": solver, "map": m, "B": b, "runs": len(g), "clear_events": int(g.clear_events.sum()),
                         "reuseB_pooled_pct": 100 * g.rescan_reusable_all.sum() / g.evals_total.sum(),
                         "reuseB_median_pct": g.reuseB_pct.median(),
                         "reuseA_pooled_pct": 100 * g.acc_redo_evals.sum() / g.evals_total.sum()})
        for b, g in D.groupby("max_bump_agents"):
            q = g.reuseB_pct.quantile([.25, .5, .75])
            rows.append({"solver": solver, "map": "ALL (per-config distribution)", "B": b, "runs": len(g),
                         "clear_events": int(g.clear_events.sum()),
                         "reuseB_pooled_pct": 100 * g.rescan_reusable_all.sum() / g.evals_total.sum(),
                         "reuseB_median_pct": q[.5], "reuseB_q25_pct": q[.25], "reuseB_q75_pct": q[.75],
                         "reuseB_max_pct": g.reuseB_pct.max(), "reuseA_pooled_pct":
                         100 * g.acc_redo_evals.sum() / g.evals_total.sum(),
                         "reuseA_median_pct": g.reuseA_pct.median(), "reuseA_max_pct": g.reuseA_pct.max()})
    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(OUT, "waste_per_map.csv"), index=False, float_format="%.2f")
    return T


if __name__ == "__main__" and "--per-map" in sys.argv:
    per_map()
