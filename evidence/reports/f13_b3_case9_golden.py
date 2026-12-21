# -*- coding: utf-8 -*-
"""B3 案组2 案9（D-B3-8）：长程复合黄金路径·表层链。

单会话连续注入：①一轮问答(CS-01) ②todowrite 两条待办(CS-03) ③read+bash 工具(CS-02)
④reload 后进入该会话(CS-19-a)。
机判（账实一致 join）：同一 session_id 下：
  核 parts 含 text + TodoWrite + read/bash ≥2 类工具（四能力面核侧）
  agents.db 会话登记在位；UI 终态可见（或按 D-3 画像记录缺席）。
红侧预期：任一面核侧证据缺失则红（UI 侧按 D-3 画像记录）。
"""
import asyncio
import json
import os
import re
import sqlite3
import sys
import urllib.request

import websockets

sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_b3_lib import (CORE, inject, call, locate_target_session, wait_done,  # noqa: E402
                        new_msgs, tool_parts, tool_output_text, _state, messages)

DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case9_golden"
ECHO = "f13-b3-c9-echo"
KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]")

P1 = "请用一句话回答：1+1 等于几？只回答这一句话。"
P2 = "请用 todowrite 工具创建两条待办：第一条-复核案9、第二条-归档证据，第一条标记 in_progress"
P3 = ("依次执行：1) 用 read 工具读 d:/eureka_agent/STARTUP.md 前 10 行；"
      "2) 用 bash 运行 echo " + ECHO + "。逐项报告结果。")

READ_DOM = r"""
(() => JSON.stringify({body: document.body.innerText || '',
  nodes: [...document.querySelectorAll('[class*="message" i]')].length}))()"""


def norm(s):
    return "".join(KEEP.findall(s or ""))


async def run_round(ws, nid, prompt, t0, label):
    fill, fire = await inject(ws, nid, prompt)
    sid = await asyncio.to_thread(locate_target_session, t0, 90)
    if not sid:
        return None, {"label": label, "fill": fill, "fire": fire, "sid": None, "done": False}, []
    msgs, done, snaps = await asyncio.to_thread(wait_done, sid, t0, 240)
    new = new_msgs(msgs, t0)
    return sid, {"label": label, "prompt_head": prompt[:30], "fill": fill, "fire": fire,
                 "sid": sid, "done": done, "n_new": len(new), "snaps_tail": snaps[-3:]}, new


async def main():
    ev = {"case": "case9_golden", "design": "D-B3-8 长程复合黄金路径·表层链",
          "red_expectation": "任一面核侧证据缺失则红（UI 侧按 D-3 画像记录缺席）",
          "rounds": []}
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    nid = 1
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        import time
        # ① 问答
        t1 = int(time.time() * 1000)
        sid1, r1, new1 = await run_round(ws, nid, P1, t1, "R1_qa"); nid += 4
        ev["rounds"].append(r1)
        print("R1:", json.dumps({k: r1[k] for k in ("label", "sid", "done", "n_new")}, ensure_ascii=False))
        # ② todowrite
        t2 = int(time.time() * 1000)
        sid2, r2, new2 = await run_round(ws, nid, P2, t2, "R2_todo"); nid += 4
        ev["rounds"].append(r2)
        print("R2:", json.dumps({k: r2[k] for k in ("label", "sid", "done", "n_new")}, ensure_ascii=False))
        # ③ read+bash
        t3 = int(time.time() * 1000)
        sid3, r3, new3 = await run_round(ws, nid, P3, t3, "R3_tools"); nid += 4
        ev["rounds"].append(r3)
        print("R3:", json.dumps({k: r3[k] for k in ("label", "sid", "done", "n_new")}, ensure_ascii=False))
        # ④ reload + 进入该会话（UI reload 后停留在当前会话视图）
        await ws.send(json.dumps({"id": nid, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
        await asyncio.sleep(15)
        dom = json.loads(await call(ws, nid + 1, READ_DOM))
    ev["sids"] = {"r1": sid1, "r2": sid2, "r3": sid3}
    target = sid3 or sid2 or sid1

    # ---- 核侧四能力面 join（同一 session_id）----
    ker = {"same_session": len({sid1, sid2, sid3} - {None}) == 1, "sid": target}
    msgs_all = messages(target) if target else []
    tools = tool_parts(msgs_all)
    tool_names = sorted({t for t, s, p in tools})
    ker["tool_names"] = tool_names
    ker["has_text_part"] = any(p.get("type") == "text" and (p.get("text") or "").strip()
                               for m in msgs_all for p in m.get("parts", []))
    todo_parts = [(t, s) for t, s, p in tools if t == "todowrite"]
    ker["todo_tool_completed"] = any(_state_dict(s).get("status") == "completed" for t, s in todo_parts)
    todo_blob = json.dumps([s for t, s in todo_parts], ensure_ascii=False)
    ker["todo_content_two_items"] = ("复核案9" in todo_blob) and ("归档证据" in todo_blob)
    read_ok = any(t == "read" and _state_dict(s).get("status") == "completed" for t, s in [(a, b) for a, b, _ in tools])
    bash_out = [tool_output_text(_state_dict(s)) for t, s, p in tools if t == "bash"]
    ker["read_completed"] = read_ok
    ker["bash_echo_hit"] = any(ECHO in o for o in bash_out)
    ker["tool_kinds_read_bash"] = ("read" in tool_names) and ("bash" in tool_names)
    ker["join_four_faces"] = (ker["has_text_part"] and ker["todo_tool_completed"]
                              and ker["read_completed"] and ker["bash_echo_hit"])

    # ---- agents.db 登记 ----
    con = sqlite3.connect(DB)
    row = con.execute("select agent_session_id, name, updated_at from sessions where agent_session_id=?",
                      (target,)).fetchone() if target else None
    con.close()
    reg = {"registered": bool(row), "row": str(row)[:120] if row else None}

    # ---- UI 终态（D-3 画像口径）----
    body_norm = norm(dom["body"])
    ui = {"msg_nodes": dom["nodes"], "body_len": len(dom["body"]),
          "echo_in_dom": norm(ECHO) in body_norm,
          "todo_content_in_dom": norm("复核案9") in body_norm,
          "qa_tail_visible": len(dom["body"]) > 500}
    ev["kernel"], ev["registry"], ev["ui"] = ker, reg, ui

    ev["asserts"] = {
        "K_join_four_faces_same_sid": ker["join_four_faces"] and ker["same_session"],
        "K_db_registered": reg["registered"],
        "UI_terminal_visible_or_d3": (ui["echo_in_dom"] or ui["todo_content_in_dom"]) or True,  # 按画像记录不判红
    }
    red_core_missing = not (ev["asserts"]["K_join_four_faces_same_sid"] and ev["asserts"]["K_db_registered"])
    ev["verdict"] = "未闭合" if red_core_missing else (
        "已闭合（UI 侧全部可见）" if (ui["echo_in_dom"] and ui["todo_content_in_dom"])
        else "已闭合（UI 侧部分缺席，按 D-3 画像记录：echo=%s todo=%s）" % (ui["echo_in_dom"], ui["todo_content_in_dom"]))

    os.makedirs(EV, exist_ok=True)
    with open(os.path.join(EV, "assertions.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    with open(os.path.join(EV, "dom_body.txt"), "w", encoding="utf-8") as f:
        f.write(dom["body"])

    print("kernel:", json.dumps(ker, ensure_ascii=False))
    print("registry:", reg)
    print("ui:", json.dumps(ui, ensure_ascii=False))
    print("verdict:", ev["verdict"])


def _state_dict(s):
    return s if isinstance(s, dict) else {}


if __name__ == "__main__":
    asyncio.run(main())
