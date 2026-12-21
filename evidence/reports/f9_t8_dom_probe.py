"""CDP DOM 探针（f9 T8 实机窗口取证工具，2026-09-19）

用途：Cherry dev 渲染层 DOM 取证——CDP 端口取 9333（9222 落在 Windows TCP 保留段
9193-9292，绑定必然 WinError 10013；见 .trae/documents/20260919_模块0_dev调试端口CDP不可用归因.md）。

用法：
  python test_reports/f9_t8_dom_probe.py              # 当前页面：顶栏结构 + 黑盒节点全景
  python test_reports/f9_t8_dom_probe.py --agents     # 导航到 #/agents，等 3.5s 后取顶栏结构
  python test_reports/f9_t8_dom_probe.py --layout     # 版面全景（顶栏位置模式 / navbar 族元素）
  python test_reports/f9_t8_dom_probe.py --persist    # 读 redux-persist 的 settings 切片
  python test_reports/f9_t8_dom_probe.py --health     # 页面健康度（Vite 错误浮层 / 可见文本 / 节点计数）
  python test_reports/f9_t8_dom_probe.py --shot <png> # 截图当前窗口到指定 PNG
  python test_reports/f9_t8_dom_probe.py @expr.js     # 从文件读取自定义 Runtime.evaluate 表达式

依赖：websockets（本机已装）
"""

import asyncio
import base64
import json
import pathlib
import sys
import urllib.request

CDP_BASE = "http://127.0.0.1:9333"

# 顶栏结构全景：.agent-navbar 由哪个组件产出、右侧是否存在、黑盒节点是否挂载
NAV_DUMP_JS = """JSON.stringify({
  href: location.href,
  navCls: (() => { const n = document.querySelector('.agent-navbar'); return n ? String(n.className) : null; })(),
  navRect: (() => { const n = document.querySelector('.agent-navbar'); if (!n) return null; const r = n.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })(),
  navRight: !!document.querySelector('.agent-navbar-right'),
  navHeader: !!document.querySelector('.h-\\\\(--navbar-height\\\\)'),
  bbNodes: document.querySelectorAll('[data-blackbox]').length,
  navChildren: (() => { const n = document.querySelector('.agent-navbar'); return n ? [...n.children].map(c => ({ cls: String(c.className).slice(0, 70), kids: c.children.length })) : null; })(),
  navbarContainerCount: document.querySelectorAll('[class*="NavbarContainer"], nav').length,
  winW: window.innerWidth
}, null, 1)"""

GOTO_AGENTS_JS = """(async () => {
  location.hash = '#/agents';
  await new Promise(r => setTimeout(r, 3500));
  return %s;
})()""" % NAV_DUMP_JS

# 版面全景：判断顶栏位置模式（left / top）与各 navbar 族元素的真实归属
LAYOUT_JS = """JSON.stringify({
  href: location.href,
  bodyChildren: [...document.body.children].map(c => String(c.className).slice(0, 90)),
  navbarish: [...document.querySelectorAll('[class*="avbar"]')].slice(0, 30).map(e => ({ tag: e.tagName, cls: String(e.className).slice(0, 100) })),
  lsKeys: Object.keys(localStorage).slice(0, 50),
  reduxLs: Object.keys(localStorage).filter(k => /redux|persist|setting|nav/i.test(k))
}, null, 1)"""

# 直接读 redux-persist 落盘的设置切片：定位 navbarPosition（isTopNavbar = navbarPosition === 'top'）
PERSIST_JS = """(() => {
  const raw = localStorage.getItem('persist:cherry-studio');
  if (!raw) return 'no persist:cherry-studio key';
  let o;
  try { o = JSON.parse(raw); } catch (e) { return 'parse fail: ' + String(e); }
  const keys = Object.keys(o);
  const hit = {};
  for (const k of keys) { if (/navbar|nav/i.test(k)) hit[k] = o[k]; }
  let settingsNav = null;
  try {
    const s = JSON.parse(o.settings || '{}');
    settingsNav = { navbarPosition: s.navbarPosition, showAssistants: s.showAssistants, topicPosition: s.topicPosition };
  } catch (e) { settingsNav = 'settings parse fail: ' + String(e); }
  return JSON.stringify({ sliceKeys: keys, navHits: hit, settingsNav }, null, 1);
})()"""

# 红绿对照开关：把持久化的 navbarPosition 切到 left/top 后刷新，验证黑盒节点是否出现
# 用法： python test_reports/f9_t8_dom_probe.py --navbar left
NAVBAR_SET_JS = """(async () => {
  const target = '%s';
  const raw = localStorage.getItem('persist:cherry-studio');
  if (!raw) return 'no persist:cherry-studio key';
  let o;
  try { o = JSON.parse(raw); } catch (e) { return 'parse fail: ' + String(e); }
  let s;
  try { s = JSON.parse(o.settings || '{}'); } catch (e) { return 'settings parse fail: ' + String(e); }
  const before = s.navbarPosition;
   s.navbarPosition = target;
   o.settings = JSON.stringify(s);
   localStorage.setItem('persist:cherry-studio', JSON.stringify(o));
   setTimeout(() => location.reload(), 250);
   return JSON.stringify({ before, target, note: 'reload scheduled in 250ms' });
 })()"""

# 页面健康度：Vite 错误浮层（"加载错误" 的直接证据）+ 可见文本 + 关键节点计数
HEALTH_JS = """JSON.stringify({
  href: location.href,
  viteOverlay: !!document.querySelector('vite-error-overlay'),
  overlayText: (() => { const o = document.querySelector('vite-error-overlay'); return o && o.shadowRoot ? String(o.shadowRoot.textContent).replace(/\\s+/g, ' ').slice(0, 700) : null; })(),
  bodyText: String(document.body.innerText || '').replace(/\\s+/g, ' ').slice(0, 300),
  counts: {
    div: document.querySelectorAll('div').length,
    svg: document.querySelectorAll('svg').length,
    dataBlackbox: document.querySelectorAll('[data-blackbox]').length,
    navbarish: document.querySelectorAll('[class*="navbar"]').length
  },
  rootLen: (() => { const r = document.getElementById('root'); return r ? r.innerHTML.length : null; })(),
  winW: window.innerWidth,
  winH: window.innerHeight
}, null, 1)"""


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else None

    targets = json.load(urllib.request.urlopen(f"{CDP_BASE}/json", timeout=5))
    pages = [t for t in targets if t.get("type") == "page"]
    if not pages:
        print("no page target; targets =", [(t.get("type"), t.get("title")) for t in targets])
        return
    for p in pages:
        print(f"--- page: {p.get('title')!r} url={p.get('url')!r}")
    ws_url = pages[0]["webSocketDebuggerUrl"]

    if arg == "--shot":
        out = sys.argv[2] if len(sys.argv) > 2 else "test_reports/shot.png"
        asyncio.run(_shot(ws_url, out))
        return

    if arg == "--agents":
        expr = GOTO_AGENTS_JS
    elif arg == "--layout":
        expr = LAYOUT_JS
    elif arg == "--persist":
        expr = PERSIST_JS
    elif arg == "--health":
        expr = HEALTH_JS
    elif arg == "--navbar":
        expr = NAVBAR_SET_JS % (sys.argv[2] if len(sys.argv) > 2 else "left")
    elif arg and arg.startswith("@"):
        expr = pathlib.Path(arg[1:]).read_text(encoding="utf-8")
    else:
        expr = arg or NAV_DUMP_JS

    asyncio.run(_eval(ws_url, expr))


async def _shot(ws_url: str, out_path: str) -> None:
    import websockets

    async with websockets.connect(ws_url, max_size=1 << 26) as sock:
        await sock.send(json.dumps({"id": 1, "method": "Page.enable"}))
        await sock.recv()
        await sock.send(json.dumps({"id": 2, "method": "Page.captureScreenshot", "params": {"format": "png"}}))
        reply = json.loads(await sock.recv())
        data = reply.get("result", {}).get("data")
        if not data:
            print("screenshot failed:", json.dumps(reply)[:500])
            return
        path = pathlib.Path(out_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(data))
        print(f"screenshot -> {path}  ({path.stat().st_size} bytes)")


async def _eval(ws_url: str, expr: str) -> None:
    import websockets

    async with websockets.connect(ws_url, max_size=1 << 24) as sock:
        await sock.send(json.dumps({
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": True, "userGesture": True},
        }))
        reply = json.loads(await sock.recv())
        result = reply.get("result", {})
        if "exceptionDetails" in result:
            print("EXCEPTION:", json.dumps(result["exceptionDetails"], ensure_ascii=False)[:2000])
        print(result.get("result", {}).get("value"))


if __name__ == "__main__":
    main()
