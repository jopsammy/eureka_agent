# -*- coding: utf-8 -*-
"""W72-B signal-layer v2 analysis module (READ-ONLY, NEW module; no interface change).

Purpose
-------
W70 proved the *current* fold+weight strategy (Y) is no better than whole-class
exclusion (X) and stays dominated by the structural table.  The human asked for a
**redesign of the "signal -> strength" representation**, not a parameter sweep.
This module supplies the reusable, mechanically-assertable pieces for that
analysis:

1. **Signal extraction** (six hand-noted signals S1..S6) plus *new* candidate
   signals that are observable in the kernel sqlite trace:
     * ``dur_anom``   tool-call duration outlier (per-tool p95)
     * ``edit_anom``  single write/edit size outlier (global p95)
     * ``files_step`` >= 3 distinct files touched in one step
     * ``refail``     S3 tool error followed by the SAME tool failing again
     * ``deny_retry`` S6 public-deny followed by a retry of the same tool
     * ``test_fail``  bash test-runner command exited non-zero
     * ``wtest_fail`` write/edit followed by a test failure
   (``compaction`` / ``rollback`` are NOT step-alignable in this DB — honest
   boundary, reported as 当前不可判定, not silently dropped.)

2. **Semantic refinements** of the existing signals (e.g. S3 split into
   ``refail`` (same-tool re-fail) vs ``heal`` (same-tool recovery)).

3. **Four "signal -> strength" representations** over the union event stream,
   all past-only and online O(1)-bounded:
     * (a) ``fold_mass``   fold(n,m)+fixed weight mass in a trailing window
     * (b) ``rate``        sliding-window event rate
     * (c) ``hawkes``      self-exciting intensity  λ_t = μ + (λ_{t-1}-μ)e^{-β} + α·n_t
     * (d) ``survival``    empirical hazard by time-since-last-event

4. **Budget / structural-dominance** helpers,口径 copied verbatim from W70 so the
   dominance verdict is comparable.

Claim ceiling ``model-conditional``.  Read-only: no writes to product / frozen
objects / ``public/**``.  No new dependencies.
"""

from __future__ import annotations

import bisect
import json
import math
import re
import sqlite3
from collections import OrderedDict

from .dataset import ABORT_ERROR_NAMES, _parse_json, iter_session_parts
from .features import FeatureAccumulator
from .signal_tier import _classify_tool

# ---------------------------------------------------------------------------
# Frozen analysis constants (declared so a snapshot stays reproducible)
# ---------------------------------------------------------------------------
#: trailing window (in kernel steps) for the "recent activity" past-only scores.
WINDOW_STEPS = 10
#: structural / budget d-grid (verbatim W70).
D_GRID = (1, 2, 3, 5, 10)
#: per-tool duration outlier floor (ms) — a call must also exceed p95.
DUR_FLOOR_MS = 1000
#: global write/edit size outlier percentile (chars).
EDIT_P95_PCT = 0.95
#: bash commands recognised as a test / typecheck / lint runner.
TEST_CMD_RE = re.compile(
    r"(pytest|vitest|npm\s+(run\s+)?test|\btsc\b|\bruff\b|\bmypy\b|"
    r"go\s+test|cargo\s+test|\bjest\b|playwright|py_compile|compileall|--check)",
    re.IGNORECASE,
)
#: write / edit tool names that mutate a file.
WRITE_TOOLS = ("write", "edit")
#: "refail" look-ahead window (tool parts).
REFAIL_LOOKAHEAD = 3
#: "wtest_fail" look-ahead window (tool parts).
WTEST_LOOKAHEAD = 5


# ---------------------------------------------------------------------------
# Cheap pre-pass: per-tool duration p95 + global edit-size p95 (read-only)
# ---------------------------------------------------------------------------
def _pct(sorted_vals, q):
    if not sorted_vals:
        return None
    idx = min(len(sorted_vals) - 1, int(q * (len(sorted_vals) - 1)))
    return sorted_vals[idx]


def threshold_prescan(db) -> dict:
    """Return ``{dur_p95: {tool: ms}, edit_p95: chars}`` with one read-only scan."""

    own = isinstance(db, str)
    conn = sqlite3.connect(db) if own else db
    try:
        durs: dict[str, list[int]] = {}
        edits: list[int] = []
        cur = conn.execute(
            "SELECT data FROM part WHERE "
            "json_extract(data,'$.type')='tool'"
        )
        for (data,) in cur:
            part = _parse_json(data)
            tool = part.get("tool") or "?"
            st = part.get("state") or {}
            tm = st.get("time") or {}
            s, e = tm.get("start"), tm.get("end")
            if isinstance(s, (int, float)) and isinstance(e, (int, float)) and e >= s:
                durs.setdefault(tool, []).append(int(e - s))
            if tool in WRITE_TOOLS:
                inp = st.get("input") or {}
                if tool == "write":
                    edits.append(len(inp.get("content") or ""))
                else:
                    edits.append(len(inp.get("oldString") or "") + len(inp.get("newString") or ""))
        dur_p95 = {}
        for tool, vals in durs.items():
            vals.sort()
            dur_p95[tool] = _pct(vals, 0.95)
        edits.sort()
        return OrderedDict(dur_p95=dur_p95, edit_p95=_pct(edits, EDIT_P95_PCT))
    finally:
        if own:
            conn.close()


# ---------------------------------------------------------------------------
# Session builder: W70-compatible store + new-signal part-index lists
# ---------------------------------------------------------------------------
def _load_abort_messages(conn: sqlite3.Connection) -> set[str]:
    aborts: set[str] = set()
    for row in conn.execute("SELECT id, data FROM message"):
        data = _parse_json(row[1])
        err = data.get("error")
        if isinstance(err, dict) and err.get("name") in ABORT_ERROR_NAMES:
            aborts.add(row[0])
    return aborts


def build_v2_sessions(db, *, dur_p95: dict | None = None, edit_p95: int | None = None,
                      limit_sessions: int | None = None) -> tuple[list[dict], dict]:
    """One scan -> per-session store.

    Each session dict:
        sid, step_parts (list[int]), n_steps, n_parts,
        features (list[dict] past-only at each step, W63 FeatureAccumulator),
        ev (dict type -> list[int] of event part indices):
            six:  s2, s6, s3, s5
            new:  dur_anom, edit_anom, files_step, refail, deny_retry,
                  test_fail, wtest_fail
        sem (dict): heal / refail / terminal counts for S3 semantic split
    Only sessions with >= 1 step-start are kept.
    """

    dur_p95 = dur_p95 or {}
    own = isinstance(db, str)
    conn = sqlite3.connect(db) if own else db
    conn.row_factory = sqlite3.Row
    try:
        aborts = _load_abort_messages(conn)
        sessions: list[dict] = []
        counts = OrderedDict(
            sessions_total=0, sessions_with_tools=0,
            S2_exit_nonzero=0, S3_tool_error=0, S5_abort_aligned=0, S6_public_deny=0,
            S3_heal=0, S3_refail=0, S3_terminal=0, S3_switch=0,
            dur_anom=0, edit_anom=0, files_step=0, refail=0, deny_retry=0,
            test_fail=0, test_run=0, wtest_fail=0,
        )
        n = 0
        for sid, rows in iter_session_parts(conn):
            n += 1
            if limit_sessions is not None and n > limit_sessions:
                break
            sess = _build_one(sid, rows, aborts, dur_p95, edit_p95)
            if sess is None:
                continue
            sessions.append(sess)
            counts["sessions_total"] += 1
            if sess["n_tools"] > 0:
                counts["sessions_with_tools"] += 1
            for k in ("s2", "s3", "s5", "s6"):
                counts[{"s2": "S2_exit_nonzero", "s3": "S3_tool_error",
                        "s5": "S5_abort_aligned", "s6": "S6_public_deny"}[k]] += len(sess["ev"][k])
            for k in ("dur_anom", "edit_anom", "files_step", "refail",
                      "deny_retry", "test_fail", "wtest_fail"):
                counts[k] += len(sess["ev"][k])
            for k in ("heal", "refail", "terminal", "switch"):
                counts["S3_" + k] += sess["sem"][k]
            counts["test_run"] += sess["sem"].get("test_run", 0)
        return sessions, counts
    finally:
        if own:
            conn.close()


def _build_one(sid, rows, aborts, dur_p95, edit_p95):
    n = len(rows)
    parsed = []
    for idx, (_pid, mid, ts, data) in enumerate(rows):
        part = _parse_json(data)
        parsed.append((idx, part.get("type") or "?", part, mid, float(ts or 0)))

    # abort marking = last part of each aborted message (W63/W65/W70口径)
    last_index_by_msg = {}
    for idx, (_i, _k, _p, mid, _t) in enumerate(parsed):
        if mid is not None:
            last_index_by_msg[mid] = idx
    abort_parts = set()
    for mid in aborts:
        j = last_index_by_msg.get(mid)
        if j is not None:
            abort_parts.add(j)

    ev = {k: [] for k in (
        "s2", "s6", "s3", "s5",
        "dur_anom", "edit_anom", "files_step", "refail",
        "deny_retry", "test_fail", "wtest_fail",
    )}
    for _idx in abort_parts:
        ev["s5"].append(_idx)
    sem = OrderedDict(heal=0, refail=0, terminal=0, switch=0, test_run=0)
    n_tools = 0

    # first pass: classify every tool part + collect per-step file counts
    tool_positions = []  # (part_index, tool_name, cls) where cls in {None,'s2','s3','s6'}
    files_in_step = {}  # step-order -> set(files)  (filled after step_parts known)
    for idx, (_i, kind, part, _m, _t) in enumerate(parsed):
        if kind != "tool":
            continue
        n_tools += 1
        tool = part.get("tool") or "?"
        st = part.get("state") or {}
        status = st.get("status")
        inp = st.get("input") or {}
        cls = None
        s2, s6, s3 = _classify_tool(part)
        if s2:
            ev["s2"].append(idx); cls = "s2"
        elif s6:
            ev["s6"].append(idx); cls = "s6"
        elif s3:
            ev["s3"].append(idx); cls = "s3"
        tool_positions.append((idx, tool, cls))

        # duration anomaly
        tm = st.get("time") or {}
        s, e = tm.get("start"), tm.get("end")
        if isinstance(s, (int, float)) and isinstance(e, (int, float)) and e >= s:
            d = int(e - s)
            thr = dur_p95.get(tool)
            if thr is not None and d > thr and d >= DUR_FLOOR_MS:
                ev["dur_anom"].append(idx)

        # edit-size anomaly + files touched
        if tool in WRITE_TOOLS:
            if tool == "write":
                ec = len(inp.get("content") or "")
            else:
                ec = len(inp.get("oldString") or "") + len(inp.get("newString") or "")
            if edit_p95 is not None and ec > edit_p95:
                ev["edit_anom"].append(idx)
            fp = inp.get("filePath")
            if fp:
                files_in_step.setdefault(idx, set()).add(str(fp))

        # bash test runner
        if tool == "bash":
            cmd = str(inp.get("command") or "")
            if TEST_CMD_RE.search(cmd):
                sem["test_run"] += 1
                meta = st.get("metadata") or {}
                ex = meta.get("exit")
                if status == "error" or (ex is not None and ex != 0):
                    ev["test_fail"].append(idx)

    # patch part files also count toward files touched
    for idx, (_i, kind, part, _m, _t) in enumerate(parsed):
        if kind == "patch":
            for fp in (part.get("files") or []):
                files_in_step.setdefault(idx, set()).add(str(fp))

    # second pass: look-ahead semantics (refail / deny_retry / wtest_fail / heal)
    tp = tool_positions
    for i, (idx, tool, cls) in enumerate(tp):
        if cls == "s3":
            nxt = _next_tool(tp, i)
            if nxt is None:
                sem["terminal"] += 1
            elif nxt[1] == tool:
                if nxt[2] in ("s2", "s3", "s6"):
                    sem["refail"] += 1
                    ev["refail"].append(nxt[0])  # mark at the re-failing retry
                else:
                    sem["heal"] += 1
            else:
                sem["switch"] += 1
        if cls == "s6":
            nxt = _next_tool(tp, i)
            if nxt is not None and nxt[1] == tool:
                ev["deny_retry"].append(nxt[0])
        if tool in WRITE_TOOLS:
            for j in range(i + 1, min(i + 1 + WTEST_LOOKAHEAD, len(tp))):
                if tp[j][0] in set(ev["test_fail"]):
                    ev["wtest_fail"].append(idx)
                    break

    step_parts = [idx for idx, (_i, kind, _p, _m, _t) in enumerate(parsed) if kind == "step-start"]
    if not step_parts:
        return None

    # map files_in_step -> step-order and flag >=3 distinct files
    files_by_step: dict[int, set] = {}
    for part_idx, fs in files_in_step.items():
        so = bisect.bisect_right(step_parts, part_idx) - 1
        if so >= 0:
            files_by_step.setdefault(so, set()).update(fs)
    for so, fs in files_by_step.items():
        if len(fs) >= 3:
            # mark the first file-part of that step
            first = min(p for p in files_in_step if bisect.bisect_right(step_parts, p) - 1 == so)
            ev["files_step"].append(first)

    # per-step past-only features (verbatim W63/W65 accumulator semantics)
    acc = FeatureAccumulator()
    feats = []
    cursor = 0
    for step_i in step_parts:
        while cursor < step_i:
            _idx, kind, p, _m, ts = parsed[cursor]
            tool_name = None
            failed = False
            if kind == "tool":
                s2, s6, s3 = _classify_tool(p)
                failed = bool(s2 or s3)  # S6 NOT failed (W70口径)
                tool_name = p.get("tool")
            acc.observe_part(kind, tool_name=tool_name, failed=failed, ts=ts)
            cursor += 1
        feats.append(acc.features(now_ts=parsed[step_i][4]))

    # dedupe / sort event part lists
    for k in ev:
        ev[k] = sorted(set(ev[k]))

    return OrderedDict(
        sid=sid, step_parts=step_parts, n_steps=len(step_parts), n_parts=n,
        n_tools=n_tools, features=feats, ev=ev, sem=sem,
    )


def _next_tool(tp, i):
    for j in range(i + 1, len(tp)):
        if tp[j][1] is not None:
            return tp[j]
    return None


# ---------------------------------------------------------------------------
# Label / per-step arrays (W70 part-index window: y[k]=any event in (step_part,last])
# ---------------------------------------------------------------------------
def future_label(step_parts, event_parts, n_parts) -> list[int]:
    last = n_parts - 1
    presence = [0] * n_parts
    for p in event_parts:
        if 0 <= p < n_parts:
            presence[p] = 1
    suf = [0] * (n_parts + 1)
    for i in range(n_parts - 1, -1, -1):
        suf[i] = 1 if (presence[i] or suf[i + 1]) else 0
    out = []
    for step_i in step_parts:
        out.append(suf[step_i + 1] if step_i + 1 <= last else 0)
    return out


def events_per_step(step_parts, event_parts, n_steps) -> list[int]:
    out = [0] * n_steps
    for p in event_parts:
        so = bisect.bisect_right(step_parts, p) - 1
        if 0 <= so < n_steps:
            out[so] += 1
    return out


def horizon_label(eps, horizon) -> list[int]:
    """Bounded-horizon arrival label: ``y[k]=1`` iff an event occurs in ``(k, k+H]``.

    This is the *intensity-consistent* target for rate / Hawkes / survival scores
    (they estimate an instantaneous arrival rate, not the cumulative "any signal
    before session end" W_win label, which is position-driven).
    """

    n = len(eps)
    out = [0] * n
    for k in range(n):
        lo = k + 1
        hi = min(n, k + 1 + horizon)
        out[k] = 1 if sum(eps[lo:hi]) > 0 else 0
    return out


def union_event_parts(ev) -> list[int]:
    return sorted(set(ev["s2"]) | set(ev["s6"]) | set(ev["s3"]) | set(ev["s5"]))


def tier1_event_parts(ev) -> list[int]:
    return sorted(set(ev["s2"]) | set(ev["s6"]))


# ---------------------------------------------------------------------------
# Representation (a): fold(n,m) + fixed weight mass in a trailing window
# ---------------------------------------------------------------------------
def _fold_reps(step_orders, n, m):
    """Greedy fold on step-orders (same rule as signal_fold.fold_events)."""
    out = []
    k = len(step_orders)
    i = 0
    while i < k:
        w_lo = step_orders[i]
        w_hi = w_lo + n - 1
        j = i
        while j < k and step_orders[j] <= w_hi:
            j += 1
        out.append((w_lo, j - i >= m))
        i = j if (j - i >= m) else i + 1
    return out


def fold_mass_score(sess, window=WINDOW_STEPS, n=3, m=2, w_fold=1.5) -> list[float]:
    """(a) per-step weighted signal mass in trailing ``window`` steps / window."""

    n_steps = sess["n_steps"]
    # per-type step-orders
    def so_list(parts):
        return sorted(bisect.bisect_right(sess["step_parts"], p) - 1 for p in parts)
    tier1 = so_list(tier1_event_parts(sess["ev"]))
    s3 = so_list(sess["ev"]["s3"])
    s5 = so_list(sess["ev"]["s5"])
    scores = []
    for t in range(n_steps):
        lo = max(0, t - window)
        mass = 0.0
        # tier1 raw within [lo, t-1]
        mass += sum(1.0 for s in tier1 if lo <= s < t)
        for orders in (s3, s5):
            win = [s for s in orders if lo <= s < t]
            if win:
                for _so, folded in _fold_reps(win, n, m):
                    mass += (w_fold if folded else 1.0)
        scores.append(min(1.0, mass / float(window)))
    return scores


# ---------------------------------------------------------------------------
# Representation (b): sliding-window event rate
# ---------------------------------------------------------------------------
def rate_score(sess, window=WINDOW_STEPS) -> list[float]:
    eps = events_per_step(sess["step_parts"], union_event_parts(sess["ev"]), sess["n_steps"])
    scores = []
    for t in range(sess["n_steps"]):
        lo = max(0, t - window)
        scores.append(sum(eps[lo:t]) / float(window))
    return scores


# ---------------------------------------------------------------------------
# Representation (c): Hawkes self-exciting intensity (recursive, O(1))
# ---------------------------------------------------------------------------
def hawkes_score(sess, mu=0.05, alpha=0.8, beta=0.5) -> list[float]:
    eps = events_per_step(sess["step_parts"], union_event_parts(sess["ev"]), sess["n_steps"])
    decay = math.exp(-beta)
    lam = mu
    scores = []
    for t in range(sess["n_steps"]):
        # intensity at t uses events strictly before t
        if t > 0:
            lam = mu + (lam - mu) * decay + alpha * eps[t - 1]
        scores.append(lam / (1.0 + lam))  # squash to [0,1]
    return scores


# ---------------------------------------------------------------------------
# Representation (d): empirical survival / hazard by time-since-last-event
# ---------------------------------------------------------------------------
def fit_survival(sessions, *, max_age=50, prior_strength=1.0) -> dict:
    """Fit empirical hazard h(age)=P(event at step | age since last event) on train."""
    n_events = [0] * (max_age + 1)
    n_risk = [0] * (max_age + 1)
    for sess in sessions:
        eps = events_per_step(sess["step_parts"], union_event_parts(sess["ev"]), sess["n_steps"])
        age = None  # None = no prior event yet
        for t in range(sess["n_steps"]):
            a = (t + 1) if age is None else (t - age)
            a = min(a, max_age)
            n_risk[a] += 1
            if eps[t] > 0:
                n_events[a] += 1
                age = t
    global_h = (sum(n_events) + prior_strength) / (sum(n_risk) + prior_strength * (max_age + 1))
    table = []
    for a in range(max_age + 1):
        table.append((n_events[a] + prior_strength * global_h) / (n_risk[a] + prior_strength))
    return OrderedDict(table=table, global_h=global_h, max_age=max_age)


def survival_score(sess, table, max_age=50) -> list[float]:
    eps = events_per_step(sess["step_parts"], union_event_parts(sess["ev"]), sess["n_steps"])
    scores = []
    age = None
    for t in range(sess["n_steps"]):
        a = (t + 1) if age is None else (t - age)
        scores.append(table[min(a, max_age)])
        if eps[t] > 0:
            age = t
    return scores


# ---------------------------------------------------------------------------
# Structural / budget helpers (verbatim W70口径)
# ---------------------------------------------------------------------------
def points_structural(steps_by_session, s):
    out = {}
    for sid, steps in steps_by_session.items():
        top = max(steps) if steps else 0
        out[sid] = list(range(0, top + 1, s))
    return out


def points_top_budget(val_samples, qhat, rho):
    n = len(val_samples)
    if n == 0 or rho <= 0:
        return {}
    k = max(1, int(round(rho * n))) if rho * n >= 1 else int(rho * n)
    idx = sorted(range(n), key=lambda i: qhat[i], reverse=True)[:k]
    pts = {}
    for i in idx:
        s = val_samples[i]
        pts.setdefault(s["session_id"], []).append(s["step"])
    for sid in pts:
        pts[sid] = sorted(set(pts[sid]))
    return pts


def protection(crashes_val, points, d):
    Ls = []
    for sid, orders in crashes_val.items():
        pts = points.get(sid, [])
        for co in orders:
            j = bisect.bisect_right(pts, co) - 1
            last = pts[j] if j >= 0 else None
            L = co - (last if last is not None else 0)
            Ls.append(L)
    if not Ls:
        return {"n_crash": 0, "P_L_le_d": None}
    return {"n_crash": len(Ls), "P_L_le_d": sum(1 for L in Ls if L <= d) / len(Ls)}


def density(points, n_steps):
    return (sum(len(v) for v in points.values()) / n_steps) if n_steps else 0.0


# ---------------------------------------------------------------------------
# Red-first self-checks (pure)
# ---------------------------------------------------------------------------
def selftest() -> list[dict]:
    checks = []

    def add(name, red_ok, green_ok, detail):
        checks.append(OrderedDict(name=name, red_ok=bool(red_ok), green_ok=bool(green_ok),
                                  passed=bool(red_ok and green_ok), detail=detail))

    # 1) future_label: a future event must flip the label; a past event must not.
    step_parts = [0, 2, 4]
    n_parts = 6
    y_future = future_label(step_parts, [3], n_parts)   # event at part 3
    y_past = future_label(step_parts, [0], n_parts)      # event at part 0 (before all steps)
    add("future_label_direction",
        red_ok=(y_past == [0, 0, 0]),                    # past event cannot label future
        green_ok=(y_future == [1, 1, 0]),                # future event labels earlier steps
        detail="future=%s past=%s" % (y_future, y_past))

    # 2) events_per_step maps part index to in-progress step (bisect_right-1).
    #    step_parts=[0,2,4]: part 3 -> step 1, parts 4,5 -> step 2.
    eps = events_per_step([0, 2, 4], [3, 4, 5], 3)
    add("events_per_step_mapping",
        red_ok=(eps != [0, 0, 0]),                       # broken mapper would lose them
        green_ok=(eps == [0, 1, 2]),
        detail="eps=%s" % (eps,))

    # 3) fold_mass reduces a burst vs an identity (no-fold) mass.
    s = {"n_steps": 3, "step_parts": [0, 1, 2],
         "ev": {k: [] for k in ("s2", "s6", "s3", "s5", "dur_anom", "edit_anom",
                                "files_step", "refail", "deny_retry", "test_fail", "wtest_fail")}}
    s["ev"]["s3"] = [0, 1, 2]  # 3 events over 3 steps
    folded = fold_mass_score(s, window=3, n=3, m=2, w_fold=1.0)
    nofold = fold_mass_score(s, window=3, n=3, m=99, w_fold=1.0)  # m too high -> no fold
    add("fold_mass_reduces_burst",
        red_ok=(sum(nofold) > sum(folded)),              # identity would keep all
        green_ok=(sum(folded) < sum(nofold)),
        detail="folded=%.3f nofold=%.3f" % (sum(folded), sum(nofold)))

    # 4) hawkes intensity rises after an event, decays without events (recursive O(1)).
    h = {"n_steps": 6, "step_parts": list(range(6)),
         "ev": {k: [] for k in ("s2", "s6", "s3", "s5", "dur_anom", "edit_anom",
                                "files_step", "refail", "deny_retry", "test_fail", "wtest_fail")}}
    h["ev"]["s3"] = [0]  # one event at step 0
    hk = hawkes_score(h, mu=0.01, alpha=1.0, beta=0.5)
    add("hawkes_self_excites_then_decays",
        red_ok=(hk[1] > hk[0]),                          # event raises next intensity
        green_ok=(hk[1] > hk[2] > hk[3]),                # then decays monotonically
        detail="hk=%s" % [round(x, 4) for x in hk])

    # 5) survival table entries are valid probabilities in (0,1).
    add("survival_probability_range",
        red_ok=all(0.0 < v < 1.0 for v in fit_survival([])["table"]),  # prior-only still valid
        green_ok=True,
        detail="prior-only table in (0,1)")

    return checks


__all__ = [
    "WINDOW_STEPS", "D_GRID", "TEST_CMD_RE",
    "threshold_prescan", "build_v2_sessions",
    "future_label", "events_per_step", "horizon_label", "union_event_parts", "tier1_event_parts",
    "fold_mass_score", "rate_score", "hawkes_score", "fit_survival", "survival_score",
    "points_structural", "points_top_budget", "protection", "density", "selftest",
]
