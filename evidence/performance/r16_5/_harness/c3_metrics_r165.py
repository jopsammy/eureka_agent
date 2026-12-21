# -*- coding: utf-8 -*-
"""R16.5 C3 measurement layer (N2).

Adds the three co-collected metrics on top of the frozen R15.5g probe faces:

  D_DOM_MO                = t_ui - t_commit           (legacy D_DOM, MO terminal attribute)
  D_DOM_paint             = t_paint - t_commit        (next rAF after commit; product 'paint' mark)
  t_first_feedback_visible= t_first_change - t_decide (stop_button | spinner | message_area | none)

Plus identity/count fields required by the R16.5 guidance §2.3:
  runId / terminalId / childSessionId / commit_seq / notify_count /
  root_commit_count / subtree_commit_count / layout_hash / label_count /
  node_count / longtask entries, and the per-sample D_total = A_main + B_render identity.

Fail-open guard: every missing face is `{"value": None, "null_reason": "..."}` — never a
fabricated 0. `commit_seq`/`root_commit_count`/`subtree_commit_count` have no product
instrumentation source in this round; they are recorded as null + an explicit reason
(see `COUNTS_UNAVAILABLE`), never as 0.
"""
from __future__ import annotations

C3_METRIC_FIELDS = ("D_DOM_MO", "D_DOM_paint", "t_first_feedback_visible")
FEEDBACK_SURFACES = ("stop_button", "spinner", "message_area", "none")
IDENTITY_TOL_MS = 2.0  # R16.5 guidance §4: |A_main+B_render-D_total| <= 2ms (documented)


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _mark_of(marks, stage, cid):
    slot = (marks or {}).get(stage)
    if not isinstance(slot, dict) or not cid:
        return None
    v = slot.get(cid)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _sub(a, b, an, bn):
    """a - b as a metric cell; any missing face -> null + explicit null_reason (never 0)."""
    a, b = _num(a), _num(b)
    if a is None or b is None:
        reasons = []
        if a is None:
            reasons.append("missing_" + an)
        if b is None:
            reasons.append("missing_" + bn)
        return {"value": None, "null_reason": "+".join(reasons)}
    return {"value": round(a - b, 1), "null_reason": None}


def _lookup(sample, keys):
    """First present non-empty scalar among dotted keys; returns (value, source) or (None, None)."""
    for path in keys:
        cur = sample
        ok = True
        for part in path.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                ok = False
                break
        if ok and cur not in (None, "", []):
            return cur, path
    return None, None


def _commit_seq(sample, cid):
    """commit sequence ordinal from the renderer __f02seq list (product f02Seq('commit'))."""
    seq = sample.get("seq")
    if not isinstance(seq, list):
        return {"value": None, "entries": None,
                "null_reason": "f02seq_not_captured__eureka_f02r9b_seq_not_honored_in_renderer"}
    hits = [i for i, e in enumerate(seq)
            if isinstance(e, dict) and e.get("stage") == "commit"
            and (cid is None or e.get("id") == cid)]
    return {"value": (hits[0] if hits else None),
            "entries": [e for e in seq if isinstance(e, dict)][:32],
            "null_reason": (None if hits else "no_commit_entry_for_target_in_f02seq")}


def compute_c3(sample):
    """C3 metrics + counts for one probe sample. Pure function; never raises on bad shape."""
    s = sample if isinstance(sample, dict) else {}
    marks = s.get("marks") or {}
    cid = s.get("child_cherry")
    r13 = s.get("r13_metrics") or {}
    inputs = r13.get("inputs") or {}
    metrics = r13.get("metrics") or {}

    t_commit = _num(inputs.get("t_commit"))
    if t_commit is None:
        t_commit = _mark_of(marks, "commit", cid)
    t_ui = _num(inputs.get("t_ui"))
    if t_ui is None:
        t_ui = _num(s.get("t_ui"))
    t_paint = _mark_of(marks, "paint", cid)
    t_decide = _num(inputs.get("t_decide"))
    if t_decide is None:
        t_decide = _num(s.get("t_decide"))

    d_dom_mo = _sub(t_ui, t_commit, "t_ui", "t_commit")
    d_dom_paint = _sub(t_paint, t_commit, "t_paint", "t_commit")

    fb = s.get("c3_feedback") if isinstance(s.get("c3_feedback"), dict) else {}
    first = fb.get("first") if isinstance(fb.get("first"), dict) else {}
    tfv_value = None
    tfv_reason = None
    surface = "none"
    if first:
        surface = first.get("surface") if first.get("surface") in FEEDBACK_SURFACES else "none"
        t_first = _num(first.get("t"))
        if t_first is None or t_decide is None:
            tfv_reason = "missing_" + ("t_first_change" if t_first is None else "t_decide")
        elif t_first < t_decide:
            tfv_reason = "feedback_before_decide"
        else:
            tfv_value = round(t_first - t_decide, 1)
    else:
        tfv_reason = (fb.get("reason")
                      or fb.get("null_reason")
                      or "no_visible_change_observed")

    t_first_feedback = {"value": tfv_value, "surface": surface,
                        "null_reason": (None if tfv_value is not None else tfv_reason),
                        "source": "c3_feedback_observer" if fb.get("present") else "not_armed"}

    # ---- identity (per-sample; NOT p50 addition) --------------------------------
    def _mv(k):
        cell = metrics.get(k)
        return _num(cell.get("value")) if isinstance(cell, dict) else _num(cell)

    a_main, b_render, d_total = _mv("A_main"), _mv("B_render"), _mv("D_total")
    if None in (a_main, b_render, d_total):
        identity = {"evaluable": False, "ok": False, "A_main": a_main, "B_render": b_render,
                    "D_total": d_total, "sum_ms": None, "abs_err": None,
                    "tol_ms": IDENTITY_TOL_MS, "reason": "missing_fields",
                    "missing": [k for k, v in (("A_main", a_main), ("B_render", b_render),
                                               ("D_total", d_total)) if v is None]}
    else:
        sum_ms = round(a_main + b_render, 1)
        err = abs(sum_ms - d_total)
        identity = {"evaluable": True, "ok": bool(err <= IDENTITY_TOL_MS),
                    "A_main": a_main, "B_render": b_render, "D_total": d_total,
                    "sum_ms": sum_ms, "abs_err": round(err, 1), "tol_ms": IDENTITY_TOL_MS,
                    "reason": (None if err <= IDENTITY_TOL_MS
                               else "identity_exceeds_%sms" % IDENTITY_TOL_MS)}

    # ---- identity / counts ------------------------------------------------------
    run_id, run_src = _lookup(s, ("run_id", "runId", "record_info.runId",
                                  "record_info.run_id", "truth_terminal.run_id",
                                  "truth_terminal.runId"))
    terminal_id, term_src = _lookup(s, ("terminal_id", "terminalId",
                                        "record_info.terminalId", "record_info.terminal_id",
                                        "truth_terminal.terminal_id", "truth_terminal.terminalId"))
    layout = s.get("layout") if isinstance(s.get("layout"), dict) else {}
    lt = s.get("longtask") if isinstance(s.get("longtask"), dict) else {}
    dom_nodes = s.get("dom_nodes")
    cseq = _commit_seq(s, cid)
    notify_cluster = (fb.get("notify_cluster") if isinstance(fb.get("notify_cluster"), int)
                      else None)
    notify_session = (fb.get("notify_session") if isinstance(fb.get("notify_session"), int)
                      else None)
    notify_count = ((notify_cluster or 0) + (notify_session or 0)
                    if isinstance(notify_cluster, int) and isinstance(notify_session, int) else None)

    counts = {
        "runId": {"value": run_id, "source": run_src,
                  "null_reason": None if run_id is not None else "no_runId_source_for_prokaryon_truth_db"},
        "terminalId": {"value": terminal_id, "source": term_src,
                       "null_reason": None if terminal_id is not None else "no_terminalId_source_for_prokaryon_truth_db"},
        "childSessionId": {"kernel": s.get("child_kernel"), "cherry": cid,
                           "null_reason": (None if (s.get("child_kernel") or cid)
                                           else "missing_child_session_id")},
        "commit_seq": cseq,
        "notify_count": {"value": notify_count,
                         "notify_cluster": notify_cluster, "notify_session": notify_session,
                         "null_reason": (None if notify_count is not None
                                         else "c3_feedback_observer_not_armed")},
        "root_commit_count": {"value": None,
                              "null_reason": "no_product_root_commit_instrumentation_R16_5"},
        "subtree_commit_count": {"value": None,
                                 "null_reason": "no_product_subtree_commit_instrumentation_R16_5"},
        "layout_hash": {"value": layout.get("layout_hash"),
                        "null_reason": None if layout.get("layout_hash") is not None
                        else layout.get("null_reason") or "layout_missing"},
        "label_count": {"value": layout.get("label_count"),
                        "null_reason": None if layout.get("label_count") is not None
                        else layout.get("null_reason") or "layout_missing"},
        "node_count": {"value": (len(dom_nodes) if isinstance(dom_nodes, list) else None),
                       "null_reason": (None if isinstance(dom_nodes, list)
                                       else "dom_nodes_missing")},
        "longtask": {"n": lt.get("n"), "max_ms": lt.get("max_ms"),
                     "entries": lt.get("entries") if isinstance(lt.get("entries"), list) else None,
                     "null_reason": lt.get("null_reason")},
    }

    return {
        "D_DOM_MO": d_dom_mo,
        "D_DOM_paint": d_dom_paint,
        "t_first_feedback_visible": t_first_feedback,
        "identity": identity,
        "counts": counts,
        "faces": {"t_commit": t_commit, "t_ui": t_ui, "t_paint": t_paint,
                  "t_decide": t_decide},
        "c3_feedback_raw": {"present": fb.get("present"), "first": first or None,
                            "reason": fb.get("reason"), "checks": fb.get("checks")},
    }


def selfcheck(c3, instrument, bridge_delta, truth_terminal_count):
    """Instrument self-check (observation actions actually happened).

    Required for a PASS verdict: MO hit > 0 AND commit observed (t_commit present) AND
    terminal ingress > 0 AND instance-port owner in self tree. `commit_seq_present` is
    recorded informationally: EUREKA_F02R9B_SEQ is not honored in the Electron renderer,
    so a null commit_seq is a known instrument limitation (D-T2), NOT a silent 0 and NOT
    a claim that the observation did not happen (the `commit` mark is the observation
    witness). A required item failing => UNDECIDABLE (never product red/green).
    """
    inst = instrument or {}
    dom_hits = (inst.get("dom") or {}).get("hits")
    mo_hits_gt0 = isinstance(dom_hits, int) and dom_hits > 0
    commit_observed = (c3.get("faces") or {}).get("t_commit") is not None
    commit_seq_present = (c3.get("counts") or {}).get("commit_seq", {}).get("value") is not None
    term_truth = truth_terminal_count if isinstance(truth_terminal_count, int) else 0
    term_bridge = 0
    for k, v in (bridge_delta or {}).items():
        if k.startswith("terminal") and isinstance(v, (int, float)) and not isinstance(v, bool):
            term_bridge += int(v)
    terminal_ingress = term_truth + term_bridge
    terminal_ingress_gt0 = terminal_ingress > 0
    owner_ok = bool((inst.get("process") or {}).get("ok"))
    required = {
        "mo_hits_gt0": mo_hits_gt0,
        "commit_observed": commit_observed,
        "terminal_ingress_gt0": terminal_ingress_gt0,
        "owner_ok": owner_ok,
    }
    ok = all(required.values())
    return {
        "verdict": "PASS" if ok else "UNDECIDABLE",
        "required": required,
        "commit_seq_present": commit_seq_present,
        "commit_seq_note": (None if commit_seq_present else
                            "commit_seq=null: EUREKA_F02R9B_SEQ not honored in renderer "
                            "(D-T2 instrument limitation); commit mark observed=%s" % commit_observed),
        "terminal_ingress": {"truth_terminal": term_truth, "bridge_terminal": term_bridge,
                             "total": terminal_ingress},
        "dom_hits": dom_hits,
    }


# ---------------------------------------------------------------- red-first support
def _red_assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def redfirst():
    """Two-run RED/GREEN for every new C3 metric. Missing must never read as 0.

    Returns {"ok": bool, "checks": [{"name","mode","ok","detail"}]}.
    """
    checks = []

    def run(name, fn, mode):
        try:
            fn()
            ok = (mode == "GREEN")
            detail = None if ok else "expected AssertionError in RED, none raised"
        except AssertionError as exc:
            ok = (mode == "RED")
            detail = str(exc)[:200]
        except Exception as exc:  # noqa: BLE001
            ok = False
            detail = "%s:%s" % (type(exc).__name__, str(exc)[:160])
        checks.append({"name": name, "mode": mode, "ok": bool(ok), "detail": detail})

    # --- fixtures
    good = {
        "child_kernel": "ses_k", "child_cherry": "ses_c", "nonce": "N",
        "t_ui": 1400.0,
        "marks": {"commit": {"ses_c": 1300.0}, "paint": {"ses_c": 1320.0}},
        "r13_metrics": {"inputs": {"t_commit": 1300.0, "t_ui": 1400.0,
                                   "t_decide": 1100.0, "t_kernel": 1150.0,
                                   "t_record": 1200.0, "t_frame_emit": 1200.0,
                                   "t_store_post": 1250.0},
                        "metrics": {"D_total": {"value": 300.0}, "A_main": {"value": 100.0},
                                    "B_render": {"value": 200.0}, "D_commit": {"value": 50.0},
                                    "D_DOM": {"value": 100.0}}},
        "c3_feedback": {"present": True, "first": {"t": 1150.0, "surface": "stop_button"},
                        "notify_cluster": 1, "notify_session": 0},
        "layout": {"layout_hash": "abcd1234", "label_count": 12},
        "dom_nodes": [{"id": "ses_c"}],
        "longtask": {"n": 1, "max_ms": 60, "entries": [{"start": 1, "dur": 60}]},
        "seq": [{"stage": "commit", "id": "ses_c", "t": 1300.0}],
    }

    def m_good():
        c = compute_c3(good)
        _red_assert(c["D_DOM_MO"]["value"] == 100.0, "D_DOM_MO good != 100: %s" % c["D_DOM_MO"])
        _red_assert(c["D_DOM_paint"]["value"] == 20.0, "D_DOM_paint good != 20: %s" % c["D_DOM_paint"])
        _red_assert(c["t_first_feedback_visible"]["value"] == 50.0,
                    "t_first_feedback good != 50: %s" % c["t_first_feedback_visible"])
        _red_assert(c["t_first_feedback_visible"]["surface"] == "stop_button",
                    "surface good != stop_button")
        _red_assert(c["identity"]["ok"] is True, "identity good not ok")
        _red_assert(c["counts"]["commit_seq"]["value"] == 0, "commit_seq good != 0")

    def m_good_wrong_expected():
        # counterfactual: assert a wrong value -> MUST raise AssertionError
        c = compute_c3(good)
        _red_assert(c["D_DOM_paint"]["value"] == 999.0, "intentional wrong D_DOM_paint")

    def m_missing_dom_paint():
        bad = dict(good)
        bad["marks"] = {"commit": {"ses_c": 1300.0}}  # paint missing
        c = compute_c3(bad)
        _red_assert(c["D_DOM_paint"]["value"] is None, "missing paint must be None, got %r"
                    % (c["D_DOM_paint"]["value"],))
        _red_assert("missing_t_paint" in (c["D_DOM_paint"]["null_reason"] or ""),
                    "missing paint null_reason wrong: %s" % c["D_DOM_paint"])

    def m_missing_read_as_zero():
        # counterfactual: treat missing paint as 0 -> MUST raise
        bad = dict(good)
        bad["marks"] = {"commit": {"ses_c": 1300.0}}
        c = compute_c3(bad)
        fake_zero = 0.0 if c["D_DOM_paint"]["value"] is None else c["D_DOM_paint"]["value"]
        _red_assert(fake_zero == 20.0, "fail-open guard violated: missing read as %r" % fake_zero)

    def m_missing_feedback_zero():
        bad = dict(good)
        bad["c3_feedback"] = {"present": True, "first": None, "reason": "timeout_4000ms_no_change"}
        c = compute_c3(bad)
        _red_assert(c["t_first_feedback_visible"]["value"] is None,
                    "missing feedback must be None")
        _red_assert(c["t_first_feedback_visible"]["surface"] == "none",
                    "missing feedback surface must be none")
        fake_zero = 0.0 if c["t_first_feedback_visible"]["value"] is None else c["t_first_feedback_visible"]["value"]
        _red_assert(fake_zero == 50.0, "fail-open: missing feedback read as %r" % fake_zero)

    def m_feedback_before_decide():
        bad = dict(good)
        bad["c3_feedback"] = {"present": True,
                              "first": {"t": 1000.0, "surface": "spinner"}}
        c = compute_c3(bad)
        _red_assert(c["t_first_feedback_visible"]["value"] is None
                    and c["t_first_feedback_visible"]["null_reason"] == "feedback_before_decide",
                    "feedback_before_decide not rejected: %s" % c["t_first_feedback_visible"])

    def m_missing_seq_zero():
        bad = dict(good)
        bad["seq"] = None
        c = compute_c3(bad)
        _red_assert(c["counts"]["commit_seq"]["value"] is None, "missing seq must be None")
        fake_zero = 0 if c["counts"]["commit_seq"]["value"] is None else c["counts"]["commit_seq"]["value"]
        _red_assert(fake_zero == 5, "fail-open: missing commit_seq read as %r" % fake_zero)

    def m_missing_dom_mo():
        bad = dict(good)
        bad["r13_metrics"] = {"inputs": {"t_ui": 1400.0, "t_decide": 1100.0},
                              "metrics": good["r13_metrics"]["metrics"]}
        bad["marks"] = {}
        c = compute_c3(bad)
        _red_assert(c["D_DOM_MO"]["value"] is None and "missing_t_commit" in
                    (c["D_DOM_MO"]["null_reason"] or ""), "missing t_commit -> null D_DOM_MO")

    def m_identity_wrong():
        bad = dict(good)
        bad["r13_metrics"] = {"inputs": good["r13_metrics"]["inputs"],
                              "metrics": {"D_total": {"value": 300.0},
                                          "A_main": {"value": 100.0},
                                          "B_render": {"value": 150.0}}}
        c = compute_c3(bad)
        _red_assert(c["identity"]["ok"] is False, "identity should fail (abs_err=50)")

    # RED checks (counterfactual must AssertionError -> ok when AssertionError raised)
    run("RED_D_DOM_paint_wrong_expected", m_good_wrong_expected, "RED")
    run("RED_missing_paint_not_zero", m_missing_read_as_zero, "RED")
    run("RED_missing_feedback_not_zero", m_missing_feedback_zero, "RED")
    run("RED_missing_commit_seq_not_zero", m_missing_seq_zero, "RED")
    # GREEN checks (positive must pass)
    run("GREEN_D_DOM_MO_D_DOM_paint_first_feedback", m_good, "GREEN")
    run("GREEN_missing_paint_null_reason", m_missing_dom_paint, "GREEN")
    run("GREEN_feedback_before_decide_rejected", m_feedback_before_decide, "GREEN")
    run("GREEN_missing_t_commit_null", m_missing_dom_mo, "GREEN")
    run("GREEN_identity_fail_on_50ms", m_identity_wrong, "GREEN")

    ok = all(c["ok"] for c in checks)
    return {"ok": bool(ok), "all_ok": bool(ok), "checks": checks,
            "fields": list(C3_METRIC_FIELDS), "identity_tol_ms": IDENTITY_TOL_MS}


if __name__ == "__main__":
    import json
    r = redfirst()
    print(json.dumps(r, ensure_ascii=False, indent=1))
    raise SystemExit(0 if r["ok"] else 1)
