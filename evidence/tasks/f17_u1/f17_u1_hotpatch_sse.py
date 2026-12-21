# -*- coding: utf-8 -*-
"""F17-U1 热补丁：渲染层 fetch SSE 到达计数（U-1b① 的正确挂点）。

背景（本轮实测勘误）：GUI 会话文本 chunk **不经** SessionStreamBus IPC
（SessionMessageService publishToBus=false 防双渲染）——渲染层经 HTTP SSE 消费
（messageThunk.ts:413 fetch `${baseURL}/v1/agents/{a}/sessions/{s}/messages` →
createSSEReadableStream(response.body)）。原 bus 监听只见 raw/complete（relay 面）。

补丁语义：包装 window.fetch（仅拦截 `/v1/agents/.../messages` 且 content-type
text/event-stream 的响应）→ response.body.tee() → 旁路分支计 SSE 帧（type/len/时刻）
入 window.__f17u1.arr（前缀 'sse:'）→ 原分支以 new Response(stream,{status,headers}) 归还。
安全性：消费者只用 response.ok/status/body（messageThunk.ts:429-441 实读），
构造 Response 保持 status/headers；tee 旁路读取保序不改变主流。

单次执行（进程退出即完成）；重复执行幂等（window.__f17u1sse 守卫）。
用法：python f17_u1_hotpatch_sse.py
"""
import asyncio
import json
import sys
from pathlib import Path

import requests
import websockets

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")

PATCH_JS = r"""
(() => {
  if (window.__f17u1sse) return JSON.stringify({ already: true });
  let st = window.__f17u1;
  if (!st) {
    st = window.__f17u1 = { version: 3, t0: Math.round(performance.now() * 10) / 10,
      timeOrigin: performance.timeOrigin, arr: [], env: [], disp: [], mut: [], anim: [],
      errs: [], hooks: {}, selftest: null };
  }
  const dec = new TextDecoder();
  const now = () => Math.round(performance.now() * 10) / 10;
  function tapSSE(stream, tag) {
    const reader = stream.getReader();
    let buf = '';
    (async () => {
      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          let idx;
          while ((idx = buf.indexOf('\n\n')) >= 0) {
            const frame = buf.slice(0, idx);
            buf = buf.slice(idx + 2);
            const lines = frame.split('\n');
            for (const ln of lines) {
              if (ln.indexOf('data:') !== 0) continue;
              const payload = ln.slice(5).trim();
              if (payload === '[DONE]') continue;
              try {
                const obj = JSON.parse(payload);
                const ct = (obj && obj.type) || 'unknown';
                let len = null;
                if (typeof obj.text === 'string') len = obj.text.length;
                else if (typeof obj.textDelta === 'string') len = obj.textDelta.length;
                st.arr.push([now(), 'sse:' + ct, len, tag]);
                if (st.arr.length > 400000) st.arr.splice(0, 200000);
              } catch (e) {
                st.arr.push([now(), 'sse:parse_error', null, tag]);
              }
            }
          }
        }
      } catch (e) { st.errs.push('sseTee:' + String(e).slice(0, 120)); }
    })();
  }
  const origFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    const url = typeof input === 'string' ? input : ((input && input.url) || '');
    const isMsg = url.indexOf('/v1/agents/') >= 0 && url.indexOf('/messages') >= 0;
    if (!isMsg) return origFetch(input, init);
    return origFetch(input, init).then((resp) => {
      try {
        if (resp && resp.body && resp.headers &&
            (resp.headers.get('content-type') || '').indexOf('text/event-stream') >= 0) {
          const parts = resp.body.tee();
          const a = parts[0], b = parts[1];
          let tag = '';
          const si = url.indexOf('/sessions/');
          if (si >= 0) tag = url.slice(si + 10, si + 22);
          tapSSE(b, tag);
          return new Response(a, { status: resp.status, statusText: resp.statusText, headers: resp.headers });
        }
      } catch (e) { st.errs.push('fetchWrap:' + String(e).slice(0, 120)); }
      return resp;
    });
  };
  window.__f17u1sse = true;
  st.hooks.sse = true;
  st.sse_installed_at = now();
  return JSON.stringify({ ok: true, t: st.sse_installed_at });
})()
"""


async def main():
    data = json.loads((HERE / "runtime_ports.json").read_text(encoding="utf-8"))
    cdp = data["ports"]["cdp"]
    tabs = requests.get(f"http://127.0.0.1:{cdp}/json/list", timeout=5).json()
    pages = [t for t in tabs if t.get("type") == "page" and t.get("url")]
    pref = [t for t in pages if "127.0.0.1:51" in t["url"]]
    tgt = (pref or pages)[0]
    ws = await websockets.connect(tgt["webSocketDebuggerUrl"], max_size=80 * 1024 * 1024)
    await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                              "params": {"expression": PATCH_JS, "returnByValue": True}}))
    while True:
        msg = json.loads(await asyncio.wait_for(ws.recv(), 15))
        if msg.get("id") == 1:
            print(json.dumps(msg.get("result", {}), ensure_ascii=False)[:600])
            break
    await ws.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
