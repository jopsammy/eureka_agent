# -*- coding: utf-8 -*-
"""F20 波次 — L-4 统一停止通道（task 子会话无治理提交）+ L-3b succeeded 竞态扩面。

场景：fresh 会话发两步 fg task（先短 1-600 后长 5001-15000）→ 短者自然完成、长者 busy。
L-4  = interrupt 长子会话（无上交记录形态）：
  ① IPC {ok:true}；② 协调器终态 failed/human_aborted（lifecycle 查询 + P1 completed 日志）；
  ③ 非终局 unknown（RED 基线=修前 unknown）；④ 核端 idle；⑤ 桥日志呈「无上交记录 {ok:false}」
  且后续经会话流端点补中断（C 项核真相腿）。
L-3b = interrupt 已自然完成的短子会话：{ok:true} 不误报 + lifecycle=succeeded + 终态短路零桥 POST。
I8：L-4 RED = 断言 ok==False / state=='unknown'（均须 AssertionError）；GREEN = ①~④。
I7：注入类 needle / DOM / 进程 / 日志窗。
用法：python -X utf8 w3_l4_taskstop.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from wlib import (AskResponder, core_busy_ids, core_children, core_msg_count,  # noqa: E402
                  db_rows_by_kernel_ids, fire_prompt, fresh_eureka_session,
                  i7_process_check, kernel_persist_gate, log_window,
                  main_log_json_lines, p_lines, red_first, read_delta, rnd6,
                  save, install_trust_probe, prepare, ev, pw_connect, cdp_lock,
                  log, wait_for, BRIDGE_LOG)

REC = {"entry": "F20-wave L-4 task 子会话停止 + L-3b succeeded 竞态",
       "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "i8": [], "steps": [], "verdicts": {}, "verdict": None, "notes": []}


async def lifecycle(page, child, actor):
    return await ev(page,
                    f"window.api.agentSessionStream.getGovernanceChildLifecycle({json.dumps(child)}, {json.dumps(actor)})",
                    timeout_ms=30000)


async def interrupt(page, child, actor):
    return await ev(page,
                    f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(child)}, {json.dumps(actor)})",
                    timeout_ms=90000)


async def main():
    t_run = time.time()
    needle = f"F20W4-{int(t_run)}"
    m_s, m_l = f"F20W4S-{rnd6()}", f"F20W4L-{rnd6()}"
    REC["markers"] = {"needle": needle, "short": m_s, "long": m_l}

    async with cdp_lock("f20_wave_w3_l4", expected_seconds=1500, note="L-4+L-3b task 子会话停止"):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w3_l4_taskstop", REC)
                return
            await install_trust_probe(page)
            if not await i7_process_check(REC):
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w3_l4_taskstop", REC)
                return
            cherry_id, active0 = await fresh_eureka_session(page, REC)
            if not cherry_id:
                save("w3_l4_taskstop", REC)
                return
            REC["session"] = {"cherry_id": cherry_id}
            w0 = log_window(REC)

            child_tmpl = ("逐行输出从 {lo} 到 {hi} 的整数，每行一个数字，不得省略、不得跳号、不要停；"
                          "全部输出完毕后，在最后一行单独回复 {mk}（该行只含此字符串）。")
            prompt = (
                f"{needle} 请严格按顺序执行两步，每步都是一次 task 工具调用（不得合并、不得省略参数、不要设置 background）；"
                f"第一步：task 工具，subagent_type='eureka'，description='f20w4-short'，"
                f"prompt='{child_tmpl.format(lo=1, hi=600, mk=m_s)}'；"
                f"第二步：第一步完全结束后，task 工具，subagent_type='eureka'，description='f20w4-long'，"
                f"prompt='{child_tmpl.format(lo=5001, hi=40000, mk=m_l)}'；"
                f"两步全部发起后，原样报告两次 task 工具返回内容，然后回复 'F20W4-FIRED'。"
            )
            t0_ms = await fire_prompt(page, prompt, REC, tag="l4_fire")
            responder = AskResponder()
            ask_task = asyncio.create_task(responder.run())
            gate = await kernel_persist_gate(cherry_id, needle, t0_ms, REC)
            if not (gate["kernel_sid"] and gate["needle_landed"]):
                responder.stop()
                REC["verdict"] = "当前不可判定：核侧持久化前置闸门未过"
                save("w3_l4_taskstop", REC)
                return
            kernel_sid = gate["kernel_sid"]
            responder.allowed.add(kernel_sid)
            REC["i7"]["injection"] = {"kernel_sid": kernel_sid}

            # 等两个子会话出现
            children = []
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline and len(children) < 2:
                children = core_children(kernel_sid, t0_ms)
                for c in children:
                    responder.allowed.add(c["id"])
                await asyncio.sleep(3)
            REC["steps"].append({"step": "children_seen", "n": len(children),
                                 "children": [c["id"] for c in children]})
            if len(children) < 2:
                responder.stop()
                REC["verdict"] = "当前不可判定：两子会话未齐"
                save("w3_l4_taskstop", REC)
                return

            # 短完成 ∧ 长 busy 的就绪态。识别修正：按子会话 user 提示词内容判短/长
            # （模型可能乱序发起，创建序不可靠——w3 首跑实证）；marker 检索直接对消息原文。
            def child_texts(sid):
                code, msgs = http_json_msgs(sid)
                return " ".join(json.dumps(m, ensure_ascii=False) for m in (msgs or []))

            def http_json_msgs(sid):
                from wlib import http_json
                return http_json("GET", f"http://127.0.0.1:4096/session/{sid}/message", timeout=10)

            short_id, long_id = None, None
            for c in children:
                blob = child_texts(c["id"])
                if "到 600 " in blob or "到600" in blob:
                    short_id = c["id"]
                elif "到 40000" in blob or "到40000" in blob:
                    long_id = c["id"]
            REC["steps"].append({"step": "children_classified", "short": short_id, "long": long_id})
            if not (short_id and long_id and short_id != long_id):
                # 兜底：按 marker 反查（user 提示词内含对应区间）
                for c in children:
                    blob = child_texts(c["id"])
                    if m_s in blob and not short_id:
                        short_id = c["id"]
                    if m_l in blob and not long_id:
                        long_id = c["id"]
            if not (short_id and long_id and short_id != long_id):
                responder.stop()
                REC["verdict"] = f"当前不可判定：短/长子会话识别失败（short={short_id} long={long_id}）"
                save("w3_l4_taskstop", REC)
                return

            state = {"ready": False, "samples": []}
            deadline = time.monotonic() + 480
            while time.monotonic() < deadline:
                busy = core_busy_ids()
                short_blob = child_texts(short_id)
                long_blob = child_texts(long_id)
                short_done = (m_s in short_blob.split('"role":"assistant"')[-1] if '"role":"assistant"' in short_blob else False) or \
                             (short_id not in busy and len(short_blob) > 1000)
                long_busy = long_id in busy
                long_done = m_l in long_blob
                state["samples"].append({"t": round(time.time() - t_run, 0),
                                         "short_done": short_done, "long_busy": long_busy, "long_done": long_done})
                if short_done and long_busy:
                    state["ready"] = True
                    break
                if long_done and not long_busy:
                    break  # 长者已跑完——就绪窗已失，勿空转
                await asyncio.sleep(4)
            REC["scenario"] = state
            REC["scenario_ids"] = {"short": short_id, "long": long_id}
            if not state["ready"]:
                responder.stop()
                REC["verdict"] = "当前不可判定：就绪态未达（短完成∧长busy）"
                save("w3_l4_taskstop", REC)
                return
            log(f"ready: short={short_id} long={long_id}")
            await asyncio.sleep(5)  # 让短者 lifecycle 沉降

            wpre = log_window(REC)

            # ---------------- L-4：interrupt 长子会话 ----------------
            lc_long_before = await lifecycle(page, long_id, cherry_id)
            REC["steps"].append({"step": "l4_lifecycle_before", "lifecycle": lc_long_before})
            t_l4 = time.strftime("%H:%M:%S")
            res_l4 = await interrupt(page, long_id, cherry_id)
            # 轮询 lifecycle 至终态
            lc_after = None
            t_p = time.monotonic()
            while time.monotonic() - t_p < 45:
                lc_after = await lifecycle(page, long_id, cherry_id)
                if lc_after.get("state") in ("failed", "succeeded", "unknown"):
                    break
                await asyncio.sleep(2)
            kernel_idle_long = long_id not in core_busy_ids()
            jl = main_log_json_lines(wpre["main_path"], wpre["main_size"])
            p1c = [j for j in p_lines(jl, "P1 governance child interrupt IPC completed") if long_id in json.dumps(j)]
            p2s = [j for j in p_lines(jl, "P2 stopGovernanceChild invoked") if long_id in json.dumps(j)]
            bridge_delta = read_delta(BRIDGE_LOG, wpre["bridge_size"])
            gov_no_record = [l for l in bridge_delta if long_id in l and "governance/child" in l]
            stream_interrupt = [l for l in bridge_delta if long_id in l and "/interrupt" in l and "governance/child" not in l]
            REC["l4"] = {"ipc": res_l4, "lifecycle_before": lc_long_before, "lifecycle_after": lc_after,
                         "kernel_idle": kernel_idle_long, "p1_completed": p1c, "p2": p2s,
                         "bridge_gov_posts": len(gov_no_record), "bridge_stream_posts": len(stream_interrupt),
                         "ts": t_l4}
            c1 = bool(res_l4) and res_l4.get("ok") is True
            c2 = lc_after and lc_after.get("state") == "failed" and lc_after.get("reason") == "human_aborted"
            c3 = (lc_after or {}).get("state") != "unknown" and not (p1c and p1c[-1].get("state") == "unknown" and c1 is False)
            c4 = kernel_idle_long
            REC["verdicts"]["l4"] = {"c1_ipc_ok_true": c1, "c2_failed_human_aborted": c2,
                                     "c3_not_unknown": c3, "c4_kernel_idle": c4}

            def _l4r1():
                if res_l4 and res_l4.get("ok") is True:
                    raise AssertionError("counterfactual『ok==False』失败（实测 ok=true）")
            def _l4g1():
                if not c1:
                    raise AssertionError(f"IPC 非 ok:true：{res_l4}")
            ok1 = red_first(REC, "L4-ok-true", _l4r1, _l4g1)
            def _l4r2():
                if (lc_after or {}).get("state") == "failed":
                    raise AssertionError("counterfactual『state==unknown』失败（实测 failed）")
            def _l4g2():
                if not c2:
                    raise AssertionError(f"终态非 failed/human_aborted：{lc_after}")
            ok2 = red_first(REC, "L4-failed-human-aborted", _l4r2, _l4g2)

            # ---------------- L-3b：interrupt 已完成的短子会话（succeeded 竞态） ----------------
            lc_short_before = await lifecycle(page, short_id, cherry_id)
            REC["steps"].append({"step": "l3b_lifecycle_before", "lifecycle": lc_short_before})
            t_l3b = time.strftime("%H:%M:%S")
            w2 = log_window(REC)
            res_l3b = await interrupt(page, short_id, cherry_id)
            lc_short_after = await lifecycle(page, short_id, cherry_id)
            bridge_delta2 = read_delta(BRIDGE_LOG, w2["bridge_size"])
            short_posts = [l for l in bridge_delta2 if short_id in l and "POST" in l]
            REC["l3b"] = {"ipc": res_l3b, "lifecycle_before": lc_short_before,
                          "lifecycle_after": lc_short_after, "bridge_posts": len(short_posts), "ts": t_l3b}
            b1 = bool(res_l3b) and res_l3b.get("ok") is True
            b2 = (lc_short_before or {}).get("state") == "succeeded" and (lc_short_after or {}).get("state") == "succeeded"
            b3 = len(short_posts) == 0
            REC["verdicts"]["l3b"] = {"b1_ipc_ok_true": b1, "b2_succeeded_settled": b2,
                                      "b3_terminal_shortcircuit_zero_post": b3}

            def _l3br():
                if res_l3b and res_l3b.get("ok") is True:
                    raise AssertionError("counterfactual『ok==False』失败（实测 ok=true）")
            def _l3bg():
                if not b1:
                    raise AssertionError(f"已成功结算的 stop 查询误报停止失败：{res_l3b} lifecycle={lc_short_before}")
            ok3 = red_first(REC, "L3b-ok-true-no-false-alarm", _l3br, _l3bg)

            responder.stop()
            REC["i7"]["log_window_alive"] = {"new_lines": len(jl) + len(main_log_json_lines(w2["main_path"], w2["main_size"]))}
            log_alive = REC["i7"]["log_window_alive"]["new_lines"] > 0
            if not (log_alive and ok1 and ok2 and ok3):
                REC["verdict"] = "当前不可判定：I7 日志类/或 I8 红先证不成立"
            else:
                l4_ok = c1 and c2 and c3 and c4
                l3b_ok = b1 and b2 and b3
                REC["verdict"] = (
                    f"L-4={'绿' if l4_ok else '红'}（c1={c1} c2={c2} c3={c3} c4={c4}）；"
                    f"L-3b={'绿' if l3b_ok else '红/当前不可判定'}（b1={b1} b2={b2} b3={b3}；"
                    f"lifecycle_before={lc_short_before}）")
            REC["elapsed_s"] = round(time.time() - t_run, 1)
            save("w3_l4_taskstop", REC)
            print(json.dumps({"verdict": REC["verdict"], "verdicts": REC["verdicts"]}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
