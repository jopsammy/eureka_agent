# -*- coding: utf-8 -*-
"""B3 案组2 案8（CS-17）：常规诊断导出。

触发：开黑盒面板（bb_open_panel 范式）→ EXPORT 链路程序化：
  selectFolder（系统对话框，CDP 不可操作）豁免 → 直调 preload 同通道
  window.api.blackbox.exportDiagnostics(targetDir)（invoke 路径与宿主 blackboxHost.ts 一致）。
机判：
  ①导出包四件生成（snapshot.json/timeline.jsonl/bringup.log/README.txt）
  ②snapshot 等值关键字段：meta.schemaVersion / capturedAtMs / processBus ≥5 段（含 asOfMs）
  ③timeline.jsonl 末行 cursor 游标
  ④脱敏（export.test T7 判据 UI 侧最小验证）：四件全文无绝对路径泄露（结构判据）
豁免登记：目录选择对话框为系统级 UI，CDP 无法操作；invoke 通道/参数与宿主点击后完全同路径。
"""
import asyncio
import json
import os
import re
import urllib.request

import websockets

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case8_export"
OUT = os.path.join(EV, "out")

OPEN_PANEL = """(() => {
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'NO_CHAIN';
  if (document.querySelector('[data-blackbox="panel"]')) return 'ALREADY_OPEN';
  chain.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED';
})()"""

PANEL_OK = """(() => JSON.stringify({panel: !!document.querySelector('[data-blackbox="panel"]'),
  exportBtn: [...document.querySelectorAll('button')].filter(b => /EXPORT/i.test(b.textContent||'')).length}))()"""

DO_EXPORT = r"""
(async () => {
  try {
    if (!window.api || !window.api.blackbox || !window.api.blackbox.exportDiagnostics) {
      return JSON.stringify({ok: false, stage: 'preload_missing'});
    }
    const r = await window.api.blackbox.exportDiagnostics(%s);
    return JSON.stringify({ok: true, exportPath: r && r.exportPath});
  } catch (e) {
    return JSON.stringify({ok: false, stage: 'invoke_error', err: String(e).slice(0, 200)});
  }
})()"""

ABS_PATH = re.compile(r"(?:[A-Za-z]:\\\\|[A-Za-z]:/|/home/|/Users/|\\\\\\\\)")


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            v = m["result"]["result"]
            if "exceptionDetails" in m["result"]:
                return json.dumps({"ok": False, "stage": "cdp_exception",
                                   "err": json.dumps(m["result"]["exceptionDetails"])[:200]})
            return v.get("value")


async def main():
    os.makedirs(OUT, exist_ok=True)
    ev = {"case": "case8_export", "design": "CS-17 常规诊断导出",
          "trigger": "开面板 → window.api.blackbox.exportDiagnostics(targetDir)（selectFolder 系统对话框豁免，invoke 同路径）",
          "red_expectation": "导出包缺失/关键字段缺/绝对路径泄露 → 红",
          "exemption": "selectFolder 为 Electron 系统目录对话框，CDP 无法程序化操作；preload invoke 通道与参数与宿主 blackboxHost.ts 点击后完全一致"}

    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        open_r = await call(ws, 1, OPEN_PANEL)
        await asyncio.sleep(2)
        panel = json.loads(await call(ws, 2, PANEL_OK))
        ev["panel"] = {"open": open_r, "state": panel}
        print("panel:", open_r, panel)

        expr = DO_EXPORT % json.dumps(OUT)
        export_r = json.loads(await call(ws, 3, expr))
        ev["invoke_result"] = export_r
        print("export:", export_r)

    export_path = export_r.get("exportPath") or ""
    files = sorted(os.listdir(export_path)) if export_path and os.path.isdir(export_path) else []
    ev["export_path"] = export_path
    ev["files"] = files

    j = {"A_files_four": set(files) >= {"snapshot.json", "timeline.jsonl", "bringup.log", "README.txt"}}
    texts = {}
    if export_r.get("ok") and os.path.isdir(export_path):
        snap = json.load(open(os.path.join(export_path, "snapshot.json"), encoding="utf-8"))
        for fn in files:
            with open(os.path.join(export_path, fn), encoding="utf-8") as f:
                texts[fn] = f.read()
        meta = snap.get("meta", {})
        bus = snap.get("processBus", [])
        j["B_snapshot_fields"] = {
            "schemaVersion": meta.get("schemaVersion"),
            "capturedAtMs_type": type(meta.get("capturedAtMs")).__name__,
            "processBus_n": len(bus),
            "processBus_members": [r.get("member") for r in bus],
            "all_bus_have_asOfMs": all(isinstance(r.get("asOfMs"), int) for r in bus),
            "chainLine_asOfMs": snap.get("chainLine", {}).get("asOfMs"),
        }
        j["B_pass"] = (meta.get("schemaVersion") is not None
                       and isinstance(meta.get("capturedAtMs"), int)
                       and len(bus) >= 5
                       and j["B_snapshot_fields"]["all_bus_have_asOfMs"])
        tl_lines = [l for l in texts.get("timeline.jsonl", "").splitlines() if l.strip()]
        last = json.loads(tl_lines[-1]) if tl_lines else {}
        j["C_timeline_cursor"] = {"lines": len(tl_lines), "last_kind": last.get("kind"),
                                  "seqCursor": last.get("seqCursor")}
        j["C_pass"] = last.get("kind") == "cursor"
        leaks = {fn: ABS_PATH.findall(txt)[:8] for fn, txt in texts.items() if ABS_PATH.search(txt)}
        j["D_redaction"] = {"abs_path_leaks": leaks, "D_pass": not leaks}
    else:
        j["B_pass"] = j["C_pass"] = j["D_pass"] = False
        j["fail_reason"] = export_r

    ev["asserts"] = j
    ev["verdict"] = "已闭合" if (j.get("A_files_four") and j.get("B_pass")
                                 and j.get("C_pass") and j.get("D_pass")) else "未闭合"
    with open(os.path.join(EV, "assertions.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)

    print(json.dumps(j, ensure_ascii=False, indent=1)[:1500])
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
