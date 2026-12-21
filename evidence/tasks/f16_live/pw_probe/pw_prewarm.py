# -*- coding: utf-8 -*-
"""F16·playwright 攻坚 — connect_over_cdp 前置「唤醒」步骤（attach 路线必需）。

背景（2026-10-05 协议级归因实证）：
- dev 实例（Electron 41 / Chrome 146）的 CDP 端点存在一个 **空 URL 的 page target**
  （`/json/list` 中 `page | (空 url)`，非 5173 页、非扩展 SW）。
- 该 target 的 renderer 从未被导航/spawn —— 对它的会话发 `Page.enable` /
  `Runtime.enable` / `Runtime.runIfWaitingForDebugger` 一律**无响应悬挂**（实测 3s TIMEOUT）。
- Playwright connectOverCDP 会 auto-attach 全部 target 并等「所有页初始化完成」
  （`_waitForAllPagesToBeInitialized`）⇒ 因该页初始化永远不完成，connect **恒超时**。
- 修复动作 = 对该空页发一次浏览器侧 `Page.navigate(about:blank)` ⇒ renderer 真正 spawn，
  之后 `Runtime.enable`/`Page.enable` 立即响应（实测 0.12s），playwright 连接 0.8s 即成功。
- 幂等：空页已醒（url=about:blank）时本脚本为 no-op；不会触碰 5173 页与扩展 SW。

用法：python pw_prewarm.py [endpoint]
产物：pw_prewarm.result.json（每次覆盖；含逐 target 动作与验证）
安全：只连既有 dev 实例，不启/杀任何进程；仅对「空 url 的 page target」发一次 navigate。
"""
import asyncio
import json
import os
import sys
import time
import urllib.request

import websockets

HERE = os.path.dirname(os.path.abspath(__file__))
ENDPOINT = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:9333"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def browser_ws(endpoint=ENDPOINT):
    d = json.loads(urllib.request.urlopen(f"{endpoint}/json/version", timeout=5).read())
    return d["webSocketDebuggerUrl"]


class Conn:
    def __init__(self, ws):
        self.ws = ws
        self.events = []
        self._mid = 500

    async def recv_until(self, mid, timeout):
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            remain = timeout - (time.monotonic() - t0)
            try:
                raw = await asyncio.wait_for(self.ws.recv(), timeout=max(0.05, remain))
            except asyncio.TimeoutError:
                return {"__timeout__": True, "elapsed_s": round(time.monotonic() - t0, 2)}
            d = json.loads(raw)
            if "id" in d and d.get("id") == mid:
                return {"__resp__": True, "elapsed_s": round(time.monotonic() - t0, 2), "msg": d}
            if "method" in d:
                self.events.append(d)
        return {"__timeout__": True, "elapsed_s": round(time.monotonic() - t0, 2)}

    async def call(self, method, params=None, session=None, timeout=3.0):
        self._mid += 1
        mid = self._mid
        m = {"id": mid, "method": method, "params": params or {}}
        if session:
            m["sessionId"] = session
        await self.ws.send(json.dumps(m))
        return await self.recv_until(mid, timeout)


def attached_pages_from(events):
    pages = []
    for d in events:
        if d.get("method") != "Target.attachedToTarget":
            continue
        p, ti = d["params"], d["params"].get("targetInfo", {})
        pages.append({"sessionId": p.get("sessionId"), "type": ti.get("type"),
                      "url": ti.get("url") or "", "targetId": ti.get("targetId"),
                      "waitingForDebugger": p.get("waitingForDebugger")})
    return pages


async def prewarm(endpoint=ENDPOINT, result_sink=None):
    """唤醒所有「空 url 的 page target」；返回结构化结果 dict。"""
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "endpoint": endpoint,
              "targets": [], "woken": [], "skipped": [], "errors": [], "ok": False}
    try:
        async with websockets.connect(browser_ws(endpoint), max_size=64 * 1024 * 1024) as ws:
            c = Conn(ws)
            r = await c.call("Target.setAutoAttach",
                             {"autoAttach": True, "waitForDebuggerOnStart": False, "flatten": True},
                             timeout=5)
            if "__resp__" not in r:
                result["errors"].append(f"setAutoAttach no response: {r}")
            await asyncio.sleep(1.0)
            pages = [p for p in attached_pages_from(c.events) if p["type"] == "page"]
            result["targets"] = pages
            for p in pages:
                if p["url"] != "":
                    result["skipped"].append({**p, "reason": "url 非空，跳过"})
                    continue
                # 空 url page：navigate 唤醒
                nav = await c.call("Page.navigate", {"url": "about:blank"},
                                   session=p["sessionId"], timeout=5.0)
                entry = {**p, "navigate": nav}
                # 验证 renderer 已响应
                rt = await c.call("Runtime.enable", {}, session=p["sessionId"], timeout=5.0)
                entry["runtime_enable"] = {"ok": "__resp__" in rt,
                                           "elapsed_s": rt.get("elapsed_s")}
                if "__resp__" in rt:
                    result["woken"].append(entry)
                    log(f"woke empty page target {p['targetId'][:12]} "
                        f"(runtime.enable {rt['elapsed_s']}s)")
                else:
                    entry["verify"] = rt
                    result["errors"].append(f"wake failed for {p['targetId'][:12]}: {rt}")
                    log(f"WAKE FAILED {p['targetId'][:12]}: {rt}")
        result["ok"] = len(result["errors"]) == 0
    except Exception as e:
        result["errors"].append(f"{type(e).__name__}: {e}")
    if not any(p["url"] == "" for p in result["targets"]) and result["targets"]:
        result["note"] = "无空 url page target（已唤醒态或环境变化）——no-op"
    if result_sink is not None:
        result_sink.update(result)
    return result


async def main():
    result = {}
    r = await prewarm(result_sink=result)
    out = os.path.join(HERE, "pw_prewarm.result.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"targets={len(r['targets'])} woken={len(r['woken'])} skipped={len(r['skipped'])} "
        f"errors={len(r['errors'])} -> {out}")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
