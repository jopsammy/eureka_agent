# -*- coding: utf-8 -*-
"""B3 案12 补案（D-B3-2 apply_patch 工具单点，通道 B · K1，CS-02）。

前置：探针自建 sandbox/f13_b3_patch_target.txt（一行初始内容）。
注入：apply_patch 追加一行 marker，只回复完成。
判据：指纹/等值（文件保留初始行 + 含追加 marker）+ 核 tool part 名含 apply_patch（completed）
      + UI 该轮消息首屏在场（v3 reload）。
考察点（任务书）：若核无此工具名或调用失败——给出核侧原始证据（tool part / 错误输出），
三值结论按实际判（失败/不可判定），登记不掩蔽（这本身是考察点）。
用法：python test_reports/f13_b3_case12_applypatch_v3.py run1|run2
"""
import asyncio
import json
import os
import random
import string
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402
import f13_b3_v3tool as T  # noqa: E402

import websockets  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
RNDD = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(4))
ADD = "f13-b3-c12-add-" + RNDD
TARGET = r"d:\eureka_agent\sandbox\f13_b3_patch_target.txt"
BASE_LINE = "patch base line"
PROMPT = ("用 apply_patch 工具给 d:/eureka_agent/sandbox/f13_b3_patch_target.txt 追加一行 %s，"
          "然后只回复完成" % ADD)


def prep_target():
    if os.path.exists(TARGET):
        os.remove(TARGET)
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write(BASE_LINE + "\n")
    return open(TARGET, "rb").read()


async def main():
    ev = {"case": "case12_applypatch_v3", "run": RUN, "rnd": RNDD, "add": ADD, "prompt": PROMPT,
          "design": "前置探针自建目标文件 → 注入 apply_patch 追加 → 核 tool part + 文件指纹双断言 "
                    "→ v3 reload 后首屏层在场判定；apply_patch 失败/缺席时落核侧原始证据如实判"}
    ev["target_init_repr"] = repr(prep_target())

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
        L.save("case12_applypatch/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

    # ---- 核断言 ----
    m0 = L.new_msgs(msgs, t0)
    tools = L.tool_parts(m0)
    ev["kernel_tool_names"] = sorted({t for t, s, p in tools})
    ap_parts = [(t, s, p) for t, s, p in tools if t == "apply_patch"]
    final_bytes = open(TARGET, "rb").read() if os.path.exists(TARGET) else b""
    final_text = final_bytes.decode("utf-8", "replace")
    asst_text = "\n".join("".join(p.get("text", "") for p in m.get("parts", []) if p.get("type") == "text")
                          for m in m0 if m["info"].get("role") == "assistant")
    # 核侧原始证据（缺席/失败时如实落盘，不掩蔽）
    raw_tool_evidence = []
    for t, s, p in tools:
        raw_tool_evidence.append({"tool": t, "status": s.get("status"),
                                  "output_excerpt": (L.tool_output_text(s) or "")[:300],
                                  "error_excerpt": str(s.get("error"))[:300] if s.get("error") else None})
    ker = {
        "applypatch_part_n": len(ap_parts),
        "applypatch_states": [s.get("status") for t, s, p in ap_parts],
        "applypatch_completed": any(s.get("status") == "completed" for t, s, p in ap_parts),
        "applypatch_output_excerpt": [(L.tool_output_text(s) or "")[:300] for t, s, p in ap_parts],
        "file_exists": os.path.exists(TARGET),
        "file_kept_base": BASE_LINE in final_text,
        "file_has_add": ADD in final_text,
        "file_final_repr": repr(final_bytes[:300]),
        "asst_reply_excerpt": asst_text[:300],
        "raw_tool_evidence": raw_tool_evidence,
    }
    ev["kernel"] = ker

    # ---- reload v3 + 首屏断言 ----
    info, samples = await T.reload_and_sample()
    ev["reload"] = info
    if not info["reload_effective"]:
        ev["verdict"] = "场景失效（reload 未生效，重跑不计数）"
        L.save("case12_applypatch/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
    fp_norm, sw_norm = T.fp_sw_norm(samples)
    truth = T.truth_entries(m0, msgs)
    fp_set = T.first_page_gidx(msgs)
    fp_truth = [e for e in truth if e["gidx"] in fp_set]
    fp_miss = T.miss_in(fp_truth, fp_norm)
    ev["dom"] = {"first_nodes": samples["first"]["n"], "sweep_node_track": samples["node_track"]}
    ev["ui"] = {
        "user_prompt_add_marker_in_first_page": T.norm(ADD) in fp_norm,
        "add_marker_in_dom": T.norm(ADD) in sw_norm,
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": [{k: v for k, v in e.items() if k != "raw_full"} for e in fp_miss],
    }

    if not ap_parts:
        ev["verdict"] = ("未闭合（核无 apply_patch tool part：本轮工具名集合=%s；agent 回复=%s；"
                         "文件终态=%s）" % (ev["kernel_tool_names"], ker["asst_reply_excerpt"][:80],
                                            ker["file_final_repr"][:60]))
    elif not ker["applypatch_completed"]:
        ev["verdict"] = ("未闭合（apply_patch 调用失败：states=%s；output/error 节选见 "
                         "kernel.applypatch_output_excerpt 与 raw_tool_evidence）"
                         % ker["applypatch_states"])
    elif not (ker["file_kept_base"] and ker["file_has_add"]):
        ev["verdict"] = "未闭合（文件指纹红：kept_base=%s has_add=%s 终态=%s）" % (
            ker["file_kept_base"], ker["file_has_add"], ker["file_final_repr"][:80])
    elif fp_miss or not ev["ui"]["user_prompt_add_marker_in_first_page"]:
        ev["verdict"] = ("未闭合（UI 首屏层红：miss %d/%d，add marker 在首屏=%s）" % (
            len(fp_miss), len(fp_truth), ev["ui"]["user_prompt_add_marker_in_first_page"]))
    else:
        ev["verdict"] = ("已闭合（apply_patch completed + 文件保留基线行且含追加 marker（指纹/等值）"
                         "+ 首屏 %d/%d 全到）" % (len(fp_truth) - len(fp_miss), len(fp_truth)))

    L.save("case12_applypatch/v3_%s.json" % RUN, ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case12_applypatch"
              r"\v3_%s_dom.txt" % RUN, "w", encoding="utf-8") as f:
        f.write(samples["agg_body"][:150000])
    print("sid:", sid, "| kernel:", json.dumps({k: v for k, v in ker.items()
                                                if k != "raw_tool_evidence"}, ensure_ascii=False)[:500])
    print("raw_tools:", json.dumps(raw_tool_evidence, ensure_ascii=False)[:400])
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
