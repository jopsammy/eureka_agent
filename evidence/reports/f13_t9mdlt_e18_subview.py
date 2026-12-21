# -*- coding: utf-8 -*-
"""f13 E18 通道B 判据④补充：子会话只读视图 anomalies（重复轮/重复思考条/残留呼吸点）。"""
import asyncio
import json
import sys
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e18_subview.json")


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


# T9-I v2 anomalies 探针核心（thinking 双块 / PROCESSING 残留 / 全 agent-session topic 扫描）
JS = r"""
(() => {
  if (!window.store) return { storeAbsent: true };
  const s = window.store.getState();
  const byTopic = s.messages.messageIdsByTopic || {};
  const anomalies = { processingMessages: [], thinkingBlockSamples: [], uuidEntities: [] };
  const summary = {};
  for (const [t, ids] of Object.entries(byTopic)) {
    if (!t.startsWith('agent-session:') || !ids || ids.length === 0) continue;
    const msgs = ids.map(id => (s.messages.entities || {})[id]).filter(Boolean);
    summary[t.slice(-30)] = { n: msgs.length,
      user: msgs.filter(m => m.role === 'user').length,
      assistant: msgs.filter(m => m.role === 'assistant').length };
    for (const m of msgs) {
      if (String(m.status || '').toUpperCase() === 'PROCESSING') anomalies.processingMessages.push({ topic: t.slice(-24), id: m.id });
      if (m.role === 'user' && /^[0-9a-f]{8}-/.test(m.id)) anomalies.uuidEntities.push({ topic: t.slice(-24), id: m.id });
      if (m.role === 'assistant') {
        const tb = (m.blocks || []).map(bid => (s.messageBlocks.entities || {})[bid]).filter(Boolean).filter(b => b.type === 'thinking');
        if (tb.length >= 2) anomalies.thinkingBlockSamples.push({ topic: t.slice(-24), msgId: m.id, count: tb.length });
      }
    }
  }
  return { topics: summary, anomalies };
})()
"""


async def main():
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), 90))
                if msg.get("id") == mid:
                    r = msg.get("result", {})
                    if r.get("exceptionDetails"):
                        return {"exc": "..." }
                    return r.get("result", {}).get("value")

        d = await ev(JS)
        Path(OUT).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        an = d.get("anomalies") or {}
        print("topics n:", len(d.get("topics") or {}))
        print("processing residue:", len(an.get("processingMessages") or []))
        print("thinking dup blocks:", len(an.get("thinkingBlockSamples") or []))
        print("uuid user entities:", len(an.get("uuidEntities") or []))
        print(json.dumps(an, ensure_ascii=False)[:500])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
