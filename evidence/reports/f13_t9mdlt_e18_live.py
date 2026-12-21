# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E18 通道B 主探针：新会话真实发消息 → live 流 → 流尾采样（P1/P3/R3-1）。

判据（i1_recon §四通道B + 变更档未闭合项）：
  P1/R1: live 发送后 user 消息 id 形态 = msg_*（rekey-on-echo 生效；修前 = uuid 残留）
  P3/R2: assistant 流尾 status=SUCCESS（onComplete 命中实体；修前 = PROCESSING 残留/呼吸点）
  R3-1: kmm 新增行含本会话（map 写路径正常态）+ 无同 kernel 双 stub 新增
  回放对照: 刷新重进后零双实体（第二步探针）
窗口标定（i1_recon §四）: status 收敛 5s = 流尾 flush + reducer + 渲染一帧 ≈ 亚秒 ×5；
  live 流总窗口 = 模型往返（flash 级短任务实测 <30s，安全 ×2 = 60s 上限）。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
AGENT = "agent_1786455138768_4d2dad0c"
SESS = "session_1790606941548_5csjslp80"  # 真用户行（source=user 无 mirror），New session 空会话
PROMPT = "请只输出这一行文本：E18-MDLT-COUNTERSIGN，不要做任何其他事。"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e18_live.json")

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

# store + kmm 采样（T9-I v2 探针核心复用）
JS_SAMPLE = r"""
(async () => {
  const topicId = 'agent-session:' + %s;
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
    // PROCESSING 残留 + uuid 形态
    out.processingResidue = out.msgs.filter(m => String(m.status || '').toUpperCase() === 'PROCESSING').map(m => ({ id: m.id, role: m.role }));
    out.uuidFormIds = out.msgs.filter(m => /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(m.id)).map(m => ({ id: m.id, role: m.role }));
  } else out.storeAbsent = true;
  // kmm 本 topic 行
  out.kmm = await new Promise((resolve) => {
    const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);
    Promise.resolve(req).then(dbs => {
      const cherry = (dbs || []).find(d => (d.name || '').includes('CherryStudio'));
      if (!cherry) { resolve([]); return; }
      const open = indexedDB.open(cherry.name);
      open.onsuccess = () => {
        const db = open.result;
        if (![...db.objectStoreNames].includes('kernel_message_map')) { resolve([]); return; }
        const all = db.transaction(['kernel_message_map'], 'readonly').objectStore('kernel_message_map').getAll();
        all.onsuccess = () => {
          const rows = (all.result || []).filter(r => r.topicId === topicId)
            .map(r => ({ cherry: r.cherryMessageId, kernel: r.kernelMessageId, round: r.roundMessageId }));
          // 同 kernel 双 stub 分组
          const byKernel = {};
          for (const r of rows) (byKernel[r.kernel] = byKernel[r.kernel] || []).push(r.cherry);
          const dup = Object.entries(byKernel).filter(([k, v]) => v.length > 1);
          resolve({ rows, totalTopicN: rows.length, dupStubGroups: dup.map(([k, v]) => ({ kernel: k, stubs: v })) });
        };
        all.onerror = () => resolve({ error: 'kmm-read' });
      };
      open.onerror = () => resolve({ error: 'open' });
    });
  });
  return out;
})()
"""

JS_INPUT_SEND = r"""
(async () => {
  const shell = document.querySelector('[data-testid="agent-session-inputbar-shell"]');
  if (!shell) return { ok: false, step: 'no-shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok: false, step: 'no-textarea' };
  ta.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, %s);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  await new Promise(r => setTimeout(r, 300));
  // 发送：Enter keydown（Inputbar 标准路径）
  ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', bubbles: true, cancelable: true }));
  return { ok: true, valueLen: ta.value.length };
})()
"""


def stamp(phase, data):
    samples.append({"phase": phase, "wall": time.strftime("%H:%M:%S"), "data": data})


async def main():
    result = {"probe": "e18_live", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "session": SESS, "prompt": PROMPT[:30] + "…"}
    sample_js = JS_SAMPLE % json.dumps(SESS)
    async with Cdp() as cdp:
        # 0) 激活 + 基线
        await cdp.eval(JS_ACTIVATE % (AGENT, AGENT, SESS))
        await asyncio.sleep(2)
        s0 = await cdp.eval(sample_js, timeout=30)
        stamp("S0_baseline", s0)

        # kmm 基线行数（全库 dup 组对照）
        kmm0 = await cdp.eval(
            "(async () => { return await new Promise((resolve) => {"
            " const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);"
            " Promise.resolve(req).then(dbs => { const cherry = (dbs||[]).find(d => (d.name||'').includes('CherryStudio'));"
            " if (!cherry) { resolve({total:0}); return; }"
            " const open = indexedDB.open(cherry.name);"
            " open.onsuccess = () => { const db = open.result;"
            "  const all = db.transaction(['kernel_message_map'],'readonly').objectStore('kernel_message_map').getAll();"
            "  all.onsuccess = () => { const rows = all.result || [];"
            "   const byKernel = {}; for (const r of rows) (byKernel[r.kernelMessageId] = byKernel[r.kernelMessageId] || []).push(r.cherryMessageId);"
            "   resolve({ total: rows.length, dupGroups: Object.values(byKernel).filter(v => v.length > 1).length }); };"
            "  all.onerror = () => resolve({error:'r'}); };"
            "  open.onerror = () => resolve({error:'o'}); });})() })()", timeout=30)
        stamp("S0_kmm_global", kmm0)

        # 1) 发消息
        send = await cdp.eval(JS_INPUT_SEND % json.dumps(PROMPT), timeout=20)
        stamp("T1_send", send)

        # 2) live 流轮询（60s 上限；每 2s 采样——流级观察 P2 尽力）
        t0 = time.time()
        settled = None
        live_trace = []
        while time.time() - t0 < 75:
            s = await cdp.eval(sample_js, timeout=30)
            live_trace.append({"t": round(time.time() - t0, 1),
                               "counts": s.get("counts"),
                               "processingN": len(s.get("processingResidue") or []),
                               "uuidN": len(s.get("uuidFormIds") or [])})
            msgs = s.get("msgs") or []
            asst = [m for m in msgs if m.role == "assistant"]
            # 流尾判据：assistant ≥1 且全部非 PROCESSING，且 user ≥1
            if asst and all(str(m.get("status") or "").upper() not in ("PROCESSING", "") for m in asst) and \
               any(m.get("role") == "user" for m in msgs):
                settled = {"t": round(time.time() - t0, 1), "sample": s}
                break
            await asyncio.sleep(2)
        stamp("T2_live_settled", settled if settled else {"timeout": True})
        stamp("T2_live_trace", {"n": len(live_trace), "trace": live_trace[-12:]})

        # 3) 流尾终采样（settle 1s 后）
        await asyncio.sleep(1.5)
        sf = await cdp.eval(sample_js, timeout=30)
        stamp("T3_final", sf)
        kmm1 = await cdp.eval(
            "(async () => { return await new Promise((resolve) => {"
            " const req = indexedDB.databases ? indexedDB.databases() : Promise.resolve([]);"
            " Promise.resolve(req).then(dbs => { const cherry = (dbs||[]).find(d => (d.name||'').includes('CherryStudio'));"
            " const open = indexedDB.open(cherry.name);"
            " open.onsuccess = () => { const db = open.result;"
            "  const all = db.transaction(['kernel_message_map'],'readonly').objectStore('kernel_message_map').getAll();"
            "  all.onsuccess = () => { const rows = all.result || [];"
            "   const byKernel = {}; for (const r of rows) (byKernel[r.kernelMessageId] = byKernel[r.kernelMessageId] || []).push(r.cherryMessageId);"
            "   resolve({ total: rows.length, dupGroups: Object.values(byKernel).filter(v => v.length > 1).length }); }; }; });})() })()", timeout=30)
        stamp("T3_kmm_global", kmm1)

    Path(OUT).write_text(json.dumps({"result": result, "samples": samples}, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in samples:
        d = s.get("data") or {}
        if s["phase"] == "T2_live_trace":
            print(f"[{s['phase']}] n={d['n']} tail={json.dumps(d['trace'][-5:], ensure_ascii=False)}")
        else:
            keep = {k: d.get(k) for k in ("ok", "step", "valueLen", "timeout", "t", "counts",
                                          "processingResidue", "uuidFormIds", "storeAbsent") if k in d}
            line = f"[{s['phase']}] {json.dumps(keep, ensure_ascii=False)[:300]}"
            if d.get("msgs") is not None:
                line += f" msgs={json.dumps(d['msgs'], ensure_ascii=False)[:400]}"
            if d.get("kmm") is not None:
                line += f" kmm={json.dumps(d['kmm'], ensure_ascii=False)[:400]}"
            print(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
