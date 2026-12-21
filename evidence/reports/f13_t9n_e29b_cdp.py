# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：CDP 探针公共库（复用 e29a_live_export 的 _eval 模式）。

只读 recon 与通用 eval；所有调用经 9333 CDP。
"""
import asyncio
import json
import sys
import urllib.request

CDP = "http://127.0.0.1:9333"


def list_targets():
    return json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=5))


def page_ws(timeout=5, url_hint="5173"):
    targets = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=timeout))
    pages = [t for t in targets if t.get("type") == "page"]
    for t in pages:
        if url_hint in t.get("url", ""):
            return t["webSocketDebuggerUrl"], t
    if pages:
        return pages[0]["webSocketDebuggerUrl"], pages[0]
    raise RuntimeError("no page target")


async def _eval(ws_url, expr, timeout=90):
    import websockets

    async with websockets.connect(ws_url, max_size=1 << 26) as sock:
        mid = 1
        await sock.send(json.dumps({
            "id": mid, "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": True, "userGesture": True},
        }))
        while True:
            reply = json.loads(await asyncio.wait_for(sock.recv(), timeout))
            if reply.get("id") == mid:
                result = reply.get("result", {})
                if "exceptionDetails" in result:
                    return {"cdpException": json.dumps(result["exceptionDetails"], ensure_ascii=False)[:600]}
                v = result.get("result", {}).get("value")
                if isinstance(v, str):
                    try:
                        return json.loads(v)
                    except (TypeError, ValueError):
                        return {"raw": v}
                return v  # dict/list/number/bool/None（JS 返回非字符串对象时 returnByValue 直出）


def ev(expr, timeout=90):
    ws, _ = page_ws()
    return asyncio.run(_eval(ws, expr, timeout))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(json.dumps([{k: t.get(k) for k in ("id", "type", "url", "title")} for t in list_targets()], ensure_ascii=False, indent=1))
