"""debug-blackbox-bringup-frames · Part 5 确定性验收（时间轴取值 + 静态夹具出像素）。

为什么分两段（Part 5 首轮失败教训）：演出寿命只有 ~2.5s 而逐帧截屏每张 ~0.3-0.5s，
采样跑到第 5 拍时组件已被 React 卸载 → 之后截的"卡片区"其实是聊天界面（mean 从 70 跳到
150.9），而失效节点上的 computed style 仍返回冻结值 → 假数据。

于是拆成：
  A 段（演出存活期内，只看数字、不截屏）：`el.__tl.time(t)` 采样 → 取到「GSAP 实际驱动出的」
     veil / noise 不透明度序列（集成验证：时间轴真的在驱动元素）
  B 段（克隆成静态夹具，慢慢出像素）：把 A 段取到的真实值回放到夹具上 → 逐时刻截屏 → PIL 统计
     「灯」的亮度包络；同帧差动（noise 峰值 vs 0）量「干扰」可见度
"""

import asyncio
import base64
import json
import os
import urllib.request

import websockets
from PIL import Image, ImageChops

P = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"
GUARD_KEY = "eureka.blackbox.bringup.done.v1"
OUT_DIR = r"d:\eureka_agent\test_reports\bringup_frames2"

NAV = '(() => { if (!location.hash.includes("agents")) location.hash = "#/agents"; return JSON.stringify({ hash: location.hash }) })()'
RELOAD = '(() => { location.reload(); return JSON.stringify({ ok: 1 }) })()'
CLEAR = f'(() => {{ sessionStorage.removeItem("{GUARD_KEY}"); return JSON.stringify({{ guard: sessionStorage.getItem("{GUARD_KEY}") }}) }})()'
GO_AGENTS = '(() => { location.hash = "#/agents"; return JSON.stringify({ h: location.hash }) })()'

PROBE = r"""
(() => {
  const card = document.querySelector('[data-blackbox="bringup"]');
  if (!card) return null;
  const tl = card.__tl;
  if (!tl) return JSON.stringify({ need: 'tl' });
  const cv = card.querySelector('canvas');
  if (!cv) return JSON.stringify({ need: 'canvas' });
  const layer = cv.parentElement;
  const veil = [...card.children].find((d) => getComputedStyle(d).zIndex === '3');
  if (!veil) return JSON.stringify({ need: 'veil' });
  const r = card.getBoundingClientRect();
  const out = { dpr: devicePixelRatio, dur: +tl.duration().toFixed(3),
    card: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }, series: [] };
  const ts = %s;
  const wasT = tl.time();
  tl.pause();
  for (const t of ts) {
    tl.time(t);
    out.series.push({ t: t, veil: +(+getComputedStyle(veil).opacity).toFixed(4),
                      noise: +(+getComputedStyle(layer).opacity).toFixed(4) });
  }
  tl.time(wasT);
  window.__fx = { card, tl, layer, veil, cv, url: cv.toDataURL() };
  return JSON.stringify(out);
})()
"""

# 克隆静态夹具：canvas 位图不随 cloneNode 复制 → 用原 canvas 的 toDataURL 作背景图铺回
FIXTURE = r"""
(() => {
  const { card, layer, url } = window.__fx;
  const old = document.getElementById('__bb_fix2'); if (old) old.remove();
  const c = card.cloneNode(true);
  c.id = '__bb_fix2';
  document.body.appendChild(c);
  const cvf = c.querySelector('canvas');
  const lf = cvf.parentElement;
  lf.style.backgroundImage = 'url(' + url + ')';
  lf.style.backgroundSize = '100% 100%';
  lf.style.imageRendering = 'pixelated';
  cvf.style.display = 'none';
  const vf = [...c.children].find((d) => getComputedStyle(d).zIndex === '3');
  card.style.display = 'none'; // 原件让位（React 不管理 display，不会被覆盖）
  window.__fix = { c, lf, vf };
  return JSON.stringify({ ok: true, children: c.children.length });
})()
"""

APPLY = r"""
(() => {
  const { lf, vf } = window.__fix;
  vf.style.opacity = '%s';
  lf.style.opacity = '%s';
  return JSON.stringify({ veil: vf.style.opacity, noise: lf.style.opacity });
})()
"""

TS = [0, 0.07, 0.12, 0.2, 0.28, 0.36, 0.45, 0.55, 0.62, 0.72, 0.86, 1.0, 1.4, 1.8, 2.1, 2.24]


async def send(ws, eid, method, params=None):
    await ws.send(json.dumps({"id": eid, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            return msg.get("result", {})


async def ev(ws, eid, expr):
    try:
        res = await send(ws, eid, "Runtime.evaluate", {"expression": expr, "returnByValue": True})
    except Exception as e:
        return {"__err": str(e)[:100]}
    if "exceptionDetails" in res or "result" not in res:
        return {"__err": json.dumps(res)[:200]}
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


def mean_l(im, box):
    g = im.crop(box).convert("L")
    px = list(g.getdata())
    return round(sum(px) / len(px), 1)


async def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    for f in os.listdir(OUT_DIR):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT_DIR, f))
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
        print(f"[2] dist={len(open(P,'rb').read())}B；清守卫 + hash 往返触发（reload 在 Electron 渲染层不生效，实测）")
        await ev(ws, 6, '(() => { for (const id of ["__tile_ctrl","__noise_ctrl","__bb_fix","__bb_fix2"])'
                        ' { const n = document.getElementById(id); if (n) n.remove(); }'
                        ' return JSON.stringify({ cleaned: 1 }) })()')
        await ev(ws, 3, CLEAR)
        await ev(ws, 4, '(() => { location.hash = "#/"; return JSON.stringify({ h: location.hash }) })()')
        await asyncio.sleep(1.0)
        await ev(ws, 5, GO_AGENTS)

        info = None
        for i in range(200):
            info = await ev(ws, 100 + i, PROBE % json.dumps(TS))
            if isinstance(info, dict) and "series" in info:
                break
            await asyncio.sleep(0.05)
        if not (isinstance(info, dict) and "series" in info):
            print("[!] 未取到时间轴/元素：", json.dumps(info, ensure_ascii=False))
            return
        print(f"[3] 卡片 = {json.dumps(info['card'])}  时间轴时长 = {info['dur']}s  dpr={info['dpr']}")
        print("[4] A 段 · 时间轴驱动真值（GSAP 集成验证）")
        for s in info["series"]:
            print(f"    t={s['t']:<5} veil={s['veil']:<7} noise={s['noise']}")

        fx = await ev(ws, 900, FIXTURE)
        print("[5] 静态夹具：", json.dumps(fx, ensure_ascii=False))
        await asyncio.sleep(3.0)  # 等原件收束卸载，夹具独占

        d = info["dpr"]
        card = info["card"]
        dbox = (int(card["x"] * d), int(card["y"] * d), int((card["x"] + card["w"]) * d), int((card["y"] + card["h"]) * d))
        print("[6] B 段 · 灯包络像素证据（veil 回放真值 → 截屏 → 卡片区平均亮度）")
        rows = []
        for i, s in enumerate(info["series"]):
            await ev(ws, 1000 + i, APPLY % (s["veil"], s["noise"]))
            p = await shot(ws, 1100 + i, f"lamp_t{str(s['t']).replace('.', '_')}.png")
            ml = mean_l(Image.open(p).convert("RGB"), dbox) if p else None
            rows.append({"t": s["t"], "veil": s["veil"], "noise": s["noise"], "cardMean": ml})
            print(f"    t={s['t']:<5} veil={s['veil']:<7} noise={s['noise']:<7} 卡片区 mean={ml}")
        dark = [r for r in rows if r["t"] == 0][0]["cardMean"]
        lit = max((r for r in rows if r["veil"] == 0), key=lambda r: r["noise"])["cardMean"]
        tail = [r for r in rows if r["t"] >= 2.1][0]["cardMean"]
        flick = [r for r in rows if 0 < r["t"] <= 0.62]
        nonmono = any(flick[i]["cardMean"] > flick[i - 1]["cardMean"] for i in range(1, len(flick)))
        print(f"[6] 判据：t=0 全黑({dark}) / 灯亮起+干扰峰值({lit}) / 干扰退尽后的静态卡面({tail})"
              f" / 打火段非单调({nonmono})"
              f" ⇒ {'通过' if dark < 12 and lit > dark + 30 and nonmono else '不达标'}")

        # 同帧差动必须在「灯已亮」的样本上做（veil>0 时干扰被黑幕压住，差值恒为 0）
        peak = max((s for s in info["series"] if s["veil"] < 0.05), key=lambda s: s["noise"])
        await ev(ws, 1200, APPLY % (peak["veil"], peak["noise"]))
        pa = await shot(ws, 1201, "noise_on.png")
        await ev(ws, 1202, APPLY % (peak["veil"], 0))
        pb = await shot(ws, 1203, "noise_off.png")
        ia, ib = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
        ga, gb = ia.crop(dbox).convert("L"), ib.crop(dbox).convert("L")
        dp = list(ImageChops.difference(ga, gb).getdata())
        nz = sum(1 for v in dp if v > 2)
        ok = sum(dp) / len(dp) > 15 and 100 * nz / len(dp) > 50
        print(f"[7] 干扰同帧差动（t={peak['t']} noise={peak['noise']}）：on={mean_l(ia, dbox)} off={mean_l(ib, dbox)}"
              f" | A−B max={max(dp)} mean={sum(dp)/len(dp):.2f} 变化像素={100*nz/len(dp):.1f}% ⇒ {'可见' if ok else '不达标'}")


asyncio.run(main())
