"""批 3.1 确定性验收（进度驱动干扰 + 软化调色 + 收尾呼吸）。

与 bb_debug_accept_envelope.py 的差异（为什么另起脚本）：
批 3.1 后干扰不再挂在时间轴上（固定时长淡出已否决，改由「自查进度 effect」驱动），
旧 A 段的 `tl.pause(); tl.time(t)` 取不到 noise 真值（pause 只能定时间轴，进度 tween 在轴外）。

两段式（沿用 Part 5 假数据事故教训）：
  A 段（演出存活期内，只看数字、不截屏）：每 ~90ms 轮询 computed opacity
     veil / noise + 已渲染自查行数（→ 未定项数）→ 真值时间序列
  B 段（克隆静态夹具，慢慢出像素）：回放 A 段真值 → 截屏 → PIL 统计
     灯包络 / 干扰同帧差动 / 软化调色板（无纯白点、灰蓝调）/ 呼吸帧
"""

import asyncio
import base64
import io
import json
import os
import urllib.request

import websockets
from PIL import Image, ImageChops

P = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"
GUARD_KEY = "eureka.blackbox.bringup.done.v1"
OUT_DIR = r"d:\eureka_agent\test_reports\bringup_frames3"
# 与 BlackboxBringup.ITEM_BEAT_SEC 同步（每项低保，秒）——批 3.3
ITEM_BEAT = 0.55

NAV = '(() => { if (!location.hash.includes("agents")) location.hash = "#/agents"; return JSON.stringify({ hash: location.hash }) })()'
CLEAR = f'(() => {{ sessionStorage.removeItem("{GUARD_KEY}"); return JSON.stringify({{ guard: sessionStorage.getItem("{GUARD_KEY}") }}) }})()'
GO_AGENTS = '(() => { location.hash = "#/agents"; return JSON.stringify({ h: location.hash }) })()'

# 每拍采样：t = 演出真实时钟（__tl.time()，首轮教训：采样相对时钟会错过灯起点）；
# pending = 组件根 data-pending 观测钩子（首轮教训：DOM 行数推断不可靠）
SAMPLE = r"""
(() => {
  const card = document.querySelector('[data-blackbox="bringup"]');
  if (!card) return null;
  if (!card.__tl) return JSON.stringify({ need: 'tl' });
  const cv = card.querySelector('canvas');
  if (!cv) return JSON.stringify({ need: 'canvas' });
  const layer = cv.parentElement;
  const veil = [...card.children].find((d) => getComputedStyle(d).zIndex === '3');
  const first = !window.__cap;
  if (first) { const r = card.getBoundingClientRect();
    window.__cap = { url: cv.toDataURL(),
      card: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
      dpr: devicePixelRatio }; }
  return JSON.stringify({
    t: +card.__tl.time().toFixed(3),
    wall: +performance.now().toFixed(1),
    veil: +(+getComputedStyle(veil).opacity).toFixed(4),
    noise: +(+getComputedStyle(layer).opacity).toFixed(4),
    pending: +card.dataset.pending,
    revealed: +(card.dataset.revealed || 0),
    shake: cv.dataset.shake || null,
    dpr: window.__cap.dpr, card: window.__cap.card,
    url: first ? window.__cap.url : null
  });
})()
"""

FIXTURE = r"""
(() => {
  const card = document.querySelector('[data-blackbox="bringup"]');
  if (!card) return JSON.stringify({ gone: true });
  const old = document.getElementById('__bb_fix3'); if (old) old.remove();
  const c = card.cloneNode(true);
  c.id = '__bb_fix3';
  document.body.appendChild(c);
  const cvf = c.querySelector('canvas');
  const lf = cvf.parentElement;
  lf.style.backgroundImage = 'url(' + window.__cap.url + ')';
  lf.style.backgroundSize = '100% 100%';
  lf.style.imageRendering = 'pixelated';
  cvf.style.display = 'none';
  const vf = [...c.children].find((d) => getComputedStyle(d).zIndex === '3');
  card.style.display = 'none';
  window.__fix = { c, lf, vf };
  return JSON.stringify({ ok: true });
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

# 抓干扰层 canvas 位图（重绘存在性的旁证；位移真值走 SAMPLE 的 shake 钩子）
GRAB_CANVAS = ('(() => { const c = document.querySelector(\'[data-blackbox="bringup"]\');'
               ' if (!c) return null; const cv = c.querySelector("canvas");'
               ' return cv ? cv.toDataURL() : null })()')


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


async def evraw(ws, eid, expr):
    """返回未做 JSON 解析的原始值（用于 dataURL 这类非 JSON 字符串）。"""
    try:
        res = await send(ws, eid, "Runtime.evaluate", {"expression": expr, "returnByValue": True})
    except Exception:
        return None
    if "result" not in res:
        return None
    return res["result"].get("value")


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
        if f.endswith((".png", ".json", ".dataurl")):
            os.remove(os.path.join(OUT_DIR, f))
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024) as ws:
        await send(ws, 0, "Page.enable")
        # 渲染层后台节流对策（实测：窗口失焦时 rAF ~1Hz + lagSmoothing 把每拍压成 33ms，
        # 演出时钟比墙钟慢几十倍，组件按墙钟收束时时间轴才走到 0.1s）——强制焦点仿真
        await send(ws, 7, "Emulation.setFocusEmulationEnabled", {"enabled": True})
        # 批 3.5 补：仿真只骗页面 API，rAF 节流由合成器驱动骗不过（04:04 无人类在场复测
        # 实测仍 2.9Hz）——必须物理把窗口带到前台
        await send(ws, 8, "Page.bringToFront")
        await ev(ws, 1, NAV)
        for _ in range(20):
            await asyncio.sleep(0.3)
            c = await ev(ws, 2, r'(() => JSON.stringify({chain: !!document.querySelector("[data-blackbox=chain]")}))()')
            if isinstance(c, dict) and c.get("chain"):
                break
        print(f"[2] dist={len(open(P,'rb').read())}B；清守卫 + hash 往返触发")
        await ev(ws, 6, '(() => { for (const id of ["__tile_ctrl","__noise_ctrl","__bb_fix","__bb_fix2","__bb_fix3"])'
                        ' { const n = document.getElementById(id); if (n) n.remove(); }'
                        ' delete window.__cap; return JSON.stringify({ cleaned: 1 }) })()')
        await ev(ws, 3, CLEAR)
        await ev(ws, 4, '(() => { location.hash = "#/"; return JSON.stringify({ h: location.hash }) })()')
        await asyncio.sleep(1.0)
        await ev(ws, 5, GO_AGENTS)

        # ---- A 段：实况采样（~90ms × 60 拍；夹具在第 2 拍后就建——原件 display:none 后
        #      GSAP 仍驱动它，computed opacity 照读；原件卸载也不影响已建夹具） ----
        series, url, card, dpr, gone, fix_built = [], None, None, 2, 0, False
        motion: list[tuple[int, str]] = []
        for i in range(60):
            s = await ev(ws, 100 + i, SAMPLE)
            if not isinstance(s, dict) or "t" not in s:
                gone += 1
                if gone >= 3 and series:
                    break
                await asyncio.sleep(0.09)
                continue
            gone = 0
            if s.get("url"):
                url, card, dpr = s["url"], s["card"], s["dpr"]
            series.append({"t": s["t"], "wall": s["wall"], "veil": s["veil"], "noise": s["noise"],
                           "pending": s["pending"], "revealed": s.get("revealed"), "shake": s.get("shake")})
            if not fix_built and len(series) >= 2:
                fx = await ev(ws, 900, FIXTURE)
                print("[5] 静态夹具（演出期内建立）：", json.dumps(fx, ensure_ascii=False))
                fix_built = True
            # 重绘采帧：仅在「灯已亮 + 干扰仍强」时抓，且**分散在整个干扰期**（每 8 拍一帧）
            if s["veil"] < 0.1 and s["noise"] > 0.5 and len(motion) < 5 and (len(series) - 1) % 8 == 5:
                g = await evraw(ws, 700 + len(motion), GRAB_CANVAS)
                if isinstance(g, str) and g.startswith("data:image"):
                    motion.append((len(series) - 1, g))
                else:
                    print(f"    [dbg] 抓帧未命中 series_idx={len(series) - 1} rel≈{len(series) * 0.096:.2f}: "
                          f"{type(g).__name__} {str(g)[:60]}")
            await asyncio.sleep(0.09)
        if len(series) < 10 or not url:
            print("[!] 采样失败：", len(series), "拍，url:", bool(url))
            return
        open(os.path.join(OUT_DIR, "series.json"), "w", encoding="utf-8").write(json.dumps(series, ensure_ascii=False))
        # 挂载相对时钟：tl.time() 在 0.86s（灯轴时长）封顶，收尾/呼吸都在封顶后——
        # 用「时间轴仍在走」的样本反推挂载墙钟，再用墙钟推出全程挂载相对时刻
        anchor = next((s for s in series if 0.05 < s["t"] < 0.85), None)
        if not anchor:
            print("[!] 无时间轴锚点样本（采样全部落在灯轴外）"); return
        mount_wall = anchor["wall"] - anchor["t"] * 1000
        for s in series:
            s["rel"] = round((s["wall"] - mount_wall) / 1000, 3)
        print(f"[3] A 段实况采样 {len(series)} 拍（rel {series[0]['rel']}s → {series[-1]['rel']}s）")
        for s in series[::3]:
            print(f"    rel={s['rel']:<6} veil={s['veil']:<7} noise={s['noise']:<7} "
                  f"pending={s['pending']} revealed={s.get('revealed')}")

        # ---- 逐项低保（批 3.3 核心）：每一条启动项都拿到它的低保节拍 ----
        first_at: dict[int, float] = {}
        for s in series:
            rv = s.get("revealed")
            if isinstance(rv, int) and rv not in first_at and s["veil"] < 0.02:
                first_at[rv] = s["rel"]
        seq = sorted(first_at.items())
        gaps = [round(seq[i][1] - seq[i - 1][1], 3) for i in range(1, len(seq))]
        max_rev = max((rv for rv, _ in seq), default=0)
        ok_beat = max_rev >= 4 and len(gaps) >= 3 and min(gaps) >= ITEM_BEAT * 0.7
        print(f"[4a] 逐项低保：展开序列(rel,条数)={[(round(r, 2), n) for n, r in seq]}")
        print(f"     相邻间隔={gaps}（判据 min ≥ ITEM_BEAT×0.7 = {round(ITEM_BEAT * 0.7, 3)}s）"
              f" ⇒ {'通过' if ok_beat else '不达标'}")

        # ---- A 段断言（灯包络非单调已在批 3 锚定且本批未改动灯，此处只验批 3.1/3.2/3.3 新增语义） ----
        t_lit = next((s["rel"] for s in series if s["veil"] < 0.02), None)
        plateau = max((s["noise"] for s in series if 0.86 <= s["rel"] <= 1.05), default=0)
        t_zero = next((s["rel"] for s in series if s["noise"] < 0.02), None)
        breath = max((s["veil"] for s in series if t_zero and s["rel"] >= t_zero), default=0)
        # 判据口径：用**相对量**（干扰可见期）而非绝对时刻——探针环境（CDP 阻塞 + gsap
        # lagSmoothing）使 ticker 落后墙钟 ~0.3-0.4s，按墙钟反推的 rel 系统性偏小；
        # 人类真实环境两钟一致。故只断言「灯亮到归零的可见期足够覆盖晃动包络」。
        visible_sec = (t_zero - t_lit) if (t_zero is not None and t_lit is not None) else None
        visible_fmt = f"{visible_sec:.2f}" if visible_sec is not None else "未观测到"
        ok_a = (t_lit is not None and 0.6 <= t_lit <= 1.2 and plateau >= 0.7
                and visible_sec is not None and visible_sec >= 1.2 and breath >= 0.02)
        print(f"[4] A 段断言：灯亮 rel={t_lit}s（0.6–1.2）/ 灯亮瞬间干扰峰值={plateau}（≥0.7）/ "
              f"干扰可见期={visible_fmt}s（判据 ≥1.2，批 3.5 随 3s→2s 同步修订；"
              f"理论 = 灯 0.86 + 每项低保 0.28×4 + 平滑 ≈ 2.1s，"
              f"探针环境 clock 偏差 −0.3s；归零 rel={t_zero}s）/ 呼吸峰值 veil={breath}（≥0.02）"
              f" ⇒ {'通过' if ok_a else '不达标'}")

        # ---- 晃动验证（批 3.2「老式电视要晃一小段」）----
        # 口径修正（批 3.2 实测）：帧间 diff 被「逐帧新随机点」主导（≈19），**不能**证明位移；
        # 位移真值取自 paint 写入的 `dataset.shake`（钩子，与 shakeOffsetAt 同源）——
        # 这同时验证「常量 → 装配」的正确性（GN-004 OBS-11a 教训）。
        shakes = []
        for s in series:
            if s.get("shake"):
                try:
                    sx, sy = (int(v) for v in s["shake"].split(","))
                    shakes.append((s["rel"], s["veil"], sx, sy))
                except ValueError:
                    pass
        # 窗口一律**相对灯亮时刻**（同为 rel 基准，不受 ticker/墙钟偏差影响）：
        # 晃动满幅期 = 灯亮后 0.16–0.61s（灯轴 0.86 结束才开始晃，veil 约 0.7 已视觉归零）
        pre = [abs(dy) for rel, veil, _, dy in shakes if veil > 0.1]
        # 批 3.5：节流轮灯可能未被采到（t_lit=None）——窗口判据安全退化为红而不崩
        t_ref = t_lit if t_lit is not None else float("inf")
        full = [abs(dy) for rel, veil, _, dy in shakes if veil < 0.02 and rel <= t_ref + 0.6]
        late = [abs(dy) for rel, veil, _, dy in shakes if rel >= t_ref + 0.85 and veil < 0.05]
        ok_shake = (bool(pre) and max(pre) == 0) and (bool(full) and max(full) >= 4) and (not late or max(late) <= 3)
        print(f"[4b] 晃动装配（位移真值钩子）：灯亮前 |dy|max={max(pre) if pre else None}（应 0）/ "
              f"灯亮后 0.6s 内 |dy|max={max(full) if full else None}（应 ≥4，满幅上限 6）/ "
              f"锁相后段 |dy|max={max(late) if late else None}（应 ≤3）⇒ {'通过' if ok_shake else '不达标'}")

        # 干扰层逐帧在重绘（存在性证据；不用于证明位移）
        diffs = []
        rels = []
        if len(motion) >= 3:
            for mi, (si, u) in enumerate(motion):
                Image.open(io.BytesIO(base64.b64decode(u.split(",", 1)[1]))).save(
                    os.path.join(OUT_DIR, f"motion_{mi}.png"))
                rels.append(series[si]["rel"])
            imgs = [Image.open(os.path.join(OUT_DIR, f"motion_{i}.png")).convert("L")
                    for i in range(len(motion))]
            for i in range(1, len(imgs)):
                dd = list(ImageChops.difference(imgs[i - 1], imgs[i]).getdata())
                diffs.append((round(rels[i], 2), round(sum(dd) / len(dd), 2)))
        ok_motion = len(motion) < 3 or (len(diffs) >= 2 and min(d for _, d in diffs) > 3)
        print(f"[4c] 重绘存在性：(rel, 帧间差) = {diffs}（采样 {len(motion)} 帧；判据 min>3，"
              f"样本不足时不判失败——位移真值以 [4b] 的 shake 钩子为准）⇒ {'在重绘' if ok_motion else '不达标'}")

        # ---- 软化调色板（canvas 位图直测：无纯白点、灰蓝调） ----
        raw = base64.b64decode(url.split(",", 1)[1])
        # OBS-31-3 处置：原始位图与 dataURL 落盘，使该条可被独立复算
        open(os.path.join(OUT_DIR, "tile.dataurl"), "w", encoding="utf-8").write(url)
        tile = Image.open(io.BytesIO(raw)).convert("RGB")
        tile.save(os.path.join(OUT_DIR, "tile.png"))
        px = list(tile.getdata())
        maxc = max(max(p) for p in px)
        mr = sum(p[0] for p in px) / len(px)
        mg = sum(p[1] for p in px) / len(px)
        mb = sum(p[2] for p in px) / len(px)
        ok_pal = maxc <= 200 and mb > mr
        print(f"[5] 调色板：max 通道={maxc}（≤200 无刺眼白点）/ meanRGB=({mr:.1f},{mg:.1f},{mb:.1f})（b>r 灰蓝调）"
              f" ⇒ {'通过' if ok_pal else '不达标'}")

        # ---- B 段：静态夹具回放真值出像素（夹具已在 A 段第 2 拍后建好） ----
        if not fix_built:
            print("[!] 夹具未建成"); return
        d = dpr
        dbox = (int(card["x"] * d), int(card["y"] * d), int((card["x"] + card["w"]) * d), int((card["y"] + card["h"]) * d))
        states = [("dark", 1, 0.8), ("lit_noise", 0, 0.8), ("settled", 0, 0)]
        means = {}
        for i, (name, v, n) in enumerate(states):
            await ev(ws, 1000 + i, APPLY % (v, n))
            p = await shot(ws, 1100 + i, f"{name}.png")
            means[name] = mean_l(Image.open(p).convert("RGB"), dbox) if p else None
            print(f"    {name:<10} veil={v} noise={n} 卡片区 mean={means[name]}")
        ok_lamp = means["dark"] < 12 and means["lit_noise"] > means["dark"] + 25
        print(f"[6] 灯判据：全黑 {means['dark']} → 亮起+干扰 {means['lit_noise']} ⇒ {'通过' if ok_lamp else '不达标'}")

        await ev(ws, 1200, APPLY % (0, 0.8))
        pa = await shot(ws, 1201, "noise_on.png")
        await ev(ws, 1202, APPLY % (0, 0))
        pb = await shot(ws, 1203, "noise_off.png")
        ia, ib = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
        ga, gb = ia.crop(dbox).convert("L"), ib.crop(dbox).convert("L")
        dp = list(ImageChops.difference(ga, gb).getdata())
        nz = sum(1 for v in dp if v > 2)
        ok_diff = sum(dp) / len(dp) > 12 and 100 * nz / len(dp) > 50
        print(f"[7] 干扰同帧差动：A−B mean={sum(dp)/len(dp):.2f} 变化像素={100*nz/len(dp):.1f}%"
              f" ⇒ {'可见' if ok_diff else '不达标'}")

        print(f"[8] 总判：{'全部通过' if (ok_beat and ok_a and ok_shake and ok_motion and ok_pal and ok_lamp and ok_diff) else '存在不达标项'}")


asyncio.run(main())
