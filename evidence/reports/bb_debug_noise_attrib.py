"""debug-blackbox-bringup-frames · Part 3 噪声可见度归因（夹具化，免时序竞态）。

问题：噪声层强制 0.85 + screen 混合 + 关掉灯 filter，卡片里仍几乎看不到雪花。

做法：演出出现的瞬间把卡片 clone 到 body 上做**静态夹具**（关动画、冻结参数），
原体自行收束后可从容做同帧差动实验，不受 2.5s 生命周期限制。

实验：
  H1 containing block 差动：夹具卡去 transform/filter → 噪声 rect 是否变成视口大小
  H2 可见度归因：A 原样(0.85 screen) / B 噪声 display:none / C 贴片贴到卡外对照 div
     —— A−B 逐像素差 = 噪声对最终合成的真实贡献；C 有雪而 A 无雪 ⇒ 卡片上下文吃掉
  H3 混合模式对照：D 改 normal 再看
  H4 范围对照：E 把噪声层移到 body 下（inset:0）→ 真·全屏雪花的观感基准
坐标：截图是设备像素（DPR），rect 是 CSS 像素，统计前必须乘 DPR。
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
OUT_DIR = r"d:\eureka_agent\test_reports\bringup_frames"

NAV = '(() => { if (!location.hash.includes("agents")) location.hash = "#/agents"; return JSON.stringify({ hash: location.hash }) })()'

# ① 出现即克隆成夹具并冻结
CLONE = r"""
(() => {
  const bu = document.querySelector('[data-blackbox="bringup"]');
  if (!bu) return null;
  const src = [...bu.querySelectorAll('div')];
  const noise = src.find(d => getComputedStyle(d).mixBlendMode === 'screen');
  const glow = src.find(d => String(d.style.animation || '').includes('bb-glow'));
  if (!noise || !glow) return null;
  const keep = document.getElementById('__bb_fix'); if (keep) keep.remove();
  const c = bu.cloneNode(true);
  c.id = '__bb_fix';
  document.body.appendChild(c);
  const all = [...c.querySelectorAll('div')];
  const n2 = all.find(d => getComputedStyle(d).mixBlendMode === 'screen');
  const g2 = all.find(d => String(d.style.animation || '').includes('bb-glow'));
  c.style.animation = 'none'; c.style.filter = 'none';
  g2.style.animation = 'none'; g2.style.opacity = '0.9';
  n2.style.animation = 'none'; n2.style.transition = 'none'; n2.style.opacity = '0.85';
  window.__fx = { c, n: n2, g: g2 };
  const R = (el) => { const r = el.getBoundingClientRect();
    return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  const cs = getComputedStyle(n2);
  return JSON.stringify({
    dpr: devicePixelRatio, card: R(c), noise: R(n2), glow: R(g2), win: {w: innerWidth, h: innerHeight},
    bgLen: String(n2.style.backgroundImage).length,
    bgHead: String(n2.style.backgroundImage).slice(0, 48),
    noiseSize: cs.backgroundSize, noiseRepeat: cs.backgroundRepeat
  });
})()
"""

DIFF_OFF = r"""
(() => {
  const { c, n } = window.__fx;
  c.style.transform = 'none'; c.style.left = '0px'; c.style.top = '0px';
  const r = n.getBoundingClientRect();
  return JSON.stringify({ noise: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }, win: { w: innerWidth, h: innerHeight } });
})()
"""
DIFF_ON = r"""
(() => {
  const { c, n } = window.__fx;
  c.style.transform = 'translate(-50%, -50%)'; c.style.left = '50%'; c.style.top = '50%';
  const r = n.getBoundingClientRect();
  return JSON.stringify({ noise: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) } });
})()
"""
SET = r"""
(() => {
  const { c, n, g } = window.__fx;
  const p = %s;
  const ctrl = document.getElementById('__noise_ctrl'); if (ctrl) ctrl.remove();
  n.style.display = ''; n.style.inset = '0'; n.parentElement === c || c.appendChild(n);
  n.style.opacity = '0.85'; n.style.mixBlendMode = 'screen'; g.style.opacity = '0.9';
  if (p.mode === 'B') n.style.display = 'none';
  if (p.mode === 'C') {
    const d = document.createElement('div');
    d.id = '__noise_ctrl';
    d.style.cssText = 'position:fixed;left:16px;top:16px;width:420px;height:200px;z-index:2147483000;'
      + 'pointer-events:none;opacity:0.85;mix-blend-mode:screen;background-repeat:repeat;';
    d.style.backgroundImage = n.style.backgroundImage;
    document.body.appendChild(d);
  }
  if (p.mode === 'D') n.style.mixBlendMode = 'normal';
  if (p.mode === 'E') { document.body.appendChild(n); n.style.inset = '0'; }
  if (p.mode === 'F') g.style.opacity = '0';                       // 噪声 over 近黑卡片底（无辉光）
  if (p.mode === 'G') { g.style.opacity = '0'; n.style.display = 'none'; }  // 同帧基线
  if (p.mode === 'H') {                                            // 贴片本体对照：不透明黑底 + 无混合
    const d = document.createElement('div');
    d.id = '__tile_ctrl';
    d.style.cssText = 'position:fixed;left:16px;top:16px;width:420px;height:200px;z-index:2147483000;'
      + 'pointer-events:none;background-color:#000;background-repeat:repeat;mix-blend-mode:normal;opacity:1;';
    d.style.backgroundImage = n.style.backgroundImage;
    document.body.appendChild(d);
  }
  const R = (el) => { const r = el.getBoundingClientRect();
    return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  return JSON.stringify({ mode: p.mode, noise: R(n), parent: n.parentElement.id || n.parentElement.tagName });
})()
"""


async def send(ws, eid, method, params=None):
    await ws.send(json.dumps({"id": eid, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            return msg.get("result", {})


async def ev(ws, eid, expr):
    try:
        res = await send(ws, eid, "Runtime.evaluate", {"expression": expr, "returnByValue": True})
    except Exception as e:  # 导航/重载期上下文被销毁 → 视作「本拍无数据」
        return {"__err": str(e)[:120]}
    if "exceptionDetails" in res:
        return {"__exc": json.dumps(res["exceptionDetails"])[:300]}
    if "result" not in res:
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


def st(im_l):
    px = list(im_l.getdata())
    m = sum(px) / len(px)
    return round(m, 1), round((sum((v - m) ** 2 for v in px) / len(px)) ** 0.5, 1)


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
        await ev(ws, 3, f'(() => {{ sessionStorage.removeItem("{GUARD_KEY}");'
                        f' return JSON.stringify({{ guard: sessionStorage.getItem("{GUARD_KEY}") }}) }})()')
        # 触发：hash 往返（#/ → #/agents）强制 navbar 卸载/重挂 → BlackboxCorner 冷挂载
        # （守卫已清 ⇒ 演出必重现）。比 HMR 可靠：React Refresh 会保留 bringupActive 状态，
        # 已收束过的实例不会因热更新重弹。
        raw = open(P, "rb").read()
        print(f"[2] dist={len(raw)}B；hash 往返触发")
        await ev(ws, 4, '(() => { location.hash = "#/"; return JSON.stringify({ h: location.hash }) })()')
        await asyncio.sleep(1.0)
        await ev(ws, 5, '(() => { location.hash = "#/agents"; return JSON.stringify({ h: location.hash }) })()')

        geo = None
        for _ in range(240):
            geo = await ev(ws, 10, CLONE)
            if isinstance(geo, dict) and "card" in geo:
                break
            await asyncio.sleep(0.08)
        if not geo:
            print("[!] 演出未出现（夹具未建立）")
            return
        print("[3] 夹具几何：", json.dumps(geo, ensure_ascii=False))
        d = geo["dpr"]
        card = geo["card"]
        dbox = (int(card["x"] * d), int(card["y"] * d), int((card["x"] + card["w"]) * d), int((card["y"] + card["h"]) * d))

        await asyncio.sleep(3.0)  # 等原体收束消失，夹具独占屏幕
        print("[3b] 原体已收束:", json.dumps(await ev(ws, 11, r'(() => JSON.stringify({n: document.querySelectorAll("[data-blackbox=bringup]").length}))()'), ensure_ascii=False))

        print("[4] H1 去 transform/filter:", json.dumps(await ev(ws, 12, DIFF_OFF), ensure_ascii=False))
        print("[4] H1 保持 transform:     ", json.dumps(await ev(ws, 13, DIFF_ON), ensure_ascii=False))

        shots = {}
        for i, mode in enumerate(["A", "B", "C", "D", "E", "F", "G", "H"]):
            r = await ev(ws, 20 + i, SET % json.dumps({"mode": mode}))
            p = await shot(ws, 40 + i, f"attrib_{mode}.png")
            shots[mode] = p
            print(f"[5] {mode}:", json.dumps(r, ensure_ascii=False))

        imA, imB, imC, imD, imE, imF, imG, imH = (Image.open(shots[m]).convert("RGB") for m in "ABCDEFGH")
        gA, gB = imA.crop(dbox).convert("L"), imB.crop(dbox).convert("L")
        print("[6] 卡片区 A(0.85 screen):", st(gA), " B(噪声关):", st(gB))
        dp = list(ImageChops.difference(gA, gB).getdata())
        nz = sum(1 for v in dp if v > 2)
        print(f"[6] A−B 逐像素差 max={max(dp)} mean={sum(dp)/len(dp):.2f} 变化像素={100*nz/len(dp):.1f}%")
        cbox = (int(16 * d), int(16 * d), int(436 * d), int(216 * d))
        print("[6] C 卡外对照 div:", st(imC.crop(cbox).convert("L")))
        print("[6] D 卡片区(normal 混合):", st(imD.crop(dbox).convert("L")))
        # E：噪声在全屏 → 取卡片区与卡片外一条带
        print("[6] E 全屏噪声 · 卡片区:", st(imE.crop(dbox).convert("L")),
              " 卡外带(x=560..860,y=460..560):", st(imE.crop((int(560*d), int(460*d), int(860*d), int(560*d))).convert("L")),
              " 基线(同区 B 帧):", st(imB.crop((int(560*d), int(460*d), int(860*d), int(560*d))).convert("L")))
        # F/G：暗底对照（辉光关）——噪声在近黑底上到底能不能看得见
        gF, gG = imF.crop(dbox).convert("L"), imG.crop(dbox).convert("L")
        print("[6] F 卡片区(辉光关·噪声0.85 screen):", st(gF), " G 同帧基线(辉光关·噪声关):", st(gG))
        dp2 = list(ImageChops.difference(gF, gG).getdata())
        nz2 = sum(1 for v in dp2 if v > 2)
        print(f"[6] F−G 逐像素差 max={max(dp2)} mean={sum(dp2)/len(dp2):.2f} 变化像素={100*nz2/len(dp2):.1f}%"
              f"  ⇒ 近黑底上噪声{'可见' if sum(dp2)/len(dp2) > 8 else '仍不可见'}")
        # H：贴片本体（不透明黑底 + 无混合）——贴片到底画没画出来
        tbox = (int(24 * d), int(24 * d), int(420 * d), int(200 * d))
        gh = imH.crop(tbox).convert("L")
        px = sorted(gh.getdata())
        p99 = px[int(len(px) * 0.99)]
        print("[6] H 贴片本体(黑底+normal+opacity1):", st(gh),
              f" p99={p99} 亮像素(>128)占比={100*sum(1 for v in px if v>128)/len(px):.1f}%"
              f" ⇒ 贴片{'有效' if p99 > 200 else '几乎全黑（贴片本身没内容）'}")


asyncio.run(main())
