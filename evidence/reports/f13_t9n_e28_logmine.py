# -*- coding: utf-8 -*-
"""E28 取证辅助：bridge.log 人类活测现场段挖掘 + round1 会话消息全文采样。

1) bridge.log 按本地时间窗 2026-09-29 13:20~13:35 提取治理/subagent 相关行
   （人类活测现场 = .anchors/ mtime 13:26/13:32 + DB Homura 行 13:25:39/13:26:03/13:32:36）
2) CDP 采 round1 会话（session_1790669713319_9h5xmwuto）消息全文——看 agent 第 1 轮
   到底回了什么（为何没触发 homura）
产出：evidence/T9N/e28/logmine_round1.json
"""
import asyncio
import io
import json
import re
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
BRIDGE_LOG = Path(r"d:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log")
OUT = Path(r"d:\eureka_agent\evidence\T9N\e28\logmine_round1.json")
SESS = "session_1790669713319_9h5xmwuto"

HIT = ("subagent", "Subagent", "homura", "Homura", "probe", "spawn",
       "session.created", "WARN", "ERROR", "降级", "governance", "治理", "anchor", "checkpoint")


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def sample_msgs():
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

        js = """
(() => {
  const topicId = 'agent-session:' + %s;
  if (!window.store) return { noStore: true };
  const s = window.store.getState();
  const ids = (s.messages.messageIdsByTopic || {})[topicId] || [];
  return ids.map(id => {
    const m = (s.messages.entities || {})[id] || {};
    const blocks = (m.blocks || []).map(bid => (s.messages.blockEntities || {})[bid] || {});
    const texts = blocks.map(b => {
      if (typeof b.content === 'string') return b.content;
      if (b.content && typeof b.content === 'object') return JSON.stringify(b.content).slice(0, 600);
      return '';
    }).filter(Boolean);
    return { role: m.role, status: m.status, text: texts.join('\\n').slice(0, 1500) };
  });
})()
""" % json.dumps(SESS)
        return await ev(js)


def mine_log():
    """提取时间窗内命中行 + 首个时间戳格式样例。"""
    hits = []
    ts_sample = None
    with io.open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh, 1):
            if ts_sample is None and i > 100:
                ts_sample = line[:80]
            # 时间窗过滤：本地 13:2x~13:3x（日志时间戳格式先粗匹配 13:2 / 13:3）
            if len(hits) < 400:
                in_window = False
                for pat in ("2026-09-29 13:2", "2026-09-29 13:3", "[29/09/2026 13:2", "29/09/2026 13:2"):
                    if pat in line:
                        in_window = True
                        break
                if in_window and any(p in line for p in HIT):
                    hits.append({"line": i, "text": line.rstrip()[-1200:]})
    return {"ts_sample": ts_sample, "n": len(hits), "hits": hits[:200]}


def main():
    out = {"t": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["log_mine"] = mine_log()
    try:
        out["msgs"] = asyncio.run(sample_msgs())
    except Exception as exc:  # noqa: BLE001
        out["msgs_error"] = f"{type(exc).__name__}: {exc}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "log_hits_n": out["log_mine"]["n"],
        "ts_sample": out["log_mine"]["ts_sample"],
        "first_hits": [h["text"][:160] for h in out["log_mine"]["hits"][:10]],
        "msgs_roles": [(m.get("role"), m.get("status")) for m in out.get("msgs") or [] if isinstance(m, dict)],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
