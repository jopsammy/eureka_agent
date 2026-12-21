# -*- coding: utf-8 -*-
"""OOM 排查 v2（2026-09-14）：DOM 变更探针——「谁在持续往 DOM 里加东西」

用途：实测发现面板挂载后 renderer 以 ~30MB/s 持续膨胀，而 IPC 帧仅 ~1/s、V8 heap 仅
~1.6MB/s；同期 DOM 节点 +7/s、事件监听器 +57/s。本探针用 MutationObserver 直接指出
**新增节点是谁、挂在谁下面、样本 outerHTML 长什么样**。

用法：
  python cdp_mutation_probe.py start     # 注入观察器
  python cdp_mutation_probe.py read      # 读取聚合（并重置计数）
"""
import asyncio
import json
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"

START_JS = r"""
(function () {
  if (window.__eurekaMutProbe) { window.__eurekaMutProbe.on = true; return JSON.stringify({ok: true, already: true}); }
  var st = { on: true, total: 0, groups: {}, samples: [], listenersAdded: 0, startedAt: Date.now() };
  window.__eurekaMutProbe = st;
  var describe = function (n) {
    try {
      var cls = (n.className && typeof n.className === 'string') ? '.' + n.className.split(' ').slice(0, 3).join('.') : '';
      var tid = n.getAttribute ? (n.getAttribute('data-testid') || '') : '';
      var pid = n.parentElement ? (n.parentElement.tagName + ':' + (n.parentElement.getAttribute('data-testid') || '') + '.' + ((n.parentElement.className && typeof n.parentElement.className === 'string') ? n.parentElement.className.split(' ')[0] : '')) : '?';
      return n.tagName + cls + (tid ? '[testid=' + tid + ']' : '') + ' <- ' + pid;
    } catch (e) { return String(e); }
  };
  var obs = new MutationObserver(function (muts) {
    if (!st.on) return;
    for (var i = 0; i < muts.length; i++) {
      var m = muts[i];
      for (var j = 0; j < m.addedNodes.length; j++) {
        var n = m.addedNodes[j];
        if (n.nodeType !== 1) continue;
        st.total++;
        var key = describe(n);
        st.groups[key] = (st.groups[key] || 0) + 1;
        if (st.samples.length < 25) st.samples.push(String(n.outerHTML || '').slice(0, 300));
      }
    }
  });
  obs.observe(document.documentElement, { childList: true, subtree: true });
  st.obs = obs;
  return JSON.stringify({ok: true, installed: true});
})()
"""

READ_JS = r"""
(function () {
  var st = window.__eurekaMutProbe;
  if (!st) return JSON.stringify({missing: true});
  var now = Date.now();
  var out = {
    elapsedMs: now - st.startedAt,
    addedElementNodes: st.total,
    top: Object.entries(st.groups).sort(function (a, b) { return b[1] - a[1]; }).slice(0, 20),
    samples: st.samples.slice(0, 8)
  };
  st.total = 0; st.groups = {}; st.samples = []; st.startedAt = now;
  return JSON.stringify(out);
})()
"""


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "read"
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    expr = START_JS if mode == "start" else READ_JS
    async with websockets.connect(ws_url, max_size=None, ping_interval=20) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "returnByValue": True}}))
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == 1:
                v = ((r.get("result") or {}).get("result") or {}).get("value")
                try:
                    print(json.dumps(json.loads(v), ensure_ascii=False, indent=1))
                except Exception:
                    print(v if v is not None else json.dumps(r, ensure_ascii=False)[:1500])
                return


if __name__ == "__main__":
    asyncio.run(main())
