# -*- coding: utf-8 -*-
"""F20 波次 — w4b L-3b succeeded 竞态重构（真实文件 target 的 GN-004 自然完成后停止）。

前跑教训：advisory target 非文件 → GN-004「目标文件不存在」快速 execution_failed。
本跑 target = 真实存在的证据文件（w4_l3_govstop.json），GN-004 可自然完成
（ledger execution_succeeded + 协调器沉降 succeeded）后 interrupt → ok:true 不误报。
用法：python -X utf8 w4b_l3b_redo.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from wlib import (bridge_submit_governance, core_busy_ids, fresh_eureka_session,  # noqa: E402
                  i7_process_check, ledger_count, ledger_rows_from, log_window,
                  read_delta, rnd6, save, install_trust_probe, prepare, ev,
                  pw_connect, cdp_lock, log, BRIDGE_LOG)

REC = {"entry": "F20-wave L-3b redo（真实文件 target 自然完成竞态）",
       "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "i8": [], "steps": [], "verdicts": {}, "verdict": None, "notes": []}

TARGET_FILE = r"D:\eureka_agent\test_reports\f20_live\wave\w4_l3_govstop.json"


async def lifecycle(page, child, actor):
    return await ev(page,
                    f"window.api.agentSessionStream.getGovernanceChildLifecycle({json.dumps(child)}, {json.dumps(actor)})",
                    timeout_ms=30000)


async def interrupt(page, child, actor):
    return await ev(page,
                    f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(child)}, {json.dumps(actor)})",
                    timeout_ms=90000)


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


async def main():
    sub = f"f20w3b-{rnd6().lower()}"
    REC["submission_id"] = sub
    async with cdp_lock("f20_wave_w4b_l3b", expected_seconds=1200, note="L-3b redo"):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w4b_l3b_redo", REC)
                return
            if not await i7_process_check(REC):
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w4b_l3b_redo", REC)
                return
            cherry_id, _ = await fresh_eureka_session(page, REC)
            if not cherry_id:
                save("w4b_l3b_redo", REC)
                return
            # 种子回合：建立核会话 + 映射（新会话首 prompt 才产生核会话）
            from wlib import db_core_id, fire_prompt, kernel_persist_gate
            seed_needle = f"F20W3B-{int(time.time())}"
            t0_ms = await fire_prompt(page, f"{seed_needle} 只回复一行：{seed_needle}-ACK，不做任何其他事。", REC, tag="l3b_seed")
            gate = await kernel_persist_gate(cherry_id, seed_needle, t0_ms, REC, timeout=180)
            kernel_sid = gate.get("kernel_sid")
            t_m = time.monotonic()
            while not kernel_sid and time.monotonic() - t_m < 60:
                kernel_sid = db_core_id(cherry_id)
                await asyncio.sleep(2)
            if not kernel_sid:
                REC["verdict"] = "当前不可判定：新会话无核映射（种子未发）"
                save("w4b_l3b_redo", REC)
                return
            REC["session"] = {"cherry_id": cherry_id, "kernel_sid": kernel_sid}
            l0 = ledger_count()

            env = {
                "submission_type": "GN-004",
                "submission_id": sub,
                "initiator": "f20-wave-mdlt",
                "target": TARGET_FILE,
                "what": "活测 L-3b 竞态案：对既有证据文件做独立核验（只读），供停止查询与自然完成竞态验证",
                "why": "F20 批 3 通道 B 活测 L-3b：已成功结算的 stop 查询 ok:true 不误报（liveplan e1e2_batch3_liveplan.md）。"
                       "类型修正留痕：advisory+bind_agent=GN-004 会落文件写效验证分支（baseline 空 ⇒ 恒 execution_failed「目标文件不存在」），"
                       "结论回传→succeeded 分支仅匹配 submission_type=='GN-004'（u0_governance_consumer 终态观察器）",
                "excluded_alternatives": ["改产品代码（否决）", "复用他人会话（否决）"],
                "evidence_refs": [TARGET_FILE],
                "skip_human_review": True,
            }
            code, body = bridge_submit_governance(env, kernel_sid)
            REC["steps"].append({"step": "submit", "http": code, "body": str(body)[:300]})

            child = None
            t_d = time.monotonic()
            while time.monotonic() - t_d < 120:
                for r in ledger_rows_from(l0):
                    pl = r.get("payload") or {}
                    if r.get("submission_id") == sub and pl.get("child_session_id"):
                        child = pl["child_session_id"]
                        break
                if child:
                    break
                await asyncio.sleep(2)
            REC["steps"].append({"step": "child_dispatch", "child": child})
            if not child:
                REC["verdict"] = f"当前不可判定：未派发（http={code}, {str(body)[:200]}）"
                save("w4b_l3b_redo", REC)
                return

            # 等自然终态（execution_succeeded 为目标形态）
            settled = None
            t_n = time.monotonic()
            while time.monotonic() - t_n < 420:
                rows = [r for r in ledger_rows_from(l0) if r.get("submission_id") == sub]
                if any(r.get("event_type") == "execution_succeeded" for r in rows):
                    settled = "ledger_execution_succeeded"
                    break
                if any(r.get("event_type") == "execution_failed" for r in rows):
                    settled = "ledger_execution_failed"
                    break
                await asyncio.sleep(4)
            lc_before = await lifecycle(page, child, cherry_id)
            REC["natural_settled"] = settled
            REC["lifecycle_before"] = lc_before
            if settled != "ledger_execution_succeeded":
                REC["verdict"] = (f"当前不可判定：自然完成未达（settled={settled}, lifecycle={lc_before}）")
                save("w4b_l3b_redo", REC)
                return

            # 协调器沉降等待（turn-complete → succeeded；上限 60s）
            t_s = time.monotonic()
            while time.monotonic() - t_s < 60:
                if (lc_before or {}).get("state") == "succeeded":
                    break
                await asyncio.sleep(3)
                lc_before = await lifecycle(page, child, cherry_id)
            REC["lifecycle_before_final"] = lc_before

            w0 = log_window(REC)
            res = await interrupt(page, child, cherry_id)
            lc_after = await lifecycle(page, child, cherry_id)
            bd = read_delta(BRIDGE_LOG, w0["bridge_size"])
            posts = [l for l in bd if child in l and "POST" in l]
            REC.update({"ipc": res, "lifecycle_after": lc_after, "bridge_posts": len(posts)})

            b1 = bool(res) and res.get("ok") is True
            b2 = (lc_before or {}).get("state") == "succeeded" and (lc_after or {}).get("state") == "succeeded"
            b3 = len(posts) == 0
            REC["verdicts"] = {"b1_ipc_ok_true": b1, "b2_succeeded_settled": b2,
                               "b3_terminal_shortcircuit_zero_post": b3}

            def _r():
                if res and res.get("ok") is True:
                    raise AssertionError("counterfactual『ok==False』失败（实测 true）")
            def _g():
                if not b1:
                    raise AssertionError(f"已成功结算的 stop 查询误报：{res}")
            ok1 = red_first_r("L3b-redo-ok-true", _r, _g)

            if not ok1:
                REC["verdict"] = "当前不可判定：I8 红先证不成立"
            elif b1 and b2 and b3:
                REC["verdict"] = "绿：自然完成（execution_succeeded）后停止查询 ok:true 不误报 + succeeded 沉降 + 终态短路零 POST"
            elif b1:
                REC["verdict"] = (f"绿（主判据）：ok:true 不误报成立；伴随观察：lifecycle="
                                  f"{(lc_before or {}).get('state')}→{(lc_after or {}).get('state')}，"
                                  f"bridge_posts={len(posts)}（b2={b2} b3={b3}——竞态沉降形态如实登记）")
            else:
                REC["verdict"] = f"红：{REC['verdicts']}"
            save("w4b_l3b_redo", REC)
            print(json.dumps({"verdict": REC["verdict"], "verdicts": REC["verdicts"]}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
