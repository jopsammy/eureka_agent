# -*- coding: utf-8 -*-
"""E28 取证辅助2：聚焦 13:24:30~13:35 治理现场 + 修正消息文本采集（blocks 经 messageBlocks）。"""
import asyncio
import io
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
BRIDGE_LOG = Path(r"d:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log")
OUT = Path(r"d:\eureka_agent\evidence\T9N\e28\logmine2.json")
SESS = "session_1790669713319_9h5xmwuto"

HIT = ("subagent", "Subagent", "homura", "Homura", "probe", "spawn", "session.created",
       "WARN", "ERROR", "降级", "governance", "治理", "anchor", "checkpoint", "已拉起", "spawn", "parent")


def mine_log():
    hits = []
    with io.open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh, 1):
            if "2026-09-29 13:2" not in line and "2026-09-29 13:3" not in line:
                continue
            # 跳过噪音：SSE 失败重连行 + checkpoint 对账循环行
            if "SSE 核订阅建立失败" in line:
                continue
            if "在 U1 日志中无记录" in line:
                continue
            if any(p in line for p in HIT):
                hits.append({"line": i, "text": line.rstrip()[-1400:]})
    return hits


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


JS_MSGS = """
(() => {
  const topicId = 'agent-session:' + %s;
  if (!window.store) return { noStore: true };
  const s = window.store.getState();
  const st = s.messages;
  const ids = (st.messageIdsByTopic || {})[topicId] || [];
  return ids.map(id => {
    const m = (st.entities || (st.messagesById) || {})[id] || {};
    let texts = [];
    const bks = m.blocks || m.blockIds || [];
    for (const bid of bks) {
      const b = (st.blockEntities || st.blocksById || {})[bid];
      if (!b) continue;
      if (typeof b.content === 'string') texts.push(b.content);
      else if (b.content && typeof b.content === 'object') {
        for (const v of Object.values(b.content)) {
          if (typeof v === 'string') texts.push(v);
        }
      }
    }
    return { role: m.role, status: m.status, keys: Object.keys(m).slice(0, 20),
             blockKeys: (st.blockEntities ? 'blockEntities' : (st.blocksById ? 'blocksById' : 'none')),
             text: texts.join(' | ').slice(0, 1800) };
  });
})()
"""


async def sample():
    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True,
                                                 "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    r = msg.get("result", {})
                    if r.get("exceptionDetails"):
                        return {"exc": json.dumps(r.get("exceptionDetails"), ensure_ascii=False)[:300]}
                    return r.get("result", {}).get("value")

        return await ev(JS_MSGS % json.dumps(SESS))


def main():
    out = {"t": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["log_hits"] = mine_log()
    try:
        out["msgs"] = asyncio.run(sample())
    except Exception as exc:  # noqa: BLE001
        out["msgs_error"] = f"{type(exc).__name__}: {exc}"
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"log_hits_n": len(out["log_hits"])}, ensure_ascii=False))
    for h in out["log_hits"][:50]:
        print(h["text"][:220])
    print("=== MSGS ===")
    for m in out.get("msgs") or []:
        if isinstance(m, dict):
            print("--", m.get("role"), m.get("status"), "| blockKeys:", m.get("blockKeys"))
            print((m.get("text") or "")[:900])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
