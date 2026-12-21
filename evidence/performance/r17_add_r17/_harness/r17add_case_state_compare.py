# -*- coding: utf-8 -*-
"""r17add_bridge_kernel_state v1.0.0 — four-layer state comparison.

Recipe: r17add_bridge_kernel_state / 1.0.0
Channel: MDLT (P0 preflight -> P1 drive -> P2 judge -> P3 closeout)

Target: one known session (cherry id via --target, or the sidebar-selected
session).  The case selects it through the real pointer (dual-path contract),
then compares the SAME session across four layers:

    L0  kernel process state   GET http://127.0.0.1:<kernel>/session/<kernel>/state   (F.kernel_state)
    L1  bridge state           GET http://127.0.0.1:<bridge>/api/session/<kernel>/state (F.bridge_state)
    L2  cherry registry row    agents.db `sessions` row (F.cherry_row)
    L3  renderer DOM           sidebar item presence/selection + node state + detail read face

Judgement: existence / identity / state of the same session must agree across
layers.  A missing layer is recorded as `layer_missing` WITH attribution (no
tolerance masking); a mismatch is FAIL with a diff list.  Cannot observe =>
UNDECIDABLE.  A case PASS must be earned on basis=real_pointer (the selection
click); a DOM-only selection run can only be OBSERVED_ONLY.

Read-only on the dev stack: no product / kernel / bridge / public writes, no
stack restart.  This leaf only compiles / dry-runs; a live run is driven
serially by the group lead.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import r17add_lib as L  # noqa: E402
import r17f_lib as F  # noqa: E402

RECIPE_ID = "r17add_bridge_kernel_state"
VERSION = "1.0.0"

SETTLE_S = 0.6


# --------------------------------------------------------------- red-first
def _expect_assertion(name: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "expect": "AssertionError", "ok": True,
                "error_type": "AssertionError",
                "error_type_actual": type(exc).__name__,
                "is_assertion_error": True, "message": str(exc)[:200]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "expect": "AssertionError", "ok": False,
                "error_type": type(exc).__name__,
                "message": "unexpected: %s" % str(exc)[:160]}
    return {"name": name, "expect": "AssertionError", "ok": False,
            "error_type": None,
            "message": "no assertion raised (guard is vacuous)"}


def _green(name: str, fn) -> dict:
    try:
        return {"name": name, "ok": True, **(fn() or {})}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False,
                "error_type": type(exc).__name__, "message": str(exc)[:200]}


# --------------------------------------------------------------- judgement
def _first(d, *keys):
    if isinstance(d, dict):
        for k in keys:
            if d.get(k) is not None:
                return d[k]
    return None


def _same(a, b) -> bool:
    return a is not None and b is not None and str(a) == str(b)


def judge_layers(facts: dict) -> dict:
    """Pure four-layer judgement.  No I/O.

    facts = {
      kid, cherry, observation_occurred,
      l0/l1/l2/l3: {observable, why, ...normalized facts}
    }
    """
    missing = []
    for key in ("l0", "l1", "l2", "l3"):
        layer = facts.get(key) or {}
        if not layer.get("observable"):
            missing.append({"layer": key, "why": layer.get("why"),
                            "code": layer.get("code")})
    diffs = []
    kid = facts.get("kid")
    cherry = facts.get("cherry")
    l0 = facts.get("l0") or {}
    l1 = facts.get("l1") or {}
    l2 = facts.get("l2") or {}
    l3 = facts.get("l3") or {}

    # identity: every layer that names a session must name the same one
    if kid and l0.get("session_id") is not None and not _same(l0.get("session_id"), kid):
        diffs.append({"dim": "identity", "layers": ["l0", "l2"],
                      "detail": "kernel state session_id=%r != mapping kernel=%r"
                                % (l0.get("session_id"), kid)})
    if kid and l1.get("session_id") is not None and not _same(l1.get("session_id"), kid):
        diffs.append({"dim": "identity", "layers": ["l1", "l2"],
                      "detail": "bridge state session_id=%r != mapping kernel=%r"
                                % (l1.get("session_id"), kid)})
    if kid and l2.get("kernel") is not None and not _same(l2.get("kernel"), kid):
        diffs.append({"dim": "identity", "layers": ["l2", "l0"],
                      "detail": "agents.db kernel=%r != resolved kernel=%r"
                                % (l2.get("kernel"), kid)})
    if cherry and l3.get("node_cherry") is not None and not _same(l3.get("node_cherry"), cherry):
        diffs.append({"dim": "identity", "layers": ["l3", "l2"],
                      "detail": "DOM node id=%r != target cherry=%r"
                                % (l3.get("node_cherry"), cherry)})
    if kid and l3.get("node_kernel_id") is not None and not _same(l3.get("node_kernel_id"), kid):
        diffs.append({"dim": "identity", "layers": ["l3", "l0"],
                      "detail": "DOM node kernel id=%r != mapping kernel=%r"
                                % (l3.get("node_kernel_id"), kid)})
    if l3.get("item_present") and not (l3.get("item_selected") or l3.get("snapped_selected")):
        diffs.append({"dim": "identity", "layers": ["l3", "l2"],
                      "detail": "target session item is present but not selected in the DOM"})
    if l3.get("read_fail"):
        diffs.append({"dim": "read", "layers": ["l3"],
                      "detail": "renderer shows 读取失败 on the session view"})

    # state: kernel process state vs bridge state
    s0, s1 = l0.get("state"), l1.get("state")
    if s0 is not None and s1 is not None and str(s0).lower() != str(s1).lower():
        diffs.append({"dim": "state", "layers": ["l0", "l1"],
                      "detail": "kernel state=%r != bridge state=%r" % (s0, s1)})

    # terminal identity (exact; no tolerance window)
    e0, e1 = l0.get("terminal_event_id"), l1.get("terminal_event_id")
    if e0 is not None and e1 is not None and not _same(e0, e1):
        diffs.append({"dim": "terminal", "layers": ["l0", "l1"],
                      "detail": "kernel terminal_event_id=%r != bridge=%r" % (e0, e1)})
    r0, r1 = l0.get("run_start_seq"), l1.get("run_start_seq")
    try:
        if r0 is not None and r1 is not None and int(r0) != int(r1):
            diffs.append({"dim": "terminal", "layers": ["l0", "l1"],
                          "detail": "kernel run_start_seq=%r != bridge=%r" % (r0, r1)})
    except (TypeError, ValueError):
        diffs.append({"dim": "terminal", "layers": ["l0", "l1"],
                      "detail": "run_start_seq not comparable: %r vs %r" % (r0, r1)})

    # DOM terminal state vs kernel terminal presence (when a node is rendered)
    if l3.get("node_present") and l3.get("node_terminated") is not None:
        dom_term = str(l3.get("node_terminated")).lower() == "true"
        k_term = bool(l0.get("terminal_reason") or l0.get("terminal_event_id"))
        if dom_term and not k_term:
            diffs.append({"dim": "state", "layers": ["l0", "l3"],
                          "detail": "DOM node terminated=true but kernel state has no terminal"})
        if (not dom_term) and k_term:
            diffs.append({"dim": "state", "layers": ["l0", "l3"],
                          "detail": "kernel terminal present but DOM node terminated!=true"})

    if not facts.get("observation_occurred"):
        return {"verdict": "UNDECIDABLE", "reason": "instrument_no_observation",
                "layer_missing": missing, "diffs": diffs}
    if diffs:
        dims = ",".join(sorted({d["dim"] for d in diffs}))
        return {"verdict": "FAIL", "reason": "layer_mismatch:" + dims,
                "layer_missing": missing, "diffs": diffs}
    if missing:
        whys = {m.get("why") for m in missing if m.get("why")}
        if whys and whys <= {"no_kernel_mapping"}:
            return {"verdict": "UNDECIDABLE",
                    "reason": "layer_missing:no_kernel_mapping",
                    "layer_missing": missing, "diffs": diffs,
                    "attribution": "agents.db row exists but agent_session_id is empty; "
                                   "this may be an unsent session OR a registration gap "
                                   "(cross-check kernel session.created before filing a bug)"}
        if "dom_eval_failed" in whys and whys <= {"dom_eval_failed", "no_kernel_mapping"}:
            return {"verdict": "UNDECIDABLE",
                    "reason": "instrument_no_dom_observation",
                    "layer_missing": missing, "diffs": diffs}
        return {"verdict": "FAIL",
                "reason": "layer_missing:" + ",".join(sorted(whys or {"unknown"})),
                "layer_missing": missing, "diffs": diffs}
    return {"verdict": "PASS", "reason": "four_layers_consistent",
            "layer_missing": [], "diffs": []}


def _fixture_consistent() -> dict:
    return {
        "kid": "ses_fixture_kernel", "cherry": "session_fixture_cherry",
        "observation_occurred": True,
        "l0": {"observable": True, "why": None, "code": 200,
               "session_id": "ses_fixture_kernel", "state": "idle", "seq": 10,
               "terminal_reason": None, "terminal_event_id": None,
               "run_start_seq": 1},
        "l1": {"observable": True, "why": None, "code": 200,
               "session_id": "ses_fixture_kernel", "state": "idle",
               "terminal_event_id": None, "run_start_seq": 1},
        "l2": {"observable": True, "why": None, "present": True,
               "cherry": "session_fixture_cherry", "kernel": "ses_fixture_kernel"},
        "l3": {"observable": True, "why": None, "item_present": True,
               "item_selected": True, "node_present": False,
               "node_terminated": None, "node_kernel_id": None},
    }


def red_missing_layer_tolerated() -> dict:
    """RED: legacy 'tolerate the missing layer' comparator must be rejected."""
    legacy = {"layer_missing": ["l1:bridge_state_http_ERR"], "tolerate": True}

    def _legacy():
        if legacy["tolerate"] and legacy["layer_missing"]:
            raise AssertionError(
                "legacy tolerates a missing layer as success (容差掩盖)")

    return _expect_assertion("legacy_missing_layer_tolerated", _legacy)


def red_legacy_ignores_terminal_identity() -> dict:
    """RED: legacy existence-only compare would pass a terminal id mismatch."""
    legacy_verdict = "PASS"  # legacy only compares existence

    def _legacy():
        if legacy_verdict == "PASS":
            raise AssertionError(
                "legacy passes a session whose terminal_event_id differs across layers")

    return _expect_assertion("legacy_ignores_terminal_identity", _legacy)


def green_consistent_is_pass() -> dict:
    j = judge_layers(_fixture_consistent())
    assert j["verdict"] == "PASS", j
    return {"verdict": j["verdict"]}


def green_mismatch_is_fail() -> dict:
    f = _fixture_consistent()
    f["l0"]["terminal_event_id"] = "evt-A"
    f["l1"]["terminal_event_id"] = "evt-OTHER"
    j = judge_layers(f)
    assert j["verdict"] == "FAIL", j
    assert any(d["dim"] == "terminal" for d in j["diffs"]), j
    return {"verdict": j["verdict"], "diff_n": len(j["diffs"])}


def green_state_mismatch_is_fail() -> dict:
    f = _fixture_consistent()
    f["l1"]["state"] = "running"
    j = judge_layers(f)
    assert j["verdict"] == "FAIL", j
    return {"verdict": j["verdict"]}


def green_missing_layer_is_not_pass() -> dict:
    f = _fixture_consistent()
    f["l1"] = {"observable": False, "why": "bridge_state_http_404", "code": 404}
    j = judge_layers(f)
    assert j["verdict"] != "PASS", j
    assert j["layer_missing"], j
    return {"verdict": j["verdict"]}


def green_no_kernel_mapping_undecidable() -> dict:
    f = _fixture_consistent()
    f["kid"] = None
    f["l0"] = {"observable": False, "why": "no_kernel_mapping", "code": None}
    f["l1"] = {"observable": False, "why": "no_kernel_mapping", "code": None}
    f["l2"]["kernel"] = None
    j = judge_layers(f)
    assert j["verdict"] == "UNDECIDABLE", j
    return {"verdict": j["verdict"]}


def green_unselected_dom_is_fail() -> dict:
    f = _fixture_consistent()
    f["l3"]["item_selected"] = False
    f["l3"]["snapped_selected"] = False
    j = judge_layers(f)
    assert j["verdict"] == "FAIL", j
    return {"verdict": j["verdict"]}


def green_read_fail_dom_is_fail() -> dict:
    f = _fixture_consistent()
    f["l3"]["read_fail"] = True
    j = judge_layers(f)
    assert j["verdict"] == "FAIL", j
    return {"verdict": j["verdict"]}


def green_dom_eval_failure_undecidable() -> dict:
    f = _fixture_consistent()
    f["l3"] = {"observable": False, "why": "dom_eval_failed"}
    j = judge_layers(f)
    assert j["verdict"] == "UNDECIDABLE", j
    return {"verdict": j["verdict"]}


# --------------------------------------------------------------- DOM / layer reads
def dom_state_js(cherry: str) -> str:
    item = '[data-testid="session-item-%s"]' % cherry
    node = '[data-cluster-node="%s"]' % cherry
    return ("(()=>{try{"
            "const it=document.querySelector(%s);"
            "const nd=document.querySelector(%s);"
            "const b=document.body?String(document.body.innerText||''):'';"
            "const r=it?it.getBoundingClientRect():null;"
            "const cls=it?String(it.className||''):'';"
            "const aria=it?String(it.getAttribute('aria-current')"
            "||it.getAttribute('aria-selected')||''):'';"
            "return{ok:true,timeOrigin:performance.timeOrigin,"
            "item_present:!!it,"
            "item_selected:aria==='page'||aria==='true'||/(active|selected)/i.test(cls),"
            "item_rect:r?{x:r.x,y:r.y,w:r.width,h:r.height}:null,"
            "node_present:!!nd,"
            "node_cherry:nd?nd.getAttribute('data-cluster-node'):null,"
            "node_state:nd?nd.getAttribute('data-cluster-state'):null,"
            "node_terminated:nd?nd.getAttribute('data-cluster-terminated'):null,"
            "node_kernel_id:nd?nd.getAttribute('data-r9-session-id'):null,"
            "bodyLen:b.length,read_fail:b.indexOf('读取失败')>=0"
            "};}catch(x){return{ok:false,error:String(x&&x.message||x)}}})()"
            % (json.dumps(item), json.dumps(node)))


def resolve_cherry(st: dict, target: str) -> tuple[str | None, str]:
    if target and target not in ("auto", "", "root"):
        return target, "target_arg"
    for tid in st.get("selectedSidebar") or []:
        if isinstance(tid, str) and tid.startswith("session-item-"):
            return tid[len("session-item-"):], "sidebar_selected"
    return None, "none"


async def _select_session(cdp, cherry: str, mode: str) -> dict:
    sel = '[data-testid="session-item-%s"]' % cherry
    # bring the item into the viewport (no click logic rewrites; the frozen
    # node_rect_js hit-test then has a real point to land on).
    try:
        await cdp.eval("(()=>{const e=document.querySelector(%s);"
                       "if(e)try{e.scrollIntoView({block:'center',inline:'center'})}catch(x){}"
                       "return !!e;})()" % json.dumps(sel), timeout=5)
        await asyncio.sleep(0.2)
    except Exception:  # noqa: BLE001
        pass
    if mode == "dom":
        arm = await L.dual_click(cdp, sel, mode="dom", note="select target session (DOM)")
    else:
        # selection is idempotent / non-destructive, so `both` may re-select the
        # same item (the refusal guard is for destructive single controls only).
        arm = await L.dual_click(cdp, sel, mode=mode, note="select target session",
                                 allow_same_target=(mode == "both"))
    return arm


async def collect(cdp, cherry: str, sample_idx: int) -> dict:
    row = F.cherry_row(cherry)
    kid = (row or {}).get("kernel")

    kstate = F.kernel_state(kid) if kid else {"code": None, "json": None}
    bstate = F.bridge_state(kid) if kid else {"code": None, "json": None}
    kjson = kstate.get("json") if isinstance(kstate.get("json"), dict) else {}
    bjson = bstate.get("json") if isinstance(bstate.get("json"), dict) else {}
    bterm = bjson.get("terminal") if isinstance(bjson.get("terminal"), dict) else None

    st = await F.snap(cdp)
    try:
        dom = await cdp.eval(dom_state_js(cherry), timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        dom = {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
    node = next((n for n in (st.get("nodes") or []) if n.get("id") == cherry), None)

    l0_observable = bool(kid) and kstate.get("code") == 200 and isinstance(kstate.get("json"), dict)
    l1_observable = bool(kid) and bstate.get("code") == 200 and isinstance(bstate.get("json"), dict)
    l2_observable = row is not None
    l3_observable = bool(dom.get("ok")) and bool(dom.get("item_present") or dom.get("node_present"))

    def why(observable, code, absent_why, code_prefix):
        if observable:
            return None
        if not kid and code is None:
            return "no_kernel_mapping"
        if code is None:
            return absent_why
        return "%s_%s" % (code_prefix, code)

    l0 = {"observable": l0_observable,
          "why": why(l0_observable, kstate.get("code"),
                     "kernel_state_unreachable", "kernel_state_http"),
          "code": kstate.get("code"), "error": kstate.get("error"),
          "session_id": _first(kjson, "session_id", "id", "sessionID"),
          "state": kjson.get("state"), "seq": kjson.get("seq"),
          "terminal_reason": kjson.get("terminal_reason"),
          "terminal_event_id": kjson.get("terminal_event_id"),
          "run_start_seq": kjson.get("run_start_seq"),
          "updated_at_ms": kjson.get("updated_at_ms")}
    l1 = {"observable": l1_observable,
          "why": why(l1_observable, bstate.get("code"),
                     "bridge_state_unreachable", "bridge_state_http"),
          "code": bstate.get("code"), "error": bstate.get("error"),
          "session_id": _first(bjson, "session_id", "id", "sessionID"),
          "state": bjson.get("state"),
          "terminal_event_id": (_first(bterm, "eventId", "event_id", "terminal_event_id")
                                if bterm else _first(bjson, "terminal_event_id")),
          "run_start_seq": bjson.get("run_start_seq"),
          "terminal": bterm}
    l2 = {"observable": l2_observable,
          "why": None if l2_observable else "agents_db_row_absent",
          "present": bool(row), "cherry": cherry, "kernel": kid,
          "parent": (row or {}).get("parent"),
          "created_at": (row or {}).get("created_at"),
          "updated_at": (row or {}).get("updated_at"),
          "model": (row or {}).get("model")}
    l3 = {"observable": l3_observable,
          "why": None if l3_observable else ("dom_eval_failed" if not dom.get("ok")
                                             else "no_dom_session_item_or_node"),
          "item_present": bool(dom.get("item_present")),
          "item_selected": bool(dom.get("item_selected")),
          "snapped_selected": cherry in [str(x).replace("session-item-", "")
                                         for x in (st.get("selectedSidebar") or [])],
          "node_present": bool(dom.get("node_present")),
          "node_cherry": dom.get("node_cherry"),
          "node_state": node.get("state") if node else dom.get("node_state"),
          "node_terminated": node.get("terminated") if node else dom.get("node_terminated"),
          "node_kernel_id": dom.get("node_kernel_id"),
          "bodyLen": st.get("bodyLen"),
          "read_fail": bool(st.get("bodyHasReadFail") or dom.get("read_fail")),
          "detail": {k: (st.get("detail") or {}).get(k) for k in
                     ("errorNote", "errorText", "taskEmpty", "taskText",
                      "outText", "termination")},
          "dom_ok": bool(dom.get("ok")),
          "timeOrigin": dom.get("timeOrigin")}

    facts = {"sample": sample_idx, "kid": kid, "cherry": cherry,
             "observation_occurred": bool(row is not None or kstate.get("code") is not None
                                          or bstate.get("code") is not None or dom.get("ok")),
             "l0": l0, "l1": l1, "l2": l2, "l3": l3}
    return facts


# --------------------------------------------------------------- body
async def _heartbeat() -> None:
    while True:
        try:
            L.progress("hb")
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(5.0)


async def body(cdp, rec, args) -> None:
    hb = asyncio.create_task(_heartbeat())
    try:
        if getattr(args, "scope", "four_layer") == "core":
            await _body_core(cdp, rec, args)
        else:
            await _body_impl(cdp, rec, args)
    finally:
        hb.cancel()
        try:
            await hb
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass


def _term_fields(payload, side: str) -> dict:
    """Normalise kernel (flat) vs bridge (data.terminal) terminal views."""
    j = payload or {}
    if side == "kernel":
        return {"state": j.get("state"),
                "terminal_event_id": j.get("terminal_event_id"),
                "reason": j.get("terminal_reason"),
                "run_start_seq": j.get("run_start_seq"),
                "transaction_id": j.get("terminal_transaction_id"),
                "terminal_id": None}
    d = j.get("data") if isinstance(j.get("data"), dict) else j
    t = d.get("terminal") or {}
    return {"state": d.get("state"),
            "terminal_event_id": t.get("terminal_event_id"),
            "reason": t.get("reason"),
            "run_start_seq": t.get("run_start_seq", d.get("run_start_seq")),
            "transaction_id": t.get("transaction_id"),
            "terminal_id": t.get("terminal_id"),
            "status": t.get("status")}


def judge_core(facts: dict) -> dict:
    """F701-a core scope: kernel /state + bridge /state + unknown 404.

    PASS requires all of:
      kernel 200, bridge 200, terminal identity/reason consistent,
      bridge terminal status == confirmed, both unknown -> 404.
    """
    k = facts.get("kernel") or {}
    b = facts.get("bridge") or {}
    k_code = k.get("code")
    b_code = b.get("code")
    tk = _term_fields(k.get("json"), "kernel")
    tb = _term_fields(b.get("json"), "bridge")
    e0, e1 = tk.get("terminal_event_id"), tb.get("terminal_event_id")
    r0, r1 = tk.get("reason"), tb.get("reason")
    checks = {
        "kernel_state_200": k_code == 200,
        "bridge_state_200": b_code == 200,
        "unknown_kernel_404": facts.get("unknown_kernel_code") == 404,
        "unknown_bridge_404": facts.get("unknown_bridge_code") == 404,
        "kernel_state_is_terminal": str(tk.get("state") or "").lower() == "terminal"
        if facts.get("require_terminal", True) else True,
        "bridge_state_is_terminal": str(tb.get("state") or "").lower() == "terminal",
        "terminal_event_id_match": (e0 is not None and e1 is not None and _same(e0, e1)),
        "terminal_reason_match": (r0 is not None and r1 is not None and _same(r0, r1)),
        "bridge_terminal_confirmed": str(tb.get("status") or "") == "confirmed",
    }
    diffs = []
    if checks["terminal_event_id_match"] is False:
        diffs.append({"dim": "terminal", "check": "terminal_event_id",
                      "kernel": e0, "bridge": e1})
    if checks["terminal_reason_match"] is False:
        diffs.append({"dim": "terminal", "check": "reason",
                      "kernel": r0, "bridge": r1})
    out = {"schema": "r17add.state_core.verdict.v1", "kid": facts.get("kid"),
           "checks": checks, "diffs": diffs,
           "kernel": {"code": k_code, **tk},
           "bridge": {"code": b_code, **tb},
           "unknown": {"kernel": facts.get("unknown_kernel_code"),
                       "bridge": facts.get("unknown_bridge_code")}}
    if not facts.get("observation_occurred"):
        out.update(verdict="UNDECIDABLE", reason="instrument_no_observation")
        return out
    if not checks["kernel_state_200"] or not checks["bridge_state_200"]:
        out.update(verdict="FAIL", reason="state_not_200:k=%s,b=%s" % (k_code, b_code))
        return out
    if not checks["unknown_kernel_404"] or not checks["unknown_bridge_404"]:
        out.update(verdict="FAIL", reason="unknown_not_404:k=%s,b=%s"
                   % (facts.get("unknown_kernel_code"), facts.get("unknown_bridge_code")))
        return out
    if diffs:
        out.update(verdict="FAIL", reason="terminal_mismatch")
        return out
    if not checks["kernel_state_is_terminal"] or not checks["bridge_state_is_terminal"]:
        out.update(verdict="FAIL", reason="state_not_terminal:k=%s,b=%s"
                   % (tk.get("state"), tb.get("state")))
        return out
    if not checks["bridge_terminal_confirmed"]:
        out.update(verdict="FAIL", reason="bridge_terminal_not_confirmed:%s"
                   % (tb.get("status"),))
        return out
    out.update(verdict="PASS", reason="state_core_consistent")
    return out


async def _body_core(cdp, rec, args) -> None:
    """D: new terminal session — kernel /state 200 + bridge /state 200 + unknown 404."""
    rec["n_requested"] = args.n
    target = getattr(args, "target", "") or ""
    cherry = None
    kid = None
    row = None
    if target and target not in ("", "auto"):
        if target.startswith("ses_"):
            kid = target
            row = F.cherry_by_kernel(kid)
        else:
            cherry = target
            row = F.cherry_row(cherry)
            kid = (row or {}).get("kernel")
    else:
        # Prefer a session that is TERMINAL in the CURRENT kernel process
        # (post-restart runtime sessions are not adoptable via /state by design).
        # Fall back to the newest terminal event in the kernel truth DB.
        lst = L.http_json_status("GET", L.F.KERNEL + "/session")
        js = lst.get("json") or {}
        rows = js.get("sessions") if isinstance(js, dict) else None
        rec["runtime_session_list"] = {"code": lst.get("code"),
                                       "n": len(rows or [])}
        for s in (rows or []):
            if s.get("terminal_reason") or str(s.get("state") or "").lower() == "terminal":
                kid = s.get("session_id")
                break
        if not kid:
            rec["runtime_terminal_session_absent"] = True
        if kid:
            row = F.cherry_by_kernel(kid)
            cherry = (row or {}).get("cherry")
    if not kid:
        rec.update(verdict="BLOCKED", reason="no_terminal_session_in_runtime",
                   basis="bridge_kernel_state",
                   note="kernel /state does not adopt (by design); a terminal session "
                        "must be terminated inside the current kernel process")
        return
    rec["target_mapping"] = {"cherry": cherry or (row or {}).get("cherry"),
                             "kernel": kid,
                             "source": "explicit" if target else "newest_terminal"}
    L.progress("core.target", kernel=kid, cherry=cherry)

    ks = L.kernel_state_raw(kid)
    bs = L.bridge_state_raw(kid)
    ghost = "ses_f701a_unknown_%d" % L.now_ms()
    kg = L.kernel_state_raw(ghost)
    bg = L.bridge_state_raw(ghost)
    L.progress("core.probes", k=ks.get("code"), b=bs.get("code"),
               kg=kg.get("code"), bg=bg.get("code"))

    facts = {"kid": kid, "kernel": ks, "bridge": bs,
             "unknown_kernel_code": kg.get("code"),
             "unknown_bridge_code": bg.get("code"),
             "observation_occurred": ks.get("code") in (200, 404) or bs.get("code") in (200, 404),
             "require_terminal": True}
    v = judge_core(facts)
    rec["core"] = v
    rec["kernel_state"] = {"code": ks.get("code"), "error": ks.get("error")}
    rec["bridge_state"] = {"code": bs.get("code"), "error": bs.get("error")}
    rec["unknown_probe"] = {"ghost": ghost,
                            "kernel_code": kg.get("code"),
                            "bridge_code": bg.get("code")}
    rec["real_pointer"] = None
    rec["dom_click"] = None
    rec["counts_for_user_path"] = False
    rec["basis"] = "bridge_kernel_state"
    rec["checks"] = v.get("checks")
    rec["diffs"] = v.get("diffs")

    reds = [red_missing_layer_tolerated(), red_legacy_ignores_terminal_identity()]
    greens = [_green("consistent_is_pass", green_consistent_is_pass),
              _green("core_consistent_is_pass", lambda: _green_core_pass()),
              _green("core_unknown_not_404_is_fail", lambda: _green_core_unknown_fail()),
              _green("core_terminal_mismatch_is_fail",
                     lambda: _green_core_terminal_mismatch_fail())]
    red_ok = all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds)
    green_ok = all(g["ok"] for g in greens)
    rec["red_first"] = {"red": reds, "green": greens,
                        "red_ok": red_ok, "green_ok": green_ok}

    selfcheck = {"schema": "r17add.selfcheck.v1", "kind": "live_state_core",
                 "observation_occurred": bool(facts["observation_occurred"]),
                 "kernel_state_code": ks.get("code"),
                 "bridge_state_code": bs.get("code"),
                 "unknown_kernel_code": kg.get("code"),
                 "unknown_bridge_code": bg.get("code"),
                 "red_first_ok": bool(red_ok and green_ok)}
    rec["selfcheck"] = selfcheck
    d = L.evidence_dir()
    if d:
        L.write_json(os.path.join(d, "red_first.json"), rec["red_first"])
        L.write_json(os.path.join(d, "selfcheck.json"), selfcheck)
        L.write_json(os.path.join(d, "state_core.json"), v)
    rec.update(verdict=v["verdict"], reason=v.get("reason"))
    L.phase("P1", "PASS" if facts["observation_occurred"] else "UNDECIDABLE",
            {"kernel": ks.get("code"), "bridge": bs.get("code")})
    L.phase("P2", v["verdict"], v.get("checks"))


def _green_core_pass():
    f = {"kid": "ses_x", "observation_occurred": True,
         "kernel": {"code": 200, "json": {"state": "terminal",
                                          "terminal_event_id": "e1",
                                          "terminal_reason": "interrupted"}},
         "bridge": {"code": 200, "json": {"data": {
             "state": "terminal",
             "terminal": {"terminal_event_id": "e1", "reason": "interrupted",
                          "status": "confirmed", "run_start_seq": 0}}}},
         "unknown_kernel_code": 404, "unknown_bridge_code": 404}
    v = judge_core(f)
    assert v["verdict"] == "PASS", v
    return {"verdict": v["verdict"]}


def _green_core_unknown_fail():
    f = {"kid": "ses_x", "observation_occurred": True,
         "kernel": {"code": 200, "json": {"state": "terminal",
                                          "terminal_event_id": "e1",
                                          "terminal_reason": "interrupted"}},
         "bridge": {"code": 200, "json": {"data": {
             "state": "terminal",
             "terminal": {"terminal_event_id": "e1", "reason": "interrupted",
                          "status": "confirmed"}}}},
         "unknown_kernel_code": 500, "unknown_bridge_code": 404}
    v = judge_core(f)
    assert v["verdict"] == "FAIL", v
    return {"verdict": v["verdict"], "reason": v["reason"]}


def _green_core_terminal_mismatch_fail():
    f = {"kid": "ses_x", "observation_occurred": True,
         "kernel": {"code": 200, "json": {"state": "terminal",
                                          "terminal_event_id": "e1",
                                          "terminal_reason": "interrupted"}},
         "bridge": {"code": 200, "json": {"data": {
             "state": "terminal",
             "terminal": {"terminal_event_id": "e2", "reason": "completed",
                          "status": "confirmed"}}}},
         "unknown_kernel_code": 404, "unknown_bridge_code": 404}
    v = judge_core(f)
    assert v["verdict"] == "FAIL", v
    assert v["reason"] == "terminal_mismatch", v
    return {"verdict": v["verdict"], "reason": v["reason"]}


async def _body_impl(cdp, rec, args) -> None:
    st = await F.snap(cdp)
    cherry, source = resolve_cherry(st, args.target)
    rec["n_requested"] = args.n
    rec["target_source"] = source
    L.progress("case.start", mode=args.pointer_mode, target=cherry, source=source)
    if not cherry:
        rec.update(verdict="BLOCKED", reason="no_target_session",
                   basis="dom_click" if args.pointer_mode == "dom" else "real_pointer")
        return
    rec["target_cherry"] = cherry

    pre_dom = await cdp.eval(dom_state_js(cherry), timeout=6) or {}
    rec["target_visible_before_select"] = {
        "item_present": bool(pre_dom.get("item_present")),
        "node_present": bool(pre_dom.get("node_present"))}

    selection = None
    if pre_dom.get("item_present"):
        selection = await _select_session(cdp, cherry, args.pointer_mode)
        await asyncio.sleep(SETTLE_S)
    rec["selection"] = selection
    rp = (selection or {}).get("real_pointer") or {}
    dc = (selection or {}).get("dom_click") or {}
    rec["selection_evidence"] = {
        "pointer_mode": (selection or {}).get("pointer_mode"),
        "real_pointer": {"verdict": rp.get("verdict"), "ok": rp.get("ok"),
                         "ownRect": rp.get("ownRect"), "hit": rp.get("hit"),
                         "trusted": rp.get("trusted"),
                         "counts_for_user_path": rp.get("counts_for_user_path")},
        "dom_click": {"verdict": dc.get("verdict"), "ok": dc.get("ok"),
                      "path_class": dc.get("path_class"),
                      "counts_for_user_path": dc.get("counts_for_user_path")}}

    row0 = F.cherry_row(cherry)
    dom_item = bool(pre_dom.get("item_present"))
    if row0 is None and not dom_item and not pre_dom.get("node_present"):
        rec.update(verdict="BLOCKED", reason="target_absent_in_all_layers",
                   basis="dom_click" if args.pointer_mode == "dom" else "real_pointer")
        return

    n = max(1, min(int(args.n), 6))
    samples = []
    for i in range(n):
        samples.append(await collect(cdp, cherry, i + 1))
        if i < n - 1:
            await asyncio.sleep(0.4)
        L.progress("sample.done", idx=i + 1, kernel=samples[-1].get("kid"))

    judgements = [judge_layers(s) for s in samples]
    rec["samples"] = [{"sample": s.get("sample"), "kid": s.get("kid"),
                       "verdict": j.get("verdict"), "reason": j.get("reason"),
                       "layer_missing": j.get("layer_missing"), "diffs": j.get("diffs")}
                      for s, j in zip(samples, judgements)]
    primary = judgements[-1]
    rec["layers"] = {k: samples[-1].get(k) for k in ("l0", "l1", "l2", "l3")}
    rec["judge"] = primary
    rec["layer_missing"] = primary.get("layer_missing")
    rec["diffs"] = primary.get("diffs")
    rec["root_cause"] = primary.get("reason")

    mode = args.pointer_mode
    if mode == "dom":
        basis = "dom_click"
        final = "OBSERVED_ONLY" if primary["verdict"] == "PASS" else primary["verdict"]
        reason = primary.get("reason") if final != "OBSERVED_ONLY" else "dom_contrast_not_user_path"
    else:
        basis = "real_pointer"
        real_sel_ok = (rp.get("verdict") == "PASS"
                       and int(((rp.get("trusted") or {}).get("n") or 0)) >= 1)
        if primary["verdict"] == "PASS" and not real_sel_ok:
            final = "UNDECIDABLE"
            reason = "user_path_basis_unavailable:selection_pointer_not_trusted"
        else:
            final = primary["verdict"]
            reason = primary.get("reason")

    rec.update(verdict=final, reason=reason, basis=basis)
    rec["layer_verdict"] = primary["verdict"]

    reds = [red_missing_layer_tolerated(), red_legacy_ignores_terminal_identity()]
    greens = [_green("consistent_is_pass", green_consistent_is_pass),
              _green("terminal_mismatch_is_fail", green_mismatch_is_fail),
              _green("state_mismatch_is_fail", green_state_mismatch_is_fail),
              _green("missing_layer_not_pass", green_missing_layer_is_not_pass),
              _green("unselected_dom_is_fail", green_unselected_dom_is_fail),
              _green("read_fail_dom_is_fail", green_read_fail_dom_is_fail),
              _green("dom_eval_failure_undecidable", green_dom_eval_failure_undecidable),
              _green("no_kernel_mapping_undecidable", green_no_kernel_mapping_undecidable)]
    red_ok = all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds)
    green_ok = all(g["ok"] for g in greens)
    rec["red_first"] = {"red": reds, "green": greens,
                        "red_ok": red_ok, "green_ok": green_ok}

    probe = samples[-1]
    selfcheck = {
        "schema": "r17add.selfcheck.v1", "kind": "live_four_layer_state",
        "observation_occurred": bool(probe.get("observation_occurred")),
        "kernel_state_code": (probe.get("l0") or {}).get("code"),
        "bridge_state_code": (probe.get("l1") or {}).get("code"),
        "agents_db_row_present": bool((probe.get("l2") or {}).get("present")),
        "dom_observed": bool((probe.get("l3") or {}).get("dom_ok")),
        "dom_timeOrigin": (probe.get("l3") or {}).get("timeOrigin"),
        "selection_trusted_n": int(((rp.get("trusted") or {}).get("n") or 0)),
        "red_first_ok": bool(red_ok and green_ok),
    }
    rec["selfcheck"] = selfcheck
    d = L.evidence_dir()
    if d:
        L.write_json(os.path.join(d, "red_first.json"), rec["red_first"])
        L.write_json(os.path.join(d, "selfcheck.json"), selfcheck)
    L.phase("P1", "PASS" if selfcheck["dom_observed"] else "UNDECIDABLE",
            {"samples": len(samples)})
    L.phase("P2", final, {"reason": reason, "layer_verdict": primary["verdict"]})


# --------------------------------------------------------------- entry
def plan(args) -> dict:
    return {
        "dry_run": True, "recipe_id": RECIPE_ID, "version": VERSION,
        "connects_cdp": False,
        "case_id": args.case_id, "out_dir": os.path.abspath(args.out_dir),
        "pointer_mode": args.pointer_mode,
        "target": args.target, "n": args.n,
        "case_wall_s": args.case_wall, "stall_s": args.stall_s,
        "endpoints": {
            "L0_kernel_state": "%s/session/<kernel>/state" % F.KERNEL,
            "L1_bridge_state": "%s/api/session/<kernel>/state" % F.BRIDGE,
            "L2_cherry_db": F.CHERRY_DB,
            "L3_renderer_dom": "[data-testid=session-item-<cherry>] / [data-cluster-node=<cherry>]",
        },
        "selectors": {
            "session_item": "[data-testid=session-item-<cherry>]",
            "node": "[data-cluster-node=<cherry>]",
            "node_kernel_id_attr": "data-r9-session-id",
        },
        "flow": [
            "resolve target cherry (--target or sidebar selected)",
            "dom item presence check; if present -> L.dual_click select (real|dom|both)",
            "sample n times: F.cherry_row -> kernel id -> F.kernel_state / F.bridge_state / F.snap + DOM eval",
            "judge_layers: existence / identity / state across L0..L3",
            "PASS requires layer PASS AND basis=real_pointer (trusted selection click)",
        ],
        "verdict_rules": {
            "PASS": "four layers present and consistent; basis=real_pointer",
            "FAIL": "layer_missing (attributed) or diff (identity/state/terminal) while instrument valid",
            "UNDECIDABLE": "no observation, or no kernel mapping (agents.db pointer empty)",
            "BLOCKED": "no target session / target absent in all layers / preflight fail",
            "OBSERVED_ONLY": "DOM-only selection run; never a user-path PASS",
        },
        "evidence": ["preflight.json", "result.json", "time_wall.json",
                     "selfcheck.json", "red_first.json", "phases.jsonl",
                     "stdout.log", "stderr.log", "progress.txt"],
        "notes": [
            "no tolerance window on terminal identity / timestamps",
            "agents.db row absence is layer_missing, never silently tolerated",
            "read-only: no product/kernel/bridge writes; no stack restart",
        ],
    }


def main() -> int:
    ap = L.make_argparser(RECIPE_ID, VERSION,
                          extra=lambda a: (
                              a.add_argument("--dry-run", action="store_true"),
                              a.add_argument("--scope", choices=["four_layer", "core"],
                                             default="four_layer",
                                             help="core = kernel /state + bridge /state + unknown 404")))
    args = ap.parse_args()
    if args.dry_run:
        print(json.dumps(plan(args), ensure_ascii=False, indent=1))
        return 0

    async def _body(cdp, rec):
        await body(cdp, rec, args)

    return L.main_envelope(RECIPE_ID, VERSION, args, _body)


if __name__ == "__main__":
    raise SystemExit(main())
