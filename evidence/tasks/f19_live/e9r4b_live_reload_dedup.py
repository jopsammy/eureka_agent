# -*- coding: utf-8 -*-
"""e9r4b live：reload → 重开主视图 ⇒ restore 重复落库收口复核（F19 R4b）。

场景（§5.6-5 live 实证形态）：主视图 topic `agent-session:session_1791298543056_f6x9tf1xm`
下 child `session_1791298564612_iceaqi15p` 在 Dexie message_blocks 有重复行。
本探针：CDP reload（器械自检：timeOrigin 变 + nav=reload）→ 重开主视图（触发
restoreDelegationBlocksForView 补产帧）→ 读 Dexie 行数/行 id + store 面 + DOM 锚。

判据：
- 不增行：childCount_after <= childCount_before；第二循环不再增长（稳定）；
- 确定性键：若落新行 ⇒ id == blk_subagent_<child>；legacy 重复行被同身份收敛清除；
- 器械自检：reload 确发生；目标锚点命中 > 0（会话条目/委派块）；restore 确发射
  （主进程日志 view delegation restore emitted 时间戳 ≥ 本轮起点——观测动作发生性断言）。

零 dev 进程操作（只读观察 + 产品行为驱动）；CDP 经 cdp_lock 串行。
"""
import asyncio
import glob
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e5_case_lib import ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import GET_ACTIVE_JS, prepare  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

STAMP = time.strftime("%Y%m%d_%H%M%S")
OUT = os.path.join(HERE, f"e9r4b_live_reload_dedup_{STAMP}.json")
SID_MAIN = "session_1791298543056_f6x9tf1xm"
CHILD = "session_1791298564612_iceaqi15p"
TOPIC = f"agent-session:{SID_MAIN}"
DET_ID = f"blk_subagent_{CHILD}"
LOG_DIR = os.path.expandvars(r"%APPDATA%\CherryStudioDev\logs")

RELOAD_STATE_JS = r"""(() => ({
  t: performance.timeOrigin,
  nav: (performance.getEntriesByType('navigation')[0] || {}).type || 'unknown',
}))()"""

DEXIE_JS = r"""(async () => {
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name); rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  const dbx = await open('CherryStudio');
  const all = await new Promise((res, rej) => {
    const rq = dbx.transaction('message_blocks', 'readonly').objectStore('message_blocks').getAll();
    rq.onsuccess = () => res(rq.result || []); rq.onerror = () => rej(rq.error);
  });
  const topicRows = all.filter(b => b.type === 'subagent' && b.metadata && b.metadata.topicId === __TOPIC__);
  const childRows = topicRows.filter(b => b.childSessionId === __CHILD__);
  return {
    ok: true,
    topicCount: topicRows.length,
    childCount: childRows.length,
    childRows: childRows.map(b => ({ id: b.id, status: b.status, messageId: b.messageId || null })),
  };
})()"""

STORE_JS = r"""(() => {
  const st = window.store.getState();
  const blocks = Object.values(st.messageBlocks.entities || {}).filter(
    b => b && b.type === 'subagent' && b.childSessionId === __CHILD__);
  return { n: blocks.length, ids: blocks.map(b => b.id), statuses: blocks.map(b => b.status) };
})()"""

DOM_JS = r"""(() => ({
  delegated_blocks: document.querySelectorAll('[data-gov-block="delegated-block"]').length,
  delegation_entries: document.querySelectorAll('[data-delegation-role]').length,
}))()"""

FIND_SESSION_JS_TMPL = r"""(() => {
  const sid = __SID__;
  const sel = '[data-rfd-drag-handle-draggable-id="' + sid + '"]';
  if (document.querySelector(sel)) return { found: true };
  const sc = document.querySelector('.sessions-tab .virtual-scroller') ||
             document.querySelector('.virtual-scroller') ||
             Array.from(document.querySelectorAll('div'))
               .filter(d => d.scrollHeight > d.clientHeight + 200)
               .sort((a, b) => b.scrollHeight - a.scrollHeight)[0] || null;
  if (!sc) return { found: false, why: 'no scroller' };
  sc.scrollTop = 0;
  return { found: !!document.querySelector(sel), st: Math.round(sc.scrollTop), sh: sc.scrollHeight };
})()"""


def scan_restore_log(since_epoch: float) -> dict:
    """主进程日志中本轮起点后的 'view delegation restore emitted' 行（观测动作发生性）。"""
    hits = []
    try:
        files = sorted(glob.glob(os.path.join(LOG_DIR, "app.2026-*.log")), key=os.path.getmtime)[-4:]
        for path in files:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if "view delegation restore emitted" not in line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:  # noqa: BLE001
                        continue
                    ts = obj.get("timestamp", "")
                    hits.append({"file": os.path.basename(path), "timestamp": ts,
                                 "cherrySessionId": (obj.get("cherrySessionId")
                                                     or (obj.get("data") or {}).get("cherrySessionId"))})
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:160], "hits": hits}
    # 时间戳字符串同日可比（YYYY-MM-DD HH:MM:SS）；取本轮起点字符串过滤
    start_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(since_epoch))
    fresh = [h for h in hits if (h.get("timestamp") or "") >= start_str]
    return {"total_seen": len(hits), "fresh": fresh[-6:], "fresh_n": len(fresh)}


async def activate(page, sid):
    cur = await ev(page, GET_ACTIVE_JS)
    if cur.get("sessionId") == sid:
        return {"ok": True, "via": "already"}
    for _ in range(3):
        r = await ev(page, FIND_SESSION_JS_TMPL.replace("__SID__", json.dumps(sid)))
        if r.get("found"):
            break
        await asyncio.sleep(1.0)
    try:
        loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{sid}"]').first
        await loc.click(timeout=10000)
        for _ in range(20):
            cur = await ev(page, GET_ACTIVE_JS)
            if cur.get("sessionId") == sid:
                return {"ok": True, "via": "click"}
            await asyncio.sleep(0.5)
        return {"ok": False, "err": "active session not switched"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {e}"[:200]}


async def dexie_read(page):
    try:
        return await ev(page, DEXIE_JS.replace("__TOPIC__", json.dumps(TOPIC)).replace("__CHILD__", json.dumps(CHILD)),
                        timeout_ms=20000)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": str(e)[:160]}


async def one_cycle(page, doc, tag: str, force_resubscribe: bool = False) -> dict:
    """一轮：reload → 重开主视图 → 等待补产/收敛 → 三面读。

    force_resubscribe：主进程 activeSubscriptions 为**进程生命周期**（sessionStreamIpc.ts:44
    已订阅即早退，不再补产）——reload 不重置它，第二循环主动 unsubscribe→subscribe 重放
    「订阅即补产」触发链（与视图重开同机制），使第二轮仍有一次真实 restore 发射。
    """
    cyc = {"tag": tag, "started_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    before = await ev(page, RELOAD_STATE_JS)
    cyc["before_dexie"] = await dexie_read(page)
    await page.reload()
    await asyncio.sleep(7)
    after = await ev(page, RELOAD_STATE_JS)
    cyc["reload_selfcheck"] = {
        "timeOrigin_changed": bool(before.get("t") and after.get("t") and after["t"] != before["t"]),
        "nav_type": after.get("nav"),
    }
    await prepare(page, require_target_session=False)
    await asyncio.sleep(1)
    cyc["activate"] = await activate(page, SID_MAIN)
    if force_resubscribe:
        try:
            u = await ev(page, f"window.api.agentSessionStream.unsubscribe({json.dumps(SID_MAIN)})")
            await asyncio.sleep(0.5)
            s = await ev(page, f"window.api.agentSessionStream.subscribe({json.dumps(SID_MAIN)})")
            cyc["resub"] = {"unsubscribe": u, "subscribe": s}
        except Exception as e:  # noqa: BLE001
            cyc["resub"] = {"err": f"{type(e).__name__}: {e}"[:160]}
    await asyncio.sleep(9)  # 补产帧 + C4 对账 + 收敛窗口（实测 restore 即时、回填 <2s；9s 富余）
    cyc["after_dexie"] = await dexie_read(page)
    try:
        cyc["after_store"] = await ev(page, STORE_JS.replace("__CHILD__", json.dumps(CHILD)), timeout_ms=15000)
    except Exception as e:  # noqa: BLE001
        cyc["after_store"] = {"err": str(e)[:160]}
    try:
        cyc["dom"] = await ev(page, DOM_JS, timeout_ms=15000)
    except Exception as e:  # noqa: BLE001
        cyc["dom"] = {"err": str(e)[:160]}
    cyc["restore_log"] = scan_restore_log(time.mktime(time.strptime(cyc["started_at"], "%Y-%m-%d %H:%M:%S")))
    return cyc


async def main():
    doc = {"case": "e9r4b_live_reload_dedup", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "ids": {"sid_main": SID_MAIN, "child": CHILD, "topic": TOPIC, "deterministic_id": DET_ID},
           "instrument_selfcheck": {}, "verdicts": {}}
    sc = doc["instrument_selfcheck"]
    async with cdp_lock("f19-e9r4b-live-dedup", expected_seconds=600):
        async with pw_connect() as w:
            page = w.page
            sc["S1_connect"] = True
            doc["env_window"] = ensure_dev_window_visible()
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                doc["verdicts"]["preflight"] = f"不可判定：{st.get('reason')}"
                return doc
            doc["cycle1"] = await one_cycle(page, doc, "cycle1", force_resubscribe=True)
            doc["cycle2"] = await one_cycle(page, doc, "cycle2", force_resubscribe=True)

    c1, c2 = doc.get("cycle1", {}), doc.get("cycle2", {})
    b1 = (c1.get("before_dexie") or {}).get("childCount")
    a1 = (c1.get("after_dexie") or {}).get("childCount")
    a2 = (c2.get("after_dexie") or {}).get("childCount")
    ids1 = [r.get("id") for r in (c1.get("after_dexie") or {}).get("childRows") or []]
    ids2 = [r.get("id") for r in (c2.get("after_dexie") or {}).get("childRows") or []]
    sc["S_reload_c1"] = bool((c1.get("reload_selfcheck") or {}).get("timeOrigin_changed")
                             and (c1.get("reload_selfcheck") or {}).get("nav_type") == "reload")
    sc["S_reload_c2"] = bool((c2.get("reload_selfcheck") or {}).get("timeOrigin_changed")
                             and (c2.get("reload_selfcheck") or {}).get("nav_type") == "reload")
    fresh1 = (c1.get("restore_log") or {}).get("fresh") or []
    fresh2 = (c2.get("restore_log") or {}).get("fresh") or []
    sc["S_restore_emitted_c1"] = any(h.get("cherrySessionId") == SID_MAIN for h in fresh1)
    sc["S_restore_emitted_c2"] = any(h.get("cherrySessionId") == SID_MAIN for h in fresh2)
    sc["S_resub_c2"] = isinstance(c2.get("resub"), dict) and "err" not in c2.get("resub", {})
    sc["S_anchor_c1"] = int((c1.get("dom") or {}).get("delegated_blocks") or 0) > 0
    sc["S_dexie_read_ok"] = bool((c1.get("before_dexie") or {}).get("ok") and (c1.get("after_dexie") or {}).get("ok")
                                 and (c2.get("after_dexie") or {}).get("ok"))
    doc["verdicts"]["no_growth_c1"] = (b1 is not None and a1 is not None and a1 <= b1)
    doc["verdicts"]["stable_c2"] = (a1 is not None and a2 is not None and a2 <= a1)
    doc["verdicts"]["deterministic_id"] = (DET_ID in ids1 or DET_ID in ids2)
    doc["verdicts"]["legacy_converged_c1"] = (a1 == 1 and ids1 == [DET_ID])
    doc["verdicts"]["observed_rows"] = {"before_c1": (c1.get("before_dexie") or {}).get("childRows"),
                                        "after_c1": (c1.get("after_dexie") or {}).get("childRows"),
                                        "after_c2": (c2.get("after_dexie") or {}).get("childRows")}
    ok_self = all(sc.get(k) for k in ("S1_connect", "S_reload_c1", "S_reload_c2", "S_restore_emitted_c1",
                                      "S_restore_emitted_c2", "S_resub_c2", "S_anchor_c1", "S_dexie_read_ok"))
    if not ok_self:
        doc["verdicts"]["R4b_live"] = "当前不可判定（器械自检未过）"
    elif doc["verdicts"]["no_growth_c1"] and doc["verdicts"]["stable_c2"] and doc["verdicts"]["deterministic_id"]:
        doc["verdicts"]["R4b_live"] = "PASS"
    else:
        doc["verdicts"]["R4b_live"] = "FAIL"
    doc["ts_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    json.dump(d, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    print(json.dumps({"selfcheck": d.get("instrument_selfcheck"),
                      "verdicts": d.get("verdicts")}, ensure_ascii=False, indent=1))
