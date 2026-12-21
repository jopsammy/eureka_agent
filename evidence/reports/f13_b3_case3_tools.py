"""B3 案3（D-B3-2 / CS-02 工具逐案）：单轮注入四工具指令。
机判：核 t0 后 tool part 名集合 ⊇ {read,bash,glob,grep}（集合）；bash output 含 f13-b3-tool-echo（等值指纹）；
UI 工具卡渲染（结构弱断言：本轮 assistant 含「工具调用」字样 + collapse 增量，记录）。
红侧预期：任一工具未被执行则集合差非空；bash 指纹缺失则等值红。
"""
import asyncio
import json

import f13_b3_lib as L
import websockets

PROMPT = ("依次执行：1) 用 read 工具读 d:/eureka_agent/STARTUP.md 前 20 行；"
          "2) 用 bash 运行 echo f13-b3-tool-echo；"
          "3) 用 glob 搜索 d:/eureka_agent/test_reports/bb_fire*.py；"
          "4) 用 grep 在 STARTUP.md 里搜 5173。逐项报告结果。")
ECHO = "f13-b3-tool-echo"
NEED = {"read", "bash", "glob", "grep"}

UI_PROBE = r"""(() => {
  const tc = document.body.textContent || '';
  const cnt = (k) => tc.split(k).length - 1;
  const nodes = [...document.querySelectorAll('[class*="message message-"]')];
  return JSON.stringify({
    toolCallText: cnt('个工具调用'),
    collapseCount: document.querySelectorAll('.ant-collapse').length,
    msgNodes: nodes.length,
    lastMsg: nodes.length ? (nodes[0].innerText || '').replace(/\s+/g, ' ').slice(0, 160) : null,
    echoInDom: cnt('f13-b3-tool-echo'),
  });
})()"""


async def main() -> None:
    ev = {"case": "case3_tools", "design": "D-B3-2/CS-02", "prompt": PROMPT}
    page = L.cdp_page()

    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        ui0 = json.loads(await L.call(ws, 50, UI_PROBE))
    ev["ui_before"] = ui0

    t0 = L.now_ms()
    ev["t0"] = t0
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        fill, fire = await L.inject(ws, 100, PROMPT)
        ev["inject"] = {"fill": fill, "fire": fire}
        assert fill == "FILLED" and fire == "ENTER_SENT"

    sid = L.locate_target_session(t0, timeout=90)
    ev["target_session"] = sid
    assert sid, "未定位到目标会话"
    msgs, done, _ = L.wait_done(sid, t0, timeout=300)
    ev["done"] = done

    m0 = L.new_msgs(msgs, t0)
    tps = L.tool_parts(m0)
    names = {n for n, _, _ in tps}
    missing = NEED - names
    bash_out = ""
    for n, st, _ in tps:
        if n == "bash":
            bash_out += L.tool_output_text(st) + "\n"
    k_set = not missing
    k_echo = ECHO in bash_out
    ev["kernel_asserts"] = {
        "K_toolset_superset": k_set,
        "tool_names_seen": sorted(names),
        "missing": sorted(missing),
        "K_bash_echo_eq": k_echo,
        "tool_states": [{"tool": n, "status": st.get("status"), "input_keys": sorted((st.get("input") or {}).keys())}
                        for n, st, _ in tps],
    }

    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        ui1 = json.loads(await L.call(ws, 60, UI_PROBE))
    ev["ui_after"] = ui1
    a_cards = (ui1.get("collapseCount", 0) - ui0.get("collapseCount", 0) >= 1) or (ui1.get("toolCallText", 0) > ui0.get("toolCallText", 0)) or ui1.get("echoInDom", 0) > 0
    ev["ui_asserts"] = {"A_tool_cards(weak)": a_cards,
                        "collapse_delta": ui1.get("collapseCount", 0) - ui0.get("collapseCount", 0),
                        "tool_call_text_delta": ui1.get("toolCallText", 0) - ui0.get("toolCallText", 0),
                        "echo_in_dom": ui1.get("echoInDom", 0),
                        "last_msg": ui1.get("lastMsg")}

    verdict = "已闭合" if (k_set and k_echo and done) else "未闭合"
    ev["verdict"] = verdict

    p1 = L.save("case3_tools/session_messages.json", msgs)
    p2 = L.save("case3_tools/assertions.json", ev)
    print(json.dumps({"verdict": verdict, "kernel": {k: v for k, v in ev["kernel_asserts"].items()},
                      "ui": {k: v for k, v in ev["ui_asserts"].items()},
                      "session": sid, "evidence": [p1, p2]}, ensure_ascii=False, indent=1))


asyncio.run(main())
