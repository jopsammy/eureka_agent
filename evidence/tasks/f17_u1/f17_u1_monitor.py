# -*- coding: utf-8 -*-
"""F17-U1 渲染侧计数探针监视器（U-1b/U-1c 的 live 观测面；零产品码——纯 CDP 注入）。

挂点（全部运行时注入，不改产品码）：
  A. 到达计数（U-1b①）：新增一个 `window.api.agentSessionStream.onChunk` 监听器
     （ipcRenderer 广播语义，追加监听不干扰产品监听器）→ per-type 到达计数+时间戳。
     ⚠️ preload 入口 `AgentSessionMessages.tsx:233` 为产品侧同通道监听；本探针为
     **第二监听器**（U-1b 到达侧「渲染层 IPC 到达计数」）。
  B. 应用计数·store（U-1b②）：包装 `window.store.dispatch`（对象属性赋值包装；
     产品代码 `store.dispatch(x)` 调用时经属性查找命中包装）→ per-action 计数+时间戳。
  C. 应用计数·DOM（U-1b③）：MutationObserver（#messages 子树；挂载前退 body 兜底）
     → characterData/childList 变更计数+时间戳（消息容器文本增长点）。
  D. 动画驱动元素（U-1c）：~1Hz `document.getAnimations()` 采样 → 动画名/时长/迭代
     /playState/目标元素选择器+文本线索（饱和翻涌驱动元素定位靶点）。
  E. 器械自检：record 路径注入测试（合成 chunk → 计数 +1）+ hooks 状态随 dump 上报。

输出：monitor_<tag>.jsonl —— 每 ~2s 一行 {"wall": ms, "dump": {...}}；
     arr/env/disp/mut/anim 为 splice 增量（页内 buffer 清空，防长跑积压）。
停止：monitor_<tag>.stop 文件出现 / --duration-s 到点 / 进程被杀。
用法：python f17_u1_monitor.py --tag U1 --duration-s 1800
"""
import argparse
import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
import websockets

HERE = Path(r"d:\eureka_agent\test_reports\f17_u1")

INSTALL_JS = r"""
(() => {
  const V = 4;
  const now = () => Math.round(performance.now() * 10) / 10;
  let st = window.__f17u1;
  if (!st || st.version !== V) {
    st = window.__f17u1 = {
      version: V, t0: now(), timeOrigin: performance.timeOrigin,
      arr: [], env: [], disp: [], mut: [], anim: [], errs: [], hooks: {},
      selftest: null
    };
  }
  // A. 到达侧①：bus IPC（raw/complete/U6 面——GUI 文本不经此通道，登记为对照面）
  if (!st.hooks.arr) {
    try {
      const api = window.api && window.api.agentSessionStream;
      if (api && typeof api.onChunk === 'function') {
        api.onChunk((ev) => {
          try {
            if (!ev) return;
            const t = now();
            if (ev.type === 'chunk' && ev.chunk) {
              const c = ev.chunk;
              let ct = c.type || (c.rawValue && c.rawValue.type) || 'unknown';
              let len = null;
              if (typeof c.text === 'string') len = c.text.length;
              else if (typeof c.textDelta === 'string') len = c.textDelta.length;
              st.arr.push([t, String(ct), len, String(ev.sessionId || '').slice(-6)]);
            } else {
              st.env.push([t, String(ev.type || '?')]);
            }
          } catch (e) {}
        });
        st.hooks.arr = true;
      }
    } catch (e) { st.errs.push('arr:' + String(e)); }
  }
  // A2. 到达侧②：HTTP SSE（GUI 会话文本真通道）——fetch 包装 + body.tee 旁路计帧
  //     挂点依据：messageThunk.ts:413 fetch(`/v1/agents/{a}/sessions/{s}/messages`)；
  //     消费只用 response.ok/body（:429-441 实读）⇒ new Response(a,{status,headers}) 安全。
  if (!st.hooks.sse) {
    try {
      if (typeof window.fetch === 'function' && !window.__f17u1sse) {
        const dec = new TextDecoder();
        const tapSSE = (stream, tag) => {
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
                  for (const ln of frame.split('\n')) {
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
                    } catch (e) { st.arr.push([now(), 'sse:parse_error', null, tag]); }
                  }
                }
              }
            } catch (e) { st.errs.push('sseTee:' + String(e).slice(0, 120)); }
          })();
        };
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
                let tag = '';
                const si = url.indexOf('/sessions/');
                if (si >= 0) tag = url.slice(si + 10, si + 22);
                tapSSE(parts[1], tag);
                return new Response(parts[0], { status: resp.status, statusText: resp.statusText, headers: resp.headers });
              }
            } catch (e) { st.errs.push('fetchWrap:' + String(e).slice(0, 120)); }
            return resp;
          });
        };
        window.__f17u1sse = true;
      }
      if (window.__f17u1sse) st.hooks.sse = true;
    } catch (e) { st.errs.push('sse:' + String(e)); }
  }
  // B. 应用侧·store dispatch
  if (!st.hooks.disp) {
    try {
      const s = window.store;
      if (s && typeof s.dispatch === 'function' && !s.__f17u1wrapped) {
        const orig = s.dispatch.bind(s);
        const wrapped = function (action) {
          try {
            st.disp.push([now(), (action && action.type) ? String(action.type) : '?']);
            if (st.disp.length > 400000) st.disp.splice(0, 200000);
          } catch (e) {}
          return orig(action);
        };
        wrapped.__f17u1 = true;
        s.dispatch = wrapped;
        s.__f17u1wrapped = true;
      }
      if (s && s.__f17u1wrapped) st.hooks.disp = true;
    } catch (e) { st.errs.push('disp:' + String(e)); }
  }
  // C. 应用侧·DOM
  if (!st.hooks.mut) {
    try {
      let root = document.querySelector('#messages');
      st.mutSel = root ? '#messages' : 'body(fallback)';
      if (!root) root = document.body || document.documentElement;
      if (!root) throw new Error('no-root-node');
      const mo = new MutationObserver((muts) => {
        try {
          const t = now();
          let chars = 0, added = 0;
          for (const m of muts) {
            if (m.type === 'characterData') chars += 1;
            else if (m.type === 'childList') added += (m.addedNodes ? m.addedNodes.length : 0);
          }
          st.mut.push([t, chars, added]);
          if (st.mut.length > 400000) st.mut.splice(0, 200000);
        } catch (e) {}
      });
      mo.observe(root, { childList: true, subtree: true, characterData: true });
      st.mo = mo;
      st.hooks.mut = true;
    } catch (e) { st.errs.push('mut:' + String(e)); }
  }
  // E. 器械自检：record 路径注入测试（合成一条 arr 记录——只看计数管线可动性）
  if (!st.selftest && st.hooks.arr) {
    try {
      const n0 = st.arr.length;
      st.arr.push([now(), '__selftest__', 0, 'test']);
      st.selftest = { record_path: st.arr.length === n0 + 1, at: now() };
      st.arr.pop();
    } catch (e) { st.selftest = { record_path: false, err: String(e) }; }
  }
  return JSON.stringify({ ok: true, hooks: st.hooks, mutSel: st.mutSel || null, t0: st.t0, timeOrigin: st.timeOrigin });
})()
"""

SAMPLE_JS = r"""
(() => {
  const st = window.__f17u1;
  if (!st) return '{"missing":true}';
  const t = Math.round(performance.now() * 10) / 10;
  const out = [];
  try {
    const anims = document.getAnimations ? document.getAnimations() : [];
    for (const a of anims) {
      try {
        const eff = a.effect;
        const tgt = eff && eff.target;
        const timing = eff && eff.getTiming ? eff.getTiming() : {};
        let hint = null, txt = null;
        if (tgt && tgt.nodeType === 1) {
          let cur = tgt, parts = [];
          for (let i = 0; i < 3 && cur && cur.nodeType === 1; i++) {
            let s2 = cur.tagName ? cur.tagName.toLowerCase() : '?';
            const id = cur.id || '';
            const cls = (typeof cur.className === 'string' ? cur.className : '').split(/\s+/).filter(Boolean).slice(0, 3);
            if (id) { s2 += '#' + id; parts.unshift(s2); break; }
            if (cls.length) s2 += '.' + cls.join('.');
            try {
              const dt = cur.getAttribute && (cur.getAttribute('data-testid') || cur.getAttribute('data-delegation-running'));
              if (dt) s2 += '[dt=' + dt + ']';
            } catch (e2) {}
            parts.unshift(s2);
            cur = cur.parentElement || null;
          }
          hint = parts.join('>');
          txt = (tgt.textContent || '').replace(/\s+/g, ' ').slice(0, 50);
        }
        out.push({ n: a.animationName || null, st: a.playState, dur: timing.duration,
                   iter: timing.iterations, hint, txt, tag: tgt && tgt.tagName ? tgt.tagName : null });
      } catch (e) {}
    }
  } catch (e) {}
  try {
    st.anim.push([t, out]);
    if (st.anim.length > 8000) st.anim.splice(0, 4000);
  } catch (e) {}
  return JSON.stringify({ t, n: out.length });
})()
"""

DUMP_JS = r"""
(() => {
  const st = window.__f17u1;
  const now = Math.round(performance.now() * 10) / 10;
  if (!st) return JSON.stringify({ missing: true, now, timeOrigin: performance.timeOrigin });
  let marks = [];
  try {
    for (const m of performance.getEntriesByType('mark')) {
      if (m.name.indexOf('f17') === 0) marks.push([m.name, Math.round(m.startTime * 10) / 10]);
    }
  } catch (e) {}
  if (marks.length > 400) marks = marks.slice(-400);
  return JSON.stringify({
    now, timeOrigin: performance.timeOrigin, t0: st.t0,
    mutSel: st.mutSel || null, hooks: st.hooks || {}, selftest: st.selftest || null,
    errs: (st.errs || []).slice(0, 20),
    arr: st.arr.splice(0), env: st.env.splice(0), disp: st.disp.splice(0),
    mut: st.mut.splice(0), anim: st.anim.splice(0), marks
  });
})()
"""


async def ws_call(ws, mid, method, params, timeout=20):
    await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
    while True:
        msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
        if msg.get("id") == mid:
            return msg


async def evaluate(ws, mid, expr, timeout=20):
    msg = await ws_call(ws, mid, "Runtime.evaluate",
                        {"expression": expr, "returnByValue": True, "awaitPromise": False}, timeout)
    res = (msg.get("result") or {})
    if res.get("exceptionDetails"):
        return {"__js_exception__": str(res["exceptionDetails"])[:300]}
    return (res.get("result") or {}).get("value")


def resolve_cdp(tag):
    """本实例 CDP 口解析：runtime_ports.json 优先 → dev 日志 DevTools 行兜底。"""
    import re
    try:
        data = json.loads((HERE / "runtime_ports.json").read_text(encoding="utf-8"))
        cdp = (data.get("ports") or {}).get("cdp")
        if cdp:
            return int(cdp)
    except Exception:  # noqa: BLE001
        pass
    try:
        txt = (HERE / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
        m = re.findall(r"DevTools listening on ws://[\d.]+:(\d+)", txt)
        if m:
            return int(m[-1])
    except Exception:  # noqa: BLE001
        pass
    return None


def page_ws(cdp_port):
    tabs = requests.get(f"http://127.0.0.1:{cdp_port}/json/list", timeout=4).json()
    pages = [t for t in tabs if t.get("type") == "page" and t.get("url")]
    pref = [t for t in pages if "127.0.0.1:51" in t["url"]]
    tgt = (pref or pages)[0] if (pref or pages) else None
    return tgt.get("webSocketDebuggerUrl") if tgt else None


async def run_monitor(tag, duration_s):
    out = open(HERE / f"monitor_{tag}.jsonl", "a", encoding="utf-8")
    logf = open(HERE / f"monitor_{tag}.log", "a", encoding="utf-8")

    def logline(s):
        logf.write(f"[{datetime.now().strftime('%H:%M:%S')}] {s}\n")
        logf.flush()

    stop_file = HERE / f"monitor_{tag}.stop"
    t_end = time.time() + duration_s
    mid = 1000
    ws = None
    ticks = 0
    logline(f"monitor start tag={tag} duration={duration_s}s")
    while time.time() < t_end and not stop_file.exists():
        if ws is None:
            port = resolve_cdp(tag)
            if not port:
                await asyncio.sleep(3)
                continue
            try:
                url = page_ws(port)
                if not url:
                    await asyncio.sleep(3)
                    continue
                ws = await websockets.connect(url, max_size=80 * 1024 * 1024)
                logline(f"attached cdp={port} url={url[:80]}")
            except Exception as e:  # noqa: BLE001
                logline(f"attach failed: {type(e).__name__} {str(e)[:120]}")
                ws = None
                await asyncio.sleep(3)
                continue
        try:
            mid += 1
            inst = await evaluate(ws, mid, INSTALL_JS)
            mid += 1
            await evaluate(ws, mid, SAMPLE_JS)
            ticks += 1
            if ticks % 2 == 0:
                mid += 1
                dump = await evaluate(ws, mid, DUMP_JS)
                if isinstance(dump, str):
                    try:
                        d = json.loads(dump)
                    except ValueError:
                        d = {"parse_error": dump[:300]}
                elif isinstance(dump, dict):
                    d = {"evaluate_error": dump}
                else:
                    d = {"null_dump": True}
                out.write(json.dumps({"wall": int(time.time() * 1000), "dump": d},
                                     ensure_ascii=False) + "\n")
                out.flush()
            await asyncio.sleep(1.0)
        except Exception as e:  # noqa: BLE001
            logline(f"loop error: {type(e).__name__} {str(e)[:160]}")
            try:
                await ws.close()
            except Exception:  # noqa: BLE001
                pass
            ws = None
            await asyncio.sleep(3)
    # 收尾 dump
    if ws is not None:
        try:
            mid += 1
            dump = await evaluate(ws, mid, DUMP_JS)
            if isinstance(dump, str):
                try:
                    d = json.loads(dump)
                except ValueError:
                    d = {"parse_error": dump[:300]}
                out.write(json.dumps({"wall": int(time.time() * 1000), "dump": d, "final": True},
                                     ensure_ascii=False) + "\n")
                out.flush()
        except Exception:  # noqa: BLE001
            pass
        try:
            await ws.close()
        except Exception:  # noqa: BLE001
            pass
    logline(f"monitor exit ticks={ticks}")
    out.close()
    logf.close()
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--duration-s", type=int, default=1800)
    args = ap.parse_args()
    return asyncio.run(run_monitor(args.tag, args.duration_s))


if __name__ == "__main__":
    sys.exit(main())
