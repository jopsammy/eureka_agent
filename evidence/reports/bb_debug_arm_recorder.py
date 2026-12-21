"""批 3.4 观测层：人类真实观看的页面内被动记录器（popper-sword 步骤②布探针）。

为什么另建（不用 bb_debug_accept_progress.py 改造）：
- 验收探针 = 机器触发（清守卫+hash往返）+ 90ms CDP 轮询——已两次证明机器路径全绿，
  但「我触发」≠「人类触发」，且 CDP evaluate 阻塞引入时钟失真；
- 本记录器 = 页面内 MutationObserver 侦测卡片挂载/卸载 + rAF 速率采样（零 CDP 阻塞），
  让人类自己的下一次观看产出波形。注入不经周期定时器（rAF 链，守判据⑤口径）。

用法：
    python bb_debug_arm_recorder.py arm    # 注入记录器 + 清守卫 + 导航回首页（等人类点「智能体」）
    python bb_debug_arm_recorder.py dump   # 读取并分析人类观看的波形，落盘 JSON
"""

import json
import os
import sys
import urllib.request

import asyncio

import websockets

OUT_DIR = r"d:\eureka_agent\test_reports\bringup_frames4"
GUARD_KEY = "eureka.blackbox.bringup.done.v1"
ITEM_BEAT = 0.28  # 与 BlackboxBringup.ITEM_BEAT_SEC 同步（批 3.5：0.55→0.28）

# 页面内记录器：卡片出现即开录（rAF 链），消失即封盘一轮。附减动效/焦点/可见性快照——
# 一次性钉死「人类环境是否 reduce」「窗口是否失焦」两个环境假设。
INJECT = r"""
(() => {
  if (window.__bbrec && window.__bbrec.armed) return JSON.stringify({ already: true });
  const rec = { armed: true, runs: [], cur: null,
    env: { reduce: matchMedia('(prefers-reduced-motion: reduce)').matches,
           focus: document.hasFocus(), vis: document.visibilityState,
           dpr: devicePixelRatio } };
  window.__bbrec = rec;
  const obs = new MutationObserver(() => {
    const card = document.querySelector('[data-blackbox="bringup"]');
    if (card && !rec.cur) {
      rec.cur = { mountWall: performance.now(), mountDate: new Date().toISOString(),
                  samples: [], unmountWall: null };
      rec.runs.push(rec.cur);
      const step = () => {
        const run = rec.cur;
        if (!run) return;
        const veil = [...card.children].find((d) => getComputedStyle(d).zIndex === '3');
        const cv = card.querySelector('canvas');
        run.samples.push({
          wall: +(performance.now() - run.mountWall).toFixed(1),
          tl: card.__tl ? +card.__tl.time().toFixed(3) : null,
          veil: veil ? +(+getComputedStyle(veil).opacity).toFixed(3) : null,
          noise: cv ? +(+getComputedStyle(cv.parentElement).opacity).toFixed(3) : null,
          revealed: +(card.dataset.revealed || 0),
          pending: +(card.dataset.pending || 0),
          shake: cv ? cv.dataset.shake || null : null
        });
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    } else if (!card && rec.cur) {
      rec.cur.unmountWall = performance.now();
      rec.cur = null;
    }
  });
  obs.observe(document.body, { childList: true, subtree: true });
  return JSON.stringify({ armed: true, env: rec.env });
})()
"""

CLEAR_GUARD = ('(() => { sessionStorage.removeItem("' + GUARD_KEY + '");'
               ' return JSON.stringify({ guard: sessionStorage.getItem("' + GUARD_KEY + '") }) })()')
GO_HOME = '(() => { location.hash = "#/"; return JSON.stringify({ h: location.hash }) })()'
DUMP = '(() => JSON.stringify(window.__bbrec || null))()'
# OBS-34-2：READ_FX 死定义（bb-fx 已随批 3.5 去 A 变体消亡）首次删除因并行竞态丢失，
# GN-004 审查捕获后已彻底移除。


async def send(ws, eid, method, params=None):
    await ws.send(json.dumps({"id": eid, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            return msg.get("result", {})


async def ev(ws, eid, expr):
    res = await send(ws, eid, "Runtime.evaluate",
                     {"expression": expr, "returnByValue": True, "awaitPromise": True})
    if "exceptionDetails" in res or "result" not in res:
        return {"__err": json.dumps(res)[:200]}
    v = res["result"].get("value")
    return json.loads(v) if v is not None else None


async def connect():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
    await send(ws, 0, "Page.enable")
    await send(ws, 7, "Emulation.setFocusEmulationEnabled", {"enabled": True})
    return ws


async def arm() -> None:
    async with await connect() as ws:
        env = await ev(ws, 1, INJECT)
        guard = await ev(ws, 2, CLEAR_GUARD)
        home = await ev(ws, 3, GO_HOME)
        print(f"[arm] 记录器={json.dumps(env, ensure_ascii=False)}")
        print(f"[arm] guard={guard} 已导航={home}")
        print("[arm] 就绪。请人类：点「智能体」页观看整场演出（不要刷新页面），看完后告知。")


def analyze(rec) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"[dump] env={json.dumps(rec.get('env'), ensure_ascii=False)}")
    for ri, run in enumerate(rec.get("runs", [])):
        samples = run["samples"]
        if not samples:
            print(f"[run {ri}] 空样本"); continue
        life = (run["unmountWall"] - run["mountWall"]) if run["unmountWall"] else None
        first_at: dict[int, float] = {}
        for s in samples:
            rv = s["revealed"]
            if rv > 0 and rv not in first_at and s["veil"] is not None and s["veil"] < 0.02:
                first_at[rv] = s["wall"] / 1000
        seq = sorted(first_at.items())  # 只统计 ≥1 条的展开档（revealed=0 是初态不是节拍）
        gaps = [round(seq[i][1] - seq[i - 1][1], 3) for i in range(1, len(seq))]
        t_lit = next((s["wall"] / 1000 for s in samples if s["veil"] is not None and s["veil"] < 0.02), None)
        t_zero = next((s["wall"] / 1000 for s in samples
                       if t_lit and s["wall"] / 1000 > t_lit and s["noise"] is not None and s["noise"] < 0.02), None)
        visible = round(t_zero - t_lit, 2) if (t_lit and t_zero) else None
        print(f"[run {ri}] mount={run['mountDate']} 样本={len(samples)} 拍 "
              f"寿命={round(life / 1000, 2) if life else '未卸载'}s")
        print(f"  展开序列(墙钟s,条数)={[(n, round(t, 2)) for n, t in seq]} 间隔={gaps}")
        print(f"  灯亮={round(t_lit, 2) if t_lit else None}s 干扰归零={round(t_zero, 2) if t_zero else None}s "
              f"可见期={visible}s")
        ok = (len(seq) >= 5 and min(gaps) >= ITEM_BEAT * 0.7 if gaps else False)
        print(f"  逐项节拍={'成立' if ok else '不成立'}（判据 ≥5 档且 min 间隔 ≥ {round(ITEM_BEAT * 0.7, 3)}s）")


async def dump() -> None:
    async with await connect() as ws:
        rec = await ev(ws, 1, DUMP)
        if not rec or not rec.get("runs"):
            print("[dump] 无记录——人类尚未触发演出（或刷新了页面导致记录器丢失）")
            return
        analyze(rec)
        ts = rec["runs"][-1]["mountDate"].replace(":", "-")[:19]
        p = os.path.join(OUT_DIR, f"human_run_{ts}.json")
        open(p, "w", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False))
        print(f"[dump] 已落盘 {p}")
        await ev(ws, 2, '(() => { window.__bbrec.runs = []; return JSON.stringify({ cleared: 1 }) })()')
        print("[dump] 已清空 runs（记录器保持 armed，可再看一轮）")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "arm"
    asyncio.run({"arm": arm, "dump": dump}[mode]())
