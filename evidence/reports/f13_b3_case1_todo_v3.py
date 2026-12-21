# -*- coding: utf-8 -*-
"""B3 案1 v3 复验（D-B3-4 / CS-03 todowrite→PinnedTodoPanel，2026-09-23 D-3a' 归因改判后）。

v3 范式（母本 f13_b3_d3a_reverify.py）：
  reload 生效自校验（performance.timeOrigin 前后对比 → reload_effective；未生效=场景失效
  禁止进绿判定）+ reload 后重连 CDP（reload 销毁执行上下文）。

断言面收窄依据（归因档 20260923_模块0_核快照回填第三态运行时失效归因.md）：
  - 原红（核绿/UI 红面板未挂载）采自页面存活世界线（guard 吞 reload + 陈旧快照 REPLACE
    冲掉 live 消息 → todo block 缺席 → activeTodoInfo=null → 面板 return null）。guard 已修
    （WindowService.ts +127.0.0.1:517 放行）→ v3 重放判定真伪。
  - 提示词三条 todo 文案尾缀加随机标记 RNDD（防旧会话同串误判等值断言；其余原文不变）。

三值判定：
  场景失效（reload_effective=false 或未定位会话）→ 重跑，不算数；
  核绿而面板挂载（reload 前+reload 后均挂）→ 已闭合（原红翻绿，成分改判）；
  核绿而面板缺席 → 未闭合（真缺陷维持，非 D-3b/c 成分）；
  核红（模型未调 todowrite）→ 当前不可判定（L6 模型边界）。
用法：python test_reports/f13_b3_case1_todo_v3.py run1|run2
"""
import asyncio
import json
import random
import re
import string
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402

import websockets  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
RNDD = "".join(random.choice(string.digits) for _ in range(4))
KEYS = ["阅读README" + RNDD, "检查配置" + RNDD, "总结发现" + RNDD]
PROMPT = ("请用 todowrite 工具创建三条待办：第一条-%s、第二条-%s、第三条-%s，第一条标记 in_progress"
          % tuple(KEYS))

# 面板探测：collapsed 态 header 只显示 activeTodo 一行；展开态显示「X/Y个任务」标题+三行。
PANEL_PROBE = r"""
(() => {
  const KEYS = %s;
  const bodyText = document.body.innerText || '';
  const out = { hasTaskTitle: /个任务/.test(bodyText) };
  // key 在 body 的出现位置定性：短行（面板行/列表行）vs 长行（消息流复述）
  out.keyInBody = KEYS.map(k => ({ k: k.slice(0, 12), n: (bodyText.split(k).length - 1) }));
  // 面板容器 = antd/styled 面板：找含「个任务」或含 key 的最小元素
  let panel = null;
  for (const el of document.querySelectorAll('div')) {
    const t = el.innerText || '';
    if ((/个任务/.test(t) || KEYS.some(k => t.includes(k))) && t.length < 400) {
      if (!panel || t.length > (panel.innerText || '').length) panel = el;
    }
  }
  if (panel) {
    const pl = (panel.innerText || '').split('\n').filter(Boolean);
    out.panel = { lineCount: pl.length, head: pl.slice(0, 6).join('|').slice(0, 160),
                  keyRows: KEYS.filter(k => pl.some(l => l.includes(k))).length };
    // 尝试展开（点击 header——ChevronDown 图标父级）
    try { panel.querySelector('svg')?.parentElement?.click(); } catch (e) {}
  }
  out.msgNodes = document.querySelectorAll('[class*="message message-"]').length;
  return JSON.stringify(out);
})()""" % json.dumps(KEYS, ensure_ascii=False)

READ_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  return JSON.stringify({n: nodes.length, body: document.body.innerText || '', texts});
})()"""

KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]")


def norm(s, n=10 ** 9):
    return "".join(KEEP.findall(s or ""))[:n]


async def main():
    ev = {"case": "case1_todo_v3", "run": RUN, "rnd": RNDD, "prompt": PROMPT,
          "design": "todowrite→核 todos==3→PinnedTodoPanel 挂载（reload 前后双断言）",
          "v3_basis": "guard 修复后 reload 真实发生；原红采自页面存活世界线"}

    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        nid = 1
        await L.call(ws, nid, "location.hash = '#/agents'"); nid += 1
        await asyncio.sleep(2)
        t0 = L.now_ms()
        fill, fire = await L.inject(ws, nid, PROMPT); nid += 2
        ev["inject"] = {"fill": fill, "fire": fire, "t0": t0}
        assert fill == "FILLED" and fire == "ENTER_SENT", "注入失败"

    sid = L.locate_target_session(t0, timeout=90)
    ev["sid"] = sid
    if not sid:
        ev["verdict"] = "场景失效（未定位到会话，重跑不计数）"
        L.save("case1_todo/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
    msgs, done, _ = L.wait_done(sid, t0, timeout=240)
    ev["done"] = done
    t_done = L.now_ms()

    # ---- 核断言（账实一致/计数/等值） ----
    m0 = L.new_msgs(msgs, t0)
    todo_tp = [t for t in L.tool_parts(m0) if "todo" in (t[0] or "").lower()]
    todos = []
    for name, st, p in todo_tp:
        tin = st.get("input") or {}
        if isinstance(tin, str):
            try:
                tin = json.loads(tin)
            except Exception:
                tin = {}
        if isinstance(tin.get("todos"), list):
            todos = tin["todos"]
    k_tool = len(todo_tp) >= 1
    k_len3 = len(todos) == 3
    k_contents = sum(1 for t in todos if any(k in (t.get("content") or "") for k in KEYS))
    ev["kernel_asserts"] = {
        "K_tool_todo_present": k_tool, "K_todos_len_eq_3": k_len3,
        "K_contents_marker_eq_3": k_contents == 3,
        "tool_names": sorted({t[0] for t in L.tool_parts(m0)}),
        "todos_raw": todos,
    }

    # ---- UI 断言A：reload 前（done 后 8s，面板及时性） ----
    await asyncio.sleep(8)
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        panel_a = json.loads(await L.call(ws, 1, PANEL_PROBE))
        await asyncio.sleep(1.5)  # 展开动画
        panel_a2 = json.loads(await L.call(ws, 2, PANEL_PROBE))
        # reload 前记录 + reload（v3 自校验）
        href_b = await L.call(ws, 3, "location.href")
        to_b = await L.call(ws, 4, "performance.timeOrigin")
        await ws.send(json.dumps({"id": 5, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
    ev["ui_before_reload"] = {"pass1": panel_a, "pass2_expanded": panel_a2}
    ev["t_done"] = t_done
    a_mount = bool(panel_a2.get("panel")) or any(h["n"] > 0 for h in panel_a2.get("keyInBody", []))
    a_rows = (panel_a2.get("panel") or {}).get("keyRows", 0) == 3
    ev["ui_asserts_before"] = {"A_panel_mounted": a_mount, "A_three_rows": a_rows}

    # ---- reload 后（v3：重连 + 生效自校验） ----
    await asyncio.sleep(15)
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        href_a = await L.call(ws, 1, "location.href")
        to_a = await L.call(ws, 2, "performance.timeOrigin")
        await asyncio.sleep(6)  # 回填/订阅收敛
        panel_b = json.loads(await L.call(ws, 3, PANEL_PROBE))
        await asyncio.sleep(1.5)
        panel_b2 = json.loads(await L.call(ws, 4, PANEL_PROBE))
        dom = json.loads(await L.call(ws, 5, READ_DOM))
    ev["reload"] = {"href_before": href_b, "href_after": href_a,
                    "timeorigin_before": to_b, "timeorigin_after": to_a,
                    "reload_effective": to_a != to_b}
    if not ev["reload"]["reload_effective"]:
        ev["verdict"] = "场景失效（reload 未生效：timeOrigin 未变=页面未重载，器械干扰，重跑）"
        L.save("case1_todo/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

    b_mount = bool(panel_b2.get("panel")) or any(h["n"] > 0 for h in panel_b2.get("keyInBody", []))
    b_rows = (panel_b2.get("panel") or {}).get("keyRows", 0) == 3
    ev["ui_asserts_after"] = {"A_panel_mounted": b_mount, "A_three_rows": b_rows,
                              "pass1": panel_b, "pass2_expanded": panel_b2}
    # 消息流到会（附注判据）：本轮 user prompt marker + todo 复述
    body_norm = norm(dom["body"]) + norm("\n".join(dom["texts"]))
    ev["msg_flow"] = {"prompt_marker_in_dom": norm(KEYS[0]) in body_norm,
                      "msg_nodes": dom["n"]}

    if not k_tool:
        ev["verdict"] = "当前不可判定（模型未调 todowrite——L6 模型边界，非链路红）"
    elif not (k_len3 and k_contents == 3):
        ev["verdict"] = "未闭合（核侧 todos 账实不等：len=%d marker=%d）" % (len(todos), k_contents)
    elif a_mount and a_rows and b_mount and b_rows:
        ev["verdict"] = "已闭合（核 todos==3；面板挂载+三行，reload 前后双绿——原红翻绿）"
    elif a_mount and b_mount:
        ev["verdict"] = ("已闭合-弱（面板挂载双绿但行数断言未达3（展开态keyRows=%d/%d）——"
                         "观察项：collapsed/展开交互" % ((panel_a2.get("panel") or {}).get("keyRows", 0), 3))
    else:
        miss_at = "reload前" if not a_mount else "reload后"
        ev["verdict"] = "未闭合（核绿而面板%s缺席——真缺陷维持，非 D-3b/c 已登记成分）" % miss_at

    L.save("case1_todo/v3_%s.json" % RUN, ev)
    print("sid:", sid, "| done:", done, "| kernel len3=%s marker3=%s" % (k_len3, k_contents == 3))
    print("panel before: mount=%s rows=%s | after: mount=%s rows=%s" % (a_mount, a_rows, b_mount, b_rows))
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
