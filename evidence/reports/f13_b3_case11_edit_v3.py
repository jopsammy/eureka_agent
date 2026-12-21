# -*- coding: utf-8 -*-
"""B3 案11 补案（D-B3-2 edit 工具单点，通道 B · K1，CS-02）。

前置：探针自建 sandbox/f13_b3_edit_target.txt（两行已知内容，旧串带随机后缀防旧残留误判）。
注入：edit 旧串 → 新串 marker，只回复完成。
判据：指纹/等值（文件含新串且无旧串残留）+ 核 tool part 名含 edit（completed）
      + UI 该轮消息首屏在场（v3 reload 生效自校验后首屏层）。
三值：全绿=已闭合；edit 未执行/文件未改=未闭合（附核侧原始证据）；
      reload 未生效/未定位会话/未 done=场景失效（重跑不计数）。
用法：python test_reports/f13_b3_case11_edit_v3.py run1|run2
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
OLD = "f13-b3-c11-old-" + RNDD
NEW = "f13-b3-c11-new-" + RNDD
TARGET = r"d:\eureka_agent\sandbox\f13_b3_edit_target.txt"
PROMPT = ("用 edit 工具把 d:/eureka_agent/sandbox/f13_b3_edit_target.txt 中的 %s 改为 %s，"
          "然后只回复完成" % (OLD, NEW))


def prep_target():
    if os.path.exists(TARGET):
        os.remove(TARGET)
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write("alpha line %s\nbeta line second\n" % OLD)
    return open(TARGET, "rb").read()


def read_target():
    with open(TARGET, "rb") as f:
        return f.read()


async def main():
    ev = {"case": "case11_edit_v3", "run": RUN, "rnd": RNDD, "old": OLD, "new": NEW,
          "prompt": PROMPT,
          "design": "前置探针自建目标文件（旧串随机后缀）→ 注入 edit → 核 tool part + 文件指纹双断言 "
                    "→ v3 reload 后首屏层该轮在场判定"}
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
        L.save("case11_edit/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

    # ---- 核断言 ----
    m0 = L.new_msgs(msgs, t0)
    tools = L.tool_parts(m0)
    ev["kernel_tool_names"] = sorted({t for t, s, p in tools})
    edit_parts = [(t, s) for t, s, p in tools if t == "edit"]
    final_bytes = read_target()
    final_text = final_bytes.decode("utf-8", "replace")
    asst_text = "\n".join("".join(p.get("text", "") for p in m.get("parts", []) if p.get("type") == "text")
                          for m in m0 if m["info"].get("role") == "assistant")
    ker = {
        "edit_part_n": len(edit_parts),
        "edit_completed": any(s.get("status") == "completed" for t, s in edit_parts),
        "edit_states": [s.get("status") for t, s in edit_parts],
        "file_exists": os.path.exists(TARGET),
        "file_has_new": NEW in final_text,
        "file_no_old": OLD not in final_text,
        "file_final_repr": repr(final_bytes[:300]),
        "asst_reply_excerpt": asst_text[:200],
    }
    ev["kernel"] = ker

    # ---- reload v3 + 首屏断言 ----
    info, samples = await T.reload_and_sample()
    ev["reload"] = info
    if not info["reload_effective"]:
        ev["verdict"] = "场景失效（reload 未生效，重跑不计数）"
        L.save("case11_edit/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
    fp_norm, sw_norm = T.fp_sw_norm(samples)
    truth = T.truth_entries(m0, msgs)
    fp_set = T.first_page_gidx(msgs)
    fp_truth = [e for e in truth if e["gidx"] in fp_set]
    fp_miss = T.miss_in(fp_truth, fp_norm)
    ev["dom"] = {"first_nodes": samples["first"]["n"], "sweep_node_track": samples["node_track"]}
    ev["ui"] = {
        "user_prompt_old_marker_in_first_page": T.norm(OLD) in fp_norm,
        "user_prompt_old_marker_in_sweep": T.norm(OLD) in sw_norm,
        "new_marker_in_dom": T.norm(NEW) in sw_norm,
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": [{k: v for k, v in e.items() if k != "raw_full"} for e in fp_miss],
    }

    if not ker["edit_completed"]:
        ev["verdict"] = ("未闭合（核无 completed edit part：edit_part_n=%d states=%s；"
                         "agent 回复节选=%s）" % (ker["edit_part_n"], ker["edit_states"],
                                                  ker["asst_reply_excerpt"][:80]))
    elif not (ker["file_has_new"] and ker["file_no_old"]):
        ev["verdict"] = "未闭合（文件指纹红：has_new=%s no_old=%s 终态=%s）" % (
            ker["file_has_new"], ker["file_no_old"], ker["file_final_repr"][:80])
    elif fp_miss or not ev["ui"]["user_prompt_old_marker_in_first_page"]:
        ev["verdict"] = ("未闭合（UI 首屏层红：miss %d/%d，old marker 在首屏=%s）" % (
            len(fp_miss), len(fp_truth), ev["ui"]["user_prompt_old_marker_in_first_page"]))
    else:
        ev["verdict"] = ("已闭合（edit completed + 文件含新串无旧串（指纹/等值）+ 首屏 %d/%d 全到 "
                         "+ prompt marker 首屏在场）" % (len(fp_truth) - len(fp_miss), len(fp_truth)))

    L.save("case11_edit/v3_%s.json" % RUN, ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case11_edit"
              r"\v3_%s_dom.txt" % RUN, "w", encoding="utf-8") as f:
        f.write(samples["agg_body"][:150000])
    print("sid:", sid, "| kernel:", json.dumps(ker, ensure_ascii=False)[:400])
    print("ui:", json.dumps({k: v for k, v in ev["ui"].items() if not k.endswith("misses")},
                            ensure_ascii=False))
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
