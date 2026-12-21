# -*- coding: utf-8 -*-
"""B3 案14 补案（D-B3-3 工具组合 read→edit→bash，通道 B · K2，CS-02）。

前置：探针自建 sandbox/f13_b3_combo2.txt（两行，旧串带随机后缀）。
注入：依次 read → edit（旧串→新串 marker）→ bash type 输出全文，逐项报告。
判据：等值（bash output 含 edit 后新串 marker）+ 工具名集合 ⊇ {read,edit,bash}（completed）
      + 文件指纹终态正确（含新串无旧串）+ UI 该轮消息首屏在场（v3 reload）。
用法：python test_reports/f13_b3_case14_combo2_v3.py run1|run2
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
OLD = "f13-b3-c14-old-" + RNDD
NEW = "f13-b3-c14-new-" + RNDD
TARGET = r"d:\eureka_agent\sandbox\f13_b3_combo2.txt"
PROMPT = ("依次执行：1) 用 read 读 d:/eureka_agent/sandbox/f13_b3_combo2.txt；"
          "2) 用 edit 把其中 %s 改为 %s；"
          "3) 用 bash 运行 type d:/eureka_agent/sandbox/f13_b3_combo2.txt。逐项报告" % (OLD, NEW))
NEED_TOOLS = {"read", "edit", "bash"}


def prep_target():
    if os.path.exists(TARGET):
        os.remove(TARGET)
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write("first line %s\nsecond line\n" % OLD)
    return open(TARGET, "rb").read()


async def main():
    ev = {"case": "case14_combo2_v3", "run": RUN, "rnd": RNDD, "old": OLD, "new": NEW,
          "prompt": PROMPT,
          "design": "前置探针自建两行目标 → read→edit→bash 三工具串联 → 等值（bash output 含 "
                    "edit 后新串）+ 集合 ⊇ {read,edit,bash} + 文件指纹终态 → v3 reload 首屏在场"}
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
        L.save("case14_combo2/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

    # ---- 核断言 ----
    m0 = L.new_msgs(msgs, t0)
    tools = L.tool_parts(m0)
    tool_names = {t for t, s, p in tools}
    ev["kernel_tool_names"] = sorted(tool_names)
    final_bytes = open(TARGET, "rb").read() if os.path.exists(TARGET) else b""
    final_text = final_bytes.decode("utf-8", "replace")
    bash_outs = [L.tool_output_text(s) or "" for t, s, p in tools if t == "bash"]
    bash_blob = "\n".join(bash_outs)
    st = {tn: sorted({s.get("status") for t, s, p in tools if t == tn}) for tn in NEED_TOOLS}
    ker = {
        "tool_names_hit": sorted(NEED_TOOLS & tool_names),
        "tool_names_missing": sorted(NEED_TOOLS - tool_names),
        "tool_states": st,
        "all_needed_completed": all("completed" in st[tn] for tn in NEED_TOOLS if tn in tool_names)
                                 and not (NEED_TOOLS - tool_names),
        "bash_output_has_new": NEW in bash_blob,
        "bash_output_excerpt": bash_blob[:400],
        "file_kept_second": "second line" in final_text,
        "file_has_new": NEW in final_text,
        "file_no_old": OLD not in final_text,
        "file_final_repr": repr(final_bytes[:300]),
    }
    ev["kernel"] = ker

    # ---- reload v3 + 首屏断言 ----
    info, samples = await T.reload_and_sample()
    ev["reload"] = info
    if not info["reload_effective"]:
        ev["verdict"] = "场景失效（reload 未生效，重跑不计数）"
        L.save("case14_combo2/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
    fp_norm, sw_norm = T.fp_sw_norm(samples)
    truth = T.truth_entries(m0, msgs)
    fp_set = T.first_page_gidx(msgs)
    fp_truth = [e for e in truth if e["gidx"] in fp_set]
    fp_miss = T.miss_in(fp_truth, fp_norm)
    ev["dom"] = {"first_nodes": samples["first"]["n"], "sweep_node_track": samples["node_track"]}
    ev["ui"] = {
        "user_prompt_old_marker_in_first_page": T.norm(OLD) in fp_norm,
        "new_marker_in_dom": T.norm(NEW) in sw_norm,
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": [{k: v for k, v in e.items() if k != "raw_full"} for e in fp_miss],
    }

    if ker["tool_names_missing"]:
        ev["verdict"] = ("未闭合（工具集合缺 %s：本轮集合=%s，状态=%s）"
                         % (ker["tool_names_missing"], ev["kernel_tool_names"], st))
    elif not ker["bash_output_has_new"]:
        ev["verdict"] = ("未闭合（等值红：bash output 不含 edit 后新串——bash 输出节选=%s）"
                         % ker["bash_output_excerpt"][:150])
    elif not (ker["file_has_new"] and ker["file_no_old"] and ker["file_kept_second"]):
        ev["verdict"] = "未闭合（文件指纹红：has_new=%s no_old=%s kept_second=%s 终态=%s）" % (
            ker["file_has_new"], ker["file_no_old"], ker["file_kept_second"],
            ker["file_final_repr"][:80])
    elif fp_miss or not ev["ui"]["user_prompt_old_marker_in_first_page"]:
        ev["verdict"] = ("未闭合（UI 首屏层红：miss %d/%d，old marker 在首屏=%s）" % (
            len(fp_miss), len(fp_truth), ev["ui"]["user_prompt_old_marker_in_first_page"]))
    else:
        ev["verdict"] = ("已闭合（集合 ⊇ {read,edit,bash} 全 completed + bash output 含新串（等值）"
                         "+ 文件指纹终态正确 + 首屏 %d/%d 全到）"
                         % (len(fp_truth) - len(fp_miss), len(fp_truth)))

    L.save("case14_combo2/v3_%s.json" % RUN, ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case14_combo2"
              r"\v3_%s_dom.txt" % RUN, "w", encoding="utf-8") as f:
        f.write(samples["agg_body"][:150000])
    print("sid:", sid, "| kernel:", json.dumps(ker, ensure_ascii=False)[:500])
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
