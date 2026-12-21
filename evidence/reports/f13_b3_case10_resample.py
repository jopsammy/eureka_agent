# -*- coding: utf-8 -*-
"""B3 案10 UI 层恢复采样（reload 后消息区渲染失败的间歇现象复判）。

背景（v3_run1.json + v3_run1_attempt1 诊断链）：
  案10 run1 真 reload 后 messages-container 仅渲染 1 条残缺消息外壳（「已深度思考」头、
  无正文），20 轮 marker 全缺席 DOM——与 case12 run1（first_nodes=8、首屏 2/2 miss）同型
  间歇现象；其余 8 次 reload（案2/11/12run2/13/14/9 等）消息正常到场。
  本探针：对案10 目标会话做「等待→滚动→重查→全量采样」，验证是否自愈；自愈则按恢复后
  世界线复判 UI 层（reload 初次失败登记为间歇现象），不自愈则未闭合信号。
用法：python test_reports/f13_b3_case10_resample.py
"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402
import f13_b3_v3tool as T  # noqa: E402

import websockets  # noqa: E402

EV0 = json.load(open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3"
                     r"\case10_longsession\v3_run1.json", encoding="utf-8"))
SID = EV0["sid"]
T0 = EV0["t0"]
RNDD = EV0["rnd"]
N_ROUNDS = EV0["n_rounds"]
MARKS = ["f13-b3-c10-r%02d-%s" % (n, RNDD) for n in range(1, N_ROUNDS + 1)]

HAS_MARK = "document.body.innerText.includes('%s')" % MARKS[-1]
N_MSGS = r"""(() => {
  const c = document.querySelector('.messages-container');
  if (!c) return JSON.stringify({ok: false, why: 'NO_CONTAINER'});
  return JSON.stringify({ok: true, n_msgs: c.querySelectorAll('[class*="message-"]').length,
                         len: (c.innerText || '').length});
})()"""


async def main():
    ev = {"case": "case10_resample", "sid": SID, "rnd": RNDD,
          "design": "reload 后消息区渲染失败的恢复试验：等待→滚动→重查→全量采样对账"}
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        nid = [1]
        stages = []
        for wait_s in (5, 10, 20, 30):
            await asyncio.sleep(wait_s)
            has = await L.call(ws, nid[0], HAS_MARK); nid[0] += 1
            mc = json.loads(await L.call(ws, nid[0], N_MSGS)); nid[0] += 1
            stages.append({"after_wait_cum_s": wait_s, "has_last_mark": has, "container": mc})
            print("wait+%ds: has_mark=%s container=%s" % (wait_s, has, mc), flush=True)
            if has:
                break
            # 滚动触发重渲染
            await L.call(ws, nid[0], T.SET_SCROLL % 120); nid[0] += 1
            await asyncio.sleep(2)
        ev["stages"] = stages
        healed = stages[-1]["has_last_mark"] if stages else False
        # 无论自愈与否都做一次全量滚扫采样
        d1 = json.loads(await L.call(ws, nid[0], T.READ_DOM)); nid[0] += 1
        agg_body, agg_texts = d1["body"], list(d1["texts"])
        node_track = [d1["n"]]
        for _ in range(2):
            agg_body, agg_texts, _g, n = await T._sweep_once(ws, nid, agg_body, agg_texts)
            if n:
                node_track.append(n)
    samples = {"first": {"n": d1["n"], "body": d1["body"], "texts": d1["texts"]},
               "agg_body": agg_body, "agg_texts": list(agg_texts), "node_track": node_track}
    fp_norm, sw_norm = T.fp_sw_norm(samples)

    # ---- 核真值重算（复判依据） ----
    msgs = L.messages(SID)
    m0 = L.new_msgs(msgs, T0)
    truth = T.truth_entries(m0, msgs)
    fp_set = T.first_page_gidx(msgs)
    fp_truth = [e for e in truth if e["gidx"] in fp_set]
    fp_miss = T.miss_in(fp_truth, fp_norm)
    kernel_markers = T.markers_in(json.dumps(msgs, ensure_ascii=False))
    dom_markers = T.markers_in(samples["agg_body"])
    dom_only = sorted(dom_markers - kernel_markers)
    ev["asserts"] = {
        "healed_after_wait": healed,
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": [{k: v for k, v in e.items() if k != "raw_full"} for e in fp_miss],
        "latest_round_mark_in_first_page": T.norm(MARKS[-1]) in fp_norm,
        "dom_marker_n": len(dom_markers), "ui_subset_kernel": not dom_only,
        "ui_only_markers": dom_only[:20],
        "node_track": node_track,
    }
    a = ev["asserts"]
    if healed and not fp_miss and a["latest_round_mark_in_first_page"] and a["ui_subset_kernel"]:
        ev["verdict"] = ("恢复采样-已闭合-首屏层（等待/滚动后消息自愈到场：首屏 %d/%d + UI marker "
                         "%d 个 ⊆ 核真值集；reload 初次渲染失败登记为间歇现象——与 case12 run1 "
                         "同型，10 次 reload 中 2 例）"
                         % (len(fp_truth), len(fp_truth), a["dom_marker_n"]))
    elif healed:
        ev["verdict"] = ("未闭合（恢复后首屏仍有 miss %d/%d 或末轮暗语缺席——见 asserts）"
                         % (len(fp_miss), len(fp_truth)))
    else:
        ev["verdict"] = ("未闭合（等待+滚动后消息区仍不自愈：marker 仍缺席 DOM——reload 后消息"
                         "渲染失败非暂态，强信号）")
    L.save("case10_longsession/resample.json", ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case10_longsession"
              r"\resample_dom.txt", "w", encoding="utf-8") as f:
        f.write(samples["agg_body"][:150000])
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
