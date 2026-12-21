"""debug-blackbox-bringup-frames · Part 2 差动实验 + 峰值定格。

两个待验命题（不靠推断，靠差动测量）：
  H1「全屏雪花其实是卡片大小的矩形」——containing block 陷阱
     差动：保持 transform → 测噪声 rect；去掉 transform/filter → 再测
     若前者 = 卡片盒、后者 = 视口，则因果成立（不是观感问题，是 CSS 定位问题）。
  H2「峰值可见度」——定格峰值（灯关掉/辉光强制 1.0/噪声强制 0.85）逐张截屏，
     交给 PIL 算卡片区与视口区的亮度统计（客观数字，不靠形容词）。

截屏落盘 → bringup_frames/，统计 → stdout。
"""

import asyncio
import base64
import json
import os
import urllib.request

import websockets
from PIL import Image

P = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"
GUARD_KEY = "eureka.blackbox.bringup.done.v1"
OUT_DIR = r"d:\eureka_agent\test_reports\bringup_frames"

NAV = '(() => { if (!location.hash.includes("agents")) location.hash = "#/agents"; return JSON.stringify({ hash: location.hash }) })()'

STASH = r"""
(() => {
  const bu = document.querySelector('[data-blackbox="bringup"]');
  if (!bu) return null;
  const all = [...bu.querySelectorAll('div')];
  const noise = all.find(d => getComputedStyle(d).mixBlendMode === 'screen');
  const glow = all.find(d => String(d.style.animation || '').includes('bb-glow'));
  window.__bb = { bu, noise, glow };
  const R = (el) => { const r = el.getBoundingClientRect();
    return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  return JSON.stringify({ card: R(bu), noise: R(noise), glow: R(glow), win: { w: innerWidth, h: innerHeight } });
})()
"""

# H1 差动：去 transform（并归位）→ 噪声 rect 应变视口大小
DIFF_OFF = r"""
(() => {
  const { bu, noise } = window.__bb;
  bu.style.transform = 'none'; bu.style.left = '0px'; bu.style.top = '0px';
  const r = noise.getBoundingClientRect();
  return JSON.stringify({ noise: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }, win: { w: innerWidth, h: innerHeight } });
})()
"""
DIFF_ON = r"""
(() => {
  const { bu, noise } = window.__bb;
  bu.style.transform = 'translate(-50%, -50%)'; bu.style.left = '50%'; bu.style.top = '50%';
  const r = noise.getBoundingClientRect();
  return JSON.stringify({ noise: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }, win: { w: innerWidth, h: innerHeight } });
})()
"""

# 峰值定格（注意：CSS 动画声明优先级高于普通 inline style，必须先关动画再写 inline）
FREEZE = r"""
(() => {
  const { bu, noise, glow } = window.__bb;
  bu.style.animation = 'none'; bu.style.filter = 'none';
  glow.style.animation = 'none'; glow.style.opacity = '0.9';
  noise.style.animation = 'none'; noise.style.transition = 'none'; noise.style.opacity = '0.85';
  noise.style.mixBlendMode = 'screen';
  return JSON.stringify({ ok: true });
})()
"""

PATCH = r"""
(() => {
  const { glow, noise } = window.__bb;
  const p = %s;
  if (p.glow !== undefined) glow.style.opacity = String(p.glow);
  if (p.blend !== undefined) noise.style.mixBlendMode = p.blend;
  return JSON.stringify({ glow: glow.style.opacity, blend: noise.style.mixBlendMode });
})()
"""


async def send(ws, eid, method, params=None):
    await ws.send(json.dumps({"id": eid, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            return msg.get("result", {})


async def ev(ws, eid, expr):
    res = await send(ws, eid, "Runtime.evaluate", {"expression": expr, "returnByValue": True})
    if "exceptionDetails" in res:
        return {"__exc": json.dumps(res["exceptionDetails"])[:300]}
    v = res["result"].get("value")
    return json.loads(v) if v is not None else None


async def shot(ws, eid, name):
    r = await send(ws, eid, "Page.captureScreenshot", {"format": "png"})
    b64 = r.get("data")
    if not b64:
        return None
    p = os.path.join(OUT_DIR, name)
    open(p, "wb").write(base64.b64decode(b64))
    return p


def stats(path, card):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    box = (card["x"], card["y"], card["x"] + card["w"], card["y"] + card["h"])
    cr = im.crop(box).convert("L")
    px = list(cr.getdata())
    mean = sum(px) / len(px)
    var = sum((v - mean) ** 2 for v in px) / len(px)
    # 视口左带（卡片之外，验证「卡片以外完全无干扰」）
    out = im.crop((0, 0, max(1, card["x"] - 4), H)).convert("L")
    opx = list(out.getdata())
    omean = sum(opx) / len(opx)
    ovar = sum((v - omean) ** 2 for v in opx) / len(opx)
    return {"size": [W, H], "cardMean": round(mean, 1), "cardStd": round(var ** 0.5, 1),
            "outMean": round(omean, 1), "outStd": round(ovar ** 0.5, 1)}


async def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024) as ws:
        await send(ws, 0, "Page.enable")
        await ev(ws, 1, NAV)
        for _ in range(20):
            await asyncio.sleep(0.3)
            c = await ev(ws, 2, r'(() => JSON.stringify({chain: !!document.querySelector("[data-blackbox=chain]")}))()')
            if isinstance(c, dict) and c.get("chain"):
                break
        r = await ev(ws, 3, f'(() => {{ sessionStorage.removeItem("{GUARD_KEY}");'
                             f' return JSON.stringify({{ guard: sessionStorage.getItem("{GUARD_KEY}") }}) }})()')
        print("[1] guard:", json.dumps(r, ensure_ascii=False))
        data = open(P, "rb").read()
        open(P, "wb").write(data)
        print("[2] dist rewritten → HMR 触发")

        geo = None
        for _ in range(120):
            geo = await ev(ws, 10, STASH)
            if geo:
                break
            await asyncio.sleep(0.05)
        if not geo:
            print("[!] 演出未出现")
            return
        print("[3] 几何（现状）：", json.dumps(geo, ensure_ascii=False))

        a = await ev(ws, 11, DIFF_OFF)
        b = await ev(ws, 12, DIFF_ON)
        print("[4] H1 差动 · 去 transform/filter：", json.dumps(a, ensure_ascii=False))
        print("[4] H1 差动 · 保持 transform：   ", json.dumps(b, ensure_ascii=False))

        await ev(ws, 13, FREEZE)
        p1 = await shot(ws, 14, "peak_as_is.png")
        await ev(ws, 15, PATCH % '{"glow": 0}')
        p2 = await shot(ws, 16, "peak_noise_only.png")
        await ev(ws, 17, PATCH % '{"glow": 0.9, "blend": "normal"}')
        p3 = await shot(ws, 18, "peak_blend_normal.png")

        card = geo["card"]
        for p in (p1, p2, p3):
            if p:
                print("[5]", os.path.basename(p), json.dumps(stats(p, card), ensure_ascii=False))


asyncio.run(main())
