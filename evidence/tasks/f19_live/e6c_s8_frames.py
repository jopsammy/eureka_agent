# -*- coding: utf-8 -*-
"""e6c · Task4 重试（S8 帧轴）：纯 raw-CDP 单连接方案（无 playwright 并存）。
  链：connect_page → Emulation 焦点模拟 → 命中扫描 → Input.dispatchMouseEvent 物理聚焦
    → 逐字符 Input keyDown/char 事件（ASCII 提示词，浏览器级 trusted）→ Enter 发送
    → 同连接 Tracing.start（ReportEvents）采 delegation 活动窗送显帧 ≤90s → Tracing.end（wait 120s）
  自检：S8 帧>0 且 dataLoss 非真；S-inject needle 核侧可检索；textarea 值回读含 needle；
        块状态轨迹轮询（Runtime.evaluate 同连接）。RED：断言帧数==0 ⇒ 期望 AssertionError。
  附产出：若窗内观测到块终态，记为第 6 个标定样本。
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)

from e1_tracing_frames import extract_frames, pick_presented_frames, CATEGORIES, _collect  # noqa: E402
from e1_cdp_lib import connect_page, log  # noqa: E402
from e5_case_lib import _assert, expect_assert, record  # noqa: E402

CORE = "http://127.0.0.1:4096"
CALIB_SID = "session_1791217667793_x8ai9wu3s"
OUT = os.path.join(HERE, "e6c_s8_frames.json")
NEEDLE = "F19E6C-S8B"
TRACE_CATEGORIES = "viz,gpu,devtools.timeline"  # 裁掉 cc/cc.debug/cc,benchmark（占 63% 事件量）防缓冲溢出
TRACE_WINDOW_S = 40
PROMPT = (f"[{NEEDLE}] Please immediately use the task tool to delegate one subagent_type=general "
          "subagent with this exact task: reply only with PONG-S8, do not read files, do not run commands. "
          "After receiving its answer, your final reply must be only: DONE-S8 = <its answer>. Nothing else.")

HIT_SCAN_JS = r"""(() => {
  const ta = document.querySelector('textarea[data-insp-path*="InputbarCore"]')
        || Array.from(document.querySelectorAll('textarea')).find(t => t.getBoundingClientRect().height > 20);
  if (!ta) return { found: false };
  const r = ta.getBoundingClientRect();
  for (let fx = 0.05; fx <= 0.95; fx += 0.05) {
    for (let fy = 0.2; fy <= 0.8; fy += 0.3) {
      const x = r.x + r.width * fx, y = r.y + r.height * fy;
      if (document.elementFromPoint(x, y) === ta) return { found: true, x, y };
    }
  }
  return { found: true, x: null, y: null };
})()"""

ACTIVATE_JS = r"""(() => { const st = window.store.getState(); const c = st.runtime.chat;
  if (c.activeSessionIdMap[c.activeAgentId] === __SID__) return 'already';
  window.store.dispatch({ type: 'runtime/setActiveSessionIdAction',
    payload: { agentId: c.activeAgentId, sessionId: __SID__ } });
  return 'dispatched'; })()"""

TA_VALUE_JS = "(() => { const ta = document.querySelector('textarea[data-insp-path*=\"InputbarCore\"]'); return ta ? ta.value : null; })()"

BLOCK_STATUS_JS = r"""(() => {
  const st = window.store.getState();
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent' && b.createdAt && Date.parse(b.createdAt) > __T0__) {
      out.push({ id: b.id, status: b.status, childSessionId: b.childSessionId || null,
                 childKernelSessionId: (b.metadata && b.metadata.childKernelSessionId) || null });
    }
  }
  return out;
})()"""


def kernel_get(path, timeout=6):
    import urllib.request
    try:
        with urllib.request.urlopen(f"{CORE}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


def row2kernel_live():
    import sqlite3
    db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = list(c.execute("SELECT id, agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL"))
        c.close()
        return {r[0]: r[1] for r in rows}
    except Exception:  # noqa: BLE001
        return {}


def kernel_terminal_ts(kernel_id):
    d = kernel_get(f"/session/{kernel_id}/message")
    if not isinstance(d, list) or not d:
        return False
    info = (d[-1].get("info") or {})
    return bool(info.get("role") == "assistant" and (info.get("time") or {}).get("completed"))


async def cdp_type_text(cdp, text):
    """逐字符 char 事件（浏览器级 trusted 输入）。"""
    for ch in text:
        await cdp.send("Input.dispatchKeyEvent", {"type": "char", "text": ch})
        await asyncio.sleep(0.008)


async def main():
    doc = {"case": "e6c_s8_frames", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "evidence": [], "overall": None}
    evd = doc["evidence"]
    sc = {}
    async with connect_page() as cdp:
        sc["S1_connect"] = True
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        act = await cdp.eval_js(ACTIVATE_JS.replace("__SID__", json.dumps(CALIB_SID)))
        doc["activate"] = act
        await asyncio.sleep(5)
        hit = await cdp.eval_js(HIT_SCAN_JS)
        doc["hit"] = hit
        if not (hit.get("found") and hit.get("x") is not None):
            doc["verdict"] = "当前不可判定（textarea 无可命中点）"
            json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
            return doc
        # 物理聚焦 + 逐字符输入
        await cdp.send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": hit["x"], "y": hit["y"],
                                                    "button": "left", "clickCount": 1})
        await cdp.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": hit["x"], "y": hit["y"],
                                                    "button": "left", "clickCount": 1})
        await asyncio.sleep(0.5)
        await cdp_type_text(cdp, PROMPT)
        await asyncio.sleep(0.5)
        v = await cdp.eval_js(TA_VALUE_JS)
        doc["textarea_has_needle"] = bool(v and NEEDLE in v)
        sc["S_ta_value"] = doc["textarea_has_needle"]
        if not sc["S_ta_value"]:
            doc["verdict"] = "当前不可判定（CDP char 输入未落入 textarea）"
            json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
            return doc

        # Tracing.start → Enter 发送 → 采帧窗
        collected = []
        q = cdp.listen("Tracing.dataCollected")
        await cdp.send("Tracing.start", {"categories": TRACE_CATEGORIES,
                                         "transferMode": "ReportEvents",
                                         "options": "sampling-frequency=10000"}, timeout=15)
        collector = asyncio.ensure_future(_collect(q, collected))
        t_send = time.time()
        await cdp.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                                  "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        await cdp.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                                  "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        doc["t_send"] = t_send

        child = None
        t_kernel_terminal = None
        t_block_terminal = None
        status_seq = []
        t0 = time.time()
        while time.time() - t0 < TRACE_WINDOW_S:
            await asyncio.sleep(4)
            el = time.time() - t0
            if child is None and el > 8:
                ss = kernel_get("/session")
                if isinstance(ss, list):
                    pk = None
                    for s in reversed([s for s in ss if not s.get("parentID")
                                       and (s.get("time") or {}).get("created", 0) > (t_send - 3600) * 1000]):
                        d = kernel_get(f"/session/{s['id']}/message")
                        if isinstance(d, list) and any(NEEDLE in json.dumps(m, ensure_ascii=False) for m in d):
                            pk = s["id"]
                            doc["needle_kernel"] = True
                            doc["parent_kernel"] = pk
                            break
                    if pk:
                        kids = [s for s in ss if s.get("parentID") == pk
                                and (s.get("time") or {}).get("created", 0) > (t_send - 10) * 1000]
                        if kids:
                            child = kids[-1]["id"]
                            doc["child_kernel"] = child
            if child and t_kernel_terminal is None and kernel_terminal_ts(child):
                t_kernel_terminal = time.time()
            if child:
                blks = await cdp.eval_js(BLOCK_STATUS_JS.replace("__T0__", str(int((t_send - 10) * 1000))))
                r2k = row2kernel_live()
                mine = [b for b in (blks or []) if b.get("childKernelSessionId") == child
                        or (b.get("childSessionId") and r2k.get(b["childSessionId"]) == child)]
                if mine:
                    stn = mine[-1].get("status")
                    if stn and (not status_seq or status_seq[-1][1] != stn):
                        status_seq.append([round(time.time() - t_send, 2), stn])
                    if stn in ("done", "failed", "success", "error") and t_block_terminal is None:
                        t_block_terminal = time.time()
            if t_block_terminal is not None and time.time() - t0 > 20:
                break

        doc["needle_kernel"] = bool(doc.get("needle_kernel"))
        doc["status_seq"] = status_seq
        if t_kernel_terminal and t_block_terminal:
            doc["calib_sample"] = {"L_prop_s": round(t_block_terminal - t_kernel_terminal, 2)}

        qc = cdp.listen("Tracing.tracingComplete")
        tracing_complete = None
        try:
            await cdp.send("Tracing.end", timeout=15)
            tracing_complete = await cdp.wait_event(qc, timeout=120,
                                                    heartbeat_msg="waiting tracingComplete")
        except Exception as e:  # noqa: BLE001
            tracing_complete = {"err": str(e)[:150]}
        finally:
            cdp.unlisten("Tracing.tracingComplete", qc)
        collector.cancel()
        try:
            await collector
        except asyncio.CancelledError:
            pass
        cdp.unlisten("Tracing.dataCollected", q)
        while not q.empty():
            collected.extend(q.get_nowait().get("value", []))

        buckets, cat_dist = extract_frames(collected)
        pseudo = {"frames_by_type": {k: v for k, v in buckets.items() if v}}
        presented = pick_presented_frames(pseudo)
        doc["frames"] = {"presented": presented.get("count"),
                         "counts": {k: len(v) for k, v in buckets.items() if v},
                         "dataLoss": (tracing_complete or {}).get("dataLossOccurred"),
                         "tracing_complete": tracing_complete,
                         "total_events": len(collected),
                         "cat_dist_top": sorted(cat_dist.items(), key=lambda kv: -kv[1])[:8]}
        sc["S_inject"] = doc["needle_kernel"]
        sc["S8_frames_positive"] = bool((doc["frames"]["presented"] or 0) > 0
                                        and not doc["frames"]["dataLoss"])
        doc["instrument_selfcheck"] = sc
        if not (sc["S1_connect"] and sc["S_ta_value"] and sc["S_inject"] and sc["S8_frames_positive"]):
            doc["verdict"] = "当前不可判定（器械自检未过）"
            json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
            return doc

        g = record(evd, "①GREEN(S8 帧轴·delegation 活动窗送显帧>0)",
                   [("presented>0", doc["frames"]["presented"] > 0),
                    ("dataLoss 非真", not doc["frames"]["dataLoss"])],
                   key_numbers={"presented": doc["frames"]["presented"],
                                "total_events": doc["frames"]["total_events"],
                                "counts": doc["frames"]["counts"]})
        rC = expect_assert(
            lambda: _assert(doc["frames"]["presented"] == 0, "counterfactual held: 帧数==0"),
            "②RED反事实(断言S8帧数==0)", evd)
        doc["i8_steps"] = {"1_green": bool(g), "2_red": bool(rC)}
        doc["overall"] = bool(g and rC)
        doc["verdict"] = "GREEN" if doc["overall"] else "见分项"
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps({k: d.get(k) for k in ("overall", "verdict", "frames", "calib_sample",
                                            "instrument_selfcheck", "needle_kernel", "child_kernel",
                                            "status_seq")}, ensure_ascii=False, indent=1))
