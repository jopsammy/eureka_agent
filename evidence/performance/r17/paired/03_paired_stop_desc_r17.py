# -*- coding: utf-8 -*-
"""R17-A W3 · root-stop paired measurement under the OPERATIONALISED t_ui.

t_ui := first NON-ROOT cluster-node terminal DOM flip after the composer-pause click
(see `tui_predicate_r17.py`; KPI refinement, pending human [V]).
`t_ui_root` is kept as `null + root_no_terminal_affordance` for honesty.

Reuses W2 `_harness/stop_pilot_r17.py` unchanged for gate/stop/instrument; only:
  * pre-boot C2 override (`Page.addScriptToEvaluateOnNewDocument` + `Page.reload`);
  * tree template: last leaf is a long task (ping 45) so a >=10 tree coexists with a
    busy root (the W2 short-leaf template often topped out at 8-9 nodes) -- identical
    template for both arms, so C0/C2 stay comparable;
  * t_ui computed by the new predicate; verdict recomputed on the raw MO flips.

Writes only under test_reports/r17/paired/**. Walls: total 112s, adapter case 118s.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
for p in (HARNESS, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import stop_pilot_r17 as SP  # noqa: E402
import f02deep_common_r17 as L  # noqa: E402
import tui_predicate_r17 as T  # noqa: E402

TOTAL_WALL_S = 112.0
SP_INNER_WALL_S = 72.0
RELOAD_WALL_S = 25.0

TUI_ROOT_NULL_REASON = "root_no_terminal_affordance"

PREBOOT_SRC = ("globalThis.__eureka_c2=%s;"
               "globalThis.__eureka_c2_preboot=true;")

STATE_JS = ("(()=>({flag:(typeof globalThis.__eureka_c2==='undefined'?null:globalThis.__eureka_c2),"
            "pre:!!globalThis.__eureka_c2_preboot,"
            "ready:document.readyState,href:location.href,"
            "to:performance.timeOrigin,"
            "nav:(performance.getEntriesByType&&performance.getEntriesByType('navigation')[0]||{}).type||null}))()")

ATTRS_JS = r"""(()=>{const ids=%s;const out={};
 for(const id of ids){const e=document.querySelector('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]');
  out[id]=e?{state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state')||null,
             terminated:e.getAttribute('data-cluster-terminated'),
             depth:e.getAttribute('data-cluster-depth'),
             text:String(e.textContent||'').trim().slice(0,40)}:null;}
 return out;})()"""


class C2PredicateError(AssertionError):
    pass


def assert_preboot(observed: dict, expected: str) -> None:
    if observed.get("flag") != expected:
        raise C2PredicateError("c2 flag %r != requested %r" % (observed.get("flag"), expected))
    if not observed.get("pre"):
        raise C2PredicateError("c2 preboot marker absent")


async def preboot_c2(cdp, value: str) -> dict:
    before = await cdp.eval(STATE_JS, timeout=8) or {}
    added = await cdp.cmd("Page.addScriptToEvaluateOnNewDocument",
                          {"source": PREBOOT_SRC % json.dumps(value)}, timeout=8)
    await cdp.cmd("Page.reload", {"ignoreCache": True}, timeout=10)
    end = time.monotonic() + RELOAD_WALL_S
    after = {}
    while time.monotonic() < end:
        await asyncio.sleep(0.3)
        try:
            after = await cdp.eval(STATE_JS, timeout=5) or {}
        except Exception:  # noqa: BLE001
            continue
        if after.get("ready") == "complete" and after.get("flag") is not None:
            break
    reloaded = (before.get("to") is not None and after.get("to") is not None
                and float(after["to"]) != float(before["to"]))
    out = {"requested": value, "script_id": (added or {}).get("identifier"),
           "before": {"timeOrigin": before.get("to"), "nav": before.get("nav")},
           "after": {"timeOrigin": after.get("to"), "nav": after.get("nav"),
                     "flag": after.get("flag"), "pre": after.get("pre"),
                     "ready": after.get("ready")},
           "reload_observed": bool(reloaded and after.get("nav") == "reload")}
    try:
        assert_preboot(after, "on" if value == "off" else "off")
        out["live_red_ok"] = False
    except C2PredicateError:
        out["live_red_ok"] = True
    try:
        assert_preboot(after, value)
        out["live_green_ok"] = True
    except C2PredicateError as exc:
        out["live_green_ok"] = False
        out["live_green_error"] = str(exc)
    out["ok"] = bool(out["reload_observed"] and out["live_red_ok"] and out["live_green_ok"])
    return out


def desc_tree_prompt(nonce, ping_n=8, c3_tail_n=20):
    """Same quota template as W2, except the LAST leaf runs a long task.

    Rationale: with all-fast leaves the root finishes in ~12-15s and the 10th-node window
    often closes before registration; with the last leaf long the root stays blocked until
    the AEP lease (~30s), giving a ~15-20s window where node>=10 AND root is busy.
    Applied identically to C0 and C2 (comparability preserved).
    """
    LONG = 45

    def leaf(ck, gj):
        if ck == 3 and gj == 2:
            return ("你是 g2。立刻执行 bash 命令 ping -n %d 127.0.0.1（长任务，必须完整执行，"
                    "不要提前结束），完成后只回复 OK-C3G2-%s。" % (LONG, nonce))
        return ("你是 g%d。立刻只回复 OK-C%dG%d-%s；不要调用任何工具，不要解释。"
                % (gj, ck, gj, nonce))

    def child(ck):
        return ("你是子代理 c%d（child_id=c%d）。你必须恰好发起 2 个 task 调用（g1、g2），一个都不能少：\n"
                "1) description=TREE-C%dG1-%s，subagent_type=general，prompt=『%s』\n"
                "2) 等 g1 返回后，description=TREE-C%dG2-%s，subagent_type=general，prompt=『%s』\n"
                "两个都返回后，汇报：child_id=c%d; grandchild_ids=g1,g2。"
                % (ck, ck, ck, nonce, leaf(ck, 1), ck, nonce, leaf(ck, 2), ck))

    parts = ["现在必须真实调用 task 工具（subagent_type=general）。禁止只回复计划、禁止解释、禁止自己执行 bash。\n"
             "你必须**恰好发起 3 个** task 调用（c1、c2、c3），一个都不能少；少于 3 个即视为本轮任务失败。\n"
             "按顺序一次一个，等上一个返回后再发下一个：\n"]
    for ck in (1, 2, 3):
        parts.append("%d) description=TREE-C%d-%s，subagent_type=general，其 prompt 必须逐字使用下面【C%d】：\n"
                     "【C%d】\n%s\n【C%d 结束】\n" % (ck, ck, nonce, ck, ck, child(ck), ck))
    parts.append("全部 3 个返回后用一句话汇报（包含 c1/c2/c3 的 child_id 与各自 grandchild_ids）。\nnonce=%s\n" % nonce)
    return "".join(parts)


async def postprocess(rec: dict) -> None:
    inner = rec.get("inner") or {}
    root_id = ((inner.get("root") or {}).get("cherry"))
    flips = inner.get("flips") or {}
    ids = inner.get("ids_at_stop") or []
    t_stop = inner.get("t_stop")

    first = T.first_descendant_flip(flips, root_id)
    t_ui = None if first is None else first[0]
    node_id = None if first is None else first[1]
    terminal = inner.get("terminal") or {}
    hits = ((inner.get("observer") or {}).get("hits") or {})
    desc_hits = sum(int(hits.get(i) or 0) for i in ids if i != root_id)
    process = ((inner.get("selfcheck") or {}).get("process") or {})
    seq = ((inner.get("read") or {}).get("seq"))

    rec["t_ui"] = t_ui
    rec["t_ui_root"] = {"value": inner.get("t_ui"),
                        "null_reason": (None if inner.get("t_ui") is not None else TUI_ROOT_NULL_REASON)}
    rec["D_total"] = (round(float(t_ui) - float(t_stop), 1)
                      if (t_ui is not None and t_stop is not None) else None)
    rec["t_stop"] = t_stop
    rec["terminated_node_id"] = node_id
    rec["node_count_at_stop"] = inner.get("node_count_at_stop")
    rec["label_count_at_stop"] = inner.get("label_count_at_stop")
    rec["layout_hash"] = T.layout_hash(ids, inner.get("label_count_at_stop"))
    rec["terminal_count"] = terminal.get("count")
    rec["dom_flip"] = {"root": bool((inner.get("dom_flip") or {}).get("root")),
                       "descendant": bool(first is not None),
                       "flip_count": len([v for v in flips.values() if v is not None])}
    rec["runId"] = {"value": None, "null_reason": "not_exposed_by_probe"}
    rec["terminalId"] = {"value": ((terminal.get("events") or [{}])[0].get("terminal_id")),
                         "source": "truth_db.session.terminal"}
    rec["commit_seq"] = ({"value": seq} if seq is not None
                         else {"value": None, "null_reason": "product_seq_mark_absent"})
    rec["D_DOM"] = {"value": None, "null_reason": "no_commit_timestamp"}
    rec["D_commit"] = {"value": None, "null_reason": "no_commit_timestamp"}
    evt = ((inner.get("read") or {}).get("evt") or {})
    rec["terminated_ingress_ms"] = (round(evt[node_id] - t_stop, 1)
                                    if node_id in evt and t_stop is not None else None)
    rec["selfcheck_desc"] = {
        "mo_desc_hits": desc_hits,
        "mo_desc_gt0": desc_hits > 0,
        "terminal_count_eq1": terminal.get("count") == 1,
        "process_ok": bool(process.get("ok")),
    }
    ok = (rec["selfcheck_desc"]["mo_desc_gt0"]
          and rec["selfcheck_desc"]["terminal_count_eq1"]
          and rec["selfcheck_desc"]["process_ok"])

    if inner.get("verdict") == "BLOCKED":
        rec["verdict"] = "BLOCKED"
        rec["reason"] = inner.get("reason")
        return
    if inner.get("t_stop") is None:
        rec["verdict"] = "UNDECIDABLE"
        rec["reason"] = inner.get("reason") or "no_stop_action"
        return
    if not ok:
        rec["verdict"] = "UNDECIDABLE"
        rec["reason"] = "selfcheck_failed_desc"
        return
    if t_ui is None:
        rec["verdict"] = "UNDECIDABLE"
        rec["reason"] = "no_descendant_terminal_flip"
        return
    rec["verdict"] = "PASS"
    rec["reason"] = "descendant_terminal_visible_measured"

    # Post-stop DOM snapshot (depth of the terminated node; read-only).
    try:
        async with L.C.Cdp() as cdp2:
            snap = await cdp2.eval(ATTRS_JS % json.dumps(ids), timeout=8) or {}
    except Exception as exc:  # noqa: BLE001
        snap = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    rec["dom_states_after_stop"] = snap
    node_attr = snap.get(node_id) if isinstance(snap, dict) else None
    rec["terminated_depth"] = (node_attr or {}).get("depth")
    rec["terminated_state_after"] = (node_attr or {}).get("state")


async def run(args) -> dict:
    rec = {"schema": "r17.w3.paired_stop_desc.v1", "case_id": args.case_id,
           "c2_state": args.c2, "order_index": args.order_index, "mode": args.mode,
           "leaf_ping_n": int(args.leaf_ping_n), "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "red_first_predicate": T.red_first(), "tui_definition": "first non-root terminal DOM flip",
           "verdict": None, "reason": ""}
    if not rec["red_first_predicate"].get("pair_ok"):
        rec.update(verdict="UNDECIDABLE", reason="tui_predicate_redfirst_failed")
        return rec

    async with L.C.Cdp() as cdp:
        pre = await asyncio.wait_for(preboot_c2(cdp, args.c2), timeout=RELOAD_WALL_S + 8)
    rec["preboot"] = pre
    if not pre.get("ok"):
        rec.update(verdict="UNDECIDABLE", reason="c2_override_not_established")
        return rec

    await asyncio.sleep(1.5)
    SP.TOTAL_WALL_S = SP_INNER_WALL_S
    SP.tree_prompt = desc_tree_prompt
    ns = argparse.Namespace(case_id=args.case_id, mode=args.mode,
                            leaf_ping_n=int(args.leaf_ping_n), arm="clean",
                            out_dir=args.out_dir)
    try:
        inner = await asyncio.wait_for(SP.run(ns), timeout=SP_INNER_WALL_S + 15)
    except asyncio.TimeoutError:
        inner = {"verdict": "UNDECIDABLE", "reason": "inner_stop_pilot_wall_exceeded"}
    except Exception as exc:  # noqa: BLE001
        inner = {"verdict": "UNDECIDABLE",
                 "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
                 "traceback": traceback.format_exc()[-1200:]}
    rec["inner"] = inner
    await postprocess(rec)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean", choices=["clean", "storm"])
    ap.add_argument("--case-id", default="w3-pdesc")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="root-stop", choices=["root-stop", "child-stop"])
    ap.add_argument("--leaf-ping-n", type=int, default=1)
    ap.add_argument("--c2", choices=["on", "off"], required=True)
    ap.add_argument("--order-index", type=int, default=0)
    args = ap.parse_args()
    t0 = time.monotonic()
    try:
        rec = asyncio.run(asyncio.wait_for(run(args), timeout=TOTAL_WALL_S))
    except asyncio.TimeoutError:
        rec = {"case_id": args.case_id, "c2_state": args.c2, "order_index": args.order_index,
               "verdict": "UNDECIDABLE", "reason": "probe_total_wall_exceeded_%ss" % TOTAL_WALL_S}
    except Exception as exc:  # noqa: BLE001
        rec = {"case_id": args.case_id, "c2_state": args.c2, "order_index": args.order_index,
               "verdict": "UNDECIDABLE", "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
               "traceback": traceback.format_exc()[-1500:]}
    rec["wall_actual_s"] = round(time.monotonic() - t0, 3)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "paired_desc.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"case_id": args.case_id, "c2_state": args.c2,
                      "order_index": args.order_index, "verdict": rec.get("verdict"),
                      "reason": rec.get("reason"), "t_ui": rec.get("t_ui"),
                      "D_total": rec.get("D_total"), "out": path}, ensure_ascii=True))
    return 0 if rec.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
