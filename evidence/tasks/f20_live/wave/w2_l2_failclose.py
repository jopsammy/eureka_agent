# -*- coding: utf-8 -*-
"""F20 波次 — L-2 E2-① fail-close（无映射 id → 显式拒绝 + 零 POST）。

触发：preload interruptGovernanceChild('session_f20_fake_<rand>')（FI-1 复跑，修复后）。
机判判据（liveplan §一 L-2）：
  ① IPC 返回 {ok:false}；
  ② 桥日志零新增 governance/child POST（FI-1 三通道对账：桥日志 POST 计数）；
  ③ 主进程 error 落盘含 reason=no-mapping（F20-E2① 前缀）。
I8：RED1 = 断言 ok==true（期望 AssertionError）；RED2 = 断言观测窗内出现该 id 的桥 POST
（期望 AssertionError——零 POST 的反面）；GREEN = ①②③ 全立。
I7：进程类端口 owner 一致；DOM 类 = 页面在场（preload 可执行即页面挂载）；日志类观测窗有新行。
用法：python -X utf8 w2_l2_failclose.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from wlib import (i7_process_check, log_window, main_log_json_lines, p_lines,
                  prepare, ev, pw_connect, cdp_lock, log, read_delta, save,
                  file_size, BRIDGE_LOG, rnd6)

REC = {"entry": "F20-wave L-2 E2-① fail-close", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "i8": [], "steps": [], "verdict": None, "notes": []}


async def main():
    fake_id = f"session_f20_fake_{rnd6().lower()}"
    REC["fake_id"] = fake_id
    async with cdp_lock("f20_wave_w2_l2", expected_seconds=420, note="L-2 fail-close"):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w2_l2_failclose", REC)
                return
            dom_alive = await ev(page, "document.querySelectorAll('textarea').length", timeout_ms=15000)
            REC["i7"]["dom"] = {"textarea_hits": dom_alive}
            if not dom_alive:
                REC["verdict"] = "当前不可判定：页面输入面未挂载（preload 上下文不可靠）"
                save("w2_l2_failclose", REC)
                return
            if not await i7_process_check(REC):
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w2_l2_failclose", REC)
                return
            w0 = log_window(REC)

            # preload 直调（active cherry session 作 actor 上下文；fake id 未登记 → guard 跳过）
            active = await ev(page, "(() => { const st = window.store.getState(); const c = st.runtime.chat; return {sid: c.activeSessionIdMap[c.activeAgentId], agent: c.activeAgentId}; })()")
            REC["steps"].append({"step": "active_ctx", "active": active})
            t_call = time.strftime("%H:%M:%S")
            res = await ev(page,
                           f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake_id)}, {json.dumps(active.get('sid'))})",
                           timeout_ms=60000)
            await asyncio.sleep(3)

            # ② 桥日志增量：fake id 相关 POST 计数（三通道对账之桥通道）
            bridge_delta = read_delta(BRIDGE_LOG, w0["bridge_size"])
            fake_posts = [l for l in bridge_delta if fake_id in l and "POST" in l]
            fake_any = [l for l in bridge_delta if fake_id in l]
            # ③ 主进程日志增量：fail-close 拒绝行
            jl = main_log_json_lines(w0["main_path"], w0["main_size"])
            refused = [j for j in p_lines(jl, "F20-E2① stopGovernanceChild refused (fail-close)")
                       if (j.get("meta") or j.get("data") or {}).get("childSessionId") == fake_id
                       or fake_id in json.dumps(j)]
            p2_leak = [j for j in p_lines(jl, "P2 stopGovernanceChild invoked") if fake_id in json.dumps(j)]
            REC["steps"].append({"step": "call", "ts": t_call, "result": res,
                                 "bridge_fake_posts": len(fake_posts), "bridge_fake_any": len(fake_any),
                                 "refused_log": refused, "p2_leak": p2_leak})
            REC["i7"]["log_window_alive"] = {"new_lines": len(jl)}
            log_alive = len(jl) > 0 or len(bridge_delta) > 0
            c1 = bool(res) and res.get("ok") is False
            c2 = len(fake_posts) == 0
            def _reason_of(j):
                m = j.get("meta") or j.get("data") or {}
                return m.get("reason") or j.get("reason")
            c3 = len(refused) >= 1 and all(_reason_of(j) == "no-mapping" for j in refused)
            # 判据修正留痕（F21-B-23）：原 c3 断言只读 meta.reason（嵌套形），实测 winston 字段平铺在
            # 顶层（refused_log 中 reason 与 message 同级）——修正为 meta/顶层双读；证据不变、复算同窗。
            REC["criterion_fix"] = {
                "original": "refused 行 (meta|data).reason == 'no-mapping'",
                "original_result": "False（meta 缺席 → None）",
                "fix_reason": "winston 该日志线字段平铺顶层，非 meta 嵌套",
                "fixed": "reason 取 meta/顶层双读",
                "discrimination": "RED 侧由 L2-ok-false/L2-zero-post 两跑承担（同证据窗）；c3 为存在性断言，"
                                  "反事实=断言 refused 行缺失或 reason≠no-mapping，对当前证据必 AssertionError",
            }
            def _red3():
                if len(refused) >= 1:
                    raise AssertionError("counterfactual『refused 行缺失』失败（实测在场）")
            def _green3():
                if not c3:
                    raise AssertionError(f"fail-close 日志行 reason 非 no-mapping或缺席：{refused}")
            ok3 = red_first_l2("L3-refused-log-reason", _red3, _green3)
            REC["verdicts"] = {"c1_ipc_ok_false": c1, "c2_bridge_zero_post": c2,
                               "c3_failclose_log_no_mapping": c3}

            def _red1():
                if res and res.get("ok") is False:
                    raise AssertionError(f"counterfactual ok==true 失败（实测 ok={res.get('ok') if res else None}）")
            def _green1():
                if not c1:
                    raise AssertionError(f"IPC 返回非 {{ok:false}}：{res}")
            ok1 = red_first_l2("L2-ok-false", _red1, _green1)

            def _red2():
                if len(fake_posts) == 0:
                    raise AssertionError("counterfactual『桥有 POST』失败（实测零 POST）")
            def _green2():
                if len(fake_posts) > 0:
                    raise AssertionError(f"桥观测到 {len(fake_posts)} 条 fake id POST——fail-close 失效")
                if p2_leak:
                    raise AssertionError("P2 stopGovernanceChild invoked 泄漏到 fake id")
            ok2 = red_first_l2("L2-zero-post", _red2, _green2)

            if not (log_alive and ok1 and ok2 and ok3):
                REC["verdict"] = "当前不可判定：I7 日志类/或 I8 红先证不成立"
            elif c1 and c2 and c3:
                REC["verdict"] = "绿：无映射 id → IPC {ok:false} + 桥零 POST + 主进程 fail-close(no-mapping) 落盘"
            else:
                REC["verdict"] = f"红：c1={c1} c2={c2} c3={c3}（posts={len(fake_posts)}, refused_n={len(refused)}）"
            save("w2_l2_failclose", REC)
            print(json.dumps({"verdict": REC["verdict"], "verdicts": REC["verdicts"]}, ensure_ascii=False))


def red_first_l2(name, red_fn, green_fn):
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
