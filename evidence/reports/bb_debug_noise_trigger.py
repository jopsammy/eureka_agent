"""debug-blackbox-bringup-noise · Part 3 确定性触发：清守卫 + dist 重写 → HMR 重挂 → 采样演出。

Phase 4 已证：守卫在位时 dist 重写不重弹演出。反之，清掉守卫键再重写 → BlackboxCorner
重挂时 useState 读 sessionStorage → 空 → 演出重现。以此确定性触发 1-2s 演出窗口，
50ms 轮询采 computed style（H1/H4 判据）。
"""

import asyncio
import json
import urllib.request

import websockets

P = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"
GUARD_KEY = "eureka.blackbox.bringup.done.v1"

SAMPLE = r"""
(() => {
  const bu = document.querySelector('[data-blackbox="bringup"]');
  if (!bu) return null;
  const noiseDiv = bu.querySelector('div[style*="inset"]');
  const glowDiv = [...bu.querySelectorAll('div')].find(d => (d.style.animation || '').includes('bb-glow'));
  const cs = noiseDiv ? getComputedStyle(noiseDiv) : null;
  const gcs = glowDiv ? getComputedStyle(glowDiv) : null;
  const cardCs = getComputedStyle(bu);
  return JSON.stringify({
    t: Math.round(performance.now()),
    noiseOpacity: cs ? cs.opacity : null,
    noiseBlend: cs ? cs.mixBlendMode : null,
    noiseBgHead: cs ? String(cs.backgroundImage).slice(0, 40) : null,
    noiseAnim: cs ? cs.animationName : null,
    glowOp: gcs ? gcs.opacity : null,
    glowAnim: gcs ? gcs.animationName : null,
    glowW: glowDiv ? glowDiv.style.width : null,
    cardFilter: cardCs.filter,
    cardAnim: cardCs.animationName,
    rows: bu.querySelectorAll('div[style*="gridTemplateColumns"]').length,
    text: bu.textContent.replace(/\s+/g, ' ').slice(0, 100)
  });
})()
"""


async def ev(ws, eid, expr):
    await ws.send(json.dumps({"id": eid, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            res = msg["result"]
            if "exceptionDetails" in res:
                return {"__exc": json.dumps(res["exceptionDetails"])[:300]}
            v = res["result"].get("value")
            return json.loads(v) if v is not None else None


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        # ⓪ 导航到 agents 路由（corner 挂载于 AgentNavbar，首页无黑盒）
        r = await ev(ws, 0, r"(() => { if (!location.hash.includes('agents')) location.hash = '#/agents'; return JSON.stringify({path: location.hash || '/'}) })()")
        print("[0] navigate:", json.dumps(r, ensure_ascii=False))
        for _ in range(20):
            await asyncio.sleep(0.3)
            c = await ev(ws, 2, r'(() => JSON.stringify({nav: !!document.querySelector(".agent-navbar"), chain: !!document.querySelector("[data-blackbox=chain]")}))()')
            if isinstance(c, dict) and c.get("chain"):
                print("[0] navbar+chain 就绪")
                break
        # ① 清守卫
        r = await ev(ws, 1, f"(() => {{ sessionStorage.removeItem('{GUARD_KEY}'); return JSON.stringify({{ guard: sessionStorage.getItem('{GUARD_KEY}') }}) }})()")
        print("[1] guard cleared:", json.dumps(r, ensure_ascii=False))
        # ② 字节级重写 dist（触发 HMR 模块更新）
        data = open(P, "rb").read()
        open(P, "wb").write(data)
        print(f"[2] dist rewritten byte-identical ({len(data)}B) → HMR")
        # ③ 50ms 轮询采样 15s
        eid = 10
        t_first = None
        samples = []
        for _ in range(300):
            eid += 1
            try:
                s = await ev(ws, eid, SAMPLE)
            except Exception as e:
                print("[ws closed]", e)
                break
            if s is not None:
                if t_first is None:
                    t_first = s["t"]
                    print("[3] BRINGUP 出现，采样中…")
                samples.append(s)
            elif t_first is not None and len(samples) > 0 and s is None:
                # 出现过后又消失 → 演出收束，多采两拍再收工
                for _extra in range(4):
                    await asyncio.sleep(0.05)
                break
            await asyncio.sleep(0.05)
        print(f"[4] 共 {len(samples)} 拍；演出生命周期 ≈ {(samples[-1]['t'] - samples[0]['t']) if samples else 0}ms")
        for s in samples:
            print(json.dumps(s, ensure_ascii=False))


asyncio.run(main())
