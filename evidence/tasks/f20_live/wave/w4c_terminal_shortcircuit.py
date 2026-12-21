# -*- coding: utf-8 -*-
"""F20 波次 — w4c L-3b 补充：已终态子会话的 stop 查询（终态短路 + 零 POST + ok:true）。

背景：succeeded 自然完成形态被 GN-004 模型（kimi-k3）周配额耗尽阻断（核日志
AI_APICallError weekly usage limit）——L-3b 的 succeeded 变体活测构造不可达（环境
资源条件，非产品缺陷；code 相两跑已证谓词）。本补充证竞态族的「已终态」形态：
对 w4 已终态（failed/human_aborted）的 child1 重发 stop ⇒ 终态短路零桥 POST + ok:true。
用法：python -X utf8 w4c_terminal_shortcircuit.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from wlib import (i7_process_check, log_window, read_delta, save, prepare, ev,  # noqa: E402
                  pw_connect, cdp_lock, log, BRIDGE_LOG)

CHILD = "ses_eefd07ea8ffezPKybwZ1RboWyd"   # w4 L-3 child1（已 failed/human_aborted 终态）
ACTOR_CHERRY = "session_1791273102082_xxxxx"  # 由运行时读回（w4 会话）
REC = {"entry": "F20-wave L-3b 补充：已终态 stop 查询终态短路",
       "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "i7": {}, "i8": [], "steps": [],
       "verdict": None, "notes": [], "child": CHILD}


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
    async with cdp_lock("f20_wave_w4c", expected_seconds=420, note="L-3b 终态短路补充"):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
                save("w4c_terminal_shortcircuit", REC)
                return
            if not await i7_process_check(REC):
                REC["verdict"] = "当前不可判定：I7 进程类自检不成立"
                save("w4c_terminal_shortcircuit", REC)
                return
            # actor = w4 会话（child1 的严格祖先）。从会话列表按更新时间找 w4 会话：
            # w4 cherry id 在其证据档中
            w4 = json.load(open("w4_l3_govstop.json", encoding="utf-8"))
            actor = w4["session"]["cherry_id"]
            REC["actor"] = actor
            lc_before = await ev(page,
                                 f"window.api.agentSessionStream.getGovernanceChildLifecycle({json.dumps(CHILD)}, {json.dumps(actor)})",
                                 timeout_ms=30000)
            REC["lifecycle_before"] = lc_before
            if (lc_before or {}).get("state") not in ("failed", "succeeded", "unknown"):
                REC["verdict"] = f"当前不可判定：child1 非终态（{lc_before}）——短路形态未构成"
                save("w4c_terminal_shortcircuit", REC)
                return
            w0 = log_window(REC)
            res = await ev(page,
                           f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(CHILD)}, {json.dumps(actor)})",
                           timeout_ms=90000)
            lc_after = await ev(page,
                                f"window.api.agentSessionStream.getGovernanceChildLifecycle({json.dumps(CHILD)}, {json.dumps(actor)})",
                                timeout_ms=30000)
            bd = read_delta(BRIDGE_LOG, w0["bridge_size"])
            posts = [l for l in bd if CHILD in l and "POST" in l]
            REC.update({"ipc": res, "lifecycle_after": lc_after, "bridge_posts": len(posts)})
            b1 = bool(res) and res.get("ok") is True
            b2 = (lc_after or {}).get("state") == (lc_before or {}).get("state")
            b3 = len(posts) == 0

            def _r():
                if res and res.get("ok") is True:
                    raise AssertionError("counterfactual『ok==False』失败（实测 true）")
            def _g():
                if not b1:
                    raise AssertionError(f"已终态 stop 查询误报停止失败：{res}")
                if not b3:
                    raise AssertionError(f"终态短路失效——仍有 {len(posts)} 条桥 POST")
            ok1 = red_first_r("L3b-terminal-shortcircuit", _r, _g)
            if not ok1:
                REC["verdict"] = "当前不可判定：I8 红先证不成立"
            elif b1 and b2 and b3:
                REC["verdict"] = (f"绿：已终态（{lc_before.get('state')}）stop 查询 → ok:true 不误报 + "
                                  f"状态不变（{lc_before.get('state')}→{lc_after.get('state')}）+ 终态短路零桥 POST")
            else:
                REC["verdict"] = f"红：b1={b1} b2={b2} b3={b3}（{lc_before}→{lc_after}, posts={len(posts)}）"
            save("w4c_terminal_shortcircuit", REC)
            print(json.dumps({"verdict": REC["verdict"]}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
