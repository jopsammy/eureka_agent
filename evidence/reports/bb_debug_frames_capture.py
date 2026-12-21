"""debug-blackbox-bringup-frames · 演出帧序列抓取 + 几何/合成实测。

目的（popper-sword 观测层）：把「启动效果差」从主观吐槽变成可复算证据。

测量项（每拍）：
  G1 噪声层 getBoundingClientRect vs window.innerWidth/Height
     —— 判定「全屏雪花」是否真覆盖视口（含 containing block 陷阱检验）
  G2 辉光层 rect vs 卡片 rect —— 判定光晕是否盖住内容、几何是否同心
  G3 卡片 computed transform/filter/animationFillMode —— 判定 filter 是否常驻（containing block 是否长期成立）
  G4 逐帧截屏 PNG（人类可直接翻帧看节奏）

触发：清 sessionStorage 守卫 → 字节级重写 dist → vite HMR 重挂 BlackboxCorner → 演出重现。
"""

import asyncio
import base64
import json
import os
import urllib.request

import websockets

P = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"
GUARD_KEY = "eureka.blackbox.bringup.done.v1"
OUT_DIR = r"d:\eureka_agent\test_reports\bringup_frames"
MAX_FRAMES = 20

SAMPLE = r"""
(() => {
  const bu = document.querySelector('[data-blackbox="bringup"]');
  if (!bu) return null;
  const all = [...bu.querySelectorAll('div')];
  const noise = all.find(d => getComputedStyle(d).mixBlendMode === 'screen');
  const glow = all.find(d => String(d.style.animation || '').includes('bb-glow'));
  const R = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
  };
  const ncs = noise ? getComputedStyle(noise) : null;
  const gcs = glow ? getComputedStyle(glow) : null;
  const bcs = getComputedStyle(bu);
  return JSON.stringify({
    t: Math.round(performance.now()),
    win: { w: window.innerWidth, h: window.innerHeight },
    card: R(bu),
    cardZ: bcs.zIndex,
    cardFilter: bcs.filter,
    cardTransform: bcs.transform,
    cardAnim: bcs.animationName + ' ' + bcs.animationDuration + ' ' + bcs.animationFillMode,
    noise: R(noise),
    noiseOp: ncs ? ncs.opacity : null,
    noiseBlend: ncs ? ncs.mixBlendMode : null,
    noisePos: ncs ? ncs.position : null,
    glow: R(glow),
    glowOp: gcs ? gcs.opacity : null,
    glowZ: gcs ? gcs.zIndex : null,
    noiseZ: ncs ? ncs.zIndex : null,
    rows: bu.querySelectorAll('div[style*="gridTemplateColumns"]').length,
    text: bu.textContent.replace(/\s+/g, ' ').slice(0, 60)
  });
})()
"""


async def send(ws, eid, method, params=None):
    await ws.send(json.dumps({"id": eid, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            return msg.get("result", {})


async def ev(ws, eid, expr):
    res = await send(ws, eid, "Runtime.evaluate",
                     {"expression": expr, "returnByValue": True})
    if "exceptionDetails" in res:
        return {"__exc": json.dumps(res["exceptionDetails"])[:300]}
    v = res["result"].get("value")
    return json.loads(v) if v is not None else None


async def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    for f in os.listdir(OUT_DIR):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT_DIR, f))

    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024) as ws:
        await send(ws, 0, "Page.enable")
        r = await ev(ws, 1, r"(() => { if (!location.hash.includes('agents')) location.hash = '#/agents'; return JSON.stringify({path: location.hash}) })()")
        print("[0] navigate:", json.dumps(r, ensure_ascii=False))
        for _ in range(20):
            await asyncio.sleep(0.3)
            c = await ev(ws, 2, r'(() => JSON.stringify({chain: !!document.querySelector("[data-blackbox=chain]")}))()')
            if isinstance(c, dict) and c.get("chain"):
                print("[0] chain 就绪")
                break
        r = await ev(ws, 3, f"(() => {{ sessionStorage.removeItem('{GUARD_KEY}'); return JSON.stringify({{guard: sessionStorage.getItem('{GUARD_KEY}')}}) }})()")
        print("[1] guard:", json.dumps(r, ensure_ascii=False))
        data = open(P, "rb").read()
        open(P, "wb").write(data)
        print(f"[2] dist rewritten byte-identical ({len(data)}B) → HMR 触发")

        eid = 100
        samples = []
        i = 0
        for _ in range(400):
            eid += 1
            s = await ev(ws, eid, SAMPLE)
            if s is not None:
                if i < MAX_FRAMES:
                    eid += 1
                    shot = await send(ws, eid, "Page.captureScreenshot", {"format": "png"})
                    b64 = shot.get("data")
                    if b64:
                        p = os.path.join(OUT_DIR, f"f{i:02d}_t{s['t']}.png")
                        open(p, "wb").write(base64.b64decode(b64))
                        s["png"] = os.path.basename(p)
                    i += 1
                samples.append(s)
            elif samples:
                break
            await asyncio.sleep(0.06)

        print(f"[3] 共 {len(samples)} 拍，截屏 {i} 张 → {OUT_DIR}")
        if samples:
            print(f"[3] 生命周期 ≈ {samples[-1]['t'] - samples[0]['t']}ms")
        for s in samples:
            print(json.dumps(s, ensure_ascii=False))


asyncio.run(main())
