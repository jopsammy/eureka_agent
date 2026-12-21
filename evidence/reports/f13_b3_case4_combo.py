"""B3 案4（D-B3-3 / CS-02 工具组合+写盘指纹）：write 创建 sandbox/f13_b3_toolcombo.txt（内容恰一行 f13-combo-ok-7741）
→ bash type 验证。机判：文件存在且内容等值（指纹）；核 tool 集合 ⊇ {write,bash}；bash output 含该行（等值）。
sandbox/** 为 allow 区（A3 passthrough）；严禁指向 public/ 或 .anchors/。红侧预期：写盘失败/内容漂移则等值红；工具缺则集合红。
"""
import asyncio
import json
import os

import f13_b3_lib as L
import websockets

PROMPT = ("用 write 工具在 d:/eureka_agent/sandbox/ 下创建 f13_b3_toolcombo.txt，"
          "内容恰为一行 f13-combo-ok-7741，然后用 bash 运行 type 该文件验证内容。")
TARGET = r"d:\eureka_agent\sandbox\f13_b3_toolcombo.txt"
EXPECT = "f13-combo-ok-7741"
NEED = {"write", "bash"}

UI_PROBE = r"""(() => {
  const tc = document.body.textContent || '';
  return JSON.stringify({ combo_in_dom: tc.split('f13-combo-ok-7741').length - 1,
    prompt_in_dom: tc.split('f13_b3_toolcombo').length - 1 });
})()"""


async def main() -> None:
    ev = {"case": "case4_combo", "design": "D-B3-3/CS-02", "prompt": PROMPT}
    # 前置清理（sandbox allow 区）：保证指纹判定纯净
    ev["preexisting_removed"] = os.path.exists(TARGET)
    if os.path.exists(TARGET):
        os.remove(TARGET)
    ev["exists_before"] = os.path.exists(TARGET)

    t0 = L.now_ms()
    ev["t0"] = t0
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        fill, fire = await L.inject(ws, 100, PROMPT)
        ev["inject"] = {"fill": fill, "fire": fire}
        assert fill == "FILLED" and fire == "ENTER_SENT", f"注入失败: {fill}/{fire}"

    sid = L.locate_target_session(t0, timeout=90)
    ev["target_session"] = sid
    assert sid, "未定位到目标会话"
    msgs, done, _ = L.wait_done(sid, t0, timeout=300)
    ev["done"] = done

    m0 = L.new_msgs(msgs, t0)
    tps = L.tool_parts(m0)
    names = {n for n, _, _ in tps}
    missing = NEED - names
    bash_out = "".join(L.tool_output_text(st) + "\n" for n, st, _ in tps if n == "bash")

    exists = os.path.exists(TARGET)
    raw = open(TARGET, "rb").read() if exists else None
    content = raw.decode("utf-8", "replace") if raw is not None else None
    ev["asserts"] = {
        "K_toolset_superset": not missing,
        "tool_names_seen": sorted(names),
        "missing": sorted(missing),
        "K_file_exists": exists,
        "K_content_eq": content is not None and content.strip() == EXPECT,
        "content_raw_repr": repr(content),
        "K_bash_contains_line": EXPECT in bash_out,
        "bash_output_excerpt": bash_out[:400],
    }

    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        ui = json.loads(await L.call(ws, 60, UI_PROBE))
    ev["ui_record"] = ui  # 记录项（弱）：UI 侧已知存在渲染缺口（案3），指纹主判据不依赖 UI

    a = ev["asserts"]
    verdict = "已闭合" if (a["K_toolset_superset"] and a["K_file_exists"] and a["K_content_eq"] and a["K_bash_contains_line"]) else "未闭合"
    ev["verdict"] = verdict

    p1 = L.save("case4_combo/session_messages.json", msgs)
    p2 = L.save("case4_combo/assertions.json", ev)
    print(json.dumps({"verdict": verdict, "asserts": {k: v for k, v in a.items()},
                      "ui_record": ui, "session": sid, "evidence": [p1, p2]}, ensure_ascii=False, indent=1))


asyncio.run(main())
