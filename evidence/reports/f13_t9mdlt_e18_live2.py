# -*- coding: utf-8 -*-
"""f13 E18 通道B v2：reload 清只读态 → 激活 → 发消息 → live 流尾采样（P1/P3/R3-1）。"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
AGENT = "agent_1786455138768_4d2dad0c"
SESS = "session_1790606941548_5csjslp80"
PROMPT = "请只输出这一行文本：E18-MDLT-COUNTERSIGN，不要做任何其他事。"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e18_live2.json")

samples = []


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

    async def call(self, method, params=None, timeout=90):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=120):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True, "timeout": timeout * 1000},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            return {"exc": json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:400]}
        return res.get("result", {}).get("value")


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

JS_SAMPLE = r"""
(async () => {
  const topicId = 'agent-session:' + %s;
  const readKmm = (filterTopic) => new Promise((resolve) => {
    const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);
    Promise.resolve(req).then(dbs => {
      const cherry = (dbs || []).find(d => (d.name || '').includes('CherryStudio'));
      if (!cherry) { resolve(null); return; }
      const open = indexedDB.open(cherry.name);
      open.onsuccess = () => {
        const db = open.result;
        if (![...db.objectStoreNames].includes('kernel_message_map')) { resolve(null); return; }
        const all = db.transaction(['kernel_message_map'], 'readonly').objectStore('kernel_message_map').getAll();
        all.onsuccess = () => {
          const rows = all.result || [];
          if (filterTopic === '__ALL__') {
            const byKernel = {};
            for (const r of rows) (byKernel[r.kernelMessageId] = byKernel[r.kernelMessageId] || []).push(r.cherryMessageId);
            resolve({ total: rows.length, dupGroups: Object.values(byKernel).filter(v => v.length > 1).length });
          } else {
            resolve(rows.filter(r => r.topicId === filterTopic)
              .map(r => ({ cherry: r.cherryMessageId, kernel: r.kernelMessageId, round: r.roundMessageId })));
          }
        };
        all.onerror = () => resolve(null);
      };
      open.onerror = () => resolve(null);
    }).catch(() => resolve(null));
  });
  const out = { topicId, ts: Date.now() };
  if (window.store) {
    const s = window.store.getState();
    const ids = (s.messages.messageIdsByTopic || {})[topicId] || [];
    out.msgs = ids.map(id => {
      const m = (s.messages.entities || {})[id] || {};
      return { id, role: m.role, status: m.status, blocksN: (m.blocks || []).length };
    });
    out.counts = { user: out.msgs.filter(m => m.role === 'user').length,
                   assistant: out.msgs.filter(m => m.role === 'assistant').length };
    out.processingResidue = out.msgs.filter(m => String(m.status || '').toUpperCase() === 'PROCESSING').map(m => ({ id: m.id, role: m.role }));
    out.uuidFormIds = out.msgs.filter(m => /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(m.id)).map(m => ({ id: m.id, role: m.role }));
  } else out.storeAbsent = true;
  out.kmmTopic = await readKmm(topicId);
  out.kmmGlobal = await readKmm('__ALL__');
  return out;
})()
"""

JS_SEND = r"""
(async () => {
  const shell = document.querySelector('[data-testid="agent-session-inputbar-shell"]');
  if (!shell) return { ok: false, step: 'no-shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok: false, step: 'no-textarea' };
  ta.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, %s);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  await new Promise(r => setTimeout(r, 400));
  ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true }));
  await new Promise(r => setTimeout(r, 600));
  return { ok: true, valueAfter: ta.value.length };
})()
"""


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


async def main():
    result = {"probe": "e18_live_v2", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "session": SESS}
    sample_js = JS_SAMPLE % json.dumps(SESS)
    async with Cdp() as cdp:
        # 0) reload 清只读态
        await cdp.eval("location.reload()")
        await asyncio.sleep(8)
        # 导航 + 激活
        await cdp.eval("location.hash = '#/agents'")
        await asyncio.sleep(3)
        await cdp.eval(JS_ACTIVATE % (AGENT, AGENT, SESS))
        await asyncio.sleep(2.5)

        # 输入框活性门
        shell = await cdp.eval("document.querySelectorAll('[data-testid=\"agent-session-inputbar-shell\"]').length")
        stamp("S0_shell_present", {"n": shell})

        s0 = await cdp.eval(sample_js, timeout=30)
        stamp("S0_baseline", s0)

        # 1) 发消息
        send = await cdp.eval(JS_SEND % json.dumps(PROMPT), timeout=25)
        stamp("T1_send", send)

        # 2) live 轮询（75s 上限）
        t0 = time.time()
        settled = None
        trace = []
        while time.time() - t0 < 75:
            s = await cdp.eval(sample_js, timeout=30)
            trace.append({"t": round(time.time() - t0, 1), "counts": s.get("counts"),
                          "processingN": len(s.get("processingResidue") or []),
                          "uuidN": len(s.get("uuidFormIds") or [])})
            msgs = s.get("msgs") or []
            asst = [m for m in msgs if m.get("role") == "assistant"]
            if asst and all(str(m.get("status") or "").upper() not in ("PROCESSING", "") for m in asst) and \
               any(m.get("role") == "user" for m in msgs):
                settled = {"t": round(time.time() - t0, 1), "sample": s}
                break
            await asyncio.sleep(2)
        stamp("T2_live_settled", settled if settled else {"timeout": True})
        stamp("T2_trace_tail", {"n": len(trace), "tail": trace[-10:]})

        # 3) 流尾终采样
        await asyncio.sleep(1.5)
        sf = await cdp.eval(sample_js, timeout=30)
        stamp("T3_final", sf)

    Path(OUT).write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        if s["phase"] == "T2_trace_tail":
            print(f"[{s['phase']}] tail={json.dumps(d.get('tail'), ensure_ascii=False)}")
        else:
            keep = {k: d.get(k) for k in ("n", "ok", "step", "valueAfter", "timeout", "t", "counts",
                                          "processingResidue", "uuidFormIds", "storeAbsent") if k in d}
            line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:260]}"
            if d.get("msgs") is not None:
                line += f"\n    msgs={json.dumps(d['msgs'], ensure_ascii=False)[:500]}"
            if d.get("kmmTopic") is not None:
                line += f"\n    kmmTopic={json.dumps(d['kmmTopic'], ensure_ascii=False)[:500]}"
            if d.get("kmmGlobal") is not None:
                line += f" kmmGlobal={json.dumps(d['kmmGlobal'], ensure_ascii=False)}"
            print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
