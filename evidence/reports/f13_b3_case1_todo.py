"""B3 案1（D-B3-4 / CS-03 待办清单，全缺面最优先）：
注入 todowrite 指令 → 核真值（tool part + state.input.todos 长度==3）→ UI PinnedTodoPanel 挂载与行数==3。
红侧预期：若 todowrite→面板链路断裂（面板不渲染/不挂载），UI 断言 A_panel/A_rows 红；
若模型未调 todowrite，核断言 K_tool 红（记模型边界，非链路红）。
"""
import asyncio
import json

import f13_b3_lib as L
import websockets

PROMPT = ("请用 todowrite 工具创建三条待办：第一条-阅读README、第二条-检查配置、第三条-总结发现，"
          "第一条标记 in_progress")

UI_PROBE = r"""(() => {
  const bodyText = document.body.innerText || '';
  const lines = bodyText.split('\n');
  const idx = lines.findIndex((l) => /个任务/.test(l));
  const out = { hasTitleLine: idx >= 0, titleLine: idx >= 0 ? lines[idx].trim().slice(0, 60) : null };
  if (idx < 0) { out.matchingLineCount = 0; return JSON.stringify(out); }
  // 面板容器 = 含「个任务」且 innerText 最长的元素
  let container = null;
  for (const el of document.querySelectorAll('div')) {
    const t = el.innerText || '';
    if (/个任务/.test(t) && t.length < 4000) {
      if (!container || (el.innerText || '').length > (container.innerText || '').length) container = el;
    }
  }
  if (!container) { out.matchingLineCount = 0; return JSON.stringify(out); }
  const cLines = (container.innerText || '').split('\n').filter(Boolean);
  const KEYS = ['阅读README', '检查配置', '总结发现'];
  out.panelLineCount = cLines.length;
  out.keyHits = KEYS.map((k) => {
    const hitLines = cLines.filter((l) => l.includes(k));
    return { key: k, lineHits: hitLines.length, sample: hitLines[0] ? hitLines[0].slice(0, 80) : null };
  });
  out.matchingLineCount = out.keyHits.filter((h) => h.lineHits >= 1).length;
  // 状态图标结构（弱断言记录）：面板行内 svg / 圆点类元素
  out.iconNodes = container.querySelectorAll('svg, [class*="icon"], [class*="check"], [class*="todo"], [role="checkbox"]').length;
  out.panelText = (container.innerText || '').slice(0, 600);
  return JSON.stringify(out);
})()"""


async def main() -> None:
    ev = {"case": "case1_todo", "design": "D-B3-4/CS-03", "prompt": PROMPT}
    t0 = L.now_ms()
    ev["t0"] = t0
    ev["sessions_before"] = [s["id"] for s in L.sessions()]

    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        fill, fire = await L.inject(ws, 100, PROMPT)
        ev["inject"] = {"fill": fill, "fire": fire}
        assert fill == "FILLED" and fire == "ENTER_SENT", f"注入失败: {fill}/{fire}"

    sid = L.locate_target_session(t0, timeout=90)
    ev["target_session"] = sid
    assert sid, "未定位到目标会话（90s 内无 t0 后 user 消息）"

    msgs, done, snaps = L.wait_done(sid, t0, timeout=240)
    ev["done"] = done
    ev["poll_snaps_tail"] = snaps[-6:]

    # ---- 核真值断言（账实一致/计数） ----
    m0 = L.new_msgs(msgs, t0)
    tps = L.tool_parts(m0)
    todo_tp = [t for t in tps if "todo" in (t[0] or "").lower()]
    k_tool = len(todo_tp) >= 1
    todos = []
    for name, st, p in todo_tp:
        tin = st.get("input") or {}
        if isinstance(tin, str):
            try:
                tin = json.loads(tin)
            except Exception:
                tin = {}
        cand = tin.get("todos")
        if isinstance(cand, list):
            todos = cand
    k_len3 = len(todos) == 3
    k_first_inprog = bool(todos) and todos[0].get("status") == "in_progress"
    ev["kernel_asserts"] = {
        "K_tool_todo_present": k_tool,
        "K_todos_len_eq_3": k_len3,
        "K_first_in_progress(weak)": k_first_inprog,
        "tool_names_seen": sorted({t[0] for t in tps}),
        "todos_raw": todos,
    }

    # ---- UI DOM 断言（计数/结构） ----
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        ui_raw = await L.call(ws, 200, UI_PROBE)
    ui = json.loads(ui_raw)
    a_panel = ui.get("hasTitleLine", False)
    a_rows3 = ui.get("matchingLineCount", 0) == 3 and all(h["lineHits"] == 1 for h in ui.get("keyHits", []))
    ev["ui_asserts"] = {
        "A_panel_mounted": a_panel,
        "A_three_todo_rows": a_rows3,
        "A_icon_structure(weak)": ui.get("iconNodes", 0),
        "titleLine": ui.get("titleLine"),
        "ui_raw": ui,
    }

    verdict = "已闭合" if (k_tool and k_len3 and a_panel and a_rows3 and done) else (
        "未闭合" if not done or (k_tool and (not a_panel or not a_rows3)) else "当前不可判定")
    if not k_tool:
        verdict = "当前不可判定（模型未调 todowrite——L6 模型边界，非链路红）"
    ev["verdict"] = verdict

    p1 = L.save("case1_todo/session_messages.json", msgs)
    p2 = L.save("case1_todo/ui_dom.json", ui)
    p3 = L.save("case1_todo/assertions.json", ev)
    print(json.dumps({"verdict": verdict,
                      "kernel": {k: v for k, v in ev["kernel_asserts"].items() if k != "todos_raw"},
                      "ui": {k: v for k, v in ev["ui_asserts"].items() if k != "ui_raw"},
                      "session": sid, "evidence": [p1, p2, p3]}, ensure_ascii=False, indent=1))


asyncio.run(main())
