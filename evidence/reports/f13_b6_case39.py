# -*- coding: utf-8 -*-
"""f13 B6 案39 · ④-2 行选中拉入（D-B6-2，CS-18/E4）。
链路：编辑器 Monaco 真实选区（CDP 原生 click + shift+click）→「引用选中行」
→ chip 含行范围（结构）→ UI 发送 → 消息含 [ref:lines] @path#Lx-y (snippet_hash=)
+ snippet 块 → fnv1a32 与磁盘行集合等值复算（等值）。
用法：python f13_b6_case39.py r1|r2
证据 → evidence/B6/case39_line_ref/run{N}.json
"""
import asyncio
import json
import re
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
import websockets  # noqa: E402

from test_reports.f13_b3_lib import locate_target_session, messages, new_msgs, now_ms, wait_done  # noqa: E402
from test_reports.f13_b6_lib import fnv1a32, panel_snap, save, tree_open_file, ui_send, uri_path  # noqa: E402

TARGET = r"d:\eureka_agent\STARTUP.md"
L1, L2 = 1, 2
PROMPT = "上述引用的选中内容里，第 1 行是什么？只原样回复那一行内容，不要加解释"


def disk_lines(path, a, b):
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    logical = lines[:-1] if lines and lines[-1] == "" else lines
    sel = logical[a - 1:b]
    ends_nl = b < len(logical) or (b == len(logical) and lines and lines[-1] == "")
    text = "\n".join(sel) + ("\n" if ends_nl else "")
    return text, sel


def snap_editor():
    from test_reports.f13_b5_lib import cdp_eval_sync
    try:
        return json.loads(cdp_eval_sync(r"""
(() => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  if (!body) return JSON.stringify({err: 'no_body'});
  const lines = [...body.querySelectorAll('.view-lines .view-line')];
  return JSON.stringify({
    monaco: !!body.querySelector('.monaco-editor'),
    viewLines: lines.length,
    lineRects: lines.slice(0, 4).map(e => { const r = e.getBoundingClientRect();
      return {x: Math.round(r.left + Math.min(24, r.width / 3)), y: Math.round(r.top + r.height / 2), h: Math.round(r.height)}; }),
    toolbarPath: (document.querySelector('[data-testid="ide-panel-editor-toolbar"]') || {}).getAttribute
      ? document.querySelector('[data-testid="ide-panel-editor-toolbar"]').getAttribute('data-path') : null
  });
})()"""))
    except Exception as e:
        return {"err": str(e)[:150]}


async def raw_click(x, y, shift=False, dbl=False):
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=1 << 25) as ws:
        async def call(id_, method, params):
            await ws.send(json.dumps({"id": id_, "method": method, "params": params}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == id_:
                    return msg
        mod = 8 if shift else 0
        cnt = 2 if dbl else 1
        await call(1, "Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
        await call(2, "Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y,
                                                   "button": "left", "clickCount": cnt, "modifiers": mod})
        await call(3, "Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y,
                                                   "button": "left", "clickCount": cnt, "modifiers": mod})


def sel_state():
    from test_reports.f13_b5_lib import cdp_eval_sync
    try:
        return json.loads(cdp_eval_sync(r"""
(() => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  const sel = body ? body.querySelectorAll('.selected-text, .cslr.selected-text').length : 0;
  const btn = document.querySelector('[data-testid="ide-panel-quote-selection"]');
  return JSON.stringify({selectedTextEls: sel, quoteBtn: !!btn});
})()"""))
    except Exception as e:
        return {"err": str(e)[:120]}


def main(run):
    rec = {"run": run, "ts": time.strftime("%H:%M:%S"), "target": uri_path(TARGET), "lines": [L1, L2]}
    snippet, sel_lines = disk_lines(TARGET, L1, L2)
    rec["disk_snippet"] = snippet
    rec["fnv1a32_expected"] = fnv1a32(snippet)

    # ① 打开文件 → Monaco 渲染
    rec["open_file"] = tree_open_file(uri_path(TARGET))
    for _ in range(10):
        time.sleep(1.5)
        st = snap_editor()
        if st.get("monaco") and st.get("viewLines", 0) >= L2 and len(st.get("lineRects") or []) >= L2:
            break
    rec["editor_state"] = st
    j1 = {"c1_monaco_ready": bool(st.get("monaco")) and st.get("viewLines", 0) >= L2,
          "c1_toolbar_path_eq": (st.get("toolbarPath") or "").replace("\\", "/") == uri_path(TARGET)}

    # ② 真实选区：click L1 行首 + shift+click L2 行中（CDP 原生输入）
    r1p, r2p = st["lineRects"][L1 - 1], st["lineRects"][L2 - 1]
    asyncio.run(raw_click(r1p["x"], r1p["y"]))
    time.sleep(0.6)
    asyncio.run(raw_click(r2p["x"], r2p["y"], shift=True))
    time.sleep(0.8)
    sst = sel_state()
    rec["selection_state"] = sst
    # ③ 引用选中行按钮
    from test_reports.f13_b6_lib import quote_click
    rec["quote_click"] = quote_click()
    time.sleep(2)
    snap1 = panel_snap()
    rec["snap_after_quote"] = {k: snap1.get(k) for k in ("chipsBar", "chipCount", "chipLabels")}
    label_ok = any(re.search(r"STARTUP\.md#L1-2", l or "") for l in snap1.get("chipLabels") or [])
    j2 = {"c2_line_chip_present": bool(snap1.get("chipsBar")) and label_ok,
          "c2_chip_labels": snap1.get("chipLabels")}

    # ④ UI 发送 → 消息 ref:lines 块
    t0 = now_ms()
    rec["ui_send"] = ui_send(PROMPT)
    time.sleep(4)
    sid = locate_target_session(t0, timeout=60)
    rec["session_id"] = sid
    j3 = {}
    if sid:
        _msgs, done, _ = wait_done(sid, t0, timeout=300)
        rec["done"] = done
        m0 = new_msgs(messages(sid), t0)
        user_blob = "\n".join(p.get("text") or "" for m in m0 if m["info"].get("role") == "user"
                              for p in m.get("parts", []) if p.get("type") == "text")
        asst_blob = "\n".join(p.get("text") or "" for m in m0 if m["info"].get("role") == "assistant"
                              for p in m.get("parts", []) if p.get("type") == "text")
        m = re.search(r"\[ref:lines\]\s+@(\S+?)#L(\d+)-(\d+)\s+\(snippet_hash=(fnv1a32:[0-9a-f]+)\)", user_blob)
        rec["ref_lines_block"] = m.group(0) if m else None
        j3["c3_reflines_block_in_message"] = bool(m)
        if m:
            j3["c3_line_range_eq"] = (int(m.group(2)), int(m.group(3))) == (L1, L2)
            j3["c3_snippet_hash_eq_disk"] = m.group(4) == rec["fnv1a32_expected"]
            # snippet 块（``` 包裹）与磁盘行集合等值
            sm = re.search(r"```(?:\w*)\n(.*?)\n```", user_blob, re.S)
            snippet_in_msg = sm.group(1) if sm else ""
            j3["c3_snippet_text_eq_disk"] = snippet_in_msg == "\n".join(sel_lines)
            rec["snippet_in_message"] = snippet_in_msg
        disk_l1 = sel_lines[0].strip()
        j3["c3_reply_has_l1"] = bool(disk_l1) and disk_l1 in asst_blob
        rec["assistant_excerpt"] = asst_blob[:200]

    rec["judgement"] = {
        "c1_editor_open": all(j1.values()), "c1_detail": j1,
        "c2_line_range_chip": j2.get("c2_line_chip_present"), "c2_detail": j2,
        "c3_content_equal": all(j3.values()) if j3 else False, "c3_detail": j3,
    }
    passed = all([rec["judgement"]["c1_editor_open"], rec["judgement"]["c2_line_range_chip"],
                  rec["judgement"]["c3_content_equal"]])
    rec["verdict"] = "通过" if passed else "失败"
    path = save(f"case39_line_ref/{run}.json", rec)
    print(json.dumps({"run": run, "verdict": rec["verdict"], "j": rec["judgement"],
                      "fnv_expected": rec["fnv1a32_expected"],
                      "sel_state": sst, "sid": sid}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "r1")
