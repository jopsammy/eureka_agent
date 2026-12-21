"""debug-blackbox-bringup-frames · 页面状态诊断（reload 后演出未出现时用）。

打印渲染层当前实况：路由 / 就绪 / 三个黑盒挂点计数 / 守卫值 / 错误覆盖层 / 正文头部。
"""

import json
import urllib.request

from websockets.sync.client import connect

DIAG = r"""
(() => JSON.stringify({
  href: location.href,
  ready: document.readyState,
  hash: location.hash,
  guard: sessionStorage.getItem('eureka.blackbox.bringup.done.v1'),
  chain: document.querySelectorAll('[data-blackbox=chain]').length,
  bringup: document.querySelectorAll('[data-blackbox=bringup]').length,
  panel: document.querySelectorAll('[data-blackbox=panel]').length,
  errOverlay: !!document.querySelector('vite-error-overlay'),
  bodyHead: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 120),
  scriptSrcs: [...document.querySelectorAll('script[type=module]')].map(s => String(s.src).slice(-60)).slice(0, 4)
}))()
"""


def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    for t in tabs:
        if t.get("type") == "page":
            print("TAB:", t.get("url"), t.get("title"))
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    with connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                            "params": {"expression": DIAG, "returnByValue": True}}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == 1:
                r = m.get("result", {})
                if "exceptionDetails" in r:
                    print("EXC:", json.dumps(r["exceptionDetails"])[:400])
                else:
                    print(json.dumps(json.loads(r["result"]["value"]), ensure_ascii=False, indent=2))
                return


main()
