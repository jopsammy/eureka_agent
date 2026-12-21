# -*- coding: utf-8 -*-
"""R17-RERUN-V4 -- shared, side-effect-free sample logic for the two n>=21 runners.

This module is deliberately PURE with respect to the running stack:
  * no CDP connection, no socket, no subprocess, no directory creation at import;
  * only stdlib (json/os/math/sqlite3), so `redfirst_v4.py` can import it offline.

What lives here (single source, no fork across the two runners):
  * identity extraction (`identity_from_record`)            -- CONTRACT_V4 §5
  * target-terminal second evidence (`target_terminal_count`) -- CONTRACT_V4 §5 (P5)
  * sample extraction (`extract_sample`, arm = root | child)
  * validity predicate (`validate_sample`)                   -- CONTRACT_V4 §5
  * frozen invalid classification (`classify_invalid`)        -- CONTRACT_V4 §5
  * product-anomaly predicate (instrument-established red)
  * distribution helpers (nearest-rank, CONTRACT_V4 §4)

Identity semantics (IMPORTANT, do not overclaim):
  `stop_pilot_r17.py` v1 records `t_stop`/`t_ui` on ONE renderer page clock and computes
  `D_total = t_ui - t_stop`. It does NOT record `A_main` / `B_render` / a cross-process
  main-frame timestamp. Therefore the strict cross-process identity
  `|D_total-(A_main+B_render)|<=2ms` (manifest r17add_dtotal_child_stop_n21) is not
  available from this instrument. `identity_from_record` uses, in order:
    1. `rec.identity_ms`               (explicit, if a future instrument adds it)
    2. `rec.identity.abs_err_ms`       (explicit nested form)
    3. `|D_total-(A_main+B_render)|`   (when A_main/B_render exist)
    4. `|D_total-(t_ui-t_stop)|`       (instrument consistency: the same event pair
                                        recorded twice; basis labelled)
  If none is available the sample has `identity_ms=None` and is invalid
  (`identity_missing`), never silently passed. Case (4) is labelled
  `identity_scope="instrument_consistency"`; it is NOT a cross-process identity and
  must not be quoted as one. It can still go red (see redfirst_v4.py), so it is not a
  tautology.

No product / public / current-note / dev-77 / shared-surface writes happen here.
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
import time

IDENTITY_TOL_MS = 2.0
IDENTITY_SCOPE_CROSS = "cross_process(A_main+B_render)"
IDENTITY_SCOPE_INSTR = "instrument_consistency(t_ui-t_stop)"

# Fields every sample row carries (append-only JSONL; nulls are explicit, never absent).
SAMPLE_FIELDS = [
    "case_id", "arm", "record_mode", "segment", "verdict", "reason",
    "pointer_mode", "dom_click_used", "trusted_n", "trusted_types",
    "hit_inAnchor", "hit_top_tag", "t_stop", "t_stop_from_trusted", "t_ui",
    "D_total", "terminal_count", "terminal_reason", "root_terminal_count",
    "target_session", "target_terminal_count", "target_terminal_basis",
    "target_terminal_reason",
    "identity_ms", "identity_ok", "identity_basis", "identity_scope",
    "polls", "max_node", "max_label", "fs_exit_for_pause_reason",
    "select_gate_ok", "action_gate_ok", "confirm_gate_ok", "terminate_modal_open",
    "wall_actual_s", "evidence_path",
    # R17-RERUN-V4 leaf ORACLE (append-only evidence fields; never part of the valid predicate):
    # which DOM value produced t_ui, and what the root DOM looked like when it did/didn't flip.
    "t_ui_basis", "root_dom_state_at_flip", "root_dom_activity_at_flip",
    "observer_installed_at", "observer_install_to_stop_ms", "root_dom_no_flip",
    # R17-RERUN-V4 leaf UD-SAMPLE (C): completed-bucket KPI semantics (human-ruled).
    # `pre_stop_root_terminal_reason` is the root truth terminal read BEFORE the pause;
    # a `completed` reason means the run ended naturally -> natural_completion bucket,
    # NOT a root-stop KPI sample and NOT a DOM-flip gap.
    "pre_stop_root_terminal_reason", "natural_completion",
    # R17-RERUN-V4 leaf FLIP55 (D): 41s -> 55s flip-window reporting (append-only; NEVER
    # part of the frozen valid predicate). flip_late_rescued = flip landed in (41s, 55s];
    # dom_succeeded_vs_interrupted = DOM ended succeeded while the kernel said interrupted
    # (not a stop; stays invalid); tree_short = invalid_reason == tree_short_model.
    "flip_window_s", "flip_wait_ms", "flip_watch_budget_ms", "flip_first_observed_at_s",
    "flip_early_exit_reason", "flip_late_rescued", "dom_succeeded_vs_interrupted",
    "tree_short",
]

# Pointer-proof failure reasons -> CONTRACT_V4 §5 `invalid(pointer_not_real)`.
POINTER_INVALID_REASONS = {
    "pointer_mode_not_real",
    "dom_click_used_not_false",
    "trusted_n_lt_2",
    "hit_not_in_anchor",
    "t_stop_not_from_trusted",
    "pointer_trusted_evidence_missing",
    "trusted_pointer_landed_off_target",
    "pointer_step_select",
    "pointer_step_action",
    "pointer_step_confirm",
    "hit_not_in_anchor(pre_case)",
}

GATE_INVALID_REASONS = {
    "invalid(root_idle_before_gate)",
    "gate_not_reached_while_busy",
    "no_busy_child_anchor_for_control_arm",
}


def _finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _as_float(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


# ---------------------------------------------------------------- distribution
def nearest_rank(sorted_vals, p: float):
    n = len(sorted_vals)
    if n == 0:
        return None
    rank = int(math.ceil(p * n))
    rank = max(1, min(n, rank))
    return sorted_vals[rank - 1]


def dist_stats(values) -> dict:
    vals = sorted(float(v) for v in values if _finite(v))
    n = len(vals)
    if n == 0:
        return {"n": 0, "p50": None, "p95": None, "max": None, "min": None, "mean": None}
    return {
        "n": n,
        "p50": round(nearest_rank(vals, 0.50), 1),
        "p95": round(nearest_rank(vals, 0.95), 1),
        "max": round(vals[-1], 1),
        "min": round(vals[0], 1),
        "mean": round(sum(vals) / float(n), 1),
    }


# ---------------------------------------------------------------- identity
def identity_from_record(rec: dict) -> dict:
    """Return {identity_ms, basis, scope, ok}. Never fabricates a value."""
    rec = rec or {}
    v = rec.get("identity_ms")
    if _finite(v):
        return {"identity_ms": round(abs(float(v)), 3), "basis": "record.identity_ms",
                "scope": "recorded", "ok": abs(float(v)) <= IDENTITY_TOL_MS}

    ident = rec.get("identity")
    if isinstance(ident, dict):
        v = ident.get("abs_err_ms")
        if _finite(v):
            return {"identity_ms": round(abs(float(v)), 3),
                    "basis": "record.identity.abs_err_ms", "scope": "recorded",
                    "ok": abs(float(v)) <= IDENTITY_TOL_MS}

    a, b, d = rec.get("A_main"), rec.get("B_render"), rec.get("D_total")
    if _finite(a) and _finite(b) and _finite(d):
        err = abs(float(d) - (float(a) + float(b)))
        return {"identity_ms": round(err, 3), "basis": "|D_total-(A_main+B_render)|",
                "scope": IDENTITY_SCOPE_CROSS, "ok": err <= IDENTITY_TOL_MS}

    t_stop, t_ui = rec.get("t_stop"), rec.get("t_ui")
    if _finite(t_stop) and _finite(t_ui) and _finite(d):
        err = abs(float(d) - (float(t_ui) - float(t_stop)))
        return {"identity_ms": round(err, 3), "basis": "|D_total-(t_ui-t_stop)|",
                "scope": IDENTITY_SCOPE_INSTR, "ok": err <= IDENTITY_TOL_MS}

    return {"identity_ms": None, "basis": "absent", "scope": "unavailable", "ok": False}


# ---------------------------------------------------------------- target terminal (P5)
def _cherry_kernel_sid(cherry_db: str, cherry_id: str):
    if not cherry_db or not cherry_id or not os.path.isfile(cherry_db):
        return None, {"error": "cherry_db_missing" if not os.path.isfile(cherry_db or "")
                      else "no_cherry_id"}
    try:
        con = sqlite3.connect("file:%s?mode=ro" % cherry_db.replace("\\", "/"), uri=True)
        try:
            # A cherry id can have mirrored rows (kernel re-created the root); take the
            # newest row that actually carries an agent_session_id.
            row = con.execute(
                "SELECT agent_session_id FROM sessions "
                "WHERE id=? AND agent_session_id IS NOT NULL AND agent_session_id<>'' "
                "ORDER BY updated_at DESC LIMIT 1", (cherry_id,)).fetchone()
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s:%s" % (type(exc).__name__, str(exc)[:140])}
    if not row or not row[0]:
        return None, {"error": "agent_session_id_missing"}
    return str(row[0]), {}


def _terminal_rows(truth_db: str, kernel_sid: str):
    if not truth_db or not kernel_sid or not os.path.isfile(truth_db):
        return None, {"error": "truth_db_missing" if not os.path.isfile(truth_db or "")
                      else "no_kernel_sid"}
    try:
        con = sqlite3.connect("file:%s?mode=ro" % truth_db.replace("\\", "/"), uri=True)
        try:
            rows = list(con.execute(
                "SELECT seq, appended_at_ms, data FROM event "
                "WHERE aggregate_id=? AND type='session.terminal' "
                "ORDER BY seq DESC LIMIT 10", (kernel_sid,)))
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s:%s" % (type(exc).__name__, str(exc)[:140])}
    return rows, {}


def target_terminal_count(cherry_db: str, truth_db: str, cherry_id: str,
                          wait_s: float = 10.0, interval_s: float = 0.25) -> dict:
    """Read-only target-child terminal count (CONTRACT_V4 §5: unique target terminal).

    Bounded wait (default 10s) because the kernel append can lag the renderer flip.
    Never fabricates: on any failure `count` is None with an explicit reason.
    """
    out = {"count": None, "reason": None, "basis": "truth.event.session.terminal(target)",
           "cherry_id": cherry_id, "kernel_sid": None, "waited_ms": 0.0, "error": None}
    if not cherry_id:
        out["error"] = "no_child_stop_target"
        return out
    kernel_sid, why = _cherry_kernel_sid(cherry_db, cherry_id)
    out["kernel_sid"] = kernel_sid
    if not kernel_sid:
        # Fallback: allow the id to already be a kernel aggregate id (read-only; labelled).
        direct, _ = _terminal_rows(truth_db, cherry_id)
        if direct:
            out["kernel_sid"] = cherry_id
            out["basis"] = "truth.event.session.terminal(target_id_as_kernel)"
            out["count"] = len(direct)
            try:
                data = json.loads(direct[0][2] or "{}")
            except Exception:  # noqa: BLE001
                data = {}
            out["reason"] = data.get("reason")
            out["fallback"] = "cherry_to_kernel_failed:%s" % json.dumps(why, ensure_ascii=False)
            return out
        out["error"] = "cherry_to_kernel_failed:%s" % json.dumps(why, ensure_ascii=False)
        return out
    t0 = time.monotonic()
    rows = []
    while True:
        rows, why = _terminal_rows(truth_db, kernel_sid)
        if rows:
            break
        if why:
            out["error"] = "truth_read_failed:%s" % json.dumps(why, ensure_ascii=False)
            return out
        if time.monotonic() - t0 >= max(0.0, float(wait_s)):
            break
        time.sleep(max(0.05, float(interval_s)))
    out["waited_ms"] = round((time.monotonic() - t0) * 1000, 1)
    out["count"] = len(rows)
    if rows:
        try:
            data = json.loads(rows[0][2] or "{}")
        except Exception:  # noqa: BLE001
            data = {}
        out["reason"] = data.get("reason")
    return out


# ---------------------------------------------------------------- extraction
def _first_terminal_event(rec: dict) -> dict:
    term = rec.get("terminal") or {}
    events = term.get("events") or []
    return events[0] if events else {}


def _pointer_step(rec: dict, arm: str) -> dict:
    if arm == "child":
        step = rec.get("confirm")
        if not isinstance(step, dict):
            step = (rec.get("pointer_steps") or {}).get("confirm") or {}
        return step if isinstance(step, dict) else {}
    step = rec.get("pause") or rec.get("pause_pointer") or {}
    return step if isinstance(step, dict) else {}


def _gate_ok(step) -> bool:
    step = step or {}
    return bool(step.get("ok")
                and int(step.get("trusted_n") or 0) >= 2
                and (step.get("hit") or {}).get("inAnchor") is True)


def extract_sample(rec: dict, case_id: str, evidence_path: str, arm: str,
                   cherry_db: str = None, truth_db: str = None) -> dict:
    """Build one sample row from a stop_pilot.json record.

    `arm` is "root" (R17 root-stop) or "child" (P5 same-stack child-stop).
    `cherry_db` / `truth_db` are only used for the child target-terminal lookup; if the
    record already carries `target_terminal_count` (offline fixtures) that value wins.
    """
    rec = rec or {}
    step = _pointer_step(rec, arm)
    trusted = step.get("trusted") or {}
    types = list(trusted.get("types") or [])
    hit = step.get("hit") or {}
    pts = rec.get("poll_trace_summary") or {}
    fs = rec.get("fs_exit_for_pause") or {}
    t_stop = rec.get("t_stop")
    ident = identity_from_record(rec)

    if arm == "child":
        if rec.get("target_terminal_count") is not None:
            target_tcount = rec.get("target_terminal_count")
            tbasis = rec.get("target_terminal_basis") or "record"
            treason = rec.get("target_terminal_reason")
        else:
            tt = target_terminal_count(cherry_db, truth_db,
                                       rec.get("child_stop_target"))
            target_tcount, tbasis, treason = (tt.get("count"), tt.get("basis"),
                                              tt.get("reason"))
        terminal_count = target_tcount
        terminal_reason = treason
        target_session = rec.get("child_stop_target")
    else:
        term = rec.get("terminal") or {}
        tev = _first_terminal_event(rec)
        terminal_count = term.get("count")
        terminal_reason = tev.get("reason")
        # Root arm has no target child; keep the target fields explicitly n/a so a
        # downstream comparison leaf cannot mistake a root sample for a child sample.
        target_tcount, treason = None, None
        tbasis = "n/a(root arm)"
        target_session = (rec.get("root") or {}).get("cherry") if isinstance(rec.get("root"), dict) else None

    _pre_pause = rec.get("root_truth_before_pause") or {}
    pre_stop_reason = (_pre_pause.get("terminal_reason")
                       if isinstance(_pre_pause, dict) else None)
    natural = bool(rec.get("natural_completion")) or (
        arm == "root" and (pre_stop_reason == "completed" or terminal_reason == "completed"))

    return {
        "case_id": case_id,
        "arm": arm,
        "record_mode": rec.get("mode"),
        "segment": None,
        "verdict": rec.get("verdict"),
        "reason": rec.get("reason"),
        "pointer_mode": rec.get("pointer_mode"),
        "dom_click_used": rec.get("dom_click_used"),
        "trusted_n": int(step.get("trusted_n") or 0),
        "trusted_types": types,
        "hit_inAnchor": hit.get("inAnchor"),
        "hit_top_tag": hit.get("top_tag"),
        "t_stop": t_stop,
        "t_stop_from_trusted": bool(t_stop is not None and "pointerdown" in types),
        "t_ui": rec.get("t_ui"),
        "D_total": rec.get("D_total"),
        "terminal_count": terminal_count,
        "terminal_reason": terminal_reason,
        "root_terminal_count": (rec.get("terminal") or {}).get("count"),
        "target_session": target_session,
        "target_terminal_count": target_tcount,
        "target_terminal_basis": tbasis,
        "target_terminal_reason": treason,
        "identity_ms": ident["identity_ms"],
        "identity_ok": ident["ok"],
        "identity_basis": ident["basis"],
        "identity_scope": ident["scope"],
        "polls": rec.get("polls"),
        "max_node": pts.get("max_node"),
        "max_label": pts.get("max_label"),
        "fs_exit_for_pause_reason": fs.get("reason"),
        "select_gate_ok": (_gate_ok((rec.get("pointer_steps") or {}).get("select"))
                           if arm == "child" else None),
        "action_gate_ok": (_gate_ok((rec.get("pointer_steps") or {}).get("action"))
                           if arm == "child" else None),
        "confirm_gate_ok": (_gate_ok(step) if arm == "child" else None),
        "terminate_modal_open": ((rec.get("terminate_modal") or {}).get("open")
                                 if arm == "child" else None),
        "wall_actual_s": rec.get("wall_actual_s"),
        "evidence_path": evidence_path,
        # ORACLE-V4 evidence (informational only; not used by validate_sample)
        "t_ui_basis": rec.get("t_ui_basis"),
        "root_dom_state_at_flip": rec.get("root_dom_state_at_flip"),
        "root_dom_activity_at_flip": rec.get("root_dom_activity_at_flip"),
        "observer_installed_at": rec.get("observer_installed_at"),
        "observer_install_to_stop_ms": rec.get("observer_install_to_stop_ms"),
        "root_dom_no_flip": rec.get("root_dom_no_flip"),
        # completed-bucket fields (root arm only; child arm keeps them explicit-null/False)
        "pre_stop_root_terminal_reason": pre_stop_reason,
        "natural_completion": natural,
        # FLIP55 reporting (informational; predicate unchanged)
        "flip_window_s": rec.get("flip_window_s"),
        "flip_wait_ms": rec.get("flip_wait_ms"),
        "flip_watch_budget_ms": rec.get("flip_watch_budget_ms"),
        "flip_first_observed_at_s": rec.get("flip_first_observed_at_s"),
        "flip_early_exit_reason": rec.get("flip_early_exit_reason"),
        "flip_late_rescued": rec.get("flip_late_rescued"),
        "dom_succeeded_vs_interrupted": rec.get("dom_succeeded_vs_interrupted"),
        "tree_short": (str(rec.get("reason") or "") == "tree_short_model"),
        # YIELD3 in-segment WS reseed/reconnect count (informational; NOT part of the valid
        # predicate). Append-only: 0 when the case never needed a reconnect.
        "in_segment_reconnects": rec.get("in_segment_reconnects"),
    }


# ---------------------------------------------------------------- validity
def is_natural_completion(s: dict) -> bool:
    """completed-bucket predicate (human-ruled C).

    True iff (root arm) the root truth terminal reason was `completed` either BEFORE the
    pause (`pre_stop_root_terminal_reason`) or as the observed terminal (`terminal_reason`),
    or the stop_pilot record explicitly flagged `natural_completion`. Such a sample is a
    natural completion: it must NOT count as a root-stop KPI sample and must NOT be counted
    as a DOM-flip gap. `interrupted` / `cancelled` / `failed` are NOT natural completions.
    """
    if (s or {}).get("arm") != "root":
        return False
    if s.get("natural_completion") is True:
        return True
    if s.get("pre_stop_root_terminal_reason") == "completed":
        return True
    return s.get("terminal_reason") == "completed"


def validate_sample(s: dict, arm: str) -> dict:
    """CONTRACT_V4 §5, frozen. Returns {valid, invalid_reason}."""
    def fail(reason):
        return {"valid": False, "invalid_reason": reason}

    # completed bucket FIRST: a naturally-completed run is not a root-stop sample at all.
    if is_natural_completion(s):
        return fail("natural_completion")

    if s.get("verdict") != "PASS":
        return fail(str(s.get("reason") or ("verdict_%s" % s.get("verdict"))))
    if s.get("pointer_mode") != "real":
        return fail("pointer_mode_not_real")
    if s.get("dom_click_used") is not False:
        return fail("dom_click_used_not_false")
    if int(s.get("trusted_n") or 0) < 2:
        return fail("trusted_n_lt_2")
    if s.get("hit_inAnchor") is not True:
        return fail("hit_not_in_anchor")
    if s.get("t_stop_from_trusted") is not True:
        return fail("t_stop_not_from_trusted")
    if arm == "child":
        # Registered manifest r17add_dtotal_child_stop_n21 P2: the four-step flow must be
        # live-true on the same sample (select -> terminate -> modal -> confirm).
        if s.get("select_gate_ok") is not True:
            return fail("flow_select_gate_failed")
        if s.get("action_gate_ok") is not True:
            return fail("flow_action_gate_failed")
        if s.get("terminate_modal_open") is not True:
            return fail("flow_modal_not_open")
        if s.get("confirm_gate_ok") is not True:
            return fail("flow_confirm_gate_failed")
    if arm == "child" and s.get("target_terminal_count") != 1:
        return fail("target_terminal_count_not_1")
    if s.get("terminal_count") != 1:
        return fail("terminal_count_not_1")
    if s.get("D_total") is None:
        return fail("D_total_none")
    if arm == "root":
        try:
            if int(s.get("max_node") or 0) < 10:
                return fail("max_node_lt_10")
        except (TypeError, ValueError):
            return fail("max_node_missing")
    if s.get("identity_ms") is None:
        return fail("identity_missing")
    if abs(float(s.get("identity_ms"))) > IDENTITY_TOL_MS:
        return fail("identity_exceeded")
    return {"valid": True, "invalid_reason": None}


# ---------------------------------------------------------------- classification
def classify_invalid(s: dict) -> str:
    """Map a raw invalid_reason to the FROZEN CONTRACT_V4 §5 class. No new classes."""
    r = str(s.get("invalid_reason") or "")
    rl = r.lower()

    if r in ("natural_completion", "invalid(natural_completion)"):
        return "invalid(natural_completion)"
    if r in POINTER_INVALID_REASONS or r.startswith("pointer_step_"):
        return "invalid(pointer_not_real)"
    if r == "identity_exceeded":
        return "invalid(identity_exceeded)"
    if r == "cdp_not_ready_pre_case" or "cdp_unreachable" in rl:
        return "invalid(cdp_unstable)"
    if "cdp" in rl and ("timed out" in rl or "timeout" in rl or "connect" in rl):
        return "invalid(cdp_unstable)"
    if "handshake" in rl:
        return "invalid(cdp_unstable)"
    if "ws" in rl and ("timeout" in rl or "timed out" in rl or "refused" in rl
                       or "closed" in rl or "handshake" in rl or "unreachable" in rl):
        return "invalid(cdp_unstable)"
    if "cache" in rl and ("missing" in rl or "error" in rl or "unavailable" in rl):
        return "invalid(cdp_unstable)"
    if r.startswith("probe_total_wall_exceeded"):
        w = s.get("wall_actual_s")
        if _finite(w) and float(w) < 95:
            return "invalid(wall_artifact)"
        return "invalid(other:%s)" % r
    if r == "no_terminal_dom_flip_observed":
        ptr_ok = (s.get("pointer_mode") == "real"
                  and int(s.get("trusted_n") or 0) >= 2
                  and s.get("hit_inAnchor") is True
                  and s.get("t_stop_from_trusted") is True
                  and s.get("dom_click_used") is False)
        if ptr_ok and s.get("terminal_count") == 1:
            return "invalid(dom_flip_missing)"
        return "invalid(other:%s)" % r
    if r in GATE_INVALID_REASONS:
        return "invalid(gate_not_reached)"
    if "gate_not_reached" in rl or "no_busy_child_anchor" in rl:
        return "invalid(gate_not_reached)"
    return "invalid(other:%s)" % (r or "unknown")


# ---------------------------------------------------------------- anomaly
def _measured_int(v):
    """Return v as int iff it is a real measured integer (not None / bool / str)."""
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _selfcheck_ok(s: dict):
    """Instrument self-check status: True / False / None (unknown).

    Reads an explicit `selfcheck.ok` dict (stop_pilot shape) or `selfcheck_ok` bool
    when present; rows that carry neither are "unknown" and never establish a red.
    """
    sc = s.get("selfcheck")
    if isinstance(sc, dict) and "ok" in sc:
        return sc.get("ok") is True
    v = s.get("selfcheck_ok")
    if isinstance(v, bool):
        return v
    return None


def product_anomaly(s: dict, arm: str) -> bool:
    """A red that is product-side AND instrument-established (used for run FAIL).

    CONTRACT_V4 §6: FAIL requires the instrument self-check to hold AND the sample
    size to be sufficient to judge. Therefore an anomaly can only be claimed when the
    instrument actually established the observation:
      * `verdict == "PASS"`, or an explicit `selfcheck.ok is True` on a non-UNDECIDABLE
        sample, and
      * the terminal count is a measured integer (root: non-None, not the 0 that the
        failed self-check writes; child: measured target terminal), and
      * root: `max_node >= 10`.
    Any UNDECIDABLE / selfcheck-fail / observation-not-happened sample -> False.
    (Pre-fix lines 448-474 only tested `terminal_count != 1` for the root arm, so a
    selfcheck-failed UNDECIDABLE sample with terminal_count=0 was mislabelled a
    product anomaly -> run-level FAIL. Evidence: R17ROOTV4-S2-02.)
    """
    if int(s.get("trusted_n") or 0) < 2:
        return False
    if s.get("hit_inAnchor") is not True or s.get("t_stop_from_trusted") is not True:
        return False
    if s.get("dom_click_used") is not False:
        return False
    if s.get("pointer_mode") != "real":
        return False

    verdict = s.get("verdict")
    sc_ok = _selfcheck_ok(s)
    if verdict == "UNDECIDABLE":
        return False
    if sc_ok is False:
        return False
    if verdict != "PASS" and sc_ok is not True:
        return False

    if arm == "root":
        try:
            if int(s.get("max_node") or 0) < 10:
                return False
        except (TypeError, ValueError):
            return False
        tc = _measured_int(s.get("terminal_count"))
        if tc is None:
            return False
        if tc == 0 and sc_ok is not True:
            return False
        return tc != 1 or str(s.get("reason") or "").startswith("terminal_count=")

    tc = _measured_int(s.get("target_terminal_count"))
    if tc is None:
        return False
    if sc_ok is not True:
        return False
    return tc != 1
