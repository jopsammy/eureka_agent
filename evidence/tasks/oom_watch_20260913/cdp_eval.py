# -*- coding: utf-8 -*-
"""OOM 排查：CDP 求值探测（2026-09-13）

用途：对渲染进程执行一段探测 JS，采集「不计入 JS heap / DOM 计数器」的结构规模——
CSSOM 规则数（styled-components 类泄漏的典型形态）、styleSheets 数、DOM 节点数、
performance.memory 明细等，用于给「11GB 非 JS 内存」找归属。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python cdp_eval.py [可选：自定义 JS 表达式]
"""
import asyncio
import json
import os
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9222"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_JS = """
(function () {
  var sheetCount = 0, ruleCount = 0, styledSheets = 0, styledRules = 0;
  var sheets = document.styleSheets;
  for (var i = 0; i < sheets.length; i++) {
    var s = sheets[i];
    sheetCount++;
    var isStyled = false;
    try {
      var owner = s.ownerNode;
      if (owner && owner.getAttribute && owner.getAttribute('data-styled') !== null) isStyled = true;
      if (owner && owner.tagName === 'STYLE' && owner.hasAttribute && owner.hasAttribute('data-styled-version')) isStyled = true;
    } catch (e) {}
    var n = 0;
    try { n = s.cssRules ? s.cssRules.length : 0; } catch (e) { n = -1; }
    ruleCount += n;
    if (isStyled) { styledSheets++; styledRules += (n > 0 ? n : 0); }
  }
  var mem = (performance && performance.memory) ? {
    usedJSHeapSize: performance.memory.usedJSHeapSize,
    totalJSHeapSize: performance.memory.totalJSHeapSize,
    jsHeapSizeLimit: performance.memory.jsHeapSizeLimit
  } : null;
  return JSON.stringify({
    styleSheets: sheetCount,
    cssRules: ruleCount,
    styledStyleSheets: styledSheets,
    styledCssRules: styledRules,
    domNodes: document.getElementsByTagName('*').length,
    styleTags: document.getElementsByTagName('style').length,
    canvases: document.getElementsByTagName('canvas').length,
    monacoEditors: document.querySelectorAll('.monaco-editor').length,
    terminalContainers: document.querySelectorAll('.xterm').length,
    perfMemory: mem
  });
})()
"""


def pick_page():
    raw = urllib.request.urlopen(CDP + "/json/list", timeout=5).read()
    for t in json.loads(raw):
        if t.get("type") == "page" and t.get("title") == "Cherry Studio":
            return t["webSocketDebuggerUrl"]
    return None


async def main():
    expr = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JS
    ws_url = pick_page()
    if not ws_url:
        print("no page target")
        return
    async with websockets.connect(ws_url, max_size=None) as ws:
        counter = 0

        async def call(method, params=None):
            nonlocal counter
            counter += 1
            mid = counter
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == mid:
                    return r

        r = await call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        result = r.get("result", {})
        value = (result.get("result") or {}).get("value")
        print("=== probe result ===")
        if isinstance(value, str):
            try:
                print(json.dumps(json.loads(value), indent=2))
            except Exception:
                print(value)
        else:
            print(json.dumps(result, indent=2))

        path = os.path.join(OUT_DIR, "cdp_eval_last.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"expr": expr, "raw": result}, f, ensure_ascii=False, indent=2)
        print(f"[eval] written: {path}")


if __name__ == "__main__":
    asyncio.run(main())
