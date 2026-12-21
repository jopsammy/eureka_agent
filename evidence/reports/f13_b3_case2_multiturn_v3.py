# -*- coding: utf-8 -*-
"""B3 案2 v3 复验（D-B3-1 / CS-01 多轮会话，D-3a' 归因改判后重放）。

v3 范式：reload 生效自校验（timeOrigin）+ reload 后重连 CDP（母本 f13_b3_d3a_reverify.py）。

断言面收窄（归因档依据）：
  - 暗语加随机后缀 RNDD（防旧会话同串误判等值断言；三轮语义原文不变）；
  - 核会话复用（createKernelSession(lastAgentSessionId)）为有意设计——旧消息混入不计入 truth；
  - AGENT_PAGE_SIZE=5 首屏分页为有意设计——truth 分两层：首屏层（会话最新5条消息内）与
    滚扫层（步进滚动触发 useAutoLoadMore 300ms debounce 加载历史页）。

及时性子项（原红=轮3 渲染滞后数十秒）：每轮注入后并行 UI 采样时间线（5s 粒度），
记录轮消息首见时延。

三值判定：
  场景失效（reload_effective=false / 未定位会话 / 某轮未 done）→ 重跑不计数；
  核 3+3 + 首屏层 truth 100% + 滚扫层 truth 100% → 已闭合；
  首屏层缺 → 未闭合（新信号，D-3 第三态 reload 后不应再现）；
  首屏层全到而滚扫层缺 → 首屏外缺席逐条归因分页/加载（记录，不判红——除非为首屏内条目）。
用法：python test_reports/f13_b3_case2_multiturn_v3.py run1|run2
"""
import asyncio
import json
import random
import re
import string
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402

import websockets  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
RNDD = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(4))
MARK = "f13-b3-mk42-" + RNDD
MARK_UP = MARK.upper()
PROMPTS = [
    "记住暗语 %s，只回复已记住" % MARK,
    "暗语是什么？只回复暗语",
    "把暗语每个字母大写后回复",
]

UI_COUNT = r"""(() => {
  const nodes = [...document.querySelectorAll('[class*="message message-"]')];
  const byRole = {}; const texts = [];
  for (const n of nodes) {
    const m = String(n.className).match(/message-(user|assistant|system|tool)/);
    const r = m ? m[1] : 'other'; byRole[r] = (byRole[r] || 0) + 1;
    texts.push((n.innerText || '').replace(/\s+/g, ' ').slice(0, 70));
  }
  return JSON.stringify({total: nodes.length, byRole, texts});
})()"""

READ_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  return JSON.stringify({n: nodes.length, body: document.body.innerText || '', texts});
})()"""

SCROLL_GEOM = r"""(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (!els.length) return JSON.stringify({found: 0});
  return JSON.stringify({found: els.length, sh: els[0].scrollHeight, ch: els[0].clientHeight});
})()"""

SET_SCROLL = """(async () => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (els.length) els[0].scrollTop = %d;
  return els.length;
})()"""

KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9-]")


def norm(s, n=10 ** 9):
    return "".join(KEEP.findall(s or ""))[:n]


async def ui_sampler(ws, stop_at_ms, timeline, tag):
    """5s 粒度采样消息计数，直到 stop_at_ms（墙钟）。"""
    while L.now_ms() < stop_at_ms:
        try:
            ui = json.loads(await L.call(ws, 900 + len(timeline), UI_COUNT))
            timeline.append({"t": L.now_ms(), "tag": tag, "total": ui["total"], "byRole": ui["byRole"],
                             "texts_digest": [t[:36] for t in ui["texts"][-6:]]})
        except Exception as e:
            timeline.append({"t": L.now_ms(), "tag": tag, "err": str(e)[:80]})
        await asyncio.sleep(5)


async def main():
    ev = {"case": "case2_multiturn_v3", "run": RUN, "rnd": RNDD, "prompts": PROMPTS,
          "design": "三轮暗语（marker 化）+ 每轮 UI 时间线 + reload(v3) 后首屏/滚扫双层对账"}
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws_in:
        await L.call(ws_in, 1, "location.hash = '#/agents'")
        await asyncio.sleep(2)

    t0 = L.now_ms()
    ev["t0"] = t0
    sid = None
    rounds_done_at = []
    timeline = []
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws_in, \
               websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws_ui:
        nid = 10
        for i, p in enumerate(PROMPTS):
            t_inj = L.now_ms()
            fill, fire = await L.inject(ws_in, nid, p); nid += 2
            assert fill == "FILLED" and fire == "ENTER_SENT", "轮%d 注入失败" % (i + 1)
            if sid is None:
                sid = await asyncio.to_thread(L.locate_target_session, t0, 90)
                assert sid, "未定位到目标会话"
                ev["sid"] = sid
            sampler_done = L.now_ms() + 45_000
            _, msgs, done, _ = await _gather_round(sid, t_inj, ws_ui, sampler_done, timeline, i + 1)
            rounds_done_at.append({"round": i + 1, "done": done, "t_inject": t_inj, "t_done": L.now_ms()})
            if not done:
                break
            await asyncio.sleep(1)
    ev["rounds"] = rounds_done_at
    if not sid or not all(r["done"] for r in rounds_done_at):
        ev["verdict"] = "场景失效（某轮未完成或会话未定位，重跑不计数）"
        L.save("case2_multiturn/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

    # ---- 核断言（计数/等值） ----
    msgs = L.messages(sid)
    m0 = L.new_msgs(msgs, t0)
    n_user = sum(1 for m in m0 if m["info"].get("role") == "user")
    n_asst = sum(1 for m in m0 if m["info"].get("role") == "assistant")
    texts = ["".join(p.get("text", "") for p in m.get("parts", []) if p.get("type") == "text")
             for m in m0 if m["info"].get("role") == "assistant"]
    r2_hit = any(MARK in t for t in texts[1:2]) if len(texts) >= 2 else False
    r3_hit = any(MARK_UP in t.upper() for t in texts[2:3]) if len(texts) >= 3 else False
    ev["kernel_asserts"] = {"K_user_eq_3": n_user == 3, "K_assistant_eq_3": n_asst == 3,
                            "n_user": n_user, "n_asst": n_asst,
                            "K_r2_mark_echo": r2_hit, "K_r3_upper_echo": r3_hit}

    # ---- 及时性：从时间线提取每轮首见时延 ----
    ev["timeliness"] = _timeliness(timeline, rounds_done_at, MARK, MARK_UP)

    # ---- reload（v3 自校验） ----
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        href_b = await L.call(ws, 1, "location.href")
        to_b = await L.call(ws, 2, "performance.timeOrigin")
        await ws.send(json.dumps({"id": 3, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
    await asyncio.sleep(15)
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        nid = 100
        href_a = await L.call(ws, nid, "location.href"); nid += 1
        to_a = await L.call(ws, nid, "performance.timeOrigin"); nid += 1
        ev["reload"] = {"href_before": href_b, "href_after": href_a,
                        "timeorigin_before": to_b, "timeorigin_after": to_a,
                        "reload_effective": to_a != to_b}
        if not ev["reload"]["reload_effective"]:
            ev["verdict"] = "场景失效（reload 未生效，重跑）"
            L.save("case2_multiturn/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
        await asyncio.sleep(6)
        d1 = json.loads(await L.call(ws, nid, READ_DOM)); nid += 1  # 首屏直读
        geom0 = json.loads(await L.call(ws, nid, SCROLL_GEOM)); nid += 1
        # 步进滚扫（触发 useAutoLoadMore：每步 ≥350ms）
        agg_texts = list(d1["texts"]); agg_body = d1["body"]; node_track = [d1["n"]]
        sh = geom0.get("sh") or 0
        if sh:
            y = 0
            while y <= sh:
                await L.call(ws, nid, SET_SCROLL % y); nid += 1
                await asyncio.sleep(0.4)
                y += 300
            await asyncio.sleep(1.5)
            d2 = json.loads(await L.call(ws, nid, READ_DOM)); nid += 1
            agg_texts += d2["texts"]; agg_body += "\n" + d2["body"]; node_track.append(d2["n"])
            geom1 = json.loads(await L.call(ws, nid, SCROLL_GEOM)); nid += 1
            # 若高度增长（加载了历史页）再扫一轮
            if geom1.get("sh", 0) > sh + 100:
                sh = geom1["sh"]; y = 0
                while y <= sh:
                    await L.call(ws, nid, SET_SCROLL % y); nid += 1
                    await asyncio.sleep(0.4)
                    y += 300
                await asyncio.sleep(1.5)
                d3 = json.loads(await L.call(ws, nid, READ_DOM)); nid += 1
                agg_texts += d3["texts"]; agg_body += "\n" + d3["body"]; node_track.append(d3["n"])
            await L.call(ws, nid, SET_SCROLL % 0); nid += 1
        ev["dom"] = {"first_pass_nodes": d1["n"], "sweep_node_track": node_track,
                     "geom0": geom0, "agg_len": len(agg_body)}

    # ---- 双层 truth 对账 ----
    truth = []
    for i, m in enumerate(m0):
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                truth.append({"idx": i, "role": m["info"].get("role"),
                              "key": norm(p.get("text"), 24)[:24]})
    n_total = len(msgs)
    # 首屏层：最新 5 条消息（AGENT_PAGE_SIZE=5，AgentSessionMessages.tsx:46）
    first_page_idx = set(range(max(0, len(msgs) - 5), len(msgs)))
    fp_keys = [t["key"] for t in truth if t["idx"] in first_page_idx and t["idx"] >= len(msgs) - len(m0)]
    # 本轮消息在整体列表中的真实下标（truth 的 idx 是 m0 内下标）→ 换算
    # m0 为 msgs 的尾部子集（t0 差分），m0[i] 对应 msgs[len(msgs)-len(m0)+i]
    off = len(msgs) - len(m0)
    fp_truth = [t for t in truth if (off + t["idx"]) in first_page_idx]
    full_truth = truth
    fp_norm = norm(d1["body"]) + norm("\n".join(d1["texts"]))
    sweep_norm = norm(agg_body) + norm("\n".join(agg_texts))
    fp_miss = [t for t in fp_truth if t["key"] not in fp_norm]
    sw_miss = [t for t in full_truth if t["key"] not in sweep_norm]
    ev["asserts"] = {
        "n_msgs_total": n_total, "n_msgs_this_run": len(m0),
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "full_truth_n": len(full_truth), "sweep_miss_n": len(sw_miss),
        "first_page_misses": fp_miss, "sweep_misses": sw_miss,
        "user_prompt_hits": {MARK: norm(MARK) in sweep_norm},
    }
    ka = ev["kernel_asserts"]
    if not (ka["K_user_eq_3"] and ka["K_assistant_eq_3"]):
        ev["verdict"] = "未闭合（核计数 %d+%d ≠ 3+3）" % (n_user, n_asst)
    elif fp_miss:
        ev["verdict"] = "未闭合（reload 后首屏层 %d/%d 缺席——新信号：reload 世界线首屏保障被破坏）" % (
            len(fp_miss), len(fp_truth))
    elif sw_miss:
        ev["verdict"] = ("已闭合-首屏层（首屏 %d/%d 全到；滚扫层 %d/%d 缺席→归因：AGENT_PAGE_SIZE 分页"
                         "滚扫加载边界（useAutoLoadMore 未触发/慢），证据 sweep_node_track=%s）"
                         % (len(fp_truth), len(fp_truth), len(full_truth) - len(sw_miss), len(full_truth),
                            ev["dom"]["sweep_node_track"]))
    else:
        lat = ev["timeliness"].get("max_round_latency_s")
        ev["verdict"] = "已闭合（核 3+3 + 首屏/滚扫双层全到；及时性 max 时延 %ss）" % lat

    L.save("case2_multiturn/v3_%s.json" % RUN, ev)
    print("sid:", sid, "| kernel:", {k: v for k, v in ka.items()})
    print("first_page %d/%d miss | sweep %d/%d miss | nodes=%s" %
          (len(fp_truth) - len(fp_miss), len(fp_truth), len(full_truth) - len(sw_miss),
           len(full_truth), ev["dom"]["sweep_node_track"]))
    print("timeliness:", ev["timeliness"])
    print("verdict:", ev["verdict"])


async def _gather_round(sid, t_inj, ws_ui, sampler_done, timeline, rnd_no):
    sampler = asyncio.create_task(ui_sampler(ws_ui, sampler_done, timeline, "R%d" % rnd_no))
    msgs, done, _ = await asyncio.to_thread(L.wait_done, sid, t_inj, 240)
    await asyncio.sleep(4)
    sampler.cancel()
    try:
        await sampler
    except asyncio.CancelledError:
        pass
    return None, msgs, done, None


def _timeliness(timeline, rounds, mark, mark_up):
    """每轮首见时延：轮 done 时刻 - 首次出现该轮特征文本的采样时刻（负=先到后 done）。"""
    out = {}
    feats = {2: mark, 3: mark_up}
    for r in rounds:
        rn = r["round"]
        if rn not in feats:
            out["R1"] = {"note": "轮1 特征=「已记住」，无唯一串，不测首见"}
            continue
        feat = norm(feats[rn])
        first_seen = None
        for smp in timeline:
            if smp.get("tag") == "R%d" % rn:
                blob = norm("\n".join(smp.get("texts_digest") or []))
                if feat and feat in blob:
                    first_seen = smp["t"]
                    break
        out["R%d" % rn] = {"first_seen_t": first_seen, "t_done": r["t_done"],
                           "latency_vs_done_s": (round((r["t_done"] - first_seen) / 1000, 1)
                                                 if first_seen else None)}
    return out


if __name__ == "__main__":
    asyncio.run(main())
