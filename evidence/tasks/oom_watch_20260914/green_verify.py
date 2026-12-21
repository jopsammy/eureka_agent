# -*- coding: utf-8 -*-
"""OOM 收口（2026-09-14）：绿侧验证驱动

判据（变更文档 §6.5）：
- measure 条目数有界（< 10,000，含 5s 检查余量）；
- 渲染进程堆有界（不越 OOM 边界）；
- 面板展开期不再崩溃；
- 守卫清理动作可审计（console.warn 计数自洽）；
- 对照红侧：条目无界（98,028 且递增）、堆 2.7GB、5 分钟内 OOM。

用法：python green_verify.py [展开后面板采样秒数，缺省 300]
输出：green_verify.log + green_verify.json
"""
import asyncio
import json
import os
import sys
import time
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(OUT_DIR, "green_verify.log")
JSON_OUT = os.path.join(OUT_DIR, "green_verify.json")

RECORDER_JS = r"""
(function () {
  if (window.__warnLog) return 'already';
  window.__warnLog = [];
  var ow = console.warn.bind(console);
  console.warn = function () {
    try {
      window.__warnLog.push(Array.prototype.map.call(arguments, function (a) { return String(a); }).join(' ').slice(0, 200));
      if (window.__warnLog.length > 60) window.__warnLog.shift();
    } catch (e) {}
    return ow.apply(null, arguments);
  };
  return 'installed';
})()
"""

SAMPLE_JS = r"""
(function () {
  var m = performance.getEntriesByType('measure');
  var warns = (window.__warnLog || []).filter(function (s) { return s.indexOf('[oom-guard]') >= 0; });
  return JSON.stringify({
    measures: m.length,
    heapMB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
    guardWarns: warns.length,
    lastGuardWarn: warns.length ? warns[warns.length - 1] : null,
    panelOpen: !!document.querySelector('[data-testid="ide-panel"]'),
    domNodes: document.getElementsByTagName('*').length
  });
})()
"""

GO_AGENTS_JS = r"""
(function () {
  var cands = Array.prototype.slice.call(document.querySelectorAll('div,a,button,li,span'))
    .filter(function (e) { return (e.innerText || '').trim() === '智能体' && e.children.length === 0; });
  if (!cands.length) return JSON.stringify({ ok: false, reason: 'agent-nav-not-found' });
  cands[cands.length - 1].click();
  return JSON.stringify({ ok: true });
})()
"""

TOGGLE_JS = r"""
(function () {
  var b = document.querySelector('[data-testid="ide-panel-toggle"]');
  if (!b) return JSON.stringify({ ok: false, reason: 'toggle-not-found' });
  b.click();
  return JSON.stringify({ ok: true });
})()
"""


def log(line):
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    dur = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None, ping_interval=20) as ws:
        n = 0

        async def call(method, params=None):
            nonlocal n
            n += 1
            mid = n
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == mid:
                    return r

        async def ev(expr):
            r = await call("Runtime.evaluate", {"expression": expr, "returnByValue": True})
            return ((r.get("result") or {}).get("result") or {}).get("value")

        log(f"=== green_verify start {time.strftime('%H:%M:%S')} ===")
        log(f"recorder: {await ev(RECORDER_JS)}")

        samples = []

        async def sample(tag):
            v = await ev(SAMPLE_JS)
            rec = {"tag": tag, "ts": time.strftime("%H:%M:%S")}
            try:
                rec.update(json.loads(v))
            except Exception:
                rec["raw"] = v
            samples.append(rec)
            log(f"  [{tag}] {json.dumps(rec, ensure_ascii=False)}")

        log("--- 阶段1：面板折叠基线 60s ---")
        for i in range(4):
            await sample(f"baseline+{i*15}s")
            await asyncio.sleep(15)

        log("--- 阶段2：展开 IDE 面板 ---")
        log(f"nav: {await ev(GO_AGENTS_JS)}")
        await asyncio.sleep(4)
        log(f"toggle: {await ev(TOGGLE_JS)}")

        log(f"--- 阶段3：展开后采样 {dur}s ---")
        spent = 0
        while spent < dur:
            await asyncio.sleep(20)
            spent += 20
            await sample(f"open+{spent}s")
            if not samples[-1].get("panelOpen"):
                log("  !! 面板已不在挂载态（可能已崩溃/被折叠）")

        with open(JSON_OUT, "w", encoding="utf-8") as f:
            json.dump(samples, f, ensure_ascii=False, indent=1)
        log(f"=== green_verify end {time.strftime('%H:%M:%S')} -> {JSON_OUT} ===")


if __name__ == "__main__":
    asyncio.run(main())
