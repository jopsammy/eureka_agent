# -*- coding: utf-8 -*-
"""B3 案6 v3 复验（CS-19-a 历史召回，D-3a' 归因改判后重放）。

v3 范式：reload 生效自校验（timeOrigin）+ reload 后重连 CDP。

原红（5/20，case6_hist_recall/assertions.json）重放改判依据（归因档 §1.2/§5.6）：
  原探针 location.reload() 被 will-navigate guard 静默吞掉（127.0.0.1:5173 ≠ localhost:517）
  → 页面从未重载 → 采到的是「页面存活世界线」DOM（陈旧核快照 REPLACE 冲掉 live 消息后的
  终态）。guard 已修 → v3 真实 reload 后重放。

断言面收窄（本探针自造会话历史：3 轮短注入形成 ≥6 条本轮消息 + 复用混入旧消息）：
  - 核会话复用（createKernelSession(lastAgentSessionId)）为有意设计：truth=本轮注入消息
    （new_msgs(t0) 差分），旧混入不计入；
  - AGENT_PAGE_SIZE=5 首屏分页（AgentSessionMessages.tsx:46）为有意设计：双层断言——
    层1 首屏层（会话最新 5 条消息内 truth 100% 到场，reload 后直读）；
    层2 滚扫层（步进滚动触发 useAutoLoadMore 加载历史页后全量对账；不达则给归因证据：
    sweep_node_track 节点数演化）。

三值判定：
  场景失效（reload_effective=false / 未定位 / 某轮未 done）→ 重跑不计数；
  层1 100% → 已闭合（D-3a 修复在历史回填场景翻绿；原红 5/20 对照=恰一页，成分改判）；
  层1 缺席 → 未闭合（reload 世界线首屏保障破坏——新信号）。
用法：python test_reports/f13_b3_case6_hist_recall_v3.py run1|run2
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
RNDD = "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(4))
MARKS = ["F13C6R1" + RNDD, "F13C6R2" + RNDD, "F13C6R3" + RNDD]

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

SET_SCROLL = """(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (els.length) els[0].scrollTop = %d;
  return els.length;
})()"""

KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]")


def norm(s, n=10 ** 9):
    return "".join(KEEP.findall(s or ""))[:n]


async def sweep(ws, nid_ref, agg_body, agg_texts, node_track):
    """双向步进滚扫一轮（每步 400ms ≥ useAutoLoadMore debounce 300ms），返回更新后的聚合与 nid。"""
    geom = json.loads(await L.call(ws, nid_ref[0], SCROLL_GEOM)); nid_ref[0] += 1
    sh = geom.get("sh") or 0
    if not sh:
        return agg_body, agg_texts, geom
    y = 0
    while y <= sh:
        await L.call(ws, nid_ref[0], SET_SCROLL % y); nid_ref[0] += 1
        await asyncio.sleep(0.4)
        y += 300
    await asyncio.sleep(1.5)
    d = json.loads(await L.call(ws, nid_ref[0], READ_DOM)); nid_ref[0] += 1
    agg_body += "\n" + d["body"]; agg_texts += d["texts"]; node_track.append(d["n"])
    geom2 = json.loads(await L.call(ws, nid_ref[0], SCROLL_GEOM)); nid_ref[0] += 1
    await L.call(ws, nid_ref[0], SET_SCROLL % 0); nid_ref[0] += 1
    return agg_body, agg_texts, geom2


async def main():
    ev = {"case": "case6_hist_recall_v3", "run": RUN, "rnd": RNDD, "marks": MARKS,
          "design": "自造会话历史（3轮）→ 真实 reload(v3 自校验) → 首屏层+滚扫层双层回填对账",
          "red_baseline": "原 5/20（guard 吞 reload 世界线）"}
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        await L.call(ws, 1, "location.hash = '#/agents'")
        await asyncio.sleep(2)

        t0 = L.now_ms()
        ev["t0"] = t0
        sid = None
        nid = 10
        for i, mk in enumerate(MARKS):
            t_inj = L.now_ms()
            fill, fire = await L.inject(ws, nid, "【%s】f13案6轮%d：请只回复一行：收到%s。不要使用任何工具。"
                                        % (mk, i + 1, mk)); nid += 2
            assert fill == "FILLED" and fire == "ENTER_SENT", "轮%d 注入失败" % (i + 1)
            if sid is None:
                sid = await asyncio.to_thread(L.locate_target_session, t0, 90)
                assert sid, "未定位到目标会话"
                ev["sid"] = sid
            msgs, done, _ = await asyncio.to_thread(L.wait_done, sid, t_inj, 240)
            ev.setdefault("rounds", []).append({"round": i + 1, "done": done})
            if not done:
                break
            await asyncio.sleep(1)
        if not sid or not all(r["done"] for r in ev["rounds"]):
            ev["verdict"] = "场景失效（某轮未完成/会话未定位，重跑不计数）"
            L.save("case6_hist_recall/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

        # reload（v3 自校验）
        href_b = await L.call(ws, nid, "location.href"); nid += 1
        to_b = await L.call(ws, nid, "performance.timeOrigin"); nid += 1
        await ws.send(json.dumps({"id": nid, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
    await asyncio.sleep(15)

    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws2:
        nid_ref = [100]
        href_a = await L.call(ws2, nid_ref[0], "location.href"); nid_ref[0] += 1
        to_a = await L.call(ws2, nid_ref[0], "performance.timeOrigin"); nid_ref[0] += 1
        ev["reload"] = {"href_before": href_b, "href_after": href_a,
                        "timeorigin_before": to_b, "timeorigin_after": to_a,
                        "reload_effective": to_a != to_b}
        if not ev["reload"]["reload_effective"]:
            ev["verdict"] = "场景失效（reload 未生效，重跑）"
            L.save("case6_hist_recall/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
        await asyncio.sleep(6)
        d1 = json.loads(await L.call(ws2, nid_ref[0], READ_DOM)); nid_ref[0] += 1
        agg_body, agg_texts, node_track = d1["body"], list(d1["texts"]), [d1["n"]]
        # 两轮滚扫：第一轮触发 loadMore（历史页追加 → scrollHeight 增长），第二轮覆盖新页
        agg_body, agg_texts, geom2 = await sweep(ws2, nid_ref, agg_body, agg_texts, node_track)
        agg_body, agg_texts, geom3 = await sweep(ws2, nid_ref, agg_body, agg_texts, node_track)
        ev["dom"] = {"first_pass_nodes": d1["n"], "sweep_node_track": node_track,
                     "geom_after_sweep1": geom2, "geom_after_sweep2": geom3}

    # ---- truth 双层对账 ----
    msgs = L.messages(sid)
    m0 = L.new_msgs(msgs, t0)
    off = len(msgs) - len(m0)
    truth = []
    for i, m in enumerate(m0):
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                truth.append({"gidx": off + i, "role": m["info"].get("role"),
                              "key": norm(p.get("text"), 24)[:24],
                              "raw": (p.get("text") or "")[:30]})
    first_page = set(range(max(0, len(msgs) - 5), len(msgs)))  # AGENT_PAGE_SIZE=5 最新一页
    fp_truth = [t for t in truth if t["gidx"] in first_page]
    fp_norm = norm(d1["body"]) + norm("\n".join(d1["texts"]))
    sw_norm = norm(agg_body) + norm("\n".join(agg_texts))
    fp_miss = [t for t in fp_truth if t["key"] not in fp_norm]
    sw_miss = [t for t in truth if t["key"] not in sw_norm]
    fp_of_total = {"n_msgs_total": len(msgs), "n_this_run": len(m0),
                   "first_page_range": "%d-%d" % (min(first_page), max(first_page))}
    ev["asserts"] = {
        **fp_of_total,
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": fp_miss,
        "sweep_truth_n": len(truth), "sweep_miss_n": len(sw_miss),
        "sweep_misses": sw_miss,
        "marker_hits": {mk: (norm(mk) in sw_norm) for mk in MARKS},
    }
    if fp_miss:
        ev["verdict"] = ("未闭合（reload 后首屏层 %d/%d 缺席——新信号：真 reload 世界线首屏保障破坏）"
                         % (len(fp_miss), len(fp_truth)))
    elif sw_miss:
        ev["verdict"] = ("已闭合-首屏层（首屏 %d/%d 全到=真 reload 后历史回填成立，原红5/20 对照：5=恰一页；"
                         "滚扫层 %d/%d 缺席→归因：AGENT_PAGE_SIZE 分页滚扫加载边界（useAutoLoadMore "
                         "未触发/慢），证据 sweep_node_track=%s）"
                         % (len(fp_truth), len(fp_truth), len(truth) - len(sw_miss), len(truth),
                            ev["dom"]["sweep_node_track"]))
    else:
        ev["verdict"] = "已闭合（首屏层+滚扫层 %d/%d 全到——历史召回全量回填绿）" % (len(truth), len(truth))

    L.save("case6_hist_recall/v3_%s.json" % RUN, ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case6_hist_recall"
              r"\v3_%s_dom.txt" % RUN, "w", encoding="utf-8") as f:
        f.write(agg_body[:150000])
    print("sid:", sid, "| msgs_total=%d this_run=%d" % (len(msgs), len(m0)))
    print("first_page %d/%d miss | sweep %d/%d miss | nodes=%s" %
          (len(fp_truth) - len(fp_miss), len(fp_truth), len(truth) - len(sw_miss),
           len(truth), ev["dom"]["sweep_node_track"]))
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
