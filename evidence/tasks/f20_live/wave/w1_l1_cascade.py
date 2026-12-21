# -*- coding: utf-8 -*-
"""F20 波次 — L-1 E1 级联（主 busy 中人类中止 → 子树全停 + 级联观测面落盘）。

触发：CDP 注入提示词拉起「2×bg eureka task 子会话 + 1×fg 子会话」长回合 →
核侧持久化前置（F16-E2-4）→ 渲染层真实点击暂停 → 对账。

机判判据（liveplan §一 L-1）：
  ① 核侧子树全部 idle（GET /session/status busy 集不含任何子会话）；
  ② cherry DB 子会话行/映射存在（agent_session_id = 子 ses id）；
  ③ 主进程日志含级联 child id 集合行（F20-E1 cascade stop；tree ⊇ 全部子 id）。

I8 两跑（liveplan §三 L-1）：RED = 断言「级联日志不含任何 child id」⇒ 必须红；
GREEN = 断言含完整 child id 集合。
I7：注入类 needle 核侧可检索 / DOM 暂停钮命中>0 / 进程类端口 owner 一致 / 日志类观测窗有新行。
用法：python -X utf8 w1_l1_cascade.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from wlib import (AskResponder, core_busy_ids, core_children, core_msg_count,  # noqa: E402
                  core_sessions, core_status, db_rows_by_kernel_ids, fire_prompt,
                  fresh_eureka_session, i7_process_check, kernel_persist_gate,
                  kernel_task_parts_background, ledger_count, log_window,
                  main_log_json_lines, main_pause_click, p_lines, red_first, rnd6,
                  save, install_trust_probe, prepare, ev, pw_connect, cdp_lock,
                  log, wait_for, snapshot, EUREKA_AGENT)

REC = {"entry": "F20-wave L-1 E1 级联", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "i8": [], "steps": [], "verdicts": {}, "verdict": None, "notes": []}


async def main():
    t_run = time.time()
    needle = f"F20W1-{int(t_run)}"
    mA, mB, mC = f"F20W1A-{rnd6()}", f"F20W1B-{rnd6()}", f"F20W1C-{rnd6()}"
    REC["markers"] = {"needle": needle, "mA": mA, "mB": mB, "mC": mC}

    async with cdp_lock("f20_wave_w1_l1", expected_seconds=1200, note="L-1 级联活测"):
        async with pw_connect() as w:
            page = w.page
            REC["i7"]["prewarm"] = w.prewarm_result
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w1_l1_cascade", REC)
                return
            await install_trust_probe(page)
            if not await i7_process_check(REC):
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w1_l1_cascade", REC)
                return

            cherry_id, active0 = await fresh_eureka_session(page, REC)
            if not cherry_id:
                save("w1_l1_cascade", REC)
                return
            REC["session"] = {"cherry_id": cherry_id, "active0": active0}
            log(f"fresh session: {cherry_id}")
            w0 = log_window(REC)

            child_tmpl = ("第一步：逐行输出从 {lo} 到 {hi} 的整数，每行一个数字，不得省略、不得跳号、不要停；"
                          "第二步：全部数字输出完毕后，在最后一行单独回复 {mk}（该行只含此字符串）。")
            prompt = (
                f"{needle} 请严格按顺序执行三步，每步都是一次 task 工具调用（不得合并、不得省略参数）；"
                f"第一步：task 工具，subagent_type='eureka'，background=true，description='f20w1-bg-a'，"
                f"prompt='{child_tmpl.format(lo=1, hi=3000, mk=mA)}'；"
                f"第二步：task 工具，subagent_type='eureka'，background=true，description='f20w1-bg-b'，"
                f"prompt='{child_tmpl.format(lo=4001, hi=7000, mk=mB)}'；"
                f"第三步：task 工具，subagent_type='eureka'，description='f20w1-fg-c'（不要设置 background），"
                f"prompt='{child_tmpl.format(lo=8001, hi=11000, mk=mC)}'；"
                f"三步全部发起后，原样报告三次 task 工具返回内容，然后回复 'F20W1-FIRED'。"
            )
            REC["prompt"] = prompt
            t0_ms = await fire_prompt(page, prompt, REC, tag="l1_fire")

            responder = AskResponder()
            ask_task = asyncio.create_task(responder.run())

            gate = await kernel_persist_gate(cherry_id, needle, t0_ms, REC)
            if not (gate["kernel_sid"] and gate["needle_landed"]):
                responder.stop()
                REC["verdict"] = "当前不可判定：核侧持久化前置闸门未过（abort 先于持久化 = 器械假绿禁区）"
                REC["ask_replies"] = responder.replies
                save("w1_l1_cascade", REC)
                return
            kernel_sid = gate["kernel_sid"]
            responder.allowed.add(kernel_sid)
            REC["i7"]["injection"] = {"kernel_sid": kernel_sid, "needle_hits": core_msg_count(kernel_sid, needle)}

            # 场景就绪：≥3 子会话 + ≥2 busy + 暂停钮在场
            scenario = {"ready": False, "samples": []}
            deadline = time.monotonic() + 420
            children = []
            while time.monotonic() < deadline:
                children = core_children(kernel_sid, t0_ms)
                for c in children:
                    responder.allowed.add(c["id"])
                busy = core_busy_ids()
                busy_ids = [c["id"] for c in children if c["id"] in busy]
                try:
                    pause = await ev(page, "!!document.querySelector('svg.lucide-circle-pause')", timeout_ms=30000)
                except Exception:
                    pause = False
                scenario["samples"].append({"t": round(time.monotonic() - t_run, 1),
                                            "n_children": len(children), "busy": busy_ids, "pause": pause})
                if len(children) >= 3 and len(busy_ids) >= 2 and pause:
                    scenario["ready"] = True
                    scenario["busy_ids"] = busy_ids
                    break
                await asyncio.sleep(3)
            scenario["children"] = children
            REC["scenario"] = scenario
            try:
                REC["i7"]["dom"] = {
                    "pause_hits": await ev(page, "document.querySelectorAll('svg.lucide-circle-pause').length", timeout_ms=30000),
                    "gov_blocks": await ev(page, "document.querySelectorAll('[data-gov-block=\"delegated-block\"]').length", timeout_ms=30000),
                    "snapshot": await snapshot(page),
                }
            except Exception as e:
                REC["i7"]["dom"] = {"err": str(e)[:150]}
            if not scenario["ready"]:
                responder.stop()
                REC["verdict"] = (f"当前不可判定：并发场景未就绪（children={len(children)}；样本已落盘）")
                REC["ask_replies"] = responder.replies
                save("w1_l1_cascade", REC)
                return

            # 停前快照 + 场景判据 I8（RFA/RFB，r1 同款）
            wpre = log_window(REC)
            main_busy_now = kernel_sid in core_busy_ids()
            pause_now = bool(await ev(page, "!!document.querySelector('svg.lucide-circle-pause')", timeout_ms=30000))

            def _rfa_red():
                if main_busy_now:
                    raise AssertionError("counterfactual『main 非 busy』失败（实测 busy）")
            def _rfa_green():
                if not main_busy_now:
                    raise AssertionError("main 非 busy（场景已漂移）")
            ok_a = red_first(REC, "RFA-kernel-busy(main running)", _rfa_red, _rfa_green)
            def _rfb_red():
                if pause_now:
                    raise AssertionError("counterfactual『暂停钮缺席』失败（实测在场）")
            def _rfb_green():
                if not pause_now:
                    raise AssertionError("暂停钮不在场")
            ok_b = red_first(REC, "RFB-pause-anchor(present)", _rfb_red, _rfb_green)
            if not (ok_a and ok_b):
                responder.stop()
                REC["verdict"] = "当前不可判定：I8 场景判据红先证不过"
                REC["ask_replies"] = responder.replies
                save("w1_l1_cascade", REC)
                return

            click = await main_pause_click(page, REC)
            if not (click and click.get("found")):
                responder.stop()
                REC["verdict"] = "当前不可判定：暂停钮点击未发生（I7 DOM 类）"
                REC["ask_replies"] = responder.replies
                save("w1_l1_cascade", REC)
                return
            t_stop = time.monotonic()

            # 停后观测窗 30s：busy 时间线
            obs = {"busy_timeline": []}
            while time.monotonic() - t_stop < 30:
                busy = core_busy_ids()
                obs["busy_timeline"].append({
                    "dt": round(time.monotonic() - t_stop, 1),
                    **{sid: (sid in busy) for sid in [kernel_sid] + [c["id"] for c in children]}})
                await asyncio.sleep(2)
            REC["post_obs"] = obs

            await asyncio.sleep(3)
            final_busy = core_busy_ids()
            still_busy = [c["id"] for c in children if c["id"] in final_busy]
            main_idle = kernel_sid not in final_busy
            # ① 核侧子树全 idle
            c1 = main_idle and not still_busy
            # ② cherry DB 子会话行/映射
            db_hits = db_rows_by_kernel_ids([c["id"] for c in children])
            c2 = len(db_hits) >= len(children)
            # ③ 级联日志（观测窗增量）
            jlines = main_log_json_lines(wpre["main_path"], wpre["main_size"])
            cascades = p_lines(jlines, "F20-E1 cascade stop")
            cascade_child_sets = []
            for j in cascades:
                meta = j.get("meta") or j.get("data") or {k: v for k, v in j.items()
                                                          if k in ("actor", "children", "tree", "source", "busyTruth", "outcomes")}
                tree = meta.get("tree") or []
                ch = meta.get("children") or []
                cascade_child_sets.append({"tree": tree, "children": ch,
                                           "source": meta.get("source"), "busyTruth": meta.get("busyTruth"),
                                           "outcomes": meta.get("outcomes"), "actor": meta.get("actor")})
            all_child_ids = [c["id"] for c in children]
            tree_full = any(set(all_child_ids) <= set(cs["tree"]) for cs in cascade_child_sets) if cascade_child_sets else False
            c3 = len(cascades) >= 1 and tree_full
            # 日志类 I7：观测窗主进程日志有新行
            log_alive = len(jlines) > 0
            REC["i7"]["log_window_alive"] = {"new_lines": len(jlines)}
            REC["harvest"] = {
                "main_idle": main_idle, "still_busy": still_busy,
                "db_hits": db_hits, "cascade_lines_n": len(cascades),
                "cascade_sets": cascade_child_sets, "all_child_ids": all_child_ids,
                "kernel_task_parts": kernel_task_parts_background(kernel_sid),
            }

            # I8 主判据两跑（liveplan §三 L-1）
            def _l1_red():
                if cascade_child_sets and any(set(all_child_ids) & set(cs["tree"]) for cs in cascade_child_sets):
                    raise AssertionError("counterfactual『级联日志不含任何 child id』失败（实测含）")
            def _l1_green():
                if not cascades:
                    raise AssertionError("F20-E1 cascade stop 日志行缺失")
                if not tree_full:
                    raise AssertionError(f"级联 tree 未覆盖全部子 id：{[cs['tree'] for cs in cascade_child_sets]} vs {all_child_ids}")
            ok_main = red_first(REC, "L1-cascade-log-childset", _l1_red, _l1_green)

            responder.stop()
            REC["ask_replies"] = responder.replies
            REC["verdicts"]["c1_kernel_subtree_idle"] = c1
            REC["verdicts"]["c2_cherry_db_rows"] = c2
            REC["verdicts"]["c3_cascade_log_childset"] = c3
            if not (log_alive and ok_main):
                REC["verdict"] = "当前不可判定：I7 日志类/或 I8 主判据红先证不成立"
            elif c1 and c2 and c3:
                REC["verdict"] = "绿：主中止后核侧子树全 idle + cherry DB 行/映射齐 + 级联日志含完整 child id 集合"
            else:
                REC["verdict"] = (f"红：c1={c1} c2={c2} c3={c3}（still_busy={still_busy},"
                                  f" db_hits={len(db_hits)}/{len(children)}, cascade_n={len(cascades)}, tree_full={tree_full}）")
            REC["elapsed_s"] = round(time.time() - t_run, 1)
            save("w1_l1_cascade", REC)
            print(json.dumps({"verdict": REC["verdict"], "verdicts": REC["verdicts"]}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
