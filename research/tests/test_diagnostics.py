"""Stage 9 tests: diagnostic hooks are observation-only and mirror upstream state exactly."""
import hashlib
import os
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(RESEARCH, "src"))
sys.path.insert(0, os.path.join(RESEARCH, "tools"))
import diag_hooks  # noqa: E402
import run_diagnostics  # noqa: E402
import validate_large  # noqa: E402

PY = sys.executable
SMALL = os.path.join(RESEARCH, "..", "oneshot", "maps", "small")
LARGE = os.path.join(RESEARCH, "..", "oneshot", "maps", "large")


def _run(tmp, solver, inv, mapname, scen, n, B, steps):
    out = tmp / f"{solver}_{inv}.npy"
    base = SMALL if solver == "small" else LARGE
    mp = f"{base}/maps/{mapname}.map"
    sc = (f"{base}/mapf-scen-random/{mapname}-random-{scen}.scen" if solver == "small"
          else f"{base}/scens/{mapname}-random_{scen}.scen")
    cmd = [PY, "-B", os.path.join(RESEARCH, "src", "run_diagnostics.py"), "--solver", solver, "--investigation", inv,
           "--metricsJSONL", str(tmp / "m.jsonl"), "--eventsOut", str(tmp / f"{solver}_{inv}.gz"),
           "--mapFile", mp, "--scenFile", sc, "--agentNum", str(n), "--maxSteps", steps, "--timeLimit", "300",
           "--max_bump_agents", str(B), "--outputCSVFile", str(tmp / "u.csv"), "--outputPathsFile", str(out),
           "--workdir", str(tmp / "wd")]
    subprocess.run(cmd, check=True, capture_output=True)
    return hashlib.sha256(out.read_bytes()).hexdigest()


@pytest.mark.parametrize("solver,mapname,n,B,steps", [
    ("small", "random-32-32-20", 120, 2, "2x"),
    ("small", "random-32-32-20", 120, 1000, "2x"),
    ("large", "empty-64-64", 104, 4, "2x"),
])
def test_observation_only(tmp_path, solver, mapname, n, B, steps):
    h = {inv: _run(tmp_path, solver, inv, mapname, 1, n, B, steps) for inv in ("none", "waste", "parent")}
    assert h["none"] == h["waste"] == h["parent"]


def test_temp_mirror_equals_upstream_table():
    """build_temp() must reproduce the temp_reservations upstream passes to check_path_collision."""
    class A:
        pass
    args = A()
    args.solver, args.investigation, args.seed, args.parent_selection_strat = "small", "none", 0, "10"
    args.eventsOut = None
    M, _, _ = run_diagnostics.prepare(args)
    ad = diag_hooks.Adapter(M, False)
    seen = {"calls": 0, "mismatch": 0}
    orig_fbp, orig_check = M.find_best_path, M.check_path_collision
    expect = {}

    def check(path, aid, start, res, temp=None, layout=None):
        if temp is not None and "t" in expect:
            seen["calls"] += 1
            seen["mismatch"] += int(temp != expect["t"])
        return orig_check(path, aid, start, res, temp, layout)

    def fbp(*a):
        st = diag_hooks.FbpState(ad, a)
        expect["t"] = st.temp()
        return orig_fbp(*a)
    M.check_path_collision, M.find_best_path = check, fbp
    import argparse
    ns = argparse.Namespace(mapFile=f"{SMALL}/maps/random-32-32-20.map",
                            scenFile=f"{SMALL}/mapf-scen-random/random-32-32-20-random-1.scen", agentNum=120,
                            maxSteps="20", seed=0, timeLimit=60, outputCSVFile="/dev/null", outputPathsFile="",
                            window_size=3, max_replans=100, commit_steps=1, max_bump_agents=1000,
                            find_path_strat="EPIBT", allow_replan_l2h=True, parent_selection_strat="10")
    cwd = os.getcwd()
    os.makedirs("/tmp/claude-0/s/973507316527/scratchpad/wdtest", exist_ok=True)
    os.chdir("/tmp/claude-0/s/973507316527/scratchpad/wdtest")
    try:
        M.main(ns)
    except Exception:
        pass
    finally:
        os.chdir(cwd)
    assert seen["calls"] > 100 and seen["mismatch"] == 0


def test_large_validator_detects_swap():
    blocked = np.zeros((6, 6), dtype=bool)
    starts = np.array([[0, 0], [0, 1]])
    P = np.array([[[0, 0], [0, 1]], [[0, 1], [0, 0]]])
    r = validate_large.validate(P, blocked, starts, starts[::-1], [1, 1])
    assert not r["valid"] and any("swap" in e for e in r["errors"])
    P2 = np.array([[[0, 0], [3, 3]], [[0, 1], [3, 2]]])
    r2 = validate_large.validate(P2, blocked, np.array([[0, 0], [3, 3]]), np.array([[0, 1], [3, 2]]), [2, 1])
    assert r2["valid"], r2


def test_large_validator_detects_footprint_overlap():
    blocked = np.zeros((6, 6), dtype=bool)
    P = np.array([[[0, 0], [2, 2]], [[1, 1], [2, 2]]])
    r = validate_large.validate(P, blocked, np.array([[0, 0], [2, 2]]), np.array([[1, 1], [2, 2]]), [2, 1])
    assert not r["valid"]
