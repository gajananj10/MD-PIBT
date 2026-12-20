# Stage 4: Formal model and safe-restoration conditions

This document was written **before** the selective implementation. It is stated against the
actual one-shot code (`oneshot/MD-PIBT/MDPIBT.py`, commit 650da4d); line numbers refer to that file.

## 1. Model of one planning window

* Agents `A = {0..N-1}`, start cells `s_a`, window `w`. A *path* is `π = (π(1),…,π(w))`, with
  `π(0) := s_a`.
* **Conflict.** For `a ≠ b`, `Conf(π_a, π_b)` holds iff there is a `t ∈ {1..w}` with
  * (vertex) `π_a(t) = π_b(t)`, or
  * (swap) `π_a(t-1) = π_b(t) ∧ π_a(t) = π_b(t-1)`.

  This is exactly what `check_path_collision` (l.185) tests. The swap at `t = 1` is checked using the
  `t = 0` occupancy grid `curr_map_layout`. Vertex conflicts at `t = 0` cannot occur, because starts are distinct.
* **Safe paths** `σ_a` (the fallback carried between windows) and the table `S` (`safe_reservations`).
* **Component state** `Σ = (P, π, Q, E_H, E_S, V, cnt, L, att, F)`:
  * `P`: the planned set (keys of `agent_paths`), with paths `π_b` for `b ∈ P`, stored in the table `R` (`reservations`);
  * `Q`: the queue;
  * `E_H` and `E_S`: hard and soft edges. `(u,v) ∈ E_H` means `u ∈ v.parents`. `(u,v) ∈ E_S` means `u ∈ v.soft_parents`;
  * `V`: `visited_agents`. `cnt`: `agent_counters`;
  * `L_a` and `att_a`: the candidate list and `path_attempts`;
  * `F`: agents forced onto their safe path.
  * `root` is the component root, and `rank` the priority rank.

### 1.1 Acceptance predicate (what `find_best_path` accepts)

`Acc(a, π | Σ)` holds iff

* **(A1)** `∀ b ∈ P∖{a}: ¬Conf(π, π_b)`. This is the `reservations` check (l.486).
* **(A2)** `∀ b ∈ T(a,Σ): ¬Conf(π, σ_b)`. This is the `temp_reservations` check (l.456–480), where
  * EPIBT mode: `T = {b ∉ P, b ≠ a : rank(b) < rank(root) ∨ cnt(b) ≥ max_replans}`;
  * PIBT mode: `T = {b ∉ P, b ≠ a : b ∈ V ∨ cnt(b) ≥ max_replans}`.
* **(A3)** `|{b ∉ P, b ≠ a : Conf(π, σ_b)}| ≤ B`, where `B` is `max_bump_agents` (l.490–500).

### 1.2 Acceptance effect (l.623–677)

`Eff(a, π)` performs these updates:

* `P ← P ∪ {a}`, `π_a ← π`, and `π` is added to `R`;
* for each `b ∉ P` with `Conf(π, σ_b)`: add `(a,b)` to `E_H` and `Q.push_back(b)`;
* for each `b ∈ P∖{a}` with `Conf(π, σ_b)`: add `(a,b)` to `E_S`;
* `Q.remove(a)`.

### 1.3 Invariants on which window validity rests

* **I0 (safe consistency).** `∀ a ≠ b: ¬Conf(σ_a, σ_b)`.
* **I1 (planned consistency).** `∀ a ≠ b ∈ P: ¬Conf(π_a, π_b)`.
* **I2 (coverage).** `∀ a ∈ P, b ∉ P, b ≠ a: Conf(π_a, σ_b) ⇒ (a,b) ∈ E_H ∧ b ∈ Q`.

**Window validity.** When `Q = ∅`, I2 means no planned path conflicts with an unplanned safe path. Together with
I0 and I1, the assignment `ρ_a = π_a` for `a ∈ P` and `ρ_a = σ_a` otherwise is pairwise conflict-free. That assignment
becomes the next component's `σ`, so I0 is re-established.

**Proof sketch that the upstream operations preserve I0–I2.**

* *Acceptance* is guarded by A1, which gives I1. `Eff` adds a hard edge and enqueues every unplanned
  agent whose safe path conflicts, which gives I2.
* *`clear_subtree(p)`* removes the paths of `D = {p} ∪ hard-desc(p)`. A subset of `P` stays pairwise consistent, so I1
  holds. The edges it deletes all start at nodes of `D`, so any edge `(a,b)` with `a ∈ P` survives. Nodes of `D` with a
  remaining (or soft-converted) hard parent are re-queued. Soft edges `(x,d)` into a cleared `d` become hard edges, and `d` is
  queued, which restores I2 for the pair `(x,d)`, because the soft edge meant `Conf(π_x, σ_d)`.
* *Fallback* (l.598–620): every hard parent of the failing agent `f` is cleared before `f` takes `σ_f`. By I2 those are the
  only planned agents conflicting with `σ_f`, so I1 holds.

This is an argument, not a machine-checked proof. Every solution produced in this project is also checked by the
independent validator.

## 2. What can be preserved

When agent `f` fails, the upstream selects a parent `p` and calls `clear_subtree(p)` **before** `p` chooses its new path.
Every `d ∈ D∖{p}` loses its path `π_d`. Its candidate list is also emptied (`all_paths = []`) and its attempt index is reset.

**Stash.** At that moment, for every `d ∈ D∖{p}` with `d ∈ P` and `d ∉ F`, we record
`stash(d) = (π̂_d, L_d, att_d, seq_d, Ĥ_d)`:

* `π̂_d`: the path being invalidated;
* `L_d`, `att_d`: its candidate list and attempt index;
* `seq_d`: its acceptance sequence number in this component;
* `Ĥ_d`: its hard parents at stash time.

The upstream `clear_subtree` then runs **unchanged**: same graph surgery, same soft-to-hard conversion, same queue.

**Trigger.** Restoration is attempted right after the replanned parent `p` (or, in a fallback, the selected
parent `main_p`) completes `Eff` with its new path `π'_p`. Pending entries are processed in increasing `seq_d`. Each entry is
attempted **once** and then discarded, whether or not it is restored.

### 2.1 Safe-restoration conditions

An existing descendant plan `π̂_d` is restored at the current state `Σ` iff **all** of the following hold.

| | Condition | Requirement it covers |
|---|---|---|
| R0 | `d ∉ P`: `d` has not been re-planned meanwhile; `d ∉ F` | stale-entry guard |
| R1 | `∀ b ∈ P: ¬Conf(π̂_d, π_b)`, i.e. A1 against the **whole current reservation table** | new parent path `π'_p`; all committed reservations; **every** other hard parent (multi-parent); converted soft parents; already restored agents; vertex **and** swap conflicts |
| R2 | A2: `∀ b ∈ T(d,Σ): ¬Conf(π̂_d, σ_b)` | same search constraints as upstream (higher-priority / maxed-out safe paths) |
| R3 | A3: at most `B` unplanned safe paths conflict with `π̂_d` | same bump bound as upstream |
| R4 | *(cascade policy, default)* `Ĥ_d ⊆ P`: every agent that was a hard parent of `d` when it was stashed is planned now (restored or re-planned) | descendants of a non-restored agent are not preserved; no priority inversion |

If R0–R4 hold, we apply `Eff(d, π̂_d)` (the *same* code path as a normal acceptance), set `V ← V ∪ {d}`,
`L_d ← stash.L_d` and `att_d ← stash.att_d`. Otherwise **nothing** is done: `d` stays exactly as the upstream left it
(queued if it has a hard parent, dropped otherwise). This is the conservative fallback to upstream subtree invalidation.

**Multiple parents (requirement 6).** R1 is checked against the entire `R`, not against `p`. If `d` has hard parents
`{p, q₁, …, q_k}`, then each `q_i` is either in `P` (so its path is in `R` and R1 checks it) or was itself cleared. In the
second case R4 requires `q_i` to have been restored or re-planned before `d` is considered. Compatibility with one parent
is never sufficient.

**Descendants of a preserved agent (requirement 5f).** Restoring `d` is a full acceptance. `Eff` re-creates hard edges
from `d` to every currently unplanned agent whose safe path `π̂_d` hits, including `d`'s former, still-stashed children.
Each child is then checked on its own merits (R0–R4), against a table that now contains `π̂_d`.

**Soft dependencies (requirement 5d).**

* Incoming soft edges of `d` were converted to hard edges by the unchanged upstream clear. They remain as ordinary hard
  edges `(x,d)` with `x ∈ P`, the normal state of a planned child.
* `Eff` recomputes outgoing soft edges for `d` against the current `P`.
* Soft edges of cleared agents were already removed by the upstream recursion.

**Policy `independent` (ablation only).** This drops R4. It is still safe (see §3), but a restored child may now block an
unrestored ancestor that originally pushed it, which inverts the priority-inheritance order. It is not the default.

### 2.2 Lemma (ordering)

If `(u,v) ∈ E_H` was created by `Eff(u, ·)`, then `v ∉ P` at that time, so `seq_u < seq_v`. Soft-to-hard conversion keeps
this order, because the soft edge `(x,d)` meant `d ∈ P` before `x` was accepted, so `seq_d < seq_x`. A single pass in `seq`
order therefore visits every stashed hard parent before its children, so R4 can be decided in one pass.

## 3. Theorem (restoration preserves validity)

*If `Σ` satisfies I0–I2 and `d` satisfies R0 and R1, then `Eff(d, π̂_d)(Σ)` satisfies I0–I2.*

Proof.

* I0 is untouched.
* I1 holds for pairs `(d, b)` with `b ∈ P` by R1. Other pairs are unchanged.
* I2:
  * For pairs `(d, b)` with `b ∉ P`, `Eff` adds the hard edge and enqueues `b`.
  * The obligations with `d` as the *unplanned* side disappear, because `d` is now in `P`.
  * Other pairs are unchanged. Removing `d` from `Q` affects only obligations whose unplanned agent is `d`, and these
    disappear.

∎

Hence, by §1.3, any window that terminates with `Q = ∅` produces a conflict-free assignment. **Only R0–R1 are needed for
safety.** R2–R4 are *fidelity* conditions: they make the restored path one that MD-PIBT's own search could accept in
the current state.

**Termination.** Restoration performs no queue iteration and increments no counter. Each stash entry is attempted at
most once, so the number of restoration attempts is at most the number of invalidated planned agents. No new kind of
loop is introduced. Whether the upstream loop always terminates is not claimed here.

**Determinism.** The tie-breaking in candidate enumeration uses the global `random` stream (l.428). Any change in how
many enumerations occur shifts all later tie-breaks, so two algorithms diverge even when they make the same decision.
Controlled A/B runs therefore use a *controlled tie-break*, `Random("seed|window|start|goal")`, applied identically to
both algorithms (`run_experiment.py --tiebreak controlled`).

## 4. Candidate-list cache (separate mechanism, ablation `--cache`)

`L_a` depends only on `(map, s_a, g_a, h_a, w)` and the tie-break. Under the controlled tie-break, re-enumeration within
a window returns the *identical* list, so reusing the cached list (with `att` reset to 0, as upstream does) is
**behaviour-identical** to upstream. This is tested exactly. Under the global tie-break it is a different but equally
distributed tie order. The cache is evaluated separately from restoration, so the two sources of savings are not
conflated.

## 5. Complexity

Notation: `N` agents; `K ≤ min(5^w, 625)` candidates per agent (125 for `w=3`); `|D|` the size of the cleared set;
`|Q|` the queue length.

| Operation | Upstream cost | Notes |
|---|---|---|
| `find_best_path` call | `O(N·w + j·w)` | builds `temp_reservations` from **all** safe paths, then scans `j` candidates |
| candidate enumeration | `O(K·w + K log K)` | BFS + sort |
| `clear_subtree(p)` | `O(|D|·(w + |Q|))` | `insert_front` / `remove_agent` rebuild the deque |
| re-planning an invalidated `d` | enumeration + ≥1 `find_best_path` | the cost restoration can avoid |

| Selective operation | Cost |
|---|---|
| stash (before clear) | `O(|D|)` (references only; paths and lists are not copied) |
| restoration check of one `d` | `O(w·deg + |Ĥ_d|)`: R1 and R3 are `w` lookups in `R` and `S`; R2 is computed as `w` lookups in `S` plus a membership test of the owner in `T`, instead of rebuilding `temp_reservations` (`O(N·w)`) |
| successful restoration | the above plus `Eff`: `O(w + |Q|)` |

Per clear event, the worst-case extra work is `O(|D|·(w + |Q|))`, which is the same order as the clear itself.
When a restoration succeeds, it replaces one enumeration (`O(K w + K log K)`) plus at least one `find_best_path`
(`O(N·w + j·w)`).

**Bounds measured on the upstream (§6 of the stage report).** With `B = 1`, `invalidated_planned = 0` in every run, so
restoration has nothing to act on. With `B = 1000`, invalidated planned agents are a minority of all rebuilds. The
possible saving is therefore bounded by the rebuild share of enumeration time, which is ≤ 14% of builds in the probe
runs. This bound is reported before any comparison is made.

## 6. Revision after the controlled study (S1): rootedness, condition R5

**Finding.** In the S1 multi-dependency runs (max_bump_agents=1000, 100 configurations), the v1 policy
(R0–R4, `cascade`) reached the upstream's "failing agent without a parent" state (`pdb.set_trace`, l.596)
in **21/100 runs**, both with and without the cache. The original had **0/100**. All produced
solutions were valid, so the safety theorem of §3 was not contradicted. Liveness was.

**Diagnosis** (`tools/diag_liveness.py`, the diagnostic counters `restored_not_in_queue`, `restored_without_hard_parent`
and `parentless_failure` in `selective_mdpibt.py`):

* In every reproduced crash, the failing agent had earlier been restored *without any hard parent*.
* Every restoration without a hard parent was a restoration of an agent **not in the queue**. That is an agent
  the upstream clear had dropped, which would have stayed unplanned on its safe path.
* Such an agent `d` is planned but unreachable from the component root via hard edges. When a hard child of `d`
  later fails, `d` is selected as the parent to replan and is inserted at the queue front. When `d` itself then
  fails, it has no parent to escalate to.

**Invariant I3 (rootedness).** Every `a ∈ P` that is not the component root and not forced (`a ∉ F`) has at least one
hard parent.

* Upstream maintains it: an agent is planned only when taken from the queue. Agents are queued only as hard
  children, as re-queued nodes that still have a hard parent, or as the replanning parent `p`, which was itself planned
  and rooted. Clears remove children together with their incoming edges.
* This is an argument, not a proof. Empirically, I3 is asserted before every queue iteration in the integration tests
  with `restore=none`, and no violation occurred.
* I3 is what guarantees that a planned agent asked to replan can escalate.

**R5 (rooted).** Restore `d` only if `d ∈ Q`, i.e. only if the upstream is itself about to re-plan `d`.

* A queued `d` has at least one hard parent in `P`.
* Restoration then never plans an agent the upstream would leave unplanned. It only replaces a re-search the
  upstream is about to perform, with the same hard parents.
* `Eff` keeps `d`'s incoming hard edges, so I3 is preserved.

R5 is a liveness/fidelity condition. The safety theorem (§3, R0–R1) is unchanged.

**Default policy is now `rooted` = R0–R5.** `cascade` (R0–R4) is kept only to reproduce the v1 finding.
`tests/test_integration.py::test_cascade_v1_policy_can_break_rootedness` documents it, and
`test_rooted_policy_never_restores_unqueued_agents` together with the I3 assertion guard the fix. Liveness of the
rooted policy is **not proven**. It is measured in the re-run study.
