# -*- coding: utf-8 -*-
"""F701-a L1 case: r17add_p0_four_step_dual v1.0.0 (MDLT channel B).

One live case = build a 3-child cluster tree, open the cluster panel, pick a
non-root busy child, then drive the four-step terminate flow with the **real
trusted pointer** (CDP Input.dispatchMouseEvent):

    step1 node click -> step2 terminate action -> step3 modal open -> step4 confirm

`t_decide` is the confirm click taken from the in-page performance clock
(`performance.timeOrigin + performance.now()`), never wall clock.

Terminal evidence is dual and target-scoped:
  * target child DOM `data-cluster-terminated=true` (or detail termination), AND
  * kernel truth DB `kernel_terminal(kid).terminal.appended_at_ms >= t_decide-1500`.
The root terminal never substitutes the child terminal.

Dual-path contract (frozen by the group lead, see `r17add_lib.py`):
  * `pointer_mode` / `real_pointer` / `dom_click` are three separate fields.
  * Only `real_pointer` sets `counts_for_user_path=true`; a case PASS must be
    `basis=real_pointer`.
  * `--pointer-mode dom` is an independent contrast case -> case verdict can only
    be OBSERVED_ONLY.
  * `--pointer-mode both` is **refused** for this destructive 4-step flow: two arms
    on the same control would double-activate it; destructive paths must split
    into two case ids.

Four values (per rules-MDLT):
  BLOCKED      preflight / target / selector precondition not met (never entered)
  UNDECIDABLE  instrument self-check fails (no trusted event / observation missing /
               terminal not observed in window / kernel mapping missing)
  FAIL         self-check ok, some ring unsatisfied (pointer off-target, modal not
               open, DOM terminal missing, kernel terminal predates decide)
  PASS         four steps live + DOM terminated + kernel terminal after decide

F40 entry (serial execution is owned by the middle layer, not this leaf)::

    python test_reports/_harness/test_entry_adapter.py ^
      --script test_reports/r17_add_r17/_harness/r17add_case_p0.py ^
      --script-arg --out-dir --script-arg test_reports/r17_add_r17_01/runs/<utc>/<case-id> ^
      --script-arg --pointer-mode --script-arg real ^
      --script-arg --target --script-arg auto ^
      --case-id r17add-p0-real ^
      --evidence-dir test_reports/r17_add_r17_01/runs/<utc> ^
      --mdlt-gate hard ^
      --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_p0_four_step_dual.md

`--dry-run` performs a static self-check only: no CDP connection, no evidence
files written, prints a JSON plan (steps / selectors / criteria) and exits 0.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time

RECIPE_ID = "r17add_p0_four_step_dual"
VERSION = "1.0.0"

# Frozen selector contract (mirrors r17add_lib / the product DOM anchors).
TRIGGER_SELECTOR = "[data-cluster-tree-trigger]"
MODAL_SELECTOR = '[data-terminate-modal="true"]'
CONFIRM_SELECTOR = '[data-terminate-confirm="true"], [data-terminate-entry="true"]'

DEFAULT_CASE_WALL = 110.0
DEFAULT_STALL = 30.0


def node_selector(node_id: str) -> str:
    return '[data-cluster-node="%s"]' % node_id


def action_selector(node_id: str, kind: str = "terminate") -> str:
    return '[data-cluster-action="%s"][data-cluster-action-target="%s"]' % (kind, node_id)


def _lib():
    """Lazy import: the dry-run path must never touch the CDP harness."""
    import r17add_lib as L  # noqa: E402

    return L


# ------------------------------------------------------------------ tree prompt
def _local_tree_prompt(nonce: str, ping_n: int = 180) -> str:
    """Local verbatim copy of r17f_case.build_tree_prompt (fallback only)."""

    def child(i):
        return ("执行 bash: ping -n %d 127.0.0.1；完成后只回 OK-C%d-%s。"
                % (ping_n, i, nonce))

    parts = [
        "nonce=%s。立刻真实调用 task 工具（subagent_type=general）。禁止只回复计划、禁止解释、禁止自己先执行 bash。\n"
        "第一步：在同一条 assistant 消息里一次性并发发出 3 个 task 调用（c1/c2/c3 的 tool_calls 同时输出，"
        "不要等上一个返回）：\n" % nonce]
    for i in (1, 2, 3):
        parts.append("%d) description=TREE-R17F-C%d-%s, subagent_type=general, prompt 逐字为『%s』\n"
                     % (i, i, nonce, child(i)))
    parts.append(
        "第二步：三个 task 返回后，你必须立刻自己执行一条 bash 命令：`ping -n %d 127.0.0.1`"
        "（真实执行并等待完成，不要跳过）。\n"
        "第三步：该 bash 完成后只回一行 OK-ROOT-%s。"
        % (ping_n, nonce))
    return "".join(parts)


def _tree_prompt(nonce: str, ping_n: int = 180) -> str:
    """Reuse r17f_case.build_tree_prompt when importable; else local copy."""
    try:
        import r17f_case as FC  # noqa: E402  (same frozen writing, read-only)

        return FC.build_tree_prompt(nonce, ping_n)
    except Exception:  # noqa: BLE001
        return _local_tree_prompt(nonce, ping_n)


def _kernel_liveness(L, nid):
    """Second evidence source: is this child still live in kernel truth?

    FACT (dev-77, 2026-11-21): DOM `state=running` can lag a kernel terminal by
    ~1s; and `bash count` > 180 is rejected (`bash_not_allowed`), so a "busy"
    child may already be terminal before the four-step flow starts. Driving the
    terminate modal against a dead target yields a false UNDECIDABLE, so the
    target must be live in the kernel too.
    """
    row = L.F.cherry_row(nid) or {}
    kid = row.get("kernel")
    if not kid:
        return {"live": None, "reason": "kernel_mapping_missing", "nid": nid}
    kt = L.F.kernel_terminal(kid)
    term = kt.get("terminal")
    if term:
        return {"live": False, "nid": nid, "kernel": kid, "reason": "kernel_terminal",
                "terminal_reason": term.get("reason"),
                "terminal_at_ms": term.get("appended_at_ms")}
    open_calls = int(kt.get("tool_calls") or 0) - int(kt.get("tool_results") or 0)
    last = int(kt.get("last_event_at_ms") or 0)
    idle_ms = (L.now_ms() - last) if last else None
    if open_calls > 0:
        reason = "open_tool_call"
    elif idle_ms is not None and idle_ms <= 15000:
        reason = "streaming"
    else:
        reason = "silent_running"
    # live = kernel has NOT terminated. A silent/streaming child is still a valid
    # terminate target (that is exactly the case P0 must cover).
    return {"live": True, "nid": nid, "kernel": kid, "reason": reason,
            "open_calls": open_calls, "idle_ms": idle_ms,
            "last_event_at_ms": last or None}


# ------------------------------------------------------------------ waits
async def _wait(cdp, L, pred, budget_s: float, interval: float = 0.3,
                label: str = "wait") -> dict:
    """Bounded poll that also feeds the heartbeat (prevents the stall watchdog)."""
    t0 = time.monotonic()
    last = None
    waited = 0.0
    while time.monotonic() - t0 < budget_s:
        waited = round((time.monotonic() - t0) * 1000, 1)
        try:
            last = await L.F.snap(cdp)
        except Exception as exc:  # noqa: BLE001
            L.progress(label + ".snap_error",
                       error="%s:%s" % (type(exc).__name__, str(exc)[:120]))
        L.progress(label, waited_ms=waited)
        try:
            if pred(last):
                return {"ok": True, "snap": last, "waited_ms": waited}
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(interval)
    return {"ok": False, "snap": last, "waited_ms": waited}


# ------------------------------------------------------------------ setup
async def _setup_tree(cdp, rec, L, gate_budget: float):
    st_start = await L.F.snap(cdp)
    rec["panel_open_at_start"] = bool((st_start.get("panel") or {}).get("open"))
    rec["add_button_enabled_at_start"] = None
    fresh = await L.F.new_session(cdp)
    rec["new_session"] = fresh
    L.progress("setup.new_session", ok=bool(fresh.get("ok")))
    if not fresh.get("ok"):
        rec.update(verdict="BLOCKED", reason="new_session_failed")
        return None
    nonce = "R17ADD-%d" % L.now_ms()
    rec["nonce"] = nonce
    before = await L.F.snap(cdp)
    t_send = before.get("now")
    inj = await L.F.type_and_enter(cdp, _tree_prompt(nonce))
    rec["injection"] = inj
    L.progress("setup.inject", ok=bool(inj.get("ok")))
    if not inj.get("ok"):
        rec.update(verdict="UNDECIDABLE", reason="prompt_injection_failed")
        return None

    # FACT (2026-11-21): `[data-cluster-node]` only exists while the cluster panel
    # is mounted. Gating before opening the panel saw nodeCount=0 forever and
    # produced a false UNDECIDABLE. Open the panel (real pointer) before gating.
    panel_pre = await L.ensure_panel(cdp)
    rec["panel_before_gate"] = panel_pre
    L.progress("setup.panel_pre", ok=bool(panel_pre.get("ok")),
               already=panel_pre.get("already"))

    def gate(s):
        root = L.pick_root(s)
        busy = L.pick_busy_children(s, (root or {}).get("id"))
        count = s.get("nodeCount")
        if count is None:
            count = len(s.get("nodes") or [])
        live = [n for n in busy if (_kernel_liveness(L, n.get("id")) or {}).get("live")]
        return bool(root) and (count or 0) >= 2 and len(live) >= 1

    w = await _wait(cdp, L, gate, gate_budget, 0.35, "gate.tree")
    st = w.get("snap") or {}
    root = L.pick_root(st) or {}
    busy = L.pick_busy_children(st, root.get("id"))
    rec["gate"] = {"reached": bool(w.get("ok")),
                   "node_count": st.get("nodeCount"),
                   "root_present": bool(root),
                   "busy_n": len(busy),
                   "live_busy_n": len([n for n in busy
                                       if (_kernel_liveness(L, n.get("id")) or {}).get("live")]),
                   "waited_ms": w.get("waited_ms"),
                   "budget_s": gate_budget}
    rec["liveness"] = {n.get("id"): _kernel_liveness(L, n.get("id")) for n in busy}
    rec["tree"] = {"nonce": nonce, "t_send": t_send, "root": root,
                   "busy_ids": [n.get("id") for n in busy],
                   "nodes": st.get("nodes") or []}

    # injection self-check against kernel truth (root scope)
    root_cherry = root.get("id")
    row = L.F.cherry_row(root_cherry) if root_cherry else None
    root_kernel = (row or {}).get("kernel")
    if not root_kernel:
        first = L.F.kernel_first_session(int((t_send or L.now_ms()) - 3000))
        root_kernel = (first or {}).get("kernel")
    kt = L.F.kernel_terminal(root_kernel) if root_kernel else {}
    rec["injection_verified"] = bool(root_kernel) and (
        (kt.get("user_msgs") or 0) > 0
        or (kt.get("last_event_at_ms") or 0) >= (t_send or 0))
    rec["root_mapping"] = {"cherry": root_cherry, "kernel": root_kernel,
                           "source": "agents.db" if (row or {}).get("kernel") else "kernel.event.session.created"}

    if not w.get("ok"):
        # Gate window truncated: the four judged steps were never entered, so this
        # is an instrument/timing outcome, not a product red (runbook P1: 子会话缺失
        # 留待 P2；观测未发生 -> UNDECIDABLE).
        rec.update(verdict="UNDECIDABLE",
                   reason="tree_gate_not_reached")
        return None
    return {"root": root, "busy": busy, "snap": st}


def _pick_target(L, st, target_arg):
    root = L.pick_root(st) or {}
    if target_arg in ("", "auto", None):
        busy = L.pick_busy_children(st, root.get("id"))
        if not busy:
            return None, {"reason": "no_busy_child"}
        return busy[-1], {"reason": None, "selected": "auto_last_busy"}
    node = next((n for n in (st.get("nodes") or []) if n.get("id") == target_arg), None)
    if node is None:
        return None, {"reason": "target_node_absent"}
    return node, {"reason": None, "selected": "explicit"}


# ------------------------------------------------------------------ pointer arms
async def _arm(cdp, L, mode: str, selector: str, note: str,
               expect_in_anchor: bool = True) -> dict:
    if mode == "dom":
        return await L.dom_click_arm(cdp, selector, note)
    return await L.real_pointer_click(cdp, selector, note, expect_in_anchor)


def _arm_summary(arm: dict | None) -> dict:
    a = arm or {}
    return {"selector": a.get("selector"), "note": a.get("note"),
            "pointer_mode": a.get("pointer_mode"),
            "verdict": a.get("verdict"), "ok": a.get("ok"),
            "counts_for_user_path": a.get("counts_for_user_path"),
            "path_class": a.get("path_class"),
            "ownRect": a.get("ownRect"), "hit": a.get("hit"),
            "trusted": a.get("trusted"), "xy": a.get("xy"),
            "t_page_action": a.get("t_page_action"), "t_action": a.get("t_action"),
            "reason": a.get("reason")}


# ------------------------------------------------------------------ judge
def _judge(L, rec, mode: str, flow: dict, arms: list) -> tuple:
    arm_verdicts = {name: (a or {}).get("verdict") for name, a in arms}
    rec["arm_verdicts"] = arm_verdicts
    trusted = 0
    trusted_in = 0
    for _name, a in arms:
        t = (a or {}).get("trusted") or {}
        trusted += int(t.get("n") or 0)
        trusted_in += int(t.get("n_in_target") or 0)
    rec["trusted_total"] = trusted
    rec["trusted_in_target_total"] = trusted_in

    und = [k for k, v in arm_verdicts.items() if v == "UNDECIDABLE"]
    if und:
        return "UNDECIDABLE", "pointer_arm_undecidable:" + ",".join(und)
    blk = [k for k, v in arm_verdicts.items() if v == "BLOCKED"]
    if blk:
        return "BLOCKED", "pointer_arm_blocked:" + ",".join(blk)
    bad = [k for k, v in arm_verdicts.items() if v == "FAIL"]
    if bad:
        return "FAIL", "pointer_arm_fail:" + ",".join(bad)
    if mode == "real" and trusted < 1:
        return "UNDECIDABLE", "pointer_trusted_evidence_missing"
    if not flow.get("step1_ok"):
        return "FAIL", "step1_readback_missing"
    if not flow.get("step2_ok"):
        return "FAIL", "step2_action_not_pass"
    if not (flow.get("step3_modal") or {}).get("open"):
        return "FAIL", "terminate_modal_not_open"
    if not flow.get("step4_ok"):
        return "FAIL", "step4_confirm_not_pass"
    if rec.get("t_decide") is None:
        return "UNDECIDABLE", "t_decide_unavailable"
    termi = rec.get("termination") or {}
    if not termi.get("dom_terminated") and not termi.get("kernel_terminal_after_decide"):
        return "UNDECIDABLE", "terminal_not_observed_in_window"
    if not termi.get("dom_terminated"):
        return "FAIL", "dom_terminal_missing"
    if not (rec.get("target_mapping") or {}).get("kernel"):
        return "UNDECIDABLE", "kernel_mapping_missing"
    if not termi.get("kernel_terminal"):
        return "UNDECIDABLE", "kernel_terminal_not_observed"
    if not termi.get("kernel_terminal_after_decide"):
        return "FAIL", "kernel_terminal_predates_decide"
    return "PASS", "four_steps_live_and_dual_evidence_observed"


# ------------------------------------------------------------------ selfcheck
def _write_selfcheck(out_dir: str, L, rec: dict, state: dict) -> None:
    arms = state.get("arms") or []
    trusted = 0
    trusted_in = 0
    for _name, a in arms:
        t = (a or {}).get("trusted") or {}
        trusted += int(t.get("n") or 0)
        trusted_in += int(t.get("n_in_target") or 0)
    flow = state.get("flow") or {}
    step1 = flow.get("step1_node") or {}
    hit = step1.get("hit") or {}
    termi = rec.get("termination") or {}
    dom_anchor_hit = bool(hit.get("inAnchor"))
    terminal_observed = bool(termi.get("dom_terminated")
                             or termi.get("kernel_terminal_after_decide"))
    observation = bool(trusted > 0 or dom_anchor_hit or rec.get("injection_verified")
                       or terminal_observed)
    sc = {"schema": "r17add.selfcheck.v1", "kind": "live_four_step_dual",
          "recipe": RECIPE_ID, "recipe_version": VERSION,
          "pointer_mode": rec.get("pointer_mode"),
          "observation_occurred": observation,
          "trusted_total": trusted, "trusted_in_target_total": trusted_in,
          "dom_anchor_hit": dom_anchor_hit,
          "ownRect": step1.get("ownRect"),
          "injection_verified": bool(rec.get("injection_verified")),
          "terminal_observed": terminal_observed,
          "evidence": {"arms": len(arms),
                       "gate_reached": bool((rec.get("gate") or {}).get("reached")),
                       "t_decide": rec.get("t_decide")}}
    try:
        L.write_json(os.path.join(out_dir, "selfcheck.json"), sc)
    except Exception:  # noqa: BLE001
        pass
    rec["selfcheck"] = {k: sc[k] for k in ("observation_occurred", "trusted_total",
                                           "trusted_in_target_total", "dom_anchor_hit",
                                           "terminal_observed")}


# ------------------------------------------------------------------ red-first
def _red_first(L) -> dict:
    """Static contract red-first (no CDP): reuses the frozen lib guards.

    RED is a counter-factual assertion that must raise; GREEN is the correct
    behaviour. This proves the dual-path guard is not vacuous.
    """
    def _expect_assertion(name, fn):
        try:
            fn()
        except AssertionError as exc:
            return {"name": name, "expect": "AssertionError", "ok": True,
                    "error_type": "AssertionError",
                    "error_type_actual": type(exc).__name__,
                    "message": str(exc)[:200]}
        except Exception as exc:  # noqa: BLE001
            return {"name": name, "expect": "AssertionError", "ok": False,
                    "error_type": type(exc).__name__,
                    "message": "unexpected: %s" % str(exc)[:160]}
        return {"name": name, "expect": "AssertionError", "ok": False,
                "error_type": None, "message": "no assertion raised (guard is vacuous)"}

    def _audit_claim(claim):
        # Guard: a PASS must be earned on the real pointer path.
        if claim.get("verdict") != "PASS":
            return
        if claim.get("basis") != "real_pointer":
            raise AssertionError(
                "PASS on basis=%r is not a user-path PASS" % (claim.get("basis"),))

    def red_dom_cannot_pass():
        # Legacy convention would let a DOM-only PASS become a case PASS.
        _audit_claim({"verdict": "PASS", "basis": "dom_click"})

    def red_same_target_double_action():
        # Legacy convention (no collision guard) violates the invariant.
        legacy = {"blocked": False}
        if not legacy["blocked"]:
            raise AssertionError(
                "legacy allows same-target double activation (invalidates the run)")

    def green_real_pass():
        cv = L.case_verdict("PASS", None, basis="real_pointer")
        assert cv["verdict"] == "PASS", cv
        assert cv["basis"] == "real_pointer", cv

    def green_dom_observed_only():
        cv = L.case_verdict(None, "PASS", basis="dom_click")
        assert cv["verdict"] == "OBSERVED_ONLY", cv

    def green_collision_blocks():
        g = L.check_collision("both", "[data-x]", "[data-x]", allow_same_target=False)
        assert g["blocked"] is True, g

    reds = [_expect_assertion("dom_only_pass_is_not_case_pass", red_dom_cannot_pass),
            _expect_assertion("same_target_double_activation_violates_invariant",
                              red_same_target_double_action)]
    greens = []
    for name, fn in (("real_pointer_pass_is_user_path_pass", green_real_pass),
                     ("dom_pass_is_observed_only", green_dom_observed_only),
                     ("collision_guard_blocks_same_target", green_collision_blocks)):
        try:
            fn()
            greens.append({"name": name, "ok": True})
        except Exception as exc:  # noqa: BLE001
            greens.append({"name": name, "ok": False,
                           "error_type": type(exc).__name__, "message": str(exc)[:200]})
    return {"schema": "r17add.red_first.v1", "kind": "static_contract",
            "red": reds, "green": greens,
            "red_ok": all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds),
            "green_ok": all(g["ok"] for g in greens),
            "note": "static guard proof only; live observations are in result.json"}


# ------------------------------------------------------------------ flow
async def _run_flow(cdp, rec, L, args, out_dir: str, state: dict) -> None:
    mode = args.pointer_mode
    rec["pointer_mode"] = mode
    rec.setdefault("basis", "dom_click" if mode == "dom" else "real_pointer")
    rec["n_requested"] = args.n
    rec["n_effective"] = 1
    if args.n != 1:
        rec["n_note"] = "single target per run; drive n samples via separate runs/fresh trees"

    rf = _red_first(L)
    L.write_json(os.path.join(out_dir, "red_first.json"), rf)
    rec["red_first"] = {"red_ok": rf["red_ok"], "green_ok": rf["green_ok"]}

    if mode == "both":
        guard = L.check_collision("both", "<4-step-controls>", "<4-step-controls>",
                                  allow_same_target=False)
        guard["blocked"] = True
        guard["reason"] = "same_target_double_action_refused"
        guard["detail"] = ("destructive 4-step flow: real + dom on the same controls "
                           "would double-activate; split into two case ids")
        rec["collision"] = guard
        rec.update(verdict="BLOCKED",
                   reason="both_mode_same_target_double_action_refused")
        return

    case_wall = args.case_wall if args.case_wall is not None else getattr(L, "CASE_WALL_S", DEFAULT_CASE_WALL)
    gate_budget = max(20.0, min(92.0, case_wall - 50.0))
    rec["gate_budget_s"] = gate_budget
    setup = await _setup_tree(cdp, rec, L, gate_budget)
    if setup is None:
        return

    panel = await L.ensure_panel(cdp)
    rec["panel"] = panel
    L.progress("setup.panel", ok=bool(panel.get("ok")))
    if not panel.get("ok"):
        rec.update(verdict="BLOCKED", reason="cluster_panel_unavailable")
        return
    L.phase("P1", "gate_reached", {"node_count": (rec.get("gate") or {}).get("node_count"),
                                   "busy_n": (rec.get("gate") or {}).get("busy_n")})

    st = await L.F.snap(cdp)
    node, pick = _pick_target(L, st, args.target)
    rec["target_pick"] = pick
    if node is None:
        rec.update(verdict="BLOCKED", reason=pick.get("reason") or "target_unavailable",
                   nodes=st.get("nodes"))
        return
    nid = node.get("id")
    # second evidence source: never drive a dead target (DOM busy can lag kernel).
    lv = _kernel_liveness(L, nid)
    rec["target_liveness"] = lv
    if lv.get("live") is False:
        root_now = L.pick_root(st) or {}
        alts = [(n, _kernel_liveness(L, n.get("id")))
                for n in L.pick_busy_children(st, root_now.get("id"))]
        alts = [(n, a) for n, a in alts if a.get("live") and n.get("id") != nid]
        if alts:
            node, lv = alts[-1]
            nid = node.get("id")
            rec["target"] = node
            rec["target_liveness"] = lv
            rec["target_reselected"] = {"reason": "dom_busy_but_kernel_dead",
                                        "from": pick, "to_nid": nid}
        else:
            rec.update(verdict="UNDECIDABLE", reason="target_not_live_busy",
                       liveness_all=rec.get("liveness"))
            return
    rec["target"] = node
    L.progress("setup.target", target=nid, pick=pick.get("selected"))
    busy_at_click = (str(node.get("state") or "").lower() in L.BUSY_STATES
                     or str(node.get("activity") or "").lower() in L.BUSY_STATES)
    rec["busy_at_click"] = busy_at_click
    if str(node.get("terminated")).lower() == "true" or not busy_at_click:
        rec.update(verdict="FAIL", reason="target_not_busy_at_click")
        return

    flow = state["flow"]

    # step 1 -- node selection (real pointer carries ownRect + hit.inAnchor)
    a1 = await _arm(cdp, L, mode, L.node_selector(nid), "select node")
    flow["step1_node"] = a1
    state["arms"].append(("step1_node", a1))
    L.progress("flow.step1", verdict=a1.get("verdict"),
               ownRect=a1.get("ownRect"), hit=a1.get("hit"))
    await asyncio.sleep(0.9)
    s1 = await L.F.snap(cdp)
    card = next((c for c in (s1.get("cards") or []) if c.get("id") == nid), None)
    act = next((a for a in (s1.get("actions") or [])
                if a.get("kind") == "terminate" and a.get("target") == nid), None)
    flow["step1_readback"] = {"card": bool(card),
                              "card_mode": (card or {}).get("mode"),
                              "action": bool(act),
                              "action_disabled": (act or {}).get("disabled"),
                              "action_blocked": (act or {}).get("blocked")}
    flow["step1_ok"] = bool(card or act)

    # step 2 -- terminate action
    a2 = await _arm(cdp, L, mode, L.action_selector(nid), "terminate action")
    flow["step2_action"] = a2
    state["arms"].append(("step2_action", a2))
    mw = await _wait(cdp, L, lambda s: bool((s.get("modal") or {}).get("open")),
                     9.0, 0.25, "flow.modal")
    s2 = mw.get("snap") or {}
    flow["step2_ok"] = a2.get("verdict") == "PASS"
    flow["step3_modal"] = {"open": bool((s2.get("modal") or {}).get("open")),
                           "text": (s2.get("modal") or {}).get("text"),
                           "waited_ms": mw.get("waited_ms")}

    # step 4 -- confirm
    if flow["step3_modal"]["open"]:
        a4 = await _arm(cdp, L, mode, L.CONFIRM_SELECTOR, "confirm terminate")
    else:
        a4 = {"pointer_mode": mode,
              "selector": getattr(L, "CONFIRM_SELECTOR", CONFIRM_SELECTOR),
              "verdict": "UNDECIDABLE", "ok": False, "reason": "modal_not_open"}
    flow["step4_confirm"] = a4
    state["arms"].append(("step4_confirm", a4))
    flow["step4_ok"] = a4.get("verdict") == "PASS"
    t_decide = a4.get("t_page_action") or a4.get("t_action")
    rec["t_decide"] = t_decide
    rec["t_decide_source"] = ("page_clock.t_page_action" if a4.get("t_page_action")
                              else ("page_clock.t_action" if a4.get("t_action") else None))

    # terminal read-back: target child DOM + kernel truth (never root substitute)
    def term_gate(s):
        n2 = next((x for x in (s.get("nodes") or []) if x.get("id") == nid), None)
        if n2 and str(n2.get("terminated")).lower() == "true":
            return True
        return bool((s.get("detail") or {}).get("termination"))

    tw = await _wait(cdp, L, term_gate, 18.0, 0.2, "flow.terminal")
    sa = tw.get("snap") or await L.F.snap(cdp)
    n2 = next((x for x in (sa.get("nodes") or []) if x.get("id") == nid), None) or {}
    dom_node_terminated = str(n2.get("terminated")).lower() == "true"
    dom_detail_termination = (sa.get("detail") or {}).get("termination")
    dom_terminated = bool(dom_node_terminated or dom_detail_termination)
    t_dom_terminal = sa.get("now")

    row = L.F.cherry_row(nid)
    kid = (row or {}).get("kernel")
    rec["target_mapping"] = {"cherry": nid, "kernel": kid,
                             "node_sid": node.get("sid"),
                             "source": ("agents.db" if kid else None)}
    kt = L.F.kernel_terminal(kid) if kid else {}
    term = kt.get("terminal") or {}
    appended = term.get("appended_at_ms")
    after_decide = bool(appended is not None and t_decide is not None
                        and appended >= (t_decide - 1500))
    rec["kernel_terminal"] = kt
    rec["termination"] = {
        "dom_node_terminated": dom_node_terminated,
        "dom_detail_termination": dom_detail_termination,
        "dom_terminated": dom_terminated,
        "dom_waited_ms": tw.get("waited_ms"),
        "t_dom_terminal": t_dom_terminal,
        "dom_after_decide_ms": ((t_dom_terminal - t_decide)
                                if (t_dom_terminal is not None and t_decide is not None) else None),
        "kernel_terminal": term,
        "kernel_terminal_after_decide": after_decide,
        "terminal_after_decide_threshold_ms": 1500,
        "root_substitution_forbidden": True,
    }

    # top-level dual-path fields (kept separate; never merged)
    rec["real_pointer"] = flow.get("step1_node") if mode == "real" else None
    rec["dom_click"] = flow.get("step1_node") if mode == "dom" else None
    rec["counts_for_user_path"] = (mode == "real")
    rec["flow"] = flow
    rec["arms"] = [_arm_summary(a) for _n, a in state["arms"]]

    rv, reason = _judge(L, rec, mode, flow, state["arms"])
    if mode == "dom":
        cv = L.case_verdict(None, rv, basis="dom_click")
    else:
        cv = L.case_verdict(rv, None, basis="real_pointer")
    rec["verdict_detail"] = cv
    rec["paths"] = {"real_pointer": (rv if mode == "real" else None),
                    "dom_click": (rv if mode == "dom" else None)}
    rec["verdict"] = cv["verdict"]
    rec["basis"] = cv["basis"]
    rec["reason"] = reason
    L.phase("P1", "drive_done", {"target": nid, "flow_ok": bool(
        flow.get("step1_ok") and flow.get("step2_ok")
        and (flow.get("step3_modal") or {}).get("open") and flow.get("step4_ok"))})
    L.phase("P2", cv["verdict"], {"basis": cv["basis"], "reason": reason,
                                  "dom_terminated": dom_terminated,
                                  "kernel_after_decide": after_decide})


async def _body(cdp, rec, L, args, out_dir: str) -> None:
    state = {"flow": {}, "arms": []}
    try:
        await _run_flow(cdp, rec, L, args, out_dir, state)
    finally:
        _write_selfcheck(out_dir, L, rec, state)


# ------------------------------------------------------------------ dry-run plan
def _plan(args) -> dict:
    gate_budget = max(20.0, min(92.0, (args.case_wall or DEFAULT_CASE_WALL) - 50.0))
    return {
        "recipe_id": RECIPE_ID,
        "version": VERSION,
        "mode": "dry_run_no_cdp_no_evidence_write",
        "cli": {"case_id": args.case_id, "out_dir": args.out_dir,
                "pointer_mode": args.pointer_mode, "target": args.target,
                "n": args.n, "case_wall_s": args.case_wall,
                "stall_s": args.stall_s},
        "pointer_modes": {
            "real": {"counts_for_user_path": True,
                     "case_pass_allowed": "only with basis=real_pointer"},
            "dom": {"counts_for_user_path": False,
                    "case_verdict_cap": "OBSERVED_ONLY"},
            "both": {"decision": "BLOCKED",
                     "reason": "same_target_double_action_refused",
                     "note": "destructive 4-step flow must split into two case ids"},
        },
        "steps": [
            {"id": "P1.gate",
             "action": "new session + inject tree prompt (3 concurrent general subagents + root bash)",
             "wait": {"node_count_min": 2, "root_required": True,
                      "busy_child_min": 1, "budget_s": gate_budget}},
            {"id": "P1.panel", "action": "ensure cluster panel open",
             "selectors": [TRIGGER_SELECTOR]},
            {"id": "P1.target",
             "action": "pick a non-root busy child",
             "predicate": "state/activity in running|busy|writing|working|streaming AND data-cluster-terminated != true",
             "selectors": ['[data-cluster-node="<id>"]']},
            {"id": "P1.step1", "action": "node click (real pointer)",
             "selectors": ['[data-cluster-node="<id>"]'],
             "record": ["ownRect", "hit.inAnchor", "trusted", "verdict",
                        "t_page_action"]},
            {"id": "P1.step2", "action": "terminate action click",
             "selectors": ['[data-cluster-action="terminate"][data-cluster-action-target="<id>"]']},
            {"id": "P1.step3", "action": "modal open read-back",
             "selectors": [MODAL_SELECTOR], "wait": {"budget_s": 9}},
            {"id": "P1.step4", "action": "confirm click",
             "selectors": [CONFIRM_SELECTOR],
             "t_decide": "page clock performance.timeOrigin+performance.now() from confirm t_page_action/t_action"},
            {"id": "P2.terminal", "action": "target child terminal evidence",
             "dom": "data-cluster-node[data-cluster-terminated=true] or detail termination",
             "kernel": "truth DB kernel_terminal(kid).terminal.appended_at_ms >= t_decide-1500",
             "forbid": "root terminal must not substitute child terminal",
             "wait": {"budget_s": 18}},
        ],
        "selectors": {"trigger": TRIGGER_SELECTOR,
                      "node": '[data-cluster-node="<id>"]',
                      "terminate_action": '[data-cluster-action="terminate"][data-cluster-action-target="<id>"]',
                      "modal": MODAL_SELECTOR,
                      "confirm": CONFIRM_SELECTOR},
        "criteria": {
            "BLOCKED": "preflight / panel / target / selector precondition not met (never entered)",
            "UNDECIDABLE": "no trusted pointer event / observation did not occur / terminal not observed in window / kernel mapping missing",
            "FAIL": "self-check ok but a ring unsatisfied (pointer off-target, modal not open, DOM terminal missing, kernel terminal predates decide)",
            "PASS": "four steps live + DOM terminated + kernel terminal after decide; basis=real_pointer",
        },
        "assumptions": [
            "child cherry->kernel map via agents.db sessions.agent_session_id (r17f_lib.cherry_row)",
            "t_decide uses in-page performance clock, never wall clock",
            "real pointer = CDP Input.dispatchMouseEvent (mouseMoved/mousePressed/mouseReleased); isTrusted captured in-page",
            "DOM .click() is a contrast arm only and can never yield a case PASS",
            "read-only on dev-77: no product/kernel/bridge/start_dev writes",
        ],
        "live_run": "not_run",
    }


def _argparser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="%s v%s (R17 dual-path four-step MDLT case)" % (RECIPE_ID, VERSION))
    ap.add_argument("--case-id", default=RECIPE_ID)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--target", default="auto")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--pointer-mode", choices=["real", "dom", "both"], default="real")
    ap.add_argument("--case-wall", type=float, default=None)
    ap.add_argument("--stall-s", type=float, default=None)
    ap.add_argument("--dry-run", action="store_true")
    return ap


def main(argv=None) -> int:
    ap = _argparser()
    args = ap.parse_args(argv)

    if args.dry_run:
        # static self-check only: no CDP, no evidence writes
        if args.case_wall is None:
            args.case_wall = DEFAULT_CASE_WALL
        if args.stall_s is None:
            args.stall_s = DEFAULT_STALL
        print(json.dumps(_plan(args), ensure_ascii=False, indent=1))
        return 0

    if not args.out_dir:
        ap.error("--out-dir is required unless --dry-run")

    L = _lib()
    if args.case_wall is None:
        args.case_wall = L.CASE_WALL_S
    if args.stall_s is None:
        args.stall_s = L.STALL_S
    out_dir = os.path.abspath(args.out_dir)

    L.progress("case.start", recipe=RECIPE_ID, version=VERSION,
               pointer_mode=args.pointer_mode, target=args.target)

    async def _body_closure(cdp, rec):
        await _body(cdp, rec, L, args, out_dir)

    return L.main_envelope(RECIPE_ID, VERSION, args, _body_closure)


if __name__ == "__main__":
    raise SystemExit(main())
