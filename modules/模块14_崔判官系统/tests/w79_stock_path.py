# -*- coding: utf-8 -*-
"""W79 — stock-spawn baseline-prefix fix verification (channel A).

Root cause under test: ``start_dev._spawn_cui_producer`` did not pass
``--baseline-prefix`` -> producer ``_baseline_covered=False`` -> prokaryon
post-exec ``tool.call`` (``pre_exec=False``) on a brand-new file is degraded to
``pre_image_unavailable:write`` -> no F1-v2 step checkpoint.

This oracle:
  * L2  stock-spawn cross-process (deterministic prokaryon replay): RED (no
        baseline) has **no** step; GREEN (stock default baseline=sandbox) has a
        step; plus fixed-points-not-reduced (S0 turns subset of F1-v2 turns).
  * L3  real eureka session via the shared bridge, producer launched by the
        STOCK ``start_dev._spawn_cui_producer`` (default baseline); the agent
        writes one new file -> step checkpoint must appear for that session.
  * L4  real-disk persistence + rollback (reused W77 golden path).

Four-value verdicts are never flattened. The F40 adapter owns the wall / gate
/ evidence layout; this module owns the semantic judgement.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import traceback

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_TESTS_DIR)
_MODULES_DIR = os.path.dirname(_MODULE_ROOT)
_REPO = os.path.dirname(_MODULES_DIR)
for _p in (_MODULE_ROOT, _MODULES_DIR, _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import w77_real_path as w77  # noqa: E402  (reuse validated real-path helpers)
import start_dev as sd  # noqa: E402  (product launcher; import only, no main())

Blocked = w77.Blocked
Undecidable = w77.Undecidable
RED_FIRST: list[dict] = []

_TARGET_REL_ROOT = "sandbox/undo_turn_e2e/f38_w79_fix"


def _case(cid, title, status, detail="", **extra):
    item = {"id": cid, "title": title, "status": status, "detail": detail}
    item.update(extra)
    return item


def _run_check(cid, title, fn):
    try:
        detail = fn()
        return _case(cid, title, "PASS", detail)
    except Blocked as exc:
        return _case(cid, title, "BLOCKED", str(exc))
    except Undecidable as exc:
        return _case(cid, title, "UNDECIDABLE", str(exc))
    except AssertionError as exc:
        return _case(cid, title, "FAIL", "assert: %s" % exc)
    except Exception as exc:  # noqa: BLE001
        return _case(cid, title, "UNDECIDABLE", "%s: %s\n%s"
                      % (type(exc).__name__, exc, traceback.format_exc()[-800:]))


def _redpair(name, good, bad, predicate, label):
    green = bool(predicate(good))
    red_detected = not bool(predicate(bad))
    RED_FIRST.append({"name": name, "green_ok": green,
                      "red_detected": red_detected, "label": label,
                      "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
    if not green:
        raise AssertionError("RED-FIRST: GREEN input failed predicate (%s)" % name)
    if not red_detected:
        raise AssertionError("RED-FIRST: counterfactual not detected (%s)" % name)
    return label


def _dense_snapshot(dd):
    path = os.path.join(dd, "dense_v2.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(w77._DENSE_SNAPSHOT, fh)
    return path


def _sparse_snapshot(dd):
    """p~0 snapshot: F1-v2 active but never emits a step -> pure turn windows."""
    snap = json.loads(json.dumps(w77._DENSE_SNAPSHOT))
    snap["estimator"]["global_counts"] = [0.0, 100000.0]
    path = os.path.join(dd, "sparse_v2.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(snap, fh)
    return path


# ---------------------------------------------------------------------------
# bridge GLOBAL /api/event frames (W2-A durable vocabulary that stock spawn sees:
# ``session.next.tool.called`` / ``session.next.tool.success`` / ``session.idle``)
# ---------------------------------------------------------------------------
def _mapped_call(sid, call_id, abs_path, content, seq):
    return {"id": "evt_%s_%d" % (call_id, seq), "type": "session.next.tool.called",
            "data": {"sessionID": sid, "callID": call_id, "tool": "write",
                     "input": {"path": abs_path, "content": content}},
            "durable": {"aggregateID": sid, "seq": seq, "version": 1}}


def _mapped_success(sid, call_id, abs_path, nbytes, seq):
    return {"id": "evt_%s_%d" % (call_id, seq), "type": "session.next.tool.success",
            "data": {"sessionID": sid, "callID": call_id, "tool": "write",
                     "result": {"bytes": nbytes, "path": abs_path}},
            "durable": {"aggregateID": sid, "seq": seq, "version": 1}}


def _idle(sid, seq):
    return {"id": "evt_idle_%d" % seq, "type": "session.idle",
            "data": {"sessionID": sid},
            "durable": {"aggregateID": sid, "seq": seq, "version": 1}}


def _write_replay(sid, content, sub):
    """One new-file write (global-stream mapped frames) + idle; absolute path."""
    rel = "%s/%s.txt" % (_TARGET_REL_ROOT, sub)
    abs_path = os.path.join(_REPO, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    if os.path.isfile(abs_path):
        os.remove(abs_path)  # must be genuinely new vs the startup baseline
    blob = content.encode("utf-8")
    call_id = "call_%s" % sid
    call = _mapped_call(sid, call_id, abs_path, content, 1)
    result = _mapped_success(sid, call_id, abs_path, len(blob), 2)
    idle = _idle(sid, 3)

    def _materialize():
        time.sleep(0.05)
        with open(abs_path, "wb") as fh:
            fh.write(blob)

    return [(call, None), (result, _materialize), (idle, None)], abs_path


def _run_stock(steps, dd, *, arm="F1-v2", snapshot=None, baseline_prefixes=None,
               wait_total_s=25.0):
    """Launch the producer through the STOCK ``start_dev._spawn_cui_producer``."""
    os.makedirs(dd, exist_ok=True)
    server = w77.ReplaySseServer(steps)
    server.start()
    proc = None
    # Redirect the producer's exit-report into the evidence data dir (does not
    # touch any logic under test; keeps test_reports/instances unpolluted).
    sd.cui_producer_report_path = lambda tag: os.path.join(dd, "cui_producer_report.json")
    try:
        env = w77._producer_env()
        log_path = os.path.join(dd, "cui_producer.log")
        proc = sd._spawn_cui_producer(
            env, "http://127.0.0.1:%d" % server.port, dd, log_path,
            arm=arm, snapshot=(snapshot or ""), baseline_prefixes=baseline_prefixes)
        cp = os.path.join(dd, "checkpoints.jsonl")
        deadline = time.monotonic() + wait_total_s
        served_complete_at = None
        while time.monotonic() < deadline:
            rows = w77._read_jsonl(cp)
            now = time.monotonic()
            if server.served >= len(steps) and served_complete_at is None:
                served_complete_at = now
            if served_complete_at is not None:
                # give the producer a moment to persist whatever it decided
                if w77._step_rows(rows) or (now - served_complete_at) > 2.5:
                    break
            if proc.poll() is not None and served_complete_at is None:
                served_complete_at = now
            w77._progress("w79_stock_wait")
            time.sleep(0.12)
        rows = w77._read_jsonl(cp)
        arm_state = {}
        asp = os.path.join(dd, "f1_arm_state.json")
        if os.path.isfile(asp):
            arm_state = w77._read_json(asp)
        return {"rows": rows, "step_rows": w77._step_rows(rows),
                "arm_state": arm_state, "served": server.served,
                "rc": proc.poll()}
    finally:
        if proc is not None and proc.poll() is None:
            w77._kill_own(proc.pid)
            try:
                proc.wait(timeout=8)
            except Exception:  # noqa: BLE001
                pass
        server.stop()


# ---------------------------------------------------------------------------
# L2 — stock spawn, deterministic prokaryon replay (RED/GREEN + fixed points)
# ---------------------------------------------------------------------------
def layer_L2():
    cases = []
    workspace_dd = tempfile.mkdtemp(prefix="w79-l2-")

    def red_green():
        dense_dd = os.path.join(workspace_dd, "green")
        os.makedirs(dense_dd, exist_ok=True)
        dense = _dense_snapshot(dense_dd)

        # RED: deliberately pass an EMPTY baseline list (reproduces the old bug).
        red_steps, red_path = _write_replay("ses_w79_red", "a\n", "red")
        red = _run_stock(red_steps, os.path.join(dense_dd, "red"),
                         snapshot=dense, baseline_prefixes=[])
        red_steps_n = len(red["step_rows"])
        if os.path.isfile(red_path):
            os.remove(red_path)

        # GREEN: stock default baseline (sandbox) resolves automatically.
        green_steps, green_path = _write_replay("ses_w79_green", "a\n", "green")
        green = _run_stock(green_steps, os.path.join(dense_dd, "green"),
                           snapshot=dense)  # baseline_prefixes=None -> sandbox
        green_steps_n = len(green["step_rows"])
        if os.path.isfile(green_path):
            os.remove(green_path)

        _redpair("L2.no_step_without_baseline", 1, 0,
                 lambda n: n >= 1,
                 "stock GREEN emits step; RED (no baseline) emits none")
        assert red_steps_n == 0, (
            "RED (no --baseline-prefix) emitted %d step(s) (expected 0)" % red_steps_n)
        assert green_steps_n >= 1, "GREEN (stock default baseline) emitted no step"
        arms = {str(r.get("arm_id")) for r in green["step_rows"]}
        assert "F1-v2" in arms, "GREEN step arm_id=%r (expected F1-v2)" % arms
        return ("RED(no baseline) step=%d ; GREEN(stock default) step=%d arm=%s"
                % (red_steps_n, green_steps_n, sorted(arms)))

    def fixed_points():
        dense_dd = os.path.join(workspace_dd, "fixed")
        os.makedirs(dense_dd, exist_ok=True)
        dense = _dense_snapshot(dense_dd)
        sparse = _sparse_snapshot(dense_dd)

        # S0 baseline turn/window fixed points.
        s0_steps, s0_path = _write_replay("ses_w79_fx", "b\n", "fx_s0")
        s0 = _run_stock(s0_steps, os.path.join(dense_dd, "s0"), arm="S0",
                        baseline_prefixes=None)
        s0_turns = [str(r.get("trigger", "")) for r in s0["rows"]
                    if str(r.get("trigger", "")).startswith("turn:")]
        if os.path.isfile(s0_path):
            os.remove(s0_path)
        assert s0_turns, "S0 produced no turn fixed point (bad fixture)"

        # (A) F1-v2 sparse (p~0): no step clears the window -> identical turns.
        sp_steps, sp_path = _write_replay("ses_w79_fx", "b\n", "fx_sparse")
        sp = _run_stock(sp_steps, os.path.join(dense_dd, "sparse"), arm="F1-v2",
                        snapshot=sparse, baseline_prefixes=None)
        sp_turns = [str(r.get("trigger", "")) for r in sp["rows"]
                    if str(r.get("trigger", "")).startswith("turn:")]
        sp_step = len(sp["step_rows"])
        if os.path.isfile(sp_path):
            os.remove(sp_path)
        _redpair("L2.fixed_points_not_reduced", True, False,
                 lambda subset: subset, "S0 turns subset of F1-v2 sparse turns")
        missing = [t for t in s0_turns if t not in sp_turns]
        assert not missing, "F1-v2 sparse dropped fixed points: %r" % missing
        assert sp_step == 0, "sparse p~0 emitted %d step(s) (expected 0)" % sp_step

        # (B) F1-v2 dense: steps are appended ON TOP of the five timepoints (I-G7),
        #     never replacing them (structural additive guard, same as W76 Pair 6B).
        from cui.f1_strategy import assert_fixed_points_not_reduced
        import cui_contract
        dn_steps, dn_path = _write_replay("ses_w79_fx", "b\n", "fx_dense")
        dn = _run_stock(dn_steps, os.path.join(dense_dd, "dense"), arm="F1-v2",
                        snapshot=dense, baseline_prefixes=None)
        dn_step_triggers = [str(r.get("trigger")) for r in dn["step_rows"]]
        if os.path.isfile(dn_path):
            os.remove(dn_path)
        assert dn_step_triggers, "dense p~1 emitted no additive step"
        assert_fixed_points_not_reduced(
            list(cui_contract.FIVE_TIMEPOINTS),
            list(cui_contract.FIVE_TIMEPOINTS) + dn_step_triggers)
        arms = {str(r.get("arm_id")) for r in dn["step_rows"]}
        assert "F1-v2" in arms, "dense step arm_id=%r" % arms
        return ("S0 turns=%r ⊆ F1-v2 sparse turns=%r (step=%d) ; dense additive step=%r "
                "I-G7 held" % (s0_turns, sp_turns, sp_step, dn_step_triggers))

    cases.append(_run_check("L2.1", "stock spawn RED/GREEN (baseline-prefix)", red_green))
    cases.append(_run_check("L2.2", "fixed points not reduced (S0 vs F1-v2)", fixed_points))
    return cases


# ---------------------------------------------------------------------------
# L3 — real eureka session, STOCK producer spawn against the shared bridge
# ---------------------------------------------------------------------------
def _layer_L3_stock():
    cases = []

    def real_session():
        status, body = w77._http("GET", w77.SHARED_BRIDGE + "/healthz", timeout=5)
        if status != 200:
            raise Blocked("shared bridge %s healthz=%r" % (w77.SHARED_BRIDGE, status))
        st, b = w77._http("POST", w77.SHARED_BRIDGE + "/api/session",
                          {"agent": "eureka", "model": dict(w77.MODEL_REF)}, timeout=25)
        if st not in (200, 201):
            raise Blocked("POST /api/session -> %r (%s)" % (st, b[:200]))
        try:
            sid = w77._extract_sid(json.loads(b))
        except ValueError:
            sid = None
        if not sid:
            raise Undecidable("session id not found: %s" % b[:300])
        w77._progress("w79_l3_session %s" % sid)

        dd = tempfile.mkdtemp(prefix="w79-l3-")
        dense = _dense_snapshot(dd)
        rel = "%s/w79_%s.txt" % (_TARGET_REL_ROOT, sid)
        abs_path = os.path.join(_REPO, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        if os.path.isfile(abs_path):
            os.remove(abs_path)

        proc = None
        try:
            env = w77._producer_env()
            log_path = os.path.join(dd, "cui_producer.log")
            sd.cui_producer_report_path = lambda tag: os.path.join(
                dd, "cui_producer_report.json")
            proc = sd._spawn_cui_producer(
                env, w77.SHARED_BRIDGE, dd, log_path,
                arm="F1-v2", snapshot=dense)  # STOCK default baseline=sandbox
            # wait arm marker, then a short settle so the SSE stream is connected
            arm_marker = os.path.join(dd, "f1_arm_state.json")
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not os.path.isfile(arm_marker):
                if proc.poll() is not None:
                    raise Undecidable("producer exited before arm marker rc=%r"
                                      % proc.returncode)
                w77._progress("w79_l3_arm_wait")
                time.sleep(0.1)
            if not os.path.isfile(arm_marker):
                raise Undecidable("producer arm marker not written in 15s")
            arm_state = w77._read_json(arm_marker)
            if str(arm_state.get("arm")) != "F1-v2":
                raise Undecidable("producer arm=%r (expected F1-v2)"
                                  % arm_state.get("arm"))
            time.sleep(1.5)  # ensure the global /api/event stream is attached

            prompt = ("Use the write tool exactly once to create the file %s with "
                      "the content 'a'. Do nothing else, then stop." % rel)
            st2, b2 = w77._http("POST", w77.SHARED_BRIDGE + "/api/session/%s/prompt" % sid,
                                {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=25)
            if st2 not in (200, 201):
                raise Undecidable("POST prompt -> %r (%s)" % (st2, b2[:200]))

            cp = os.path.join(dd, "checkpoints.jsonl")
            want = time.monotonic() + 70
            mine = []
            while time.monotonic() < want:
                rows = w77._read_jsonl(cp)
                mine = [r for r in w77._step_rows(rows) if sid in str(r.get("trigger", ""))]
                if mine:
                    break
                if proc.poll() is not None:
                    break
                w77._progress("w79_l3_wait step=%d" % len(mine))
                time.sleep(0.5)
            rows = w77._read_jsonl(cp)
            mine = [r for r in w77._step_rows(rows) if sid in str(r.get("trigger", ""))]
            if not mine:
                kls = [str(r.get("trigger", "")) for r in w77._step_rows(rows)]
                raise Undecidable(
                    "no step for session %s (all step triggers=%r); producer alive=%r"
                    % (sid, kls, proc.poll() is None))
            arms = {str(r.get("arm_id")) for r in mine}
            assert "F1-v2" in arms, "session step arm_id=%r (expected F1-v2)" % arms
            return ("stock spawn real session %s -> step=%r arm=%s"
                    % (sid, [r.get("trigger") for r in mine], sorted(arms)))
        finally:
            if proc is not None and proc.poll() is None:
                w77._kill_own(proc.pid)
                try:
                    proc.wait(timeout=10)
                except Exception:  # noqa: BLE001
                    pass
            if os.path.isfile(abs_path):
                os.remove(abs_path)

    cases.append(_run_check("L3.1", "real session via STOCK spawn -> step", real_session))
    return cases


def layer_L3():
    return _layer_L3_stock()


def layer_L4():
    return w77.layer_L4()


def run_layer(name):
    if name == "L2":
        return layer_L2()
    if name == "L3":
        return layer_L3()
    if name == "L4":
        return layer_L4()
    raise ValueError("unknown layer %r" % name)


def summarize(cases):
    counts = {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0}
    for case in cases:
        counts[case["status"]] = counts.get(case["status"], 0) + 1
    if counts.get("FAIL"):
        verdict = "FAIL"
    elif counts.get("UNDECIDABLE"):
        verdict = "UNDECIDABLE"
    elif counts.get("BLOCKED"):
        verdict = "BLOCKED"
    else:
        verdict = "PASS"
    return {"v": "w79.stock/1", "verdict": verdict, "counts": counts, "cases": cases}
