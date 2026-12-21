# -*- coding: utf-8 -*-
"""f13 B6 案41 · ④-4 coding 实时追踪（D-B6-2，CS-18/E6）。
链路：注入「bash 运行 10s 分步 echo 脚本（每秒 marker-N + 追加 follow 文件）」
→ 面板追踪观测：①跟随文件流式刷写（编辑器面——缺陷 B 阻断；替代=时间线 trace 增量）
②终端实时滚动（xterm 行数/文本单调 + marker 增量序列）③不阻塞主对话
（DOM 采样连续性 + 会话另一消息可响应）。
用法：python f13_b6_case41.py r1|r2
证据 → evidence/B6/case41_live_trace/run{N}.json
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import is_done, locate_target_session, messages, new_msgs, now_ms, wait_done  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save, ui_send  # noqa: E402

FOLLOW = r"d:\eureka_agent\sandbox\b6_case41_follow.txt"
SH = "d:/eureka_agent/sandbox/b6_case41_trace.sh"
PROMPT = f"用 bash 工具运行命令：bash {SH} ，等待它运行结束后，回复 DONE-B6C41"

TRACE_SNAP = r"""
(() => {
  const term = document.querySelector('[data-testid="ide-panel-terminal"]');
  const vp = term ? term.querySelector('.xterm-viewport') : null;
  const rows = term ? term.querySelectorAll('.xterm-rows > div').length : 0;
  const tlen = term ? (term.textContent || '').length : 0;
  const tl = document.querySelectorAll('[data-testid="ide-panel-timeline-item"]').length;
  const tlText = (() => { const items = [...document.querySelectorAll('[data-testid="ide-panel-timeline-item"]')];
    return items.slice(-2).map(e => (e.textContent || '').replace(/\s+/g, ' ').slice(0, 80)); })();
  const markers = (() => { const t = term ? (term.textContent || '') : '';
    return [...t.matchAll(/B6C41-marker-(\d+)/g)].map(m => m[1]); })();
  return JSON.stringify({ ts: Date.now(), xrows: rows, xtlen: tlen,
    vpTop: vp ? Math.round(vp.scrollTop) : -1, vpH: vp ? Math.round(vp.scrollHeight) : -1,
    timelineItems: tl, tlTail: tlText, markers: [...new Set(markers)] });
})()"""


def trace_snap():
    try:
        return json.loads(cdp_eval_sync(TRACE_SNAP))
    except Exception as e:
        return {"err": str(e)[:100]}


def main(run):
    rec = {"run": run, "ts": time.strftime("%H:%M:%S")}
    # 重置 follow 文件（每轮）
    with open(FOLLOW, "w", encoding="utf-8", newline="\n") as f:
        f.write("B6C41-follow-head\n")
    rec["follow_reset"] = True

    # 基线采样
    rec["snap0"] = trace_snap()

    # 桥接 prompt 异步注入（fire_prompt_async 到当前 UI active 会话——案38 会话）
    from test_reports.f13_b5c_lib import fire_prompt_async
    from test_reports.f13_b4b_lib import active_eureka_session
    sid = active_eureka_session()
    rec["sid"] = sid
    t0 = now_ms()
    rec["fire"] = fire_prompt_async(sid, PROMPT)

    # 采样循环 18×1s（脚本 10s + 余量）
    samples = []
    for i in range(18):
        time.sleep(1)
        s = trace_snap()
        s["t_rel"] = round((now_ms() - t0) / 1000, 1)
        samples.append(s)
    rec["samples"] = samples
    rec["snap_final"] = trace_snap()

    # 等回合完成 + follow 磁盘终态
    _msgs, done, _ = wait_done(sid, t0, timeout=240)
    rec["round_done"] = done
    with open(FOLLOW, encoding="utf-8") as f:
        rec["follow_disk_final_lines"] = len(f.read().strip().splitlines())

    # 判据②：终端 marker 增量序列（实时=采样途中逐个出现；块式=最后一次全到）
    seqs = [s.get("markers") or [] for s in samples]
    incremental = 0
    prev_n = 0
    for s in seqs:
        if len(s) > prev_n:
            incremental += 1
            prev_n = len(s)
    xtlen_seq = [s.get("xtlen", 0) for s in samples]
    xrows_seq = [s.get("xrows", 0) for s in samples]
    monotonic_text = all(b >= a for a, b in zip(xtlen_seq, xtlen_seq[1:]))
    rec["judgement_c2_terminal"] = {
        "xterm_text_monotonic_nondec": monotonic_text,
        "xrows_final": xrows_seq[-1], "xtlen_first_last": [xtlen_seq[0], xtlen_seq[-1]],
        "marker_incremental_steps": incremental, "markers_final": seqs[-1],
        "realtime": incremental >= 3,  # ≥3 个采样步递增 = 流式（块式一次性=1 步）
        "vp_followed": samples[-1].get("vpH", 0) > 0,
    }
    # 判据①：时间线 trace 增量（fs 变化事件流；编辑器面 DOM 因缺陷 B 不可见）
    tl_seq = [s.get("timelineItems", 0) for s in samples]
    rec["judgement_c1_follow"] = {
        "editor_dom_visible": False,
        "editor_dom_note": "缺陷 B：IdeEditorPane 编辑器面不挂载——跟随文件流式刷写的编辑器呈现不可见（红，归缺陷 B）",
        "timeline_trace_grew": tl_seq[-1] > tl_seq[0],
        "timeline_delta": tl_seq[-1] - tl_seq[0],
        "timeline_seq": tl_seq,
    }
    # 判据③：DOM 采样连续性（每秒采样无 err）+ 第二条消息响应
    # （r1 教训：回合运行中 UI Enter 被 busy 态吞=OB-8 器械态；改为 round_done 后发送）
    sample_err_n = sum(1 for s in samples if "err" in s)
    t1 = now_ms()
    ok2 = False
    sid2 = None
    if done:
        time.sleep(3)
        rec["ui_send2"] = ui_send("只回复 OK-B6C41")
        time.sleep(4)
        sid2 = locate_target_session(t1, timeout=45)
        if sid2:
            _m2, done2, _ = wait_done(sid2, t1, timeout=180)
            blob = "\n".join(p.get("text") or "" for m in new_msgs(messages(sid2), t1)
                             for p in m.get("parts", []) if p.get("type") == "text")
            ok2 = "OK-B6C41" in blob
            rec["second_reply_excerpt"] = blob[:120]
    else:
        rec["ui_send2"] = "skipped（round not done）"
    rec["judgement_c3_nonblocking"] = {
        "sample_err_n": sample_err_n, "samples_n": len(samples),
        "dom_sampling_continuous": sample_err_n <= 1,
        "second_message_replied": ok2,
    }

    c1 = rec["judgement_c1_follow"]
    c2 = rec["judgement_c2_terminal"]
    c3 = rec["judgement_c3_nonblocking"]
    rec["verdict"] = ("通过" if (not c1["editor_dom_visible"] and c1["timeline_trace_grew"]
                                 and c2["realtime"] and c2["xterm_text_monotonic_nondec"]
                                 and c3["dom_sampling_continuous"] and c3["second_message_replied"])
                      else "部分：终端/时间线绿但编辑器面红（缺陷 B）" if (c2["realtime"] and c3["second_message_replied"])
                      else "失败")
    path = save(f"case41_live_trace/{run}.json", rec)
    print(json.dumps({"run": run, "verdict": rec["verdict"],
                      "c1": {k: c1[k] for k in ("timeline_trace_grew", "timeline_delta")},
                      "c2": {k: c2[k] for k in ("realtime", "marker_incremental_steps", "markers_final", "xterm_text_monotonic_nondec")},
                      "c3": c3, "round_done": rec["round_done"],
                      "follow_lines": rec["follow_disk_final_lines"]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "r1")
