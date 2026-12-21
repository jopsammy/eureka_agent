"""F16 E1 共享 CDP 客户端库（渲染页 target · websockets asyncio · 纪律=手册 §B-增补3）。

用法：
    from e1_cdp_lib import CDP, connect_page, log
    async with connect_page() as cdp:
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        res = await cdp.send("Runtime.evaluate", {...})

纪律落实（§B-增补3）：
- B-1 每步 deadline：所有 send / wait_event 必带 timeout，超时 raise TimeoutError。
- B-2 心跳：log() 带 (+elapsed)s；长等待循环每 ~2s 打一次进度。
- B-4 超时≠缺席：wait_event 三值语义由调用侧区分（TimeoutError 显式抛出，不返 None 冒充空）。
- 进程安全：本库不起/杀任何进程，只连既有 dev 实例 9333。
"""
import asyncio
import json
import time
import urllib.request

import websockets

CDP_HTTP = "http://127.0.0.1:9333/json"
PAGE_URL_HINT = "5173"
_T0 = time.monotonic()


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] (+{time.monotonic() - _T0:6.1f}s) {msg}", flush=True)


def get_page_target(url_hint=PAGE_URL_HINT):
    tabs = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
    pages = [t for t in tabs if t.get("type") == "page" and url_hint in t.get("url", "")]
    if not pages:
        raise RuntimeError(f"no page target matching '{url_hint}': {[t.get('url') for t in tabs]}")
    return pages[0]


class CDP:
    def __init__(self, ws):
        self.ws = ws
        self._id = 0
        self._pending = {}          # id -> Future
        self._listeners = {}        # method -> list[queue]
        self._reader = asyncio.ensure_future(self._read_loop())
        self.counters = {}          # method -> int（I7 交叉计数用）

    async def _read_loop(self):
        async for raw in self.ws:
            msg = json.loads(raw)
            if "id" in msg:
                fut = self._pending.pop(msg["id"], None)
                if fut and not fut.done():
                    fut.set_result(msg)
            else:
                m = msg.get("method")
                self.counters[m] = self.counters.get(m, 0) + 1
                for q in self._listeners.get(m, []):
                    q.put_nowait(msg.get("params", {}))

    async def send(self, method, params=None, timeout=15):
        self._id += 1
        mid = self._id
        fut = asyncio.get_event_loop().create_future()
        self._pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        msg = await asyncio.wait_for(fut, timeout=timeout)  # B-1 deadline
        if "error" in msg:
            raise RuntimeError(f"CDP error {method}: {msg['error']}")
        return msg.get("result", {})

    def listen(self, method):
        q = asyncio.Queue()
        self._listeners.setdefault(method, []).append(q)
        return q

    def unlisten(self, method, q):
        if q in self._listeners.get(method, []):
            self._listeners[method].remove(q)

    async def wait_event(self, queue, timeout, heartbeat_msg=None):
        """B-1/B-2/B-4：deadline 强制 + 心跳；超时显式 raise TimeoutError（三值之『超时』）。"""
        t0 = time.monotonic()
        while True:
            remain = timeout - (time.monotonic() - t0)
            if remain <= 0:
                raise TimeoutError(f"wait_event timeout after {timeout}s")
            try:
                return await asyncio.wait_for(queue.get(), timeout=min(2.0, remain))
            except asyncio.TimeoutError:
                if heartbeat_msg:
                    log(f"{heartbeat_msg} (waited {time.monotonic() - t0:.1f}/{timeout}s)")

    async def eval_js(self, expression, timeout=15):
        res = await self.send("Runtime.evaluate", {
            "expression": expression, "awaitPromise": True, "returnByValue": True,
        }, timeout=timeout)
        if res.get("exceptionDetails"):
            raise RuntimeError(f"js exception: {json.dumps(res['exceptionDetails'])[:400]}")
        return res.get("result", {}).get("value")

    async def close(self):
        self._reader.cancel()
        try:
            await self._reader
        except (asyncio.CancelledError, Exception):
            pass


class connect_page:
    """async with connect_page() as cdp"""
    def __init__(self, url_hint=PAGE_URL_HINT):
        self.url_hint = url_hint

    async def __aenter__(self):
        target = get_page_target(self.url_hint)
        log(f"target: {target.get('url','')[:80]} ws={target['webSocketDebuggerUrl'][:60]}...")
        self.ws = await websockets.connect(target["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
        self.cdp = CDP(self.ws)
        return self.cdp

    async def __aexit__(self, *exc):
        await self.cdp.close()
        await self.ws.close()
        return False


# ---- 渲染活动驱动（页内注入，瞬态、零产品码改动） ----

ANIM_START_JS = r"""(() => {
  if (window.__e1probe && window.__e1probe.running) return { already: true };
  const state = { rafCount: 0, rafTs: [], running: true, t0: performance.now(), scrollerFound: false };
  window.__e1probe = state;
  const div = document.createElement('div');
  div.id = '__e1_anim';
  div.style.cssText = 'position:fixed;left:0;top:0;width:120px;height:120px;background:rgba(255,0,0,0.20);z-index:2147483647;pointer-events:none;will-change:transform;';
  document.body.appendChild(div);
  const els = Array.from(document.querySelectorAll('*')).filter(e => e.scrollHeight > e.clientHeight + 50 && e.clientHeight > 200);
  els.sort((a, b) => b.scrollHeight - a.scrollHeight);
  const scroller = els[0] || null;
  state.scrollerFound = !!scroller;
  let dir = 1, scrollPos = scroller ? scroller.scrollTop : 0;
  function tick(ts) {
    if (!state.running) return;
    state.rafCount++;
    state.rafTs.push(ts);
    const t = (ts - state.t0) / 1000;
    div.style.transform = 'translateX(' + (200 + 180 * Math.sin(t * 6)) + 'px) translateY(' + (50 + 40 * Math.cos(t * 4)) + 'px)';
    if (scroller) {
      scrollPos += dir * 3;
      if (scrollPos > scroller.scrollHeight - scroller.clientHeight - 5) dir = -1;
      if (scrollPos < 5) dir = 1;
      scroller.scrollTop = scrollPos;
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return { started: true, scrollerFound: state.scrollerFound };
})()"""

ANIM_STOP_JS = r"""(() => {
  const s = window.__e1probe;
  if (!s) return { found: false };
  s.running = false;
  const div = document.getElementById('__e1_anim');
  if (div) div.remove();
  const ts = s.rafTs.slice();
  const intervals = [];
  for (let i = 1; i < ts.length; i++) intervals.push(ts[i] - ts[i - 1]);
  return { found: true, rafCount: s.rafCount, scrollerFound: s.scrollerFound,
           durMs: ts.length > 1 ? ts[ts.length - 1] - ts[0] : 0,
           intervals: intervals };
})()"""

FRAME_EVENT_CANDIDATES = [
    "DrawFrame", "CompositeLayers", "SwapBuffers", "PipelineReporter",
    "BeginFrame", "DrawAndSwap", "Display::DrawAndSwap", "GenerateFrame",
    "Presentation", "PresentFrame", "Commit",
]
