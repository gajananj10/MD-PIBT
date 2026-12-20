"""Stage 9 diagnostics: observation-only hooks on an unmodified MD-PIBT module instance.

Two *separate* investigations, each installed on its own private module instance
(never both in one run):

  WasteDiag   Investigation 1 -- plan-invalidation waste caused by clear_subtree.
  ParentDiag  Investigation 2 -- parent-selection attribution at failed planning attempts.

Non-interference rules (checked by the verification runs, see 08_STAGE9_report.md):
  * wrappers call the original function with the original arguments and return its result;
  * all analysis runs on read-only views or private copies (dict(...)) of the planner state;
  * no random numbers are drawn (the attribution code never calls `random`);
  * defaultdict agent_counters is only read with .get(), so no keys are inserted;
  * module helpers used for analysis (check_path_collision, add/remove_path_to/from_reservations)
    are pure with respect to the planner state when applied to private tables.

Works for both solvers:
  small  oneshot/MD-PIBT/MDPIBT.py                    (point agents)
  large  oneshot/MDPIBT_bigagents/multi_size_MDPIBT.py (square footprints; extra agent_sizes_list arg)
"""
import gzip
import json
import time
from collections import defaultdict


# --------------------------------------------------------------------------
# Solver adapter and pure helpers
# --------------------------------------------------------------------------

class Adapter:
    """Uniform access to the module's own collision / reservation helpers."""

    def __init__(self, M, large):
        self.M, self.large, self.sizes = M, large, None

    def coll(self, path, aid, start, table, layout):
        if self.large:
            return self.M.check_path_collision(path, aid, start, table, self.sizes, None, layout)
        return self.M.check_path_collision(path, aid, start, table, None, layout)

    def add(self, table, aid, path):
        if self.large:
            self.M.add_path_to_reservations(table, aid, path, self.sizes)
        else:
            self.M.add_path_to_reservations(table, aid, path)

    def remove(self, table, aid, path):
        if self.large:
            self.M.remove_path_from_reservations(table, aid, path, self.sizes)
        else:
            self.M.remove_path_from_reservations(table, aid, path)

    def table(self, paths):
        t = {}
        for a, p in paths.items():
            self.add(t, a, p)
        return t


def hard_descendants(node):
    """Distinct nodes reachable via hard child edges (excluding node) -- exactly the agents that
    upstream clear_subtree_recursive(node) visits below the root."""
    seen, out, stack = {id(node)}, [], list(node.children)
    while stack:
        n = stack.pop()
        if id(n) in seen:
            continue
        seen.add(id(n))
        out.append(n)
        stack.extend(n.children)
    return out


def build_temp(ad, aid, safe_paths, planned, priority_rank, cur_rank, counters, max_replans, strat, visited):
    """Mirror of upstream find_best_path's temp_reservations (protected safe paths), same iteration order."""
    temp = {}
    for oid, opath in safe_paths.items():
        if oid == aid or oid in planned:
            continue
        maxed = counters.get(oid, 0) >= max_replans
        if strat == "EPIBT":
            inc = priority_rank[oid] < cur_rank or maxed
        elif strat == "PIBT":
            inc = oid in visited or maxed
        else:
            inc = False
        if inc:
            ad.add(temp, oid, opath)
    return temp


class FbpState:
    """Read-only snapshot of the arguments of one find_best_path call."""

    def __init__(self, ad, a):
        (self.agent, self.start, self.priority_rank, self.cur_rank, self.counters, self.max_replans,
         self.safe_paths, self.agent_paths, self.reservations, self.safe_reservations, self.layout,
         self.B, self.strat, self.l2h, self.visited) = a[:15]
        self.ad = ad
        self.aid = self.agent.agent_id
        self._temp = None
        self._safe_wo_self = None

    def temp(self):
        if self._temp is None:
            self._temp = build_temp(self.ad, self.aid, self.safe_paths, self.agent_paths, self.priority_rank,
                                    self.cur_rank, self.counters, self.max_replans, self.strat, self.visited)
        return self._temp

    def safe_wo_self(self):
        if self._safe_wo_self is None:
            t = dict(self.safe_reservations)          # private copy; upstream removes/re-adds in place
            self.ad.remove(t, self.aid, self.safe_paths[self.aid])
            self._safe_wo_self = t
        return self._safe_wo_self

    def bump(self, path, planned):
        sc = self.ad.coll(path, self.aid, self.start, self.safe_wo_self(), self.layout)
        return sum(1 for c in sc if c not in planned)

    def acceptable(self, path):
        """Exact upstream acceptance predicate for `path` in the current state."""
        if self.ad.coll(path, self.aid, self.start, self.reservations, self.layout):
            return False
        if self.ad.coll(path, self.aid, self.start, self.temp(), self.layout):
            return False
        return self.bump(path, self.agent_paths) <= self.B


def _evals(agent, start, result):
    """Candidates scanned by one find_best_path call (== upstream candidate checks)."""
    return (agent.path_attempts - start) if result is not None else (len(agent.all_paths) - start)


def _same(p, q):
    return [tuple(map(int, x)) for x in p] == [tuple(map(int, x)) for x in q]


class _Base:
    def __init__(self, M, large, events_path):
        self.M, self.ad = M, Adapter(M, large)
        self.large = large
        self.window = -1
        self.ev = gzip.open(events_path, "wt") if events_path else None
        self.c = defaultdict(int)

    def emit(self, rec):
        if self.ev is not None:
            self.ev.write(json.dumps(rec, separators=(",", ":")) + "\n")

    def close(self):
        if self.ev is not None:
            self.ev.close()

    def _install_window(self, on_start, on_end):
        orig_win = self.M.winPIBTPro

        def winPIBTPro(*a, **k):
            if self.large:
                self.ad.sizes = a[9] if len(a) > 9 else k["agent_sizes_list"]
            self.cur_positions = a[3] if self.large else a[2]
            on_start()
            r = orig_win(*a, **k)
            on_end(r)
            return r
        self.M.winPIBTPro = winPIBTPro


# --------------------------------------------------------------------------
# Investigation 1: plan-invalidation waste
# --------------------------------------------------------------------------

def protected_set(st):
    """Agents whose safe path is in upstream's temp table for this call (same rule as build_temp)."""
    out = set()
    for oid in st.safe_paths:
        if oid == st.aid or oid in st.agent_paths:
            continue
        maxed = st.counters.get(oid, 0) >= st.max_replans
        if st.strat == "EPIBT":
            inc = st.priority_rank[oid] < st.cur_rank or maxed
        elif st.strat == "PIBT":
            inc = oid in st.visited or maxed
        else:
            inc = False
        if inc:
            out.add(int(oid))
    return out


class WasteDiag(_Base):
    """Counters (per run) -- definitions in 08_STAGE9_diagnostics_report.md §2:
      evals_total / builds_total / paths_generated_total   all candidate evaluations / list builds / paths
      clear_events, root_plans_removed                     clear_subtree calls; clear roots that had a plan
      inv_desc{,_planned,_unplanned,_trigger}              invalidated descendants (distinct per clear event)
      disc_lists{,_planned} / disc_list_paths              candidate lists discarded / their size
      disc_evals_{planned,trigger,other}                   evaluations already spent on the discarded lists
      outcome_<fate>__<acc|notacc|nocall>                  fate of each invalidated plan
      redo_evals__* / redo_builds__*                       work between invalidation and re-acceptance
      rescan_*__<cat>                                      first re-scan of a discarded list (cat = trigger,
                                                           other, planned): evaluations, of which provably
                                                           still rejected by an unchanged blocker
    """

    def __init__(self, M, large, events_path=None):
        super().__init__(M, large, events_path)
        self.ev_id = 0
        self.t_enum = self.t_fbp = 0.0   # inner (upstream-only) time, indicative
        self._reset_window()
        self._install_window(self._reset_window, self._window_end)
        self._install()

    def _reset_window(self):
        self.window += 1
        self.list_obj, self.evals_on_list = {}, defaultdict(int)
        self.cum_evals, self.cum_builds = defaultdict(int), defaultdict(int)
        self.version = defaultdict(int)      # bumped whenever an agent's plan is assigned or removed
        self.pending = {}                    # invalidated plans awaiting their fate
        self.memo = {}                       # aid -> (category, discarded list, per-index blocker memo)
        self.cur_failure = None
        self.last_state = None

    # ---- invalidated-plan bookkeeping -------------------------------------------------------
    def _close(self, aid, outcome, **extra):
        p = self.pending.pop(aid)
        redo_e = self.cum_evals[aid] - p["evals0"]
        redo_b = self.cum_builds[aid] - p["builds0"]
        acc = p["acceptable_at_replan"]
        key = {True: "acc", False: "notacc", None: "nocall"}[acc]
        self.c["outcome_" + outcome] += 1
        self.c[f"outcome_{outcome}__{key}"] += 1
        self.c[f"redo_evals__{outcome}__{key}"] += redo_e
        self.c[f"redo_builds__{outcome}__{key}"] += redo_b
        self.emit({"k": "plan", "w": self.window, "ev": p["ev"], "a": int(aid), "outcome": outcome,
                   "acc": acc, "old_idx": p["old_idx"], "new_idx_of_old": p.get("new_idx_of_old"),
                   "redo_evals": redo_e, "redo_builds": redo_b, **extra})

    def _window_end(self, r):
        for aid in list(self.pending):
            self._close(aid, "unreplanned")
        for aid, (cat, _, _) in self.memo.items():
            self.c[f"rescan_never__{cat}"] += 1
        self.memo = {}

    # ---- rejection memo ---------------------------------------------------------------------
    def _rescan(self, st, start, n, accepted_idx):
        """Called after the first find_best_path call on a rebuilt list."""
        aid = int(st.aid)
        cat, old_list, memo = self.memo.pop(aid)
        new_list = st.agent.all_paths
        same = len(old_list) == len(new_list) and all(_same(a, b) for a, b in zip(old_list, new_list))
        self.c[f"rescan_calls__{cat}"] += 1
        self.c[f"rescan_evals__{cat}"] += n
        if not same:
            self.c[f"rescan_list_changed__{cat}"] += 1
            return
        prot = protected_set(st)
        reusable = 0
        for i in range(start, start + n):
            if memo is None or i >= len(memo):
                continue
            self.c[f"rescan_evals_memo_known__{cat}"] += 1
            R, T = memo[i]
            ok = any(b in st.agent_paths and self.version[b] == v for b, v in R) or \
                any(t in prot and tuple(map(tuple, st.safe_paths[t])) == sp for t, sp in T)
            if ok:
                reusable += 1
                if i == accepted_idx:
                    self.c["sanity_memo_rejected_but_accepted"] += 1
        self.c[f"rescan_evals_reusable__{cat}"] += reusable

    def _install(self):
        M, ad = self.M, self.ad
        orig_fbp, orig_clear, orig_enum = M.find_best_path, M.AgentQueue.clear_subtree, M.enumerate_all_paths_window

        def enumerate_all_paths_window(*a, **k):
            t0 = time.perf_counter()
            r = orig_enum(*a, **k)
            self.t_enum += time.perf_counter() - t0
            self.c["builds_total_enum"] += 1
            self.c["paths_generated_total"] += len(r)
            return r

        def find_best_path(*a):
            st = FbpState(ad, a)
            ag, aid = st.agent, st.aid
            new_list = ag.all_paths is not self.list_obj.get(aid)
            if new_list:                                       # a candidate list was built for this call
                self.list_obj[aid] = ag.all_paths
                self.evals_on_list[aid] = 0
                self.cum_builds[aid] += 1
                self.c["builds_total"] += 1
            p = self.pending.get(aid)
            if p is not None and p["acceptable_at_replan"] is None:   # first re-planning call after invalidation
                p["acceptable_at_replan"] = st.acceptable(p["path"])
                p["new_idx_of_old"] = next((i for i, c in enumerate(ag.all_paths) if _same(c, p["path"])), -1)
            start = ag.path_attempts
            t0 = time.perf_counter()
            r = orig_fbp(*a)
            self.t_fbp += time.perf_counter() - t0
            n = _evals(ag, start, r)
            self.evals_on_list[aid] += n
            self.cum_evals[aid] += n
            self.c["evals_total"] += n
            if new_list and aid in self.memo:
                self._rescan(st, start, n, ag.path_attempts - 1 if r is not None else -1)
            self.last_state = st
            if r is None:
                branch = "replan" if (st.counters.get(aid, 0) < st.max_replans and st.l2h) else "fallback"
                self.cur_failure = (int(aid), branch)
                if branch == "fallback":
                    self.version[int(aid)] += 1                # forced onto its safe path
                    if aid in self.pending:
                        self._close(aid, "forced")
            else:
                self.version[int(aid)] += 1
                if aid in self.pending:
                    self._close(aid, "replanned_same" if _same(r, self.pending[aid]["path"]) else "replanned_diff")
            return r

        def clear_subtree(qself, agent_paths, agent, *rest):
            self.ev_id += 1
            self.c["clear_events"] += 1
            root_planned = agent.agent_id in agent_paths
            self.c["root_plans_removed"] += int(root_planned)
            trig = self.cur_failure[0] if self.cur_failure else None
            branch = self.cur_failure[1] if self.cur_failure else None
            descs = hard_descendants(agent)
            rec = {"k": "clear", "w": self.window, "ev": self.ev_id, "root": int(agent.agent_id),
                   "root_planned": root_planned, "trigger": trig, "branch": branch, "n_desc": len(descs),
                   "planned": [], "unplanned": []}
            st = self.last_state
            for d in descs:
                did = int(d.agent_id)
                planned = d.agent_id in agent_paths
                has_list = bool(d.all_paths)
                ev_disc = self.evals_on_list[d.agent_id] if (has_list and self.list_obj.get(d.agent_id) is d.all_paths) else 0
                cat = "planned" if planned else ("trigger" if did == trig else "other")
                self.c["inv_desc"] += 1
                self.c["inv_desc_trigger"] += int(did == trig)
                self.c[f"disc_evals_{cat}"] += ev_disc
                if has_list:
                    self.c["disc_lists"] += 1
                    self.c[f"disc_lists__{cat}"] += 1
                    self.c["disc_list_paths"] += len(d.all_paths)
                    # rejection memo for the already-scanned prefix, in the current (pre-clear) state.
                    # Only the failing agent's call state is exact at this moment; for the other
                    # descendants the blockers are evaluated in the same pre-clear state with their own
                    # start position (the reservation / protected tables are shared, see report §2.4).
                    if st is not None:
                        frontier = d.path_attempts if planned else min(d.path_attempts, len(d.all_paths))
                        if did == trig and not planned:
                            frontier = len(d.all_paths)  # the failing call scanned to the end
                        if planned:
                            frontier = max(0, d.path_attempts - 1)  # exclude its own accepted path
                        start_pos = tuple(map(int, self._start_of(d)))
                        memo = [self._blockers_for(st, did, start_pos, d.all_paths[i]) for i in range(frontier)]
                        self.memo[did] = (cat, list(d.all_paths), memo)
                if planned:
                    self.c["inv_desc_planned"] += 1
                    self.c["disc_lists_planned"] += int(has_list)
                    if d.agent_id in self.pending:
                        self._close(d.agent_id, "reinvalidated")
                    self.pending[d.agent_id] = {"ev": self.ev_id, "path": list(agent_paths[d.agent_id]),
                                                "old_idx": d.path_attempts - 1, "evals0": self.cum_evals[d.agent_id],
                                                "builds0": self.cum_builds[d.agent_id], "acceptable_at_replan": None}
                    rec["planned"].append([did, ev_disc, len(d.all_paths)])
                else:
                    self.c["inv_desc_unplanned"] += 1
                    rec["unplanned"].append([did, ev_disc, len(d.all_paths)])
            self.emit(rec)
            r = orig_clear(qself, agent_paths, agent, *rest)
            self.version[int(agent.agent_id)] += 1
            for d in descs:
                self.version[int(d.agent_id)] += 1
                if d.agent_id in agent_paths:   # sanity: upstream must have removed every planned descendant
                    self.c["sanity_desc_still_planned"] += 1
            return r

        M.enumerate_all_paths_window = enumerate_all_paths_window
        M.find_best_path = find_best_path
        M.AgentQueue.clear_subtree = clear_subtree

    # ---- helpers needing the window's start positions ----------------------------------------
    def _start_of(self, node):
        return self.cur_positions[node.agent_id]

    def _blockers_for(self, st, aid, start, path):
        R = tuple(sorted((int(b), self.version[int(b)])
                         for b in self.ad.coll(path, aid, start, st.reservations, st.layout)))
        T = tuple(sorted((int(t), tuple(map(tuple, st.safe_paths[int(t)])))
                         for t in self.ad.coll(path, aid, start, self._temp_for(st, aid), st.layout)))
        return R, T

    def _temp_for(self, st, aid):
        if aid == st.aid:
            return st.temp()
        return build_temp(self.ad, aid, st.safe_paths, st.agent_paths, st.priority_rank, st.cur_rank,
                          st.counters, st.max_replans, st.strat, st.visited)


# --------------------------------------------------------------------------
# Investigation 2: parent-selection attribution
# --------------------------------------------------------------------------

class ParentDiag(_Base):
    """One event per failed find_best_path call; attribution rule in 08_STAGE9_diagnostics_report.md §3.

    Observed (S = candidates the failing call actually evaluated, indices path_attempts..len-1):
      R(c) planned agents whose committed path conflicts with c (vertex/swap; module's own check);
      T(c) unplanned agents whose protected safe path conflicts with c (upstream temp table);
      R(c) = T(c) = {} means c was rejected by the bump bound.
      involved(p): p in R(c) for some c in S.   sole(p): R(c) | T(c) == {p} for some c in S.
    Counterfactual (full candidate list, exact acceptance predicate):
      unlock_clear(p): in the state upstream's clear_subtree(p) creates (p + hard descendants unplanned);
      unlock_path(p):  only p's own path removed (p unplanned), everything else unchanged.
    Chains: consecutive failures of the same agent in one window until it is planned, forced or the
    window ends; the cost of a chain is the candidate evaluations of *all* agents in between.
    """

    def __init__(self, M, large, events_path=None, strat="10"):
        super().__init__(M, large, events_path)
        self.strat = strat
        self.last = None
        self.eid = 0
        self.evals = 0
        self.chains = {}
        self._install_window(self._win_start, self._win_end)
        self._install()

    def _win_start(self):
        self.window += 1
        self._flush()

    def _win_end(self, r):
        self._flush()
        for aid in list(self.chains):
            self._close_chain(aid, "window_end")

    def _close_chain(self, aid, how):
        ch = self.chains.pop(aid)
        ch.update(k="chain", end=how, evals_between=self.evals - ch.pop("evals0"))
        c = self.c
        c["chains"] += 1
        c[f"chain_end_{how}"] += 1
        c["chain_failures"] += ch["n_fail"]
        c["chain_evals"] += ch["evals_between"]
        first = ch["events"][0]
        if first["multi"]:
            key = "m2" if first["m2"] else "nom2"
            c[f"chain_first_multi_{key}"] += 1
            c[f"chain_first_multi_{key}_failures"] += ch["n_fail"]
            c[f"chain_first_multi_{key}_evals"] += ch["evals_between"]
        self.emit(ch)

    def _flush(self):
        e = self.last
        if e is None:
            return
        self.last = None
        clears = e.pop("_clears")
        e["clears"] = clears
        e["selected"] = clears[0] if clears else None
        if e["selected"] is not None and e["predicted"] is not None:
            self.c["selection_prediction_ok" if e["selected"] == e["predicted"] else "selection_prediction_mismatch"] += 1
        self._summarise(e)
        self.emit(e)

    def _summarise(self, e):
        c = self.c
        c["fail_events"] += 1
        c[f"fail_{e['branch']}"] += 1
        npar = len(set(e["parents"]))
        c[f"npar_{min(npar, 4)}{'+' if npar >= 4 else ''}"] += 1
        c["cand_scanned"] += e["n_scanned"]
        for k in ("rej_parent", "rej_nonparent_only", "rej_temp_only", "rej_mixed", "rej_bump"):
            c[k] += e[k]
        if e["n_scanned"] == 0:
            c["exhausted_events"] += 1
        if npar == 0 or e["selected"] is None:
            c["noparent_or_noselection"] += 1
            return
        sel, P = str(e["selected"]), e["per_parent"]
        if sel not in P:
            c["selected_not_a_parent"] += 1
            return
        others = [v for k, v in P.items() if k != sel]
        tag = "single" if npar == 1 else "multi"
        f = {}
        f["sel_inv"] = P[sel]["inv_S"] > 0
        f["oth_inv"] = any(v["inv_S"] > 0 for v in others)
        f["sel_sole"] = P[sel]["sole_S"] > 0
        f["oth_sole"] = any(v["sole_S"] > 0 for v in others)
        for u in ("clear", "path"):
            f[f"sel_unl_{u}"] = P[sel][f"unlock_{u}"]
            f[f"oth_unl_{u}"] = any(v[f"unlock_{u}"] for v in others)
        # other parents that are NOT ancestors of the selected parent (clearing them does not clear it)
        nonanc = [v for v in others if not v["anc_of_sel"]]
        f["oth_nonanc_unl_clear"] = any(v["unlock_clear"] for v in nonanc)
        f["oth_is_anc"] = any(v["anc_of_sel"] for v in others)
        c[f"{tag}_events"] += 1
        if e["n_scanned"] > 0:
            c[f"{tag}_S_events"] += 1
            c[f"{tag}_sel_involved"] += f["sel_inv"]
            c[f"{tag}_other_involved"] += f["oth_inv"]
            c[f"{tag}_M1_sel_not_other_yes"] += (not f["sel_inv"]) and f["oth_inv"]
            c[f"{tag}_no_parent_involved"] += (not f["sel_inv"]) and (not f["oth_inv"])
            c[f"{tag}_no_parent_involved_np_blocker"] += ((not f["sel_inv"]) and (not f["oth_inv"])
                                                          and e["nonparent_planned_blockers"] > 0)
            c[f"{tag}_sel_sole"] += f["sel_sole"]
            c[f"{tag}_other_sole"] += f["oth_sole"]
            c[f"{tag}_Msole_sel_not_other_yes"] += (not f["sel_sole"]) and f["oth_sole"]
        for u in ("clear", "path"):
            c[f"{tag}_sel_unlock_{u}"] += f[f"sel_unl_{u}"]
            c[f"{tag}_other_unlock_{u}"] += f[f"oth_unl_{u}"]
            c[f"{tag}_M2{u}_sel_no_other_yes"] += (not f[f"sel_unl_{u}"]) and f[f"oth_unl_{u}"]
            c[f"{tag}_none_unlock_{u}"] += (not f[f"sel_unl_{u}"]) and (not f[f"oth_unl_{u}"])
        c[f"{tag}_other_is_ancestor_of_sel"] += f["oth_is_anc"]
        c[f"{tag}_M2clear_nonancestor"] += (not f["sel_unl_clear"]) and f["oth_nonanc_unl_clear"]
        e["flags"] = f

    def _unlock(self, st, removed):
        """Exact acceptance test of the failing agent's full list with the plans of `removed` taken away."""
        planned = {a: q for a, q in st.agent_paths.items() if a not in removed}
        res = self.ad.table(planned)
        visited = set(st.visited) - removed
        temp = build_temp(self.ad, st.aid, st.safe_paths, planned, st.priority_rank, st.cur_rank,
                          st.counters, st.max_replans, st.strat, visited)
        for i, c in enumerate(st.agent.all_paths):
            if self.ad.coll(c, st.aid, st.start, res, st.layout):
                continue
            if self.ad.coll(c, st.aid, st.start, temp, st.layout):
                continue
            if st.bump(c, planned) <= st.B:
                return True, i
        return False, -1

    def _install(self):
        M, ad = self.M, self.ad
        orig_fbp, orig_clear = M.find_best_path, M.AgentQueue.clear_subtree

        def find_best_path(*a):
            self._flush()
            st = FbpState(ad, a)
            ag = st.agent
            aid = int(st.aid)
            start = ag.path_attempts
            r = orig_fbp(*a)
            self.evals += _evals(ag, start, r)
            if r is not None:
                if aid in self.chains:
                    self._close_chain(aid, "planned")
                return r
            branch = "replan" if (st.counters.get(st.aid, 0) < st.max_replans and st.l2h) else "fallback"
            parents = list(ag.parents)
            pids = [int(p.agent_id) for p in parents]
            digit = int(self.strat[0] if branch == "replan" else self.strat[1])
            predicted = None
            if pids:
                predicted = pids[-1] if digit == 1 else (pids[0] if digit == 0 else None)
            S = ag.all_paths[start:]
            pset = set(pids)
            per = {str(q): {"inv_S": 0, "sole_S": 0, "inv_full": 0, "planned": q in st.agent_paths}
                   for q in pids}
            self.eid += 1
            e = {"k": "fail", "id": self.eid, "w": self.window, "a": aid, "branch": branch,
                 "counter": int(st.counters.get(st.aid, 0)), "start": int(start), "list_len": len(ag.all_paths),
                 "n_scanned": len(S), "parents": pids, "predicted": predicted, "per_parent": per,
                 "rej_parent": 0, "rej_nonparent_only": 0, "rej_temp_only": 0, "rej_mixed": 0, "rej_bump": 0,
                 "nonparent_planned_blockers": 0, "_clears": []}
            npb = set()
            temp = st.temp()
            for c in S:
                R = {int(x) for x in ad.coll(c, st.aid, st.start, st.reservations, st.layout)}
                T = {int(x) for x in ad.coll(c, st.aid, st.start, temp, st.layout)}
                if not R and not T:
                    e["rej_bump"] += 1
                    continue
                Rp, Rn = R & pset, R - pset
                npb |= Rn
                if Rp:
                    e["rej_parent"] += 1
                elif Rn and not T:
                    e["rej_nonparent_only"] += 1
                elif T and not Rn:
                    e["rej_temp_only"] += 1
                else:
                    e["rej_mixed"] += 1
                for q in Rp:
                    per[str(q)]["inv_S"] += 1
                if len(R | T) == 1 and Rp:
                    per[str(next(iter(Rp)))]["sole_S"] += 1
            e["nonparent_planned_blockers"] = len(npb)
            if pids:
                ptab = ad.table({p.agent_id: st.agent_paths[p.agent_id] for p in parents
                                 if p.agent_id in st.agent_paths})
                for c in ag.all_paths:
                    for q in ad.coll(c, st.aid, st.start, ptab, st.layout):
                        per[str(int(q))]["inv_full"] += 1
                desc = {int(p.agent_id): {int(d.agent_id) for d in hard_descendants(p)} for p in parents}
                for p in parents:
                    q = int(p.agent_id)
                    ok_c, i_c = self._unlock(st, {p.agent_id} | {d.agent_id for d in hard_descendants(p)})
                    ok_p, i_p = self._unlock(st, {p.agent_id})
                    per[str(q)].update(unlock_clear=ok_c, unlock_clear_idx=i_c, unlock_path=ok_p,
                                       unlock_path_idx=i_p, n_cleared=1 + len(desc[q]),
                                       anc_of_sel=(predicted is not None and predicted in desc[q]),
                                       desc_of_sel=(predicted is not None and q in desc.get(predicted, ())))
            self.last = e
            # chain bookkeeping (selection is deterministic for strategies 0/1 and verified at flush)
            if aid not in self.chains:
                self.chains[aid] = {"w": self.window, "a": aid, "n_fail": 0, "evals0": self.evals - _evals(ag, start, r),
                                    "events": []}
            ch = self.chains[aid]
            ch["n_fail"] += 1
            sel = per.get(str(predicted)) if predicted is not None else None
            multi = len(pset) > 1
            m2 = bool(multi and sel is not None and not sel["unlock_clear"]
                      and any(v["unlock_clear"] for k, v in per.items() if k != str(predicted)))
            ch["events"].append({"id": self.eid, "sel": predicted, "npar": len(pset), "multi": multi, "m2": m2,
                                 "sel_unl_clear": None if sel is None else bool(sel["unlock_clear"]),
                                 "sel_unl_path": None if sel is None else bool(sel["unlock_path"])})
            if branch == "fallback":
                self._close_chain(aid, "forced")
            return r

        def clear_subtree(qself, agent_paths, agent, *rest):
            if self.last is not None:
                self.last["_clears"].append(int(agent.agent_id))
            return orig_clear(qself, agent_paths, agent, *rest)

        M.find_best_path = find_best_path
        M.AgentQueue.clear_subtree = clear_subtree
