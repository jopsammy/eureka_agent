# -*- coding: utf-8 -*-
"""f13 B5 案28（D-B5-1d）D-3c 复核·委派场景工具输出卡：
task 委派子代理执行 bash echo → 核侧工具 part 真值（绿断言）+ UI 呈现形态
（子会话视图/委派块/主线工具输出卡三面检索）→ D-3c 三态归置。
用法：python test_reports/f13_b5_case28.py r1
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import brg_post, log_size  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    cdp_eval_sync, core_children_of, core_permission_reply, deleg_count_dom,
    deleg_zone_dom, save, wait_ask,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
MARKER = f"B5-C28-ECHO-{random.randint(10**5, 10**6 - 1)}"
rec = {"run": RUN, "marker": MARKER}

PROMPT = (f"用 task 工具委派一个 eureka 类型子代理，任务：用 bash 工具执行命令 "
          f"echo {MARKER}，拿到输出后只回复该输出原文。你拿到子代理回复后原样报告给我。")

sid = active_eureka_session()
rec["parent_sid"] = sid
rec["baseline_dom"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom()}

t0 = now_ms()
code, body = brg_post(f"/api/session/{sid}/prompt",
                      {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
rec["inject"] = {"http": code}
ask = wait_ask(log_size(), "task", timeout=240, interval=2)
rec["ask"] = bool(ask)
if ask:
    rec["reply"] = core_permission_reply(ask["rid"], "once", f"f13-B5 case28 {RUN}")[0]

msgs, done, _snaps = wait_done(sid, t0, timeout=420)
rec["parent_done"] = done

children = core_children_of(sid, t0)
rec["children_new"] = children

# 核侧真值：子会话 bash 工具 part + 输出含 MARKER（等值判据）
core_truth = []
for c in children:
    cm = messages(c["id"])
    tools = []
    texts = []
    for m in cm:
        for p in m.get("parts", []):
            if p.get("type") == "tool":
                st = p.get("state") or {}
                if isinstance(st, str):
                    try:
                        st = json.loads(st)
                    except Exception:
                        st = {}
                tools.append({"tool": p.get("tool"), "status": (st or {}).get("status"),
                              "output": str((st or {}).get("output") or "")[:200]})
            elif p.get("type") == "text" and (p.get("text") or "").strip():
                texts.append((p.get("text") or "")[:150])
    core_truth.append({"id": c["id"], "tools": tools, "texts": texts})
rec["core_child_truth"] = core_truth

# UI 三面检索：①子会话视图入口（委派区/委派块）②主线 bash 工具输出卡 ③主线回传文本含 MARKER
ui_search = cdp_eval_sync(r"""
(() => {
  const b = document.body.innerText || '';
  const toolCards = [...document.querySelectorAll('[class*="tool" i]')].filter(e => /bash|echo/i.test(e.textContent||'') && e.getBoundingClientRect().height > 8).length;
  return JSON.stringify({bodyHasMarker: b.includes('""" + MARKER + r"""'),
    bodyHasDelegZone: b.includes('Delegated'), bashToolCards: toolCards,
    subagentBlocks: [...document.querySelectorAll('[class*="subagent" i]')].filter(e=>e.getBoundingClientRect().height>5).length});
})()""")
rec["ui_search"] = ui_search
rec["after_dom"] = {"zone": deleg_zone_dom(), "count": deleg_count_dom()}

rec["verdict"] = {
    "核_子会话bash_part": any(any(t.get("tool") == "bash" for t in c["tools"]) for c in core_truth),
    "核_bash输出含MARKER": any(MARKER in str(t.get("output")) for c in core_truth for t in c["tools"]),
    "核_子回复含MARKER": any(MARKER in " ".join(c["texts"]) for c in core_truth),
    "UI_主线文本含MARKER(回传在场)": ("bodyHasMarker" in str(ui_search)) and json.loads(ui_search)["bodyHasMarker"],
    "UI_委派入口(块/区)": bool((rec["after_dom"]["zone"] or {}).get("found")) or json.loads(ui_search)["subagentBlocks"] > 0,
    "UI_bash工具输出卡数": json.loads(ui_search)["bashToolCards"] if "bashToolCards" in ui_search else -1,
    "parent_done": done,
}
save(f"case28_d3c_toolcard/{RUN}.json", rec)
print("RUN", RUN, "marker:", MARKER)
for k, v in rec["verdict"].items():
    print(" ", k, "=", v)
print("core tools:", [[(t["tool"], t["status"], t["output"][:60]) for t in c["tools"]] for c in core_truth])
print("core texts:", [c["texts"][:2] for c in core_truth])
print("ui:", ui_search)
