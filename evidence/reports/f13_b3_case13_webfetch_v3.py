# -*- coding: utf-8 -*-
"""B3 案13 补案（D-B3-2 webfetch 工具单点，通道 B · K1，CS-02）。

注入：webfetch 访问 http://127.0.0.1:5173（本地 Vite dev server，不依赖外网）并报告页面标题。
判据：核 tool part 名含 webfetch 且 completed + output 非空（等值：output 含 Vite/页面特征或
      本地 5173 响应特征，如 root/main.tsx/title/html/5173）+ UI 该轮消息首屏在场（v3 reload）。
预期暴露点：环境网络层拦截（B1/04 D-B3-2 口径「webfetch（可豁免网络则登记）」）——
      若拦截：登记豁免 + 核侧原始证据，结论按三值如实。
用法：python test_reports/f13_b3_case13_webfetch_v3.py run1|run2
"""
import asyncio
import json
import random
import re
import string
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402
import f13_b3_v3tool as T  # noqa: E402

import websockets  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
RNDD = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(4))
MK = "f13-b3-c13-" + RNDD
PROMPT = ("【%s】用 webfetch 工具访问 http://127.0.0.1:5173 并报告页面标题，只回复标题" % MK)

# 本地 5173（Vite dev）响应特征：宽口径任一命中即算等值特征在场
FEATURE_PAT = re.compile(r"vite|/src/main\.t|<title|<div id=\"?root|<!doctype|<html|5173", re.I)


def feat_hits(text):
    return sorted({m.group(0).lower() for m in FEATURE_PAT.finditer(text or "")})


async def main():
    ev = {"case": "case13_webfetch_v3", "run": RUN, "rnd": RNDD, "marker": MK, "prompt": PROMPT,
          "design": "注入 webfetch 访问本地 5173（Vite dev，零外网依赖）→ 核 tool part completed "
                    "+ output 非空 + 页面特征等值 → v3 reload 首屏在场；网络层拦截则登记豁免如实判"}

    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        await L.call(ws, 1, "location.hash = '#/agents'")
        await asyncio.sleep(2)
        t0 = L.now_ms()
        ev["t0"] = t0
        fill, fire = await L.inject(ws, 10, PROMPT)
        assert fill == "FILLED" and fire == "ENTER_SENT", "注入失败"

    sid = await asyncio.to_thread(L.locate_target_session, t0, 90)
    assert sid, "未定位到目标会话"
    ev["sid"] = sid
    msgs, done, snaps = await asyncio.to_thread(L.wait_done, sid, t0, 240)
    if not done:
        ev["verdict"] = "场景失效（轮未完成，重跑不计数）"
        L.save("case13_webfetch/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

    # ---- 核断言 ----
    m0 = L.new_msgs(msgs, t0)
    tools = L.tool_parts(m0)
    ev["kernel_tool_names"] = sorted({t for t, s, p in tools})
    wf_parts = [(t, s, p) for t, s, p in tools if t == "webfetch"]
    asst_text = "\n".join("".join(p.get("text", "") for p in m.get("parts", []) if p.get("type") == "text")
                          for m in m0 if m["info"].get("role") == "assistant")
    wf_outputs = [L.tool_output_text(s) or "" for t, s, p in wf_parts]
    raw_tool_evidence = []
    for t, s, p in tools:
        raw_tool_evidence.append({"tool": t, "status": s.get("status"),
                                  "output_excerpt": (L.tool_output_text(s) or "")[:400],
                                  "error_excerpt": str(s.get("error"))[:300] if s.get("error") else None})
    blob = "\n".join(wf_outputs)
    ker = {
        "webfetch_part_n": len(wf_parts),
        "webfetch_states": [s.get("status") for t, s, p in wf_parts],
        "webfetch_completed": any(s.get("status") == "completed" for t, s, p in wf_parts),
        "output_nonempty": bool(blob.strip()),
        "output_excerpt": blob[:500],
        "output_feature_hits": feat_hits(blob),
        "asst_reply_excerpt": asst_text[:300],
        "raw_tool_evidence": raw_tool_evidence,
    }
    ev["kernel"] = ker

    # ---- reload v3 + 首屏断言 ----
    info, samples = await T.reload_and_sample()
    ev["reload"] = info
    if not info["reload_effective"]:
        ev["verdict"] = "场景失效（reload 未生效，重跑不计数）"
        L.save("case13_webfetch/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
    fp_norm, sw_norm = T.fp_sw_norm(samples)
    truth = T.truth_entries(m0, msgs)
    fp_set = T.first_page_gidx(msgs)
    fp_truth = [e for e in truth if e["gidx"] in fp_set]
    fp_miss = T.miss_in(fp_truth, fp_norm)
    ev["dom"] = {"first_nodes": samples["first"]["n"], "sweep_node_track": samples["node_track"]}
    ev["ui"] = {
        "user_prompt_marker_in_first_page": T.norm(MK) in fp_norm,
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": [{k: v for k, v in e.items() if k != "raw_full"} for e in fp_miss],
    }

    if not wf_parts:
        ev["verdict"] = ("未闭合（核无 webfetch tool part：工具名集合=%s；agent 回复=%s）"
                         % (ev["kernel_tool_names"], ker["asst_reply_excerpt"][:80]))
    elif not ker["webfetch_completed"]:
        ev["verdict"] = ("未闭合（webfetch 调用失败：states=%s；output/error 节选见 "
                         "kernel.output_excerpt 与 raw_tool_evidence）" % ker["webfetch_states"])
    elif not ker["output_nonempty"]:
        ev["verdict"] = "未闭合（webfetch completed 但 output 为空——见 raw_tool_evidence）"
    elif not ker["output_feature_hits"]:
        ev["verdict"] = ("当前不可判定（webfetch completed 且 output 非空，但无 5173/Vite 页面特征"
                         "——疑似环境网络层拦截：按 B1/04 D-B3-2 口径登记豁免，output 节选=%s）"
                         % ker["output_excerpt"][:150])
    elif fp_miss or not ev["ui"]["user_prompt_marker_in_first_page"]:
        ev["verdict"] = ("未闭合（UI 首屏层红：miss %d/%d，marker 在首屏=%s）" % (
            len(fp_miss), len(fp_truth), ev["ui"]["user_prompt_marker_in_first_page"]))
    else:
        ev["verdict"] = ("已闭合（webfetch completed + output 非空含特征 %s（等值）+ 首屏 %d/%d 全到）"
                         % (ker["output_feature_hits"][:4], len(fp_truth) - len(fp_miss), len(fp_truth)))

    L.save("case13_webfetch/v3_%s.json" % RUN, ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case13_webfetch"
              r"\v3_%s_dom.txt" % RUN, "w", encoding="utf-8") as f:
        f.write(samples["agg_body"][:150000])
    print("sid:", sid, "| kernel:", json.dumps({k: v for k, v in ker.items()
                                                if k != "raw_tool_evidence"}, ensure_ascii=False)[:500])
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
