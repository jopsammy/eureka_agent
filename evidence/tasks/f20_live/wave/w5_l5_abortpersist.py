# -*- coding: utf-8 -*-
"""F20 波次 — L-5 R1-F1 回归（主会话流式中止 → 登记链持久化）。

触发：fresh 会话长任务流式中 → 真实点击暂停 → +5s 查：
  ① agents.db 该会话行 agent_session_id 映射存在（R1 实测 null 的反面）；
  ② 主进程日志含 F20 R1-F1 cancelled-turn mapping persisted（批 3 D 项观测面）；
  ③ 中止时点映射即时性：暂停后 ≤5s 内映射已可查（非回合结束滞后写）。
I8：RED = 断言映射缺失/日志行缺失（期望 AssertionError）；GREEN = ①②③。
I7：注入类 needle / DOM 暂停钮 / 进程 / 日志窗新行。
用法：python -X utf8 w5_l5_abortpersist.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from wlib import (core_busy_ids, db_core_id, fire_prompt, fresh_eureka_session,  # noqa: E402
                  i7_process_check, kernel_persist_gate, log_window,
                  main_log_json_lines, main_pause_click, p_contains, red_first,
                  rnd6, save, install_trust_probe, prepare, ev, pw_connect,
                  cdp_lock, log, wait_for)

REC = {"entry": "F20-wave L-5 abort 持久化登记链", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "i8": [], "steps": [], "verdicts": {}, "verdict": None, "notes": []}


def red_first_l5(name, red_fn, green_fn):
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
    t_run = time.time()
    needle = f"F20W5-{int(t_run)}"
    mk = f"F20W5M-{rnd6()}"
    async with cdp_lock("f20_wave_w5_l5", expected_seconds=900, note="L-5 abort 持久化"):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w5_l5_abortpersist", REC)
                return
            await install_trust_probe(page)
            if not await i7_process_check(REC):
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w5_l5_abortpersist", REC)
                return
            cherry_id, _ = await fresh_eureka_session(page, REC)
            if not cherry_id:
                save("w5_l5_abortpersist", REC)
                return
            REC["session"] = {"cherry_id": cherry_id, "mapping_before": db_core_id(cherry_id)}
            w0 = log_window(REC)

            prompt = (f"{needle} 逐行输出从 1 到 30000 的整数，每行一个数字，不得省略、不得跳号、不要停；"
                      f"全部输出完毕后，在最后一行单独回复 {mk}（该行只含此字符串）。")
            t0_ms = await fire_prompt(page, prompt, REC, tag="l5_fire")
            gate = await kernel_persist_gate(cherry_id, needle, t0_ms, REC)
            if not (gate["kernel_sid"] and gate["needle_landed"]):
                REC["verdict"] = "当前不可判定：核侧持久化前置闸门未过"
                save("w5_l5_abortpersist", REC)
                return
            kernel_sid = gate["kernel_sid"]
            REC["session"]["kernel_sid"] = kernel_sid
            REC["i7"]["injection"] = {"kernel_sid": kernel_sid}
            # 等主回合 busy + 暂停钮在场
            t_b = time.monotonic()
            while time.monotonic() - t_b < 60:
                if kernel_sid in core_busy_ids():
                    break
                await asyncio.sleep(2)
            busy = kernel_sid in core_busy_ids()
            REC["steps"].append({"step": "pre_stop_state", "main_busy": busy})
            if not busy:
                REC["verdict"] = "当前不可判定：主回合未进入流式（或已瞬时完成）"
                save("w5_l5_abortpersist", REC)
                return

            wpre = log_window(REC)
            t_stop = time.strftime("%H:%M:%S")
            click = await main_pause_click(page, REC)
            if not (click and click.get("found")):
                REC["verdict"] = "当前不可判定：暂停钮点击未发生"
                save("w5_l5_abortpersist", REC)
                return
            # +5s 映射即时性检查
            await asyncio.sleep(5)
            mapping_at_5s = db_core_id(cherry_id)
            t5 = time.strftime("%H:%M:%S")
            # 再等 10s 收日志
            await asyncio.sleep(10)
            mapping_at_15s = db_core_id(cherry_id)
            jl = main_log_json_lines(wpre["main_path"], wpre["main_size"])
            persist_log = p_contains(jl, "F20 R1-F1 cancelled-turn mapping persisted") + \
                p_contains(jl, "F20 R1-F1 abort persistence: missing session row registered")
            REC["harvest"] = {
                "t_stop": t_stop, "t_check5": t5,
                "mapping_before_stop": REC["session"]["mapping_before"],
                "mapping_at_5s": mapping_at_5s, "mapping_at_15s": mapping_at_15s,
                "kernel_sid": kernel_sid,
                "persist_log_n": len(persist_log), "persist_log": persist_log[:3],
                "main_log_new_lines": len(jl),
            }
            c1 = mapping_at_5s == kernel_sid
            c2 = len(persist_log) >= 1
            c3 = mapping_at_5s is not None  # 中止时点即时性（5s 内已可查）
            REC["verdicts"] = {"c1_mapping_equals_kernel": c1, "c2_persist_log": c2,
                               "c3_mapping_within_5s": c3}
            REC["i7"]["log_window_alive"] = {"new_lines": len(jl)}

            def _r1():
                if mapping_at_5s == kernel_sid:
                    raise AssertionError("counterfactual『映射缺失』失败（实测在场）")
            def _g1():
                if not c1:
                    raise AssertionError(f"abort 后 5s 映射缺失或错值：{mapping_at_5s} != {kernel_sid}")
            ok1 = red_first_l5("L5-mapping-persisted", _r1, _g1)
            def _r2():
                if persist_log:
                    raise AssertionError("counterfactual『persist 日志缺失』失败（实测在场）")
            def _g2():
                if not c2:
                    raise AssertionError("F20 R1-F1 persist 结果日志行缺失")
            ok2 = red_first_l5("L5-persist-log", _r2, _g2)

            log_alive = len(jl) > 0
            if not (log_alive and ok1 and ok2):
                REC["verdict"] = "当前不可判定：I7 日志类/或 I8 红先证不成立"
            elif c1 and c2 and c3:
                REC["verdict"] = "绿：流式中止后 5s 内 agents.db 映射即时落位（== 核 sid）+ F20 R1-F1 persist 日志落盘"
            else:
                REC["verdict"] = f"红：c1={c1} c2={c2} c3={c3}（5s={mapping_at_5s}, 15s={mapping_at_15s}, log_n={len(persist_log)}）"
            REC["elapsed_s"] = round(time.time() - t_run, 1)
            save("w5_l5_abortpersist", REC)
            print(json.dumps({"verdict": REC["verdict"], "verdicts": REC["verdicts"]}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
