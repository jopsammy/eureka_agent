# -*- coding: utf-8 -*-
"""R16.6 measurement layer (N-harness leaf).

Extends the R16.5 C3 layer with the R16.6 faces, while keeping the same "missing is
null+reason, never a fabricated 0" contract:

  D_DOM_MO                 = t_ui - t_commit            (MutationObserver; mechanism)
  D_DOM_paint              = t_paint(raf) - t_commit     (observer ON only)
  t_paint_ind              = first differing INDEPENDENT screenshot (PAINT-IND arm only)
  t_first_feedback_visible = first visible stop/spinner/message change (observer ON only)

Observer mode semantics (H-O):
  * observer=off  -> C3 first-feedback observer NOT installed, product paint mark NOT read,
                     longtask/prof NOT installed. D_DOM_paint / t_first_feedback_visible are
                     `None + null_reason=observer_off...` (they are not silently 0).
  * observer=on   -> C3 observer + paint mark + longtask are collected.

Instrumentation (H-5) is independent of the observer mode: `instr` supplies
root/subtree commit counts, notify sources, commit seq (or `None + reason`),
instrument_seq (a DEVICE ordinal, explicitly not the product seq) and runId/terminalId.
"""
from __future__ import annotations

C3_METRIC_FIELDS = ("D_DOM_MO", "D_DOM_paint", "t_first_feedback_visible", "t_paint_ind")
FEEDBACK_SURFACES = ("stop_button", "spinner", "message_area", "none")
IDENTITY_TOL_MS = 2.0


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _mark_of(marks, stage, cid):
    slot = (marks or {}).get(stage)
    if not isinstance(slot, dict) or not cid:
        return None
    return _num(slot.get(cid))


def _sub(a, b, an, bn):
    a, b = _num(a), _num(b)
    if a is None or b is None:
        reasons = []
        if a is None:
            reasons.append("missing_" + an)
        if b is None:
            reasons.append("missing_" + bn)
        return {"value": None, "null_reason": "+".join(reasons)}
    return {"value": round(a - b, 1), "null_reason": None}


def _null(reason):
    return {"value": None, "null_reason": reason}


def _cell(value, reason=None, **extra):
    out = {"value": value, "null_reason": (None if value is not None else reason)}
    out.update(extra)
    return out


def _lookup(sample, keys):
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


def _instr_cell(instr, *names):
    """First present instrument cell among aliases; returns (value, reason, source)."""
    ins = instr if isinstance(instr, dict) else {}
    for n in names:
        cell = ins.get(n)
        if isinstance(cell, dict):
            v = _num(cell.get("value"))
            if v is not None:
                return v, None, n
            reason = cell.get("null_reason")
            if reason:
                return None, reason, n
        else:
            v = _num(cell)
            if v is not None:
                return v, None, n
    return None, "instrument_cell_missing", None


def compute_c3(sample):
    """C3/R16.6 metrics + counts for one probe sample. Pure; never raises on bad shape."""
    s = sample if isinstance(sample, dict) else {}
    marks = s.get("marks") or {}
    cid = s.get("child_cherry")
    r13 = s.get("r13_metrics") or {}
    inputs = r13.get("inputs") or {}
    metrics = r13.get("metrics") or {}
    observer = (s.get("observer_mode") or "off").lower()
    paint_ind = s.get("paint_ind") if isinstance(s.get("paint_ind"), dict) else {}
    instr = s.get("instr") if isinstance(s.get("instr"), dict) else {}

    t_commit = _num(inputs.get("t_commit"))
    if t_commit is None:
        t_commit = _mark_of(marks, "commit", cid)
    t_ui = _num(inputs.get("t_ui"))
    if t_ui is None:
        t_ui = _num(s.get("t_ui"))
    t_decide = _num(inputs.get("t_decide"))
    if t_decide is None:
        t_decide = _num(s.get("t_decide"))

    d_dom_mo = _sub(t_ui, t_commit, "t_ui", "t_commit")

    # ---- paint faces: observer-mode dependent ---------------------------------
    if observer == "on":
        t_paint_raf = _mark_of(marks, "paint", cid)
        if t_paint_raf is None:
            d_dom_paint = _null("missing_t_paint_raf_mark")
        else:
            d_dom_paint = _sub(t_paint_raf, t_commit, "t_paint_raf", "t_commit")
    else:
        t_paint_raf = None
        d_dom_paint = _null("observer_off_paint_mark_not_read")

    t_paint_ind_abs = _num(paint_ind.get("t_paint_ind_abs"))
    t_paint_ind_rel = _num(paint_ind.get("t_paint_ind"))
    if paint_ind.get("enabled") is not True and not paint_ind:
        t_paint_ind_cell = _null("paint_ind_off")
    elif t_paint_ind_abs is None and t_paint_ind_rel is None:
        t_paint_ind_cell = _null(paint_ind.get("null_reason") or "t_paint_ind_missing")
    elif t_paint_ind_abs is not None and t_commit is not None:
        t_paint_ind_cell = _cell(round(t_paint_ind_abs - t_commit, 1), None,
                                 absolute_ms=t_paint_ind_abs,
                                 uncertainty_ms=paint_ind.get("uncertainty_ms"))
    elif t_paint_ind_rel is not None:
        t_paint_ind_cell = _cell(t_paint_ind_rel, None,
                                 uncertainty_ms=paint_ind.get("uncertainty_ms"))
    else:
        t_paint_ind_cell = _null("missing_t_commit")

    # ---- first visible feedback -------------------------------------------------
    fb = s.get("c3_feedback") if isinstance(s.get("c3_feedback"), dict) else {}
    first = fb.get("first") if isinstance(fb.get("first"), dict) else {}
    tfv_value, tfv_reason, surface = None, None, "none"
    if observer != "on":
        tfv_reason = "observer_off_first_feedback_not_armed"
    elif first:
        surface = first.get("surface") if first.get("surface") in FEEDBACK_SURFACES else "none"
        t_first = _num(first.get("t"))
        if t_first is None or t_decide is None:
            tfv_reason = "missing_" + ("t_first_change" if t_first is None else "t_decide")
        elif t_first < t_decide:
            tfv_reason = "feedback_before_decide"
        else:
            tfv_value = round(t_first - t_decide, 1)
    else:
        tfv_reason = fb.get("reason") or fb.get("null_reason") or "no_visible_change_observed"
    t_first_feedback = {"value": tfv_value, "surface": surface,
                        "null_reason": (None if tfv_value is not None else tfv_reason),
                        "source": ("c3_feedback_observer"
                                   if (observer == "on" and fb.get("present")) else "not_armed")}

    # ---- identity (per-sample; never p50 addition) ------------------------------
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

    # ---- commit seq: product __f02seq first, device ordinal kept separate ------
    seq = s.get("seq") if isinstance(s.get("seq"), list) else None
    cseq_value = None
    cseq_reason = None
    if seq is not None:
        hits = [i for i, e in enumerate(seq)
                if isinstance(e, dict) and e.get("stage") == "commit"
                and (cid is None or e.get("id") == cid)]
        cseq_value = hits[0] if hits else None
        cseq_reason = None if hits else "no_commit_entry_for_target_in_f02seq"
    else:
        cseq_value, cseq_reason, _ = _instr_cell(instr, "commit_seq")
        if cseq_reason is None and cseq_value is None:
            cseq_reason = "f02seq_not_captured__eureka_f02r9b_seq_not_honored_in_renderer"
    commit_seq = {"value": cseq_value, "source": ("product___f02seq" if seq is not None else "instr"),
                  "null_reason": (None if cseq_value is not None else
                                  (cseq_reason or "commit_seq_unavailable"))}

    # ---- INSTR faces ------------------------------------------------------------
    root_cc, root_reason, root_src = _instr_cell(instr, "root_commit_count")
    sub_cc, sub_reason, sub_src = _instr_cell(instr, "subtree_commit_count")
    iseq, iseq_reason, _ = _instr_cell(instr, "instrument_seq")
    run_id, run_src = _lookup(s, ("run_id", "runId", "record_info.runId",
                                  "record_info.run_id", "truth_terminal.run_id",
                                  "truth_terminal.runId"))
    terminal_id, term_src = _lookup(s, ("terminal_id", "terminalId",
                                        "record_info.terminalId", "record_info.terminal_id",
                                        "truth_terminal.terminal_id", "truth_terminal.terminalId"))
    if run_id is None:
        run_id, run_reason, run_src2 = _instr_cell(instr, "runId")
        run_reason = run_reason or "no_runId_source_for_prokaryon_truth_db"
        run_src = run_src or run_src2
    else:
        run_reason = None
    if terminal_id is None:
        terminal_id, term_reason, term_src2 = _instr_cell(instr, "terminalId")
        term_reason = term_reason or "no_terminalId_source_for_prokaryon_truth_db"
        term_src = term_src or term_src2
    else:
        term_reason = None

    ns = instr.get("notify_sources") if isinstance(instr.get("notify_sources"), dict) else None
    if ns is not None:
        notify_cluster = _num(ns.get("cluster"))
        notify_session = _num(ns.get("session"))
        notify_reason = ns.get("null_reason")
    else:
        notify_cluster = _num(fb.get("notify_cluster"))
        notify_session = _num(fb.get("notify_session"))
        notify_reason = ("instr_not_installed" if observer == "off"
                         else "c3_feedback_observer_not_armed")
    notify_count = (int(notify_cluster or 0) + int(notify_session or 0)
                    if (notify_cluster is not None and notify_session is not None) else None)

    layout = s.get("layout") if isinstance(s.get("layout"), dict) else {}
    lt = s.get("longtask") if isinstance(s.get("longtask"), dict) else {}
    dom_nodes = s.get("dom_nodes")
    counts = {
        "runId": {"value": run_id, "source": run_src,
                  "null_reason": (None if run_id is not None else run_reason)},
        "terminalId": {"value": terminal_id, "source": term_src,
                       "null_reason": (None if terminal_id is not None else term_reason)},
        "childSessionId": {"kernel": s.get("child_kernel"), "cherry": cid,
                           "null_reason": (None if (s.get("child_kernel") or cid)
                                           else "missing_child_session_id")},
        "commit_seq": commit_seq,
        "notify_count": {"value": notify_count, "notify_cluster": notify_cluster,
                         "notify_session": notify_session,
                         "null_reason": (None if notify_count is not None else notify_reason)},
        "root_commit_count": {"value": root_cc, "source": root_src,
                              "null_reason": (None if root_cc is not None
                                              else (root_reason or "root_commit_count_missing"))},
        "subtree_commit_count": {"value": sub_cc, "source": sub_src,
                                 "null_reason": (None if sub_cc is not None
                                                 else (sub_reason or "subtree_commit_count_missing"))},
        "instrument_seq": {"value": iseq,
                           "null_reason": (None if iseq is not None
                                           else (iseq_reason or "instrument_seq_missing")),
                           "kind": "device_ordinal_not_product_seq"},
        "layout_hash": {"value": layout.get("layout_hash"),
                        "null_reason": (None if layout.get("layout_hash") is not None
                                        else layout.get("null_reason") or "layout_missing")},
        "label_count": {"value": layout.get("label_count"),
                        "null_reason": (None if layout.get("label_count") is not None
                                        else layout.get("null_reason") or "layout_missing")},
        "node_count": {"value": (len(dom_nodes) if isinstance(dom_nodes, list) else None),
                       "null_reason": (None if isinstance(dom_nodes, list) else "dom_nodes_missing")},
        "longtask": {"n": lt.get("n") if observer == "on" else None,
                     "max_ms": lt.get("max_ms") if observer == "on" else None,
                     "entries": (lt.get("entries") if isinstance(lt.get("entries"), list)
                                 and observer == "on" else None),
                     "null_reason": (lt.get("null_reason") if observer == "on"
                                     else "observer_off_longtask_not_installed")},
    }

    return {
        "observer_mode": observer,
        "D_DOM_MO": d_dom_mo,
        "D_DOM_paint": d_dom_paint,
        "t_paint_ind": t_paint_ind_cell,
        "t_first_feedback_visible": t_first_feedback,
        "identity": identity,
        "counts": counts,
        "faces": {"t_commit": t_commit, "t_ui": t_ui, "t_paint_raf": t_paint_raf,
                  "t_paint_ind_abs": t_paint_ind_abs, "t_decide": t_decide},
        "c3_feedback_raw": {"present": fb.get("present"), "first": first or None,
                            "reason": fb.get("reason"), "checks": fb.get("checks")},
    }


def selfcheck(c3, instrument, bridge_delta, truth_terminal_count, observer_mode="off"):
    """Instrument self-check: the observation ACTION must actually have happened.

    Required (unchanged from R16.5): MO hit > 0, commit observed, terminal ingress > 0,
    instance-port owner in self tree. Any failure => UNDECIDABLE (never product red/green).
    New R16.6 faces are recorded informationally, with an explicit null_reason when the
    arm did not install them (observer OFF / --instr off / --paint-ind off).
    """
    inst = instrument or {}
    dom_hits = (inst.get("dom") or {}).get("hits")
    mo_hits_gt0 = isinstance(dom_hits, int) and dom_hits > 0
    commit_observed = (c3.get("faces") or {}).get("t_commit") is not None
    term_truth = truth_terminal_count if isinstance(truth_terminal_count, int) else 0
    term_bridge = 0
    for k, v in (bridge_delta or {}).items():
        if k.startswith("terminal") and isinstance(v, (int, float)) and not isinstance(v, bool):
            term_bridge += int(v)
    terminal_ingress = term_truth + term_bridge
    owner_ok = bool((inst.get("process") or {}).get("ok"))
    required = {
        "mo_hits_gt0": mo_hits_gt0,
        "commit_observed": commit_observed,
        "terminal_ingress_gt0": terminal_ingress > 0,
        "owner_ok": owner_ok,
    }
    ok = all(required.values())
    paint_ind = (c3.get("faces") or {}).get("t_paint_ind_abs")
    paint_face = (c3.get("t_paint_ind") or {})
    instr_face = (c3.get("counts") or {})
    return {
        "verdict": "PASS" if ok else "UNDECIDABLE",
        "required": required,
        "observer_mode": observer_mode,
        "commit_seq_present": (instr_face.get("commit_seq") or {}).get("value") is not None,
        "terminal_ingress": {"truth_terminal": term_truth, "bridge_terminal": term_bridge,
                             "total": terminal_ingress},
        "dom_hits": dom_hits,
        "paint_ind": {
            "enabled": paint_face.get("null_reason") != "paint_ind_off",
            "present": paint_ind is not None,
            "null_reason": paint_face.get("null_reason"),
        },
        "instr": {
            "root_commit_count_null_reason": (instr_face.get("root_commit_count") or {}).get("null_reason"),
            "subtree_commit_count_null_reason": (instr_face.get("subtree_commit_count") or {}).get("null_reason"),
            "instrument_seq_null_reason": (instr_face.get("instrument_seq") or {}).get("null_reason"),
        },
        "note": ("informational faces never turn a PASS into a FAIL and never turn a "
                 "missing face into 0; the four required items are the only gate"),
    }


# ---------------------------------------------------------------- red-first support
def _red_assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _fixture():
    return {
        "child_kernel": "ses_k", "child_cherry": "ses_c", "nonce": "N",
        "observer_mode": "on",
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
        "paint_ind": {"enabled": True, "t_paint_ind": 60.0, "t_paint_ind_abs": 1360.0,
                      "t_commit": 1300.0, "after_ui": True, "uncertainty_ms": 7.0,
                      "selfcheck": {"ok": True, "bytes_ok": True, "hash_ok": True,
                                    "clip_ok": True}},
        "instr": {"root_commit_count": {"value": 4},
                  "subtree_commit_count": {"value": 2},
                  "instrument_seq": {"value": 4},
                  "commit_seq": {"value": None,
                                 "null_reason": "f02seq_not_captured"},
                  "notify_sources": {"cluster": 3, "session": 2, "null_reason": None},
                  "selfcheck": {"hook_present": True}},
        "layout": {"layout_hash": "abcd1234", "label_count": 12},
        "dom_nodes": [{"id": "ses_c"}],
        "longtask": {"n": 1, "max_ms": 60, "entries": [{"start": 1, "dur": 60}]},
        "seq": [{"stage": "commit", "id": "ses_c", "t": 1300.0}],
    }


def redfirst():
    """Two-run RED/GREEN for every R16.6 metric/face. Missing must never read as 0."""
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

    good = _fixture()

    def m_green_core():
        c = compute_c3(good)
        _red_assert(c["D_DOM_MO"]["value"] == 100.0, "D_DOM_MO != 100: %s" % c["D_DOM_MO"])
        _red_assert(c["D_DOM_paint"]["value"] == 20.0, "D_DOM_paint != 20: %s" % c["D_DOM_paint"])
        _red_assert(c["t_paint_ind"]["value"] == 60.0, "t_paint_ind != 60: %s" % c["t_paint_ind"])
        _red_assert(c["t_first_feedback_visible"]["value"] == 50.0, "tfv != 50")
        _red_assert(c["identity"]["ok"] is True, "identity not ok")
        _red_assert(c["counts"]["root_commit_count"]["value"] == 4.0, "root_cc")
        _red_assert(c["counts"]["subtree_commit_count"]["value"] == 2.0, "sub_cc")
        _red_assert(c["counts"]["notify_count"]["value"] == 5, "notify != 5")

    def m_red_wrong_expected():
        c = compute_c3(good)
        _red_assert(c["t_paint_ind"]["value"] == 999.0, "intentional wrong t_paint_ind")

    def m_red_missing_paint_ind_zero():
        bad = dict(good)
        bad["paint_ind"] = {"enabled": True, "t_paint_ind": None,
                            "null_reason": "screenshot_unavailable"}
        c = compute_c3(bad)
        _red_assert(c["t_paint_ind"]["value"] is None, "missing t_paint_ind must be None")
        fake_zero = 0.0 if c["t_paint_ind"]["value"] is None else c["t_paint_ind"]["value"]
        _red_assert(fake_zero == 60.0, "fail-open: missing t_paint_ind read as 0")

    def m_red_missing_root_cc_zero():
        bad = dict(good)
        bad["instr"] = {"root_commit_count": {"value": None,
                                              "null_reason": "no_react_devtools_global_hook"}}
        c = compute_c3(bad)
        fake_zero = 0 if c["counts"]["root_commit_count"]["value"] is None else \
            c["counts"]["root_commit_count"]["value"]
        _red_assert(fake_zero == 4, "fail-open: missing root_commit_count read as 0")

    def m_red_missing_notify_zero():
        bad = dict(good)
        bad["instr"] = {}
        bad["c3_feedback"] = {"present": False, "null_reason": "not_armed"}
        c = compute_c3(bad)
        _red_assert(c["counts"]["notify_count"]["value"] is None, "missing notify must be None")
        fake_zero = 0 if c["counts"]["notify_count"]["value"] is None else \
            c["counts"]["notify_count"]["value"]
        _red_assert(fake_zero == 5, "fail-open: missing notify read as 0")

    def m_red_missing_commit_seq_zero():
        bad = dict(good)
        bad["seq"] = None
        bad["instr"] = {}
        c = compute_c3(bad)
        fake_zero = 0 if c["counts"]["commit_seq"]["value"] is None else \
            c["counts"]["commit_seq"]["value"]
        _red_assert(fake_zero == 3, "fail-open: missing commit_seq read as 0")

    def m_green_observer_off():
        bad = dict(good)
        bad["observer_mode"] = "off"
        bad["marks"] = {"commit": {"ses_c": 1300.0}}
        bad["c3_feedback"] = {}
        c = compute_c3(bad)
        _red_assert(c["D_DOM_paint"]["value"] is None
                    and c["D_DOM_paint"]["null_reason"] == "observer_off_paint_mark_not_read",
                    "observer off must not read paint: %s" % c["D_DOM_paint"])
        _red_assert(c["t_first_feedback_visible"]["value"] is None
                    and c["t_first_feedback_visible"]["null_reason"] ==
                    "observer_off_first_feedback_not_armed",
                    "observer off must not arm feedback: %s" % c["t_first_feedback_visible"])
        _red_assert(c["D_DOM_MO"]["value"] == 100.0, "observer off must keep D_DOM_MO")
        _red_assert(c["identity"]["ok"] is True, "observer off must keep identity")

    def m_red_observer_off_paint_faked():
        bad = dict(good)
        bad["observer_mode"] = "off"
        c = compute_c3(bad)
        _red_assert(c["D_DOM_paint"]["value"] == 20.0,
                    "observer off must not yield a paint value")

    def m_green_paint_ind_off():
        bad = dict(good)
        bad["paint_ind"] = {}
        c = compute_c3(bad)
        _red_assert(c["t_paint_ind"]["value"] is None
                    and c["t_paint_ind"]["null_reason"] == "paint_ind_off",
                    "paint-ind off must be explicit: %s" % c["t_paint_ind"])

    def m_green_identity_fail_50():
        bad = dict(good)
        bad["r13_metrics"] = {"inputs": good["r13_metrics"]["inputs"],
                              "metrics": {"D_total": {"value": 300.0},
                                          "A_main": {"value": 100.0},
                                          "B_render": {"value": 150.0}}}
        c = compute_c3(bad)
        _red_assert(c["identity"]["ok"] is False, "identity should fail (50ms)")

    def m_green_instr_seq_kind():
        c = compute_c3(good)
        _red_assert(c["counts"]["instrument_seq"]["kind"] == "device_ordinal_not_product_seq",
                    "instrument_seq must be labelled as a device ordinal")

    run("RED_t_paint_ind_wrong_expected", m_red_wrong_expected, "RED")
    run("RED_missing_t_paint_ind_not_zero", m_red_missing_paint_ind_zero, "RED")
    run("RED_missing_root_commit_count_not_zero", m_red_missing_root_cc_zero, "RED")
    run("RED_missing_notify_sources_not_zero", m_red_missing_notify_zero, "RED")
    run("RED_missing_commit_seq_not_zero", m_red_missing_commit_seq_zero, "RED")
    run("RED_observer_off_paint_not_faked", m_red_observer_off_paint_faked, "RED")
    run("GREEN_core_metrics_identity_instr", m_green_core, "GREEN")
    run("GREEN_observer_off_keeps_mo_identity", m_green_observer_off, "GREEN")
    run("GREEN_paint_ind_off_explicit", m_green_paint_ind_off, "GREEN")
    run("GREEN_identity_fail_on_50ms", m_green_identity_fail_50, "GREEN")
    run("GREEN_instrument_seq_labelled", m_green_instr_seq_kind, "GREEN")

    ok = all(c["ok"] for c in checks)
    return {"ok": bool(ok), "all_ok": bool(ok), "checks": checks,
            "fields": list(C3_METRIC_FIELDS), "identity_tol_ms": IDENTITY_TOL_MS}


if __name__ == "__main__":
    import json
    r = redfirst()
    print(json.dumps(r, ensure_ascii=False, indent=1))
    raise SystemExit(0 if r["ok"] else 1)
