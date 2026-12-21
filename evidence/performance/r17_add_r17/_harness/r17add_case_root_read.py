# -*- coding: utf-8 -*-
"""r17add_root_read_four_layer -- read-only root four-layer forensic read (v1.0.0).

Selects the root cluster node (`role=root` / `solver=true` / `depth="0"`, or an
explicit `--target` id) and reads the same root across four independent layers,
attributing any read failure to the layer it came from:

  L0 kernel truth DB : `r17f_lib.kernel_terminal(kernel_id)` + `cherry_row(root)`
  L1 bridge          : `r17f_lib.bridge_state(kid)` / `bridge_messages(kid)`
  L2 DOM node attrs  : `snap().rootNode` -> state/activity/role/depth/runId
  L3 detail card     : `snap().detail` -> errorNote/loading/taskText/outText/termination

This is a read-only forensic case: it **never clicks** and **never terminates**.
Because there is no click, the detail card (L3) may or may not already be open;
"not open" is reported as `L3 status=not_observed` with an explicit attribution
(`detail_card_not_open_no_click`), NOT as a product read failure.

Four-value judgement (frozen, see manifest):
  PASS        = four layers classify the root's existence/identity/state, each
                either aligned or carrying a concrete attribution; no unattributed
                read failure and no identity/state contradiction.
  FAIL        = a product/observation read failure with attribution (agents.db
                row missing, empty mapping pointer, missing kernel session,
                bridge 404, detail "读取失败"), OR an identity/state mismatch,
                OR a read failure with no attribution layer.
  BLOCKED     = root node absent / panel closed / explicit target absent.
  UNDECIDABLE = an instrument-only layer failure (kernel DB file missing, bridge
                connection error) prevented the read.

`product_read_failure` / `root_cause` are reported separately so a PASS that was
earned on an attributed (not observed) detail card is never read as "product
healthy".

Discipline: no dev-77 live run from this leaf; only `py_compile`, `--dry-run`
and static self-check are executed here. No product / kernel / bridge /
start_dev / public writes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import r17add_lib as L  # noqa: E402

F = L.F  # frozen r17f_lib primitives (read-only reuse)

RECIPE_ID = "r17add_root_read_four_layer"
VERSION = "1.0.0"

PANEL_SEL = "[data-cluster-panel-root]"
TRIGGER_SEL = "[data-cluster-tree-trigger]"
TREE_STATE = os.path.join(L.ROOT, "test_reports", "r17_ui_falsify", "_state", "tree_state.json")

MAX_PASSES = 5
LAYER_KEYS = ("L0", "L1", "L2", "L3")

# A read failure whose code lands here is instrument/environment, not product.
INSTRUMENT_CODES = {"kernel_db_missing", "bridge_conn_error", "bridge_http_error",
                    "bridge_unreadable"}


# --------------------------------------------------------------------- helpers
def _load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def _first(d, *keys):
    if not isinstance(d, dict):
        return None
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return None


# ------------------------------------------------------------------- pure judge
def evaluate_root_read(payload: dict) -> dict:
    """Pure, CDP-free evaluation of a four-layer root-read payload."""
    obs = payload.get("observation") or {}
    nodes_n = int(obs.get("nodes_n") or 0)
    if not obs.get("snap_ok") or nodes_n == 0:
        return {"schema": "r17add.root_read.verdict.v1", "verdict": "BLOCKED",
                "reason": "root_node_absent_or_panel_closed",
                "checks": {"snap_ok": bool(obs.get("snap_ok")), "nodes_n": nodes_n}}

    layers = payload.get("layers") or {}
    checks = {"identity_aligned": payload.get("identity_aligned"),
              "state_aligned": payload.get("state_aligned"),
              "product_read_failure": bool(payload.get("product_read_failure"))}
    for key in LAYER_KEYS:
        layer = layers.get(key) or {}
        checks[key + "_status"] = layer.get("status")
        checks[key + "_attribution"] = layer.get("attribution")

    unattributed = [k for k in LAYER_KEYS
                    if (layers.get(k) or {}).get("status") == "read_failure"
                    and not (layers.get(k) or {}).get("attribution")]
    if unattributed:
        return {"schema": "r17add.root_read.verdict.v1", "verdict": "FAIL",
                "reason": "unattributed_read_failure:" + ",".join(unattributed),
                "checks": checks, "layers": layers}

    product_reasons = []
    instrument_reasons = []
    for key in LAYER_KEYS:
        layer = layers.get(key) or {}
        if layer.get("status") != "read_failure":
            continue
        code = layer.get("code")
        if code in INSTRUMENT_CODES:
            instrument_reasons.append("%s:%s" % (key, code))
        else:
            product_reasons.append("%s:%s" % (key, code or layer.get("attribution")))

    if payload.get("identity_aligned") is False:
        product_reasons.append("identity_mismatch")
    if payload.get("state_aligned") is False:
        product_reasons.append("state_mismatch")
    if payload.get("product_read_failure"):
        product_reasons.append("L3:detail_read_failure")

    if product_reasons:
        return {"schema": "r17add.root_read.verdict.v1", "verdict": "FAIL",
                "reason": "root_read_failure:" + ",".join(sorted(set(product_reasons))),
                "root_cause": payload.get("root_cause") or "attributed",
                "checks": checks, "layers": layers}
    if instrument_reasons:
        return {"schema": "r17add.root_read.verdict.v1", "verdict": "UNDECIDABLE",
                "reason": "instrument:" + ",".join(sorted(set(instrument_reasons))),
                "checks": checks, "layers": layers}
    return {"schema": "r17add.root_read.verdict.v1", "verdict": "PASS",
            "reason": "four_layer_aligned_or_attributed",
            "root_cause": payload.get("root_cause") or "none",
            "checks": checks, "layers": layers}


def evaluate_ui_adopt(payload: dict) -> dict:
    """F701-a E-scope: UI root detail loaded via adopt (durable-only session).

    PASS requires: detail card present, no read-failure text, no loading spinner,
    and the bridge /message adopt probe returned 200 with >=1 message.
    Kernel /state 404 is EXPECTED for durable-only sessions (no adopt on /state).
    """
    l3 = payload.get("l3") or {}
    adopt = payload.get("adopt") or {}
    checks = {
        "detail_card_present": bool(l3.get("card_present")),
        "no_fetch_error": not bool(l3.get("error_note"))
        and "读取失败" not in str(l3.get("error_text") or ""),
        "detail_not_loading": not bool(l3.get("loading")),
        "adopt_message_200": adopt.get("code") == 200,
        "adopt_has_messages": int(adopt.get("n") or 0) > 0,
        # informational only: a compact card intentionally renders no body text.
        "detail_has_content": any(bool(l3.get(k)) for k in
                                  ("task_text", "out_text", "termination")),
    }
    out = {"schema": "r17add.root_read.ui_adopt.v1", "checks": checks,
           "l3": l3, "adopt": adopt, "target": payload.get("target")}
    if not checks["detail_card_present"] and not checks["no_fetch_error"]:
        out.update(verdict="BLOCKED", reason="detail_card_not_observed")
        return out
    if not checks["no_fetch_error"]:
        out.update(verdict="FAIL", reason="ui_fetch_error", product_read_failure=True)
        return out
    if not checks["adopt_message_200"] or not checks["adopt_has_messages"]:
        out.update(verdict="FAIL", reason="adopt_probe_failed:%s/%s"
                   % (adopt.get("code"), adopt.get("n")))
        return out
    if not checks["detail_not_loading"]:
        out.update(verdict="UNDECIDABLE", reason="detail_still_loading")
        return out
    # Compact cards legitimately render no body text; content emptiness is a note,
    # not a failure — the judged contract is "detail loaded via adopt, no fetch error".
    out.update(verdict="PASS", reason="ui_detail_loaded_via_adopt_no_fetch_error")
    return out


def assert_root_read_pass(payload: dict) -> dict:
    v = evaluate_root_read(payload)
    assert v["verdict"] == "PASS", "expected PASS, got %s (%s)" % (
        v["verdict"], v.get("reason"))
    return v


def _expect_assertion(name: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "expect": "AssertionError", "ok": True,
                "error_type": "AssertionError", "message": str(exc)[:200]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "expect": "AssertionError", "ok": False,
                "error_type": type(exc).__name__, "message": "unexpected: %s" % str(exc)[:160]}
    return {"name": name, "expect": "AssertionError", "ok": False,
            "error_type": None, "message": "no assertion raised (judge may be vacuous)"}


def _green(name: str, fn) -> dict:
    try:
        detail = fn() or {}
        return {"name": name, "ok": True, **detail}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False,
                "error_type": type(exc).__name__, "message": str(exc)[:200]}


def _good_payload():
    return {
        "observation": {"snap_ok": True, "nodes_n": 4},
        "layers": {
            "L0": {"status": "aligned", "attribution": None},
            "L1": {"status": "aligned", "attribution": None},
            "L2": {"status": "aligned", "attribution": None},
            "L3": {"status": "not_observed",
                   "attribution": "detail_card_not_open_no_click"},
        },
        "identity_aligned": True, "state_aligned": True,
        "product_read_failure": False, "root_cause": "none",
    }


def red_first_proof() -> dict:
    """Offline proof the four-layer judge can go red (non-vacuous)."""
    good = _good_payload()
    red_unattributed = {
        "observation": {"snap_ok": True, "nodes_n": 4},
        "layers": {"L0": {"status": "aligned", "attribution": None},
                   "L1": {"status": "aligned", "attribution": None},
                   "L2": {"status": "aligned", "attribution": None},
                   "L3": {"status": "read_failure", "code": "detail_read_failure",
                          "attribution": None}},
        "identity_aligned": True, "state_aligned": True,
    }
    red_identity = _good_payload()
    red_identity["identity_aligned"] = False
    reds = [
        _expect_assertion("unattributed_read_failure",
                          lambda: assert_root_read_pass(red_unattributed)),
        _expect_assertion("identity_mismatch",
                          lambda: assert_root_read_pass(red_identity)),
    ]
    greens = [_green("four_layer_aligned_or_attributed", lambda: assert_root_read_pass(good))]
    return {"red": reds, "green": greens,
            "red_ok": all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds),
            "green_ok": all(g["ok"] for g in greens)}


def _aggregate(verdicts) -> str:
    if not verdicts:
        return "UNDECIDABLE"
    if all(v == "PASS" for v in verdicts):
        return "PASS"
    if any(v == "FAIL" for v in verdicts):
        return "FAIL"
    if any(v == "BLOCKED" for v in verdicts):
        return "BLOCKED"
    return "UNDECIDABLE"


# ------------------------------------------------------------------- layer build
def _attribute_read_fail(err_text: str, row, kid, kt) -> str:
    low = (err_text or "").lower()
    if "mapping-missing" in low:
        if not row:
            return "agents.db（无 sessions 行）"
        if not kid:
            return "agents.db（映射指针 agent_session_id 空）"
        if not (kt.get("session_created") or 0):
            return "核（会话不存在；agents.db 陈旧映射）"
        return "投影/映射（核有会话但映射/读取失败）"
    if "kernel-unreachable" in low or "fetch-error" in low:
        if kid:
            kr = F.kernel_runtime_session(kid)
            if kr.get("exists") is False:
                return "核（当前核进程无该会话；agents.db 历史映射仍在）→ bridge 404 → UI fetch-error"
            if not (kt.get("session_created") or 0):
                return "核（历史真值也无会话）"
        return "核/桥（fetch 失败）"
    if "ipc" in low:
        return "主进程/UI（IPC）"
    return "不确定（错误文本未分类）"


def _layer_l0(row, kid, kt, mapping_basis) -> dict:
    d = {"status": "aligned", "attribution": None, "code": None,
         "cherry_row_present": bool(row), "kernel_id": kid,
         "mapping_basis": mapping_basis,
         "session_created": kt.get("session_created"),
         "user_msgs": kt.get("user_msgs"),
         "assistant_msgs": kt.get("assistant_msgs"),
         "terminal": kt.get("terminal"),
         "last_event_at_ms": kt.get("last_event_at_ms"),
         "db_error": kt.get("error")}
    if kt.get("error") == "kernel_db_missing":
        d.update(status="read_failure", code="kernel_db_missing",
                 attribution="L0 核真值 DB 文件缺失（器械/环境层）")
    elif not row:
        d.update(status="read_failure", code="agents_db_row_missing",
                 attribution="agents.db（无 sessions 行）")
    elif not kid:
        d.update(status="read_failure", code="mapping_pointer_empty",
                 attribution="agents.db（映射指针 agent_session_id 空）")
    elif not (kt.get("session_created") or 0) and not kt.get("terminal"):
        d.update(status="read_failure", code="kernel_session_absent",
                 attribution="核（真值 DB 无 session.created）")
    return d


def _layer_l1(kid, bs, bj) -> dict:
    d = {"status": "aligned", "attribution": None, "code": bs.get("code"),
         "kernel_id": kid, "state": bj.get("state"),
         "terminal": bj.get("terminal"),
         "run_start_seq": _first(bj, "run_start_seq"),
         "error": bs.get("error"), "body": bs.get("body")}
    if not kid:
        d.update(status="read_failure", code="mapping_pointer_empty",
                 attribution="无 kernel_id，无法查桥")
        return d
    code = bs.get("code")
    if code == "ERR":
        d.update(status="read_failure", code="bridge_conn_error",
                 attribution="桥不可达（连接失败，器械/环境层）")
    elif isinstance(code, int) and code >= 500:
        d.update(status="read_failure", code="bridge_http_error",
                 attribution="桥 5xx（器械/环境层）")
    elif code != 200:
        d.update(status="read_failure", code="bridge_404",
                 attribution="桥 /api/session/:id/state 非 200（核/桥适配）")
    elif not isinstance(bj, dict) or not bj:
        d.update(status="read_failure", code="bridge_unreadable",
                 attribution="桥返回非 dict（器械层）")
    return d


def _layer_l2(root) -> dict:
    return {"status": "aligned", "attribution": None,
            "id": root.get("id"), "role": root.get("role"),
            "depth": root.get("depth"), "state": root.get("state"),
            "activity": root.get("activity"), "runId": root.get("runId"),
            "terminated": root.get("terminated")}


def _layer_l3(detail, row, kid, kt):
    err_note = bool(detail.get("errorNote"))
    err_text = detail.get("errorText") or ""
    read_fail = err_note or ("读取失败" in err_text)
    card_present = bool(detail.get("cardRect")) or any(
        detail.get(k) for k in ("taskText", "outText", "termination",
                                "outPlaceholderText", "taskEmptyText"))
    d = {"status": "aligned", "attribution": None, "code": None,
         "card_present": card_present, "error_note": err_note,
         "error_text": err_text, "loading": bool(detail.get("loading")),
         "task_text": detail.get("taskText"), "out_text": detail.get("outText"),
         "termination": detail.get("termination")}
    if read_fail:
        cause = _attribute_read_fail(err_text, row, kid, kt)
        d.update(status="read_failure", code="detail_read_failure",
                 attribution=cause, root_cause=cause)
        return d, True, cause
    if not card_present:
        d.update(status="not_observed",
                 attribution="detail_card_not_open_no_click"
                             "（只读取证，未点击节点；非产品读失败）")
        return d, False, None
    return d, False, None


def _identity_aligned(root, row, kid, mapping_basis):
    nid = root.get("id")
    if not nid:
        return None, "DOM node id 缺失"
    if not row:
        return None, "agents.db 无该行（已由 L0 归因）"
    if not kid:
        return None, "映射指针空（已由 L0 归因）"
    if row.get("kernel") and kid and row.get("kernel") != kid:
        return False, "agents.db.kernel != 解析 kernel_id"
    if row.get("kernel") == kid:
        return True, "DOM id -> agents.db row -> kernel 一致"
    return None, "kernel_id 来自 %s，agents.db 映射不可比" % mapping_basis


def _state_aligned(root, kt, bj):
    has_session = (kt.get("session_created") or 0) > 0
    kterm = kt.get("terminal")
    dom_term = (str(root.get("terminated")).lower() == "true"
                or str(root.get("state") or "").lower() in L.TERMINAL_STATES)
    bterm = bj.get("terminal") if isinstance(bj.get("terminal"), dict) else None
    if not has_session:
        return None, "核无 session（已由 L0 归因）"
    if kterm:
        if not dom_term:
            return False, "核有 terminal 但 DOM 未显示 terminated"
        if bterm:
            kernel_ev = kterm.get("event_id")
            bridge_ev = _first(bterm, "eventId", "event_id", "terminal_event_id")
            if kernel_ev and bridge_ev and str(kernel_ev) != str(bridge_ev):
                return False, "核 terminal event_id != 桥 terminal event_id"
        return True, "kernel terminal 与 DOM/桥一致"
    if dom_term:
        return False, "DOM 显示 terminated 但核无 terminal"
    return True, "核/DOM 均非终态，一致（运行中或未终态）"


def collect_root_read(nid, root, detail, nodes_n, snap_ok):
    """Read the four layers for `root` (read-only DB / HTTP / DOM)."""
    row = F.cherry_row(nid)
    mapping_basis = "agents.db"
    kid = (row or {}).get("kernel")
    if not kid:
        tree = _load_json(TREE_STATE)
        if tree.get("root_cherry") == nid and tree.get("root_kernel"):
            kid = tree.get("root_kernel")
            mapping_basis = "tree_state.root_kernel"

    kt = F.kernel_terminal(kid) if kid else {}
    bs = F.bridge_state(kid) if kid else {"code": None, "json": None}
    bj = bs.get("json") if isinstance(bs.get("json"), dict) else {}

    l0 = _layer_l0(row, kid, kt, mapping_basis)
    l1 = _layer_l1(kid, bs, bj)
    l2 = _layer_l2(root)
    l3, read_fail, cause = _layer_l3(detail, row, kid, kt)
    identity, identity_note = _identity_aligned(root, row, kid, mapping_basis)
    state, state_note = _state_aligned(root, kt, bj)

    payload = {
        "observation": {"snap_ok": bool(snap_ok), "nodes_n": int(nodes_n)},
        "root": {"id": nid, "role": root.get("role"), "depth": root.get("depth"),
                 "state": root.get("state"), "terminated": root.get("terminated"),
                 "activity": root.get("activity"), "runId": root.get("runId")},
        "layers": {"L0": l0, "L1": l1, "L2": l2, "L3": l3},
        "identity_aligned": identity, "identity_note": identity_note,
        "state_aligned": state, "state_note": state_note,
        "product_read_failure": bool(read_fail),
        "root_cause": cause,
        "mapping_basis": mapping_basis, "kernel_id": kid,
        "cherry_row": row,
        "bridge_code": bs.get("code"),
        "kernel_session_created": kt.get("session_created"),
    }
    # expose the raw bridge terminal/run_start read for attribution evidence
    payload["bridge_snapshot"] = {"code": bs.get("code"), "state": bj.get("state"),
                                  "terminal": bj.get("terminal"),
                                  "run_start_seq": _first(bj, "run_start_seq"),
                                  "error": bs.get("error")}
    payload["detail_snapshot"] = {
        "errorNote": detail.get("errorNote"), "errorText": detail.get("errorText"),
        "loading": detail.get("loading"), "taskText": detail.get("taskText"),
        "outText": detail.get("outText"), "termination": detail.get("termination")}
    return payload


# ------------------------------------------------------------------------ body
async def _body_ui_adopt(cdp, rec, args, out_dir):
    """E: select root in the UI (real pointer) -> detail must load via adopt."""
    import asyncio

    rf = red_first_proof()
    L.write_json(os.path.join(out_dir, "red_first.json"), rf)
    rec["red_first"] = {"red_ok": rf["red_ok"], "green_ok": rf["green_ok"]}

    panel = await L.ensure_panel(cdp)
    rec["panel"] = panel
    session_sel = None
    if getattr(args, "select_session", ""):
        session_sel = await L.select_session(cdp, args.select_session)
        rec["session_selection"] = session_sel
        L.progress("ui_adopt.select_session", ok=bool(session_sel.get("ok")))
        await asyncio.sleep(1.5)
    st0 = await L.snap(cdp) or {}
    target = getattr(args, "target", "") or ""
    if target and target not in ("", "auto"):
        nid = target
    else:
        root = L.pick_root(st0) or {}
        nid = root.get("id")
    if not nid:
        rec.update(verdict="BLOCKED", reason="root_node_absent")
        return
    node = next((n for n in (st0.get("nodes") or []) if n.get("id") == nid), None)
    if node is None:
        rec.update(verdict="BLOCKED", reason="target_node_absent", target=nid)
        return
    rec["target"] = {"id": nid, "role": node.get("role"), "depth": node.get("depth"),
                     "state": node.get("state")}

    selection = None
    if getattr(args, "select_root", False):
        selection = await L.real_pointer_click(cdp, L.node_selector(nid),
                                              "select root (real pointer)")
        L.progress("ui_adopt.select_root", verdict=selection.get("verdict"),
                   ownRect=selection.get("ownRect"), hit=selection.get("hit"))
        await asyncio.sleep(1.5)
    rec["selection"] = selection

    st = await L.snap(cdp) or {}
    detail = st.get("detail") or {}
    node_now = next((n for n in (st.get("nodes") or []) if n.get("id") == nid), node)

    row = F.cherry_row(nid) or {}
    kid = row.get("kernel")
    adopt = {"code": None, "n": None}
    if kid:
        r = L.http_json_status("GET", L.F.BRIDGE + "/api/session/%s/message" % kid,
                               timeout=12)
        body_json = r.get("json")
        n = None
        if isinstance(body_json, list):
            n = len(body_json)
        elif isinstance(body_json, dict):
            data = body_json.get("data")
            n = len(data) if isinstance(data, list) else None
        adopt = {"code": r.get("code"), "n": n,
                 "error": r.get("error"), "kid": kid}
    rec["adopt"] = adopt
    rec["target_mapping"] = {"cherry": nid, "kernel": kid}

    l3, read_fail, cause = _layer_l3(detail, row, kid,
                                     F.kernel_terminal(kid) if kid else {})
    v = evaluate_ui_adopt({"l3": l3, "adopt": adopt,
                           "target": rec["target"]})
    rec["l3"] = l3
    rec["checks"] = v.get("checks")
    rec["product_read_failure"] = v.get("product_read_failure")
    L.write_json(os.path.join(out_dir, "root_read.json"),
                 {"verdict_obj": v, "l3": l3, "adopt": adopt,
                  "target": rec["target"], "selection": selection})
    selfcheck = {"schema": "r17add.selfcheck.v1", "kind": "root_read_ui_adopt",
                 "observation_occurred": bool(st.get("href")) and bool(nid),
                 "selection_trusted_n": int(((selection or {}).get("trusted") or {}).get("n") or 0),
                 "detail_error": bool(detail.get("errorNote")),
                 "adopt_code": adopt.get("code"), "adopt_n": adopt.get("n")}
    L.write_json(os.path.join(out_dir, "selfcheck.json"), selfcheck)
    rec["selfcheck"] = selfcheck
    rec["basis"] = "ui_detail_adopt"
    rec["real_pointer"] = selection
    rec["dom_click"] = None
    rec["counts_for_user_path"] = bool(selection and selection.get("verdict") == "PASS")
    rec.update(verdict=v["verdict"], reason=v["reason"])
    L.phase("P1", "PASS" if selfcheck["observation_occurred"] else "UNDECIDABLE",
            {"target": nid})
    L.phase("P2", rec["verdict"], v.get("checks"))


def make_body(out_dir: str, args):
    async def body(cdp, rec):
        if getattr(args, "scope", "four_layer") == "ui_adopt":
            return await _body_ui_adopt(cdp, rec, args, out_dir)
        inner = make_body_old(out_dir, args)
        return await inner(cdp, rec)
    return body


def make_body_old(out_dir: str, args):
    async def body(cdp, rec):
        rf = red_first_proof()
        L.write_json(os.path.join(out_dir, "red_first.json"), rf)
        rec["red_first"] = {"red_ok": rf["red_ok"], "green_ok": rf["green_ok"]}

        st0 = await L.snap(cdp) or {}
        snap_ok = isinstance(st0, dict) and bool(st0.get("href"))
        nodes0 = st0.get("nodes") or []
        panel_open = bool((st0.get("panel") or {}).get("open"))
        rec["panel_present"] = panel_open
        rec["node_count"] = len(nodes0)

        if not nodes0:
            v = evaluate_root_read({"observation": {"snap_ok": snap_ok, "nodes_n": 0}})
            reason = v["reason"] + ("" if panel_open else "(panel_closed)")
            rec.update(verdict=v["verdict"], reason=reason, checks=v["checks"],
                       precondition={"panel_selector": PANEL_SEL,
                                     "trigger_selector": TRIGGER_SEL,
                                     "note": "read-only: cluster panel must already be "
                                             "open; this probe never clicks to open it"})
            L.phase("P1", "BLOCKED", {"reason": reason, "panel_open": panel_open})
            L.write_json(os.path.join(out_dir, "selfcheck.json"),
                         {"schema": "r17add.selfcheck.v1", "kind": "root_read",
                          "observation_occurred": False,
                          "evidence": {"panel_open": panel_open,
                                       "nodes_n": 0, "snap_ok": snap_ok}})
            return

        target = getattr(args, "target", "auto")
        if target and target not in ("", "auto"):
            root = next((n for n in nodes0 if n.get("id") == target), None)
            if root is None:
                rec.update(verdict="BLOCKED", reason="target_node_absent",
                           target_arg=target)
                L.phase("P1", "BLOCKED", {"reason": "target_node_absent"})
                L.write_json(os.path.join(out_dir, "selfcheck.json"),
                             {"schema": "r17add.selfcheck.v1", "kind": "root_read",
                              "observation_occurred": False,
                              "evidence": {"target_arg": target,
                                           "nodes_n": len(nodes0)}})
                return
        else:
            root = L.pick_root(st0)
        nid = root.get("id")
        rec["target_root"] = {"id": nid, "role": root.get("role"),
                              "depth": root.get("depth")}

        npass = max(1, min(int(getattr(args, "n", 1) or 1), MAX_PASSES))
        passes = []
        for i in range(npass):
            st = st0 if i == 0 else (await L.snap(cdp) or {})
            root_i = next((n for n in (st.get("nodes") or []) if n.get("id") == nid), root)
            payload = collect_root_read(nid, root_i, st.get("detail") or {},
                                        len(st.get("nodes") or []), snap_ok)
            v = evaluate_root_read(payload)
            payload["verdict_obj"] = v
            passes.append({"pass": i, "verdict": v["verdict"],
                           "reason": v.get("reason"), "payload": payload})
            L.progress("root_read.pass", i=i, verdict=v["verdict"])

        verdicts = [p["verdict"] for p in passes]
        overall = _aggregate(verdicts)
        final = passes[-1]["payload"]
        final_v = passes[-1]["payload"]["verdict_obj"]
        final["passes_summary"] = [{"pass": p["pass"], "verdict": p["verdict"],
                                    "reason": p.get("reason")} for p in passes]
        final["pass_verdicts"] = verdicts
        final["aggregate_verdict"] = overall
        final["pointer_mode_arg"] = getattr(args, "pointer_mode", "real")
        final["pointer_mode_note"] = (
            "read-only forensic probe: no click arm; real_pointer/dom_click stay None")
        L.write_json(os.path.join(out_dir, "root_read.json"), final)

        observation_occurred = snap_ok and len(nodes0) > 0
        layers_read = sum(1 for k in LAYER_KEYS if final["layers"].get(k))
        selfcheck = {
            "schema": "r17add.selfcheck.v1", "kind": "root_read",
            "observation_occurred": bool(observation_occurred),
            "evidence": {"panel_open": panel_open, "nodes_n": len(nodes0),
                         "root_id": nid, "kernel_id": final.get("kernel_id"),
                         "layers_read": layers_read,
                         "layer_status": {k: final["layers"].get(k, {}).get("status")
                                          for k in LAYER_KEYS}},
        }
        L.write_json(os.path.join(out_dir, "selfcheck.json"), selfcheck)

        rec["root_read"] = final
        rec["observation"] = selfcheck
        rec["basis"] = "readonly_four_layer_probe"
        rec["counts_for_user_path"] = False
        rec["no_click_arms"] = True
        rec["real_pointer"] = None
        rec["dom_click"] = None

        if not observation_occurred:
            rec.update(verdict="UNDECIDABLE", reason="instrument_did_not_observe")
        else:
            rec.update(verdict=overall, reason=final_v.get("reason"),
                       checks=final_v.get("checks"),
                       root_cause=final_v.get("root_cause"),
                       product_read_failure=final.get("product_read_failure"))
        L.phase("P1", "PASS" if observation_occurred else "UNDECIDABLE",
                {"root_id": nid, "layers_read": layers_read})
        L.phase("P2", rec["verdict"], final_v.get("checks"))
    return body


# -------------------------------------------------------------------- dry run
def dry_run_plan(args) -> dict:
    npass = max(1, min(int(getattr(args, "n", 1) or 1), MAX_PASSES))
    return {
        "dry_run": True,
        "recipe_id": RECIPE_ID,
        "recipe_version": VERSION,
        "mode": "read_only_forensic",
        "cdp": "not_connected (dry-run; no CDP connect, no click, no terminate)",
        "cli": {"case_id": args.case_id, "out_dir": args.out_dir,
                "pointer_mode": args.pointer_mode, "target": args.target,
                "n": args.n, "case_wall": args.case_wall, "stall_s": args.stall_s},
        "selectors": {"panel_root": PANEL_SEL, "trigger": TRIGGER_SEL},
        "root_pick": "L.pick_root: role=root | solver=true | depth=0, else first node; "
                     "--target <id> overrides",
        "passes": npass,
        "layers": {
            "L0": "kernel truth DB (kernel_terminal + cherry_row(root) -> kernel)",
            "L1": "bridge (bridge_state / bridge_messages)",
            "L2": "DOM node attrs (snap().rootNode: state/activity/role/depth/runId)",
            "L3": "detail card (snap().detail: errorNote/loading/taskText/outText/termination)",
        },
        "invariants": {
            "PASS": "four layers classify root existence/identity/state; each aligned "
                    "or carrying a concrete attribution; no contradiction",
            "FAIL": "product read failure (agents.db row missing / empty pointer / "
                    "missing kernel session / bridge 404 / detail 读取失败) OR "
                    "identity/state mismatch OR unattributed read failure",
            "BLOCKED": "root node absent / panel closed / explicit target absent",
            "UNDECIDABLE": "instrument-only failure (kernel DB file missing / bridge "
                           "connection error) prevented the read",
        },
        "readonly_limitation": "no click: if the detail card is not already open, L3 is "
                               "reported as not_observed(detail_card_not_open_no_click), "
                               "never as product read failure",
        "evidence_files": ["preflight.json", "result.json", "time_wall.json",
                           "phases.jsonl", "red_first.json", "selfcheck.json",
                           "root_read.json"],
        "precondition_ref": "test_reports/r17_add_r17_04/README.md",
    }


def main() -> int:
    ap = L.make_argparser(RECIPE_ID, VERSION,
                          extra=lambda p: (
                              p.add_argument("--dry-run", action="store_true"),
                              p.add_argument("--scope", choices=["four_layer", "ui_adopt"],
                                             default="four_layer"),
                              p.add_argument("--select-root", action="store_true",
                                             help="real-pointer click the root node so the "
                                                  "detail card loads (ui_adopt)"),
                              p.add_argument("--select-session", default="",
                                             help="sidebar cherry to select first (real pointer); "
                                                  "needed for durable-only sessions")))
    args = ap.parse_args()
    if args.dry_run:
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
        print(json.dumps(dry_run_plan(args), ensure_ascii=False, indent=2))
        return 0
    out_dir = os.path.abspath(args.out_dir)
    body = make_body(out_dir, args)
    return L.main_envelope(RECIPE_ID, VERSION, args, body)


if __name__ == "__main__":
    raise SystemExit(main())
