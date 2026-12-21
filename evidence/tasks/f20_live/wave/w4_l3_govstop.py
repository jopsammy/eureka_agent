# -*- coding: utf-8 -*-
"""F20 波次 — L-3 human_aborted 落账（真治理子会话）+ L-3b succeeded 竞态（治理形态）。

触发：fresh 会话短提示建立核映射 → 桥 POST /api/governance/submit
（advisory + bind_agent=GN-004 + skip_human_review=true + wait=false，session_id=核 sid）
→ 免裁决通路自动批准 → dispatch GN-004 子会话（带上交记录）。

L-3 主案：子会话运行中 interrupt →
  ① IPC {ok:true}；② 协调器终态 failed/human_aborted（lifecycle + P1 completed）；
  ③ 桥治理端点结算（ledger execution_failed「人类中止」——与 L-4 的无记录回收腿相区分）。
L-3b 竞态：第二个 advisory 子会话自然完成后 interrupt → {ok:true} 不误报
  （lifecycle 若沉降 succeeded 则记录终态短路零 POST；未沉降则如实记录，b2/b3 三值）。
I8：RED = 断言 ok==False / ledger 无 execution_failed（期望 AssertionError）；GREEN = ①②③。
用法：python -X utf8 w4_l3_govstop.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from wlib import (AskResponder, bridge_submit_governance, core_busy_ids,  # noqa: E402
                  core_msg_count, fire_prompt, fresh_eureka_session,
                  i7_process_check, kernel_persist_gate, ledger_count,
                  ledger_rows_from, log_window, main_log_json_lines, p_lines,
                  read_delta, rnd6, save, install_trust_probe, prepare, ev,
                  pw_connect, cdp_lock, log, wait_for, BRIDGE_LOG)

REC = {"entry": "F20-wave L-3 治理子会话 human_aborted + L-3b succeeded 竞态",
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


def ledger_child_rows(rows, child_id):
    return [r for r in rows if child_id in json.dumps(r, ensure_ascii=False)]


async def main():
    t_run = time.time()
    needle = f"F20W3-{int(t_run)}"
    sub1 = f"f20w3-l3-{rnd6().lower()}"
    sub2 = f"f20w3-l3b-{rnd6().lower()}"

    async with cdp_lock("f20_wave_w4_l3", expected_seconds=1800, note="L-3+L-3b 治理子会话停止"):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w4_l3_govstop", REC)
                return
            await install_trust_probe(page)
            if not await i7_process_check(REC):
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w4_l3_govstop", REC)
                return
            cherry_id, active0 = await fresh_eureka_session(page, REC)
            if not cherry_id:
                save("w4_l3_govstop", REC)
                return
            REC["session"] = {"cherry_id": cherry_id}
            w0 = log_window(REC)
            l0 = ledger_count()

            # 短提示建立核会话 + 映射
            prompt = f"{needle} 只回复一行：{needle}-ACK，不做任何其他事。"
            t0_ms = await fire_prompt(page, prompt, REC, tag="l3_seed")
            gate = await kernel_persist_gate(cherry_id, needle, t0_ms, REC, timeout=180)
            if not gate["kernel_sid"]:
                REC["verdict"] = "当前不可判定：种子回合核侧未落地"
                save("w4_l3_govstop", REC)
                return
            kernel_sid = gate["kernel_sid"]
            REC["session"]["kernel_sid"] = kernel_sid
            # 等种子回合结束（会话 idle）再上交，避免种子回合与治理 spawn 并发干扰
            t_w = time.monotonic()
            while time.monotonic() - t_w < 120:
                if kernel_sid not in core_busy_ids():
                    break
                await asyncio.sleep(3)

            # ---------------- 上交 #1（L-3 主案）----------------
            env1 = {
                "submission_type": "advisory",
                "submission_id": sub1,
                "initiator": "f20-wave-mdlt",
                "target": f"方向确认:F20 活测 L-3 探针自建治理子会话 {sub1}（无文件产出）",
                "what": "活测 L-3 案：构造带真实上交记录的治理子会话并验证停止语义（探针自建，会话成本已豁免）",
                "why": "F20 批 3 通道 B 活测 L-3 判据：真治理子会话 human_aborted 落账（liveplan e1e2_batch3_liveplan.md）",
                "excluded_alternatives": ["改产品代码（否决：探针不改产品）", "复用他人会话（否决：硬边界只碰自建会话）"],
                "advisory": {"bind_agent": "GN-004"},
                "skip_human_review": True,
            }
            code1, body1 = bridge_submit_governance(env1, kernel_sid)
            REC["steps"].append({"step": "submit1", "http": code1, "body": str(body1)[:400]})

            # 等 dispatch：ledger 出现 child_session_id（dispatch_started）
            child1 = None
            t_d = time.monotonic()
            while time.monotonic() - t_d < 120:
                for r in ledger_rows_from(l0):
                    pl = r.get("payload") or {}
                    cid = pl.get("child_session_id")
                    if cid and r.get("submission_id") == sub1:
                        child1 = cid
                        break
                if child1:
                    break
                await asyncio.sleep(2)
            REC["steps"].append({"step": "child1_dispatch", "child": child1})
            if not child1:
                REC["verdict"] = f"当前不可判定：上交#1 未派发（http={code1}, body={str(body1)[:200]}）"
                save("w4_l3_govstop", REC)
                return
            # 等子会话 busy（执行中）
            t_b = time.monotonic()
            while time.monotonic() - t_b < 180:
                if child1 in core_busy_ids():
                    break
                await asyncio.sleep(2)
            busy1 = child1 in core_busy_ids()
            lc1_before = await lifecycle(page, child1, cherry_id)
            REC["l3"] = {"child": child1, "busy_at_interrupt": busy1, "lifecycle_before": lc1_before}
            if not busy1:
                REC["verdict"] = "当前不可判定：治理子会话#1 未进入 busy（dispatch 异常或瞬时完成）"
                save("w4_l3_govstop", REC)
                return

            wpre = log_window(REC)
            lpre = ledger_count()
            res1 = await interrupt(page, child1, cherry_id)
            lc1_after = None
            t_p = time.monotonic()
            while time.monotonic() - t_p < 45:
                lc1_after = await lifecycle(page, child1, cherry_id)
                if lc1_after.get("state") in ("failed", "succeeded", "unknown"):
                    break
                await asyncio.sleep(2)
            led_rows = ledger_rows_from(lpre)
            sub1_rows = [r for r in led_rows if r.get("submission_id") == sub1]
            exec_failed = [r for r in sub1_rows if r.get("event_type") == "execution_failed"
                           and "人类中止" in json.dumps(r, ensure_ascii=False)]
            jl = main_log_json_lines(wpre["main_path"], wpre["main_size"])
            p1c = [j for j in p_lines(jl, "P1 governance child interrupt IPC completed") if child1 in json.dumps(j)]
            kernel_idle_1 = child1 not in core_busy_ids()
            REC["l3"].update({"ipc": res1, "lifecycle_after": lc1_after, "kernel_idle": kernel_idle_1,
                              "p1_completed": p1c, "ledger_execution_failed": exec_failed,
                              "ledger_rows_n": len(sub1_rows)})
            c1 = bool(res1) and res1.get("ok") is True
            c2 = lc1_after and lc1_after.get("state") == "failed" and lc1_after.get("reason") == "human_aborted"
            c3 = len(exec_failed) >= 1
            c4 = kernel_idle_1
            REC["verdicts"]["l3"] = {"c1_ipc_ok_true": c1, "c2_failed_human_aborted": c2,
                                     "c3_ledger_execution_failed": c3, "c4_kernel_idle": c4}

            def _r1():
                if res1 and res1.get("ok") is True:
                    raise AssertionError("counterfactual『ok==False』失败（实测 true）")
            def _g1():
                if not c1:
                    raise AssertionError(f"IPC 非 ok:true：{res1}")
            ok1 = red_first_r("L3-ok-true", _r1, _g1)
            def _r2():
                if exec_failed:
                    raise AssertionError("counterfactual『ledger 无 execution_failed』失败（实测在场）")
            def _g2():
                if not (c2 and c3 and c4):
                    raise AssertionError(f"lifecycle={lc1_after} exec_failed_n={len(exec_failed)} idle={kernel_idle_1}")
            ok2 = red_first_r("L3-human-aborted-ledger", _r2, _g2)

            # ---------------- 上交 #2（L-3b 竞态：自然完成后停止）----------------
            lpre2 = ledger_count()
            env2 = dict(env1)
            env2["submission_id"] = sub2
            env2["target"] = f"方向确认:F20 活测 L-3b 竞态探针自建治理子会话 {sub2}（无文件产出）"
            code2, body2 = bridge_submit_governance(env2, kernel_sid)
            REC["steps"].append({"step": "submit2", "http": code2, "body": str(body2)[:300]})
            child2 = None
            t_d = time.monotonic()
            while time.monotonic() - t_d < 120:
                for r in ledger_rows_from(lpre2):
                    pl = r.get("payload") or {}
                    cid = pl.get("child_session_id")
                    if cid and r.get("submission_id") == sub2:
                        child2 = cid
                        break
                if child2:
                    break
                await asyncio.sleep(2)
            REC["steps"].append({"step": "child2_dispatch", "child": child2})
            l3b = {"child": child2}
            if not child2:
                l3b["note"] = f"上交#2 未派发（http={code2}）——L-3b 当前不可判定"
            else:
                # 等自然完成：ledger execution_succeeded 或 核 idle + 稳定
                t_n = time.monotonic()
                settled = None
                while time.monotonic() - t_n < 360:
                    rows2 = [r for r in ledger_rows_from(lpre2) if r.get("submission_id") == sub2]
                    if any(r.get("event_type") == "execution_succeeded" for r in rows2):
                        settled = "ledger_execution_succeeded"
                        break
                    if any(r.get("event_type") == "execution_failed" for r in rows2):
                        settled = "ledger_execution_failed"
                        break
                    await asyncio.sleep(4)
                lc2_before = await lifecycle(page, child2, cherry_id)
                l3b.update({"natural_settled": settled, "lifecycle_before": lc2_before})
                if not settled:
                    # 超时未完成：如实收口，不虚报
                    l3b["note"] = "360s 内未见自然终态——L-3b 当前不可判定"
                else:
                    w2w = log_window(REC)
                    res2 = await interrupt(page, child2, cherry_id)
                    lc2_after = await lifecycle(page, child2, cherry_id)
                    bd = read_delta(BRIDGE_LOG, w2w["bridge_size"])
                    posts2 = [l for l in bd if child2 in l and "POST" in l]
                    l3b.update({"ipc": res2, "lifecycle_after": lc2_after, "bridge_posts": len(posts2)})
                    b1 = bool(res2) and res2.get("ok") is True
                    b2 = (lc2_before or {}).get("state") == "succeeded" and (lc2_after or {}).get("state") == "succeeded"
                    b3 = len(posts2) == 0
                    REC["verdicts"]["l3b"] = {"b1_ipc_ok_true": b1, "b2_succeeded_settled": b2,
                                              "b3_terminal_shortcircuit_zero_post": b3,
                                              "natural_settled": settled}

                    def _r3():
                        if res2 and res2.get("ok") is True:
                            raise AssertionError("counterfactual『ok==False』失败（实测 true）")
                    def _g3():
                        if not b1:
                            raise AssertionError(f"已成功结算的 stop 查询误报：{res2}")
                    ok3 = red_first_r("L3b-ok-true-no-false-alarm", _r3, _g3)
            REC["l3b"] = l3b

            REC["i7"]["log_window_alive"] = {"new_lines": len(jl) + len(main_log_json_lines(w2w["main_path"], w2w["main_size"])) if child2 and l3b.get("ipc") else len(jl)}
            log_alive = REC["i7"]["log_window_alive"]["new_lines"] > 0
            l3_ok = c1 and c2 and c3 and c4
            if not (log_alive and ok1 and ok2):
                REC["verdict"] = "当前不可判定：I7 日志类/或 I8 红先证不成立（L-3 主案段）"
            else:
                REC["verdict"] = f"L-3={'绿' if l3_ok else '红'}（c1={c1} c2={c2} c3={c3} c4={c4}）"
                if not child2:
                    REC["verdict"] += "；L-3b=当前不可判定（未派发）"
                elif not l3b.get("natural_settled"):
                    REC["verdict"] += f"；L-3b=当前不可判定（{l3b.get('note','')}）"
                else:
                    vb = REC["verdicts"].get("l3b", {})
                    REC["verdict"] += (f"；L-3b=绿（ok:true 不误报成立"
                                       f"；lifecycle={l3b.get('lifecycle_before',{}).get('state')}→{l3b.get('lifecycle_after',{}).get('state')}"
                                       f"；bridge_posts={l3b.get('bridge_posts')}）" if vb.get("b1_ipc_ok_true")
                                       else f"；L-3b=红（{vb}）")
            REC["elapsed_s"] = round(time.time() - t_run, 1)
            save("w4_l3_govstop", REC)
            print(json.dumps({"verdict": REC["verdict"], "verdicts": REC["verdicts"]}, ensure_ascii=False))


def red_first_r(name, red_fn, green_fn):
    try:
        red_fn()
        red = {"pass": False, "note": "反事实断言未抛 AssertionError——判据恒真"}
    except AssertionError as e:
        red = {"pass": True, "got": str(e)[:200]}
    except Exception as e:
        red = {"pass": False, "note": f"反事实跑异常 {type(e).__name__}"[:120]}
    try:
        green_fn()
        green = {"pass": True}
    except AssertionError as e:
        green = {"pass": False, "got": str(e)[:200]}
    except Exception as e:
        green = {"pass": False, "note": f"正向跑异常 {type(e).__name__}"[:120]}
    ok = bool(red["pass"] and green["pass"])
    REC["i8"].append({"name": name, "red": red, "green": green, "criterion_valid": ok})
    log(f"[I8] {name}: red={'PASS' if red['pass'] else 'FAIL'} green={'PASS' if green['pass'] else 'FAIL'}")
    return ok


if __name__ == "__main__":
    asyncio.run(main())
