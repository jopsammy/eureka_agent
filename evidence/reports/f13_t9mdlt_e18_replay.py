# -*- coding: utf-8 -*-
"""f13 E18 通道B 回放对照 + kmm diff：reload 重进会话 → 零双实体判定 + P2 双 stub 组归属。"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
BRIDGE = "http://127.0.0.1:8770"
AGENT = "agent_1786455138768_4d2dad0c"
SESS = "session_1790606941548_5csjslp80"
KERNEL = "ses_f17d06d98ffe609YLIvTzWTy8e"  # recon4：该 cherry 会话的核 id
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e18_replay.json")

samples = []


def kernel_truth():
    try:
        r = requests.get(f"{BRIDGE}/api/session/{KERNEL}/message", timeout=30)
        data = (r.json() or {}).get("data")
        if not isinstance(data, list):
            return {"error": "data 非列表"}
        return {"n": len(data),
                "users": [x.get("id") for x in data if isinstance(x, dict) and (x.get("type") or x.get("role")) == "user"],
                "assistants": [x.get("id") for x in data if isinstance(x, dict) and (x.get("type") or x.get("role")) == "assistant"]}
    except Exception as e:
        return {"error": repr(e)[:200]}


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def eval(self, expr, timeout=120):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                       "params": {"expression": expr, "awaitPromise": True, "returnByValue": True,
                                                  "timeout": timeout * 1000}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout + 15))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(str(msg["error"]))
                r = msg.get("result", {})
                if r.get("exceptionDetails"):
                    return {"exc": json.dumps(r.get("exceptionDetails"), ensure_ascii=False)[:400]}
                return r.get("result", {}).get("value")


JS_ACTIVATE = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " let store = null;"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null); if (s) { store = s; break; } }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); }"
    " if (!store) return { ok: false };"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: true }; })()"
)

JS_SAMPLE_ALL = r"""
(async () => {
  const topicId = 'agent-session:' + %s;
  const readKmmAll = () => new Promise((resolve) => {
    const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);
    Promise.resolve(req).then(dbs => {
      const cherry = (dbs || []).find(d => (d.name || '').includes('CherryStudio'));
      if (!cherry) { resolve([]); return; }
      const open = indexedDB.open(cherry.name);
      open.onsuccess = () => {
        const db = open.result;
        if (![...db.objectStoreNames].includes('kernel_message_map')) { resolve([]); return; }
        const all = db.transaction(['kernel_message_map'], 'readonly').objectStore('kernel_message_map').getAll();
        all.onsuccess = () => resolve((all.result || []).map(r => ({
          cherry: r.cherryMessageId, kernel: r.kernelMessageId, round: r.roundMessageId, topicId: r.topicId,
          updatedAt: r.updatedAt })));
        all.onerror = () => resolve([]);
      };
      open.onerror = () => resolve([]);
    }).catch(() => resolve([]));
  });
  const out = { topicId, ts: Date.now() };
  if (window.store) {
    const s = window.store.getState();
    const ids = (s.messages.messageIdsByTopic || {})[topicId] || [];
    out.msgs = ids.map(id => {
      const m = (s.messages.entities || {})[id] || {};
      return { id, role: m.role, status: m.status };
    });
    out.counts = { user: out.msgs.filter(m => m.role === 'user').length,
                   assistant: out.msgs.filter(m => m.role === 'assistant').length };
    out.uuidFormIds = out.msgs.filter(m => /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(m.id)).map(m => m.id);
    out.processingResidue = out.msgs.filter(m => String(m.status || '').toUpperCase() === 'PROCESSING').map(m => m.id);
  } else out.storeAbsent = true;
  out.kmmAll = await readKmmAll();
  return out;
})()
"""


async def main():
    result = {"probe": "e18_replay", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    # 核真值
    kt = kernel_truth()
    result["kernel_truth"] = kt

    async with Cdp() as cdp:
        # reload → 激活（触发 GetHistory 回放）
        await cdp.eval("location.reload()")
        await asyncio.sleep(8)
        await cdp.eval("location.hash = '#/agents'")
        await asyncio.sleep(3)
        await cdp.eval(JS_ACTIVATE % (AGENT, AGENT, SESS))
        # 回放窗口（GetHistory 经桥 → 核）
        await asyncio.sleep(5)
        s = await cdp.eval(JS_SAMPLE_ALL % json.dumps(SESS), timeout=40)
        result["replay"] = {k: s.get(k) for k in ("counts", "uuidFormIds", "processingResidue", "storeAbsent", "msgs")}
        # kmm 全库
        kmm_all = s.get("kmmAll") or []
        by_kernel = {}
        for r in kmm_all:
            by_kernel.setdefault(r["kernel"], []).append(r)
        dup_groups = {k: [x["cherry"] for x in v] for k, v in by_kernel.items() if len(v) > 1}
        # 本 topic 行
        topic_rows = [r for r in kmm_all if r.get("topicId") == "agent-session:" + SESS]
        # live 批（T1 前后）：本 topic 的 kmm 行 + 新 dup 组成员 topic
        result["kmm_analysis"] = {
            "total": len(kmm_all),
            "dupGroups": dup_groups,
            "dupGroupN": len(dup_groups),
            "topicRows": topic_rows,
            "dupTopicDistribution": {},
        }
        for k, stubs in dup_groups.items():
            topics = {x.get("topicId") for x in by_kernel[k]}
            result["kmm_analysis"]["dupTopicDistribution"][k[:24]] = sorted(str(t)[:40] for t in topics)

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("kernel_truth:", json.dumps(kt, ensure_ascii=False)[:300])
    rp = result["replay"]
    print("replay counts:", json.dumps(rp.get("counts")), "| uuid:", rp.get("uuidFormIds"), "| processing:", rp.get("processingResidue"))
    print("kmm:", json.dumps({k: result["kmm_analysis"][k] for k in ("total", "dupGroupN")}, ensure_ascii=False))
    print("topic rows n:", len(result["kmm_analysis"]["topicRows"]))
    print("dup groups:", json.dumps(result["kmm_analysis"]["dupGroups"], ensure_ascii=False)[:600])
    print("dup topic dist:", json.dumps(result["kmm_analysis"]["dupTopicDistribution"], ensure_ascii=False)[:500])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
