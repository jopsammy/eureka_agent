# -*- coding: utf-8 -*-
"""E29-α 通道 B：CDP 注入真实导出（f13-infra-sweep T9-N4 批 E29-α）。

前置：dev 5173 已重启（主进程新代码：blackbox:renderReport handler + 三面组装），
渲染层可交互（module-top 已出现——rendererReporter 已随挂载启动并至少上报过 1 帧）。

动作（全只读观测 + 一次显式导出 invoke）：
  1. CDP Runtime.evaluate 探渲染层在位性（navbar/blackbox 节点/renderReport API 面）；
  2. invoke window.api.blackbox.exportDiagnostics(targetDir) → 返回 exportPath；
  3. 读包验三面 + 字节数 + 脱敏正则（禁全路径盘符残留）。

输出：evidence/T9N/e29/alpha/new_export/live_probe.json + 控制台摘要。
"""
import asyncio
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

CDP_BASE = "http://127.0.0.1:9333"
EVID = pathlib.Path(r"d:\eureka_agent\evidence\T9N\e29\alpha")
OUT_DIR = str(EVID / "new_export")

PROBE_JS = """(async () => {
  const bb = window.api && window.api.blackbox ? window.api.blackbox : null;
  const snap = bb ? await bb.getSnapshot() : null;
  return JSON.stringify({
    atMs: Date.now(),
    navPresent: !!document.querySelector('.agent-navbar'),
    bbNodes: document.querySelectorAll('[data-blackbox]').length,
    renderReportApi: typeof (bb ? bb.renderReport : null),
    snapshotVersion: snap ? snap.snapshot.meta.schemaVersion : null,
    hasRendererProbe: snap ? ('rendererProbe' in snap.snapshot) : null,
    chainPulseAge: snap ? snap.snapshot.chainLine.pulseAgeMs : null,
    snapshotBytes: snap ? JSON.stringify(snap.snapshot).length : null
  });
})()"""

EXPORT_JS = """(async () => {
  const bb = window.api && window.api.blackbox ? window.api.blackbox : null;
  if (!bb || !bb.exportDiagnostics) return JSON.stringify({ error: 'no exportDiagnostics api' });
  try {
    const r = await bb.exportDiagnostics(%s);
    return JSON.stringify({ ok: true, exportPath: r.exportPath, atMs: Date.now() });
  } catch (e) {
    return JSON.stringify({ ok: false, error: String(e) });
  }
})()""" % json.dumps(OUT_DIR)


async def _eval(ws_url, expr, msg_id_start=1):
    import websockets

    async with websockets.connect(ws_url, max_size=1 << 26) as sock:
        await sock.send(json.dumps({
            "id": msg_id_start,
            "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": True, "userGesture": True},
        }))
        reply = json.loads(await sock.recv())
        result = reply.get("result", {})
        if "exceptionDetails" in result:
            return {"cdpException": result["exceptionDetails"]}
        v = result.get("result", {}).get("value")
        try:
            return json.loads(v)
        except (TypeError, ValueError):
            return {"raw": v}


def cdp_pages():
    targets = json.load(urllib.request.urlopen(f"{CDP_BASE}/json", timeout=5))
    return [t for t in targets if t.get("type") == "page"]


def verify_package(export_root):
    """读最新导出包，验三面 + 帧预算 + 脱敏。"""
    dirs = sorted([d for d in pathlib.Path(export_root).iterdir() if d.is_dir() and d.name.startswith("blackbox_")])
    if not dirs:
        return {"error": "no blackbox_* dir under export root"}
    pkg = dirs[-1]
    files = {}
    for f in pkg.iterdir():
        files[f.name] = f.stat().st_size
    snap = json.loads(io.open(pkg / "snapshot.json", encoding="utf-8").read())
    readme = io.open(pkg / "README.txt", encoding="utf-8").read()
    snap_text = json.dumps(snap, ensure_ascii=False)
    # #9 脱敏正则：导出 snapshot.json 内禁反斜杠盘符全路径与 PROMPT_SECRET（先例 = export.test.ts）
    path_leak = re.findall(r"[A-Za-z]:\\\\[\w\\\\.-]+\\\\", snap_text)
    return {
        "package": str(pkg),
        "files": files,
        "schemaVersion": snap["meta"]["schemaVersion"],
        "chainLine": snap["chainLine"],
        "rendererProbe": snap.get("rendererProbe"),
        "delegation": snap.get("delegation"),
        "governance_keys": sorted(snap["governance"].keys()),
        "pendingCount": snap["governance"]["pendingCount"],
        "pendingList_len": len(snap["governance"].get("pendingList") or []),
        "m8_cell": [c for c in snap["moduleMatrix"]["cells"] if c["unitId"] == "M8"],
        "wch_detail_keys": sorted((next((r.get("detail") for r in snap["processBus"] if r["member"] == "WCH"), None) or {}).keys()),
        "sessionRing_sample": snap["sessionRing"]["sessions"][:2],
        "readme_has_renderProbe": "渲染层观测" in readme,
        "readme_has_pendingList": "待裁决明细" in readme,
        "readme_has_delegation": "委派子会话" in readme,
        "privacy_path_leak_count": len(path_leak),
        "privacy_prompt_secret": "PROMPT_SECRET" in snap_text,
    }


def main():
    EVID.mkdir(parents=True, exist_ok=True)
    pages = cdp_pages()
    if not pages:
        print(json.dumps({"error": "no CDP page target"}))
        sys.exit(2)
    ws_url = pages[0]["webSocketDebuggerUrl"]
    probe = asyncio.run(_eval(ws_url, PROBE_JS))
    print("probe:", json.dumps(probe, ensure_ascii=False))
    # 等渲染层上报至少一帧落主进程（reporter 1Hz；页面已可交互则早已上报）
    time.sleep(2)
    result = asyncio.run(_eval(ws_url, EXPORT_JS))
    print("export:", json.dumps(result, ensure_ascii=False))
    time.sleep(1)
    verdict = verify_package(OUT_DIR)
    pid_probe = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-NetTCPConnection -State Listen -LocalPort 5173 | Select-Object -First 1 -ExpandProperty OwningProcess"],
        capture_output=True, text=True)
    out = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "dev_pid_5173": pid_probe.stdout.strip(),
        "cdp_pages": len(pages),
        "probe": probe,
        "export": result,
        "verdict": verdict,
    }
    (EVID / "new_export").mkdir(parents=True, exist_ok=True)
    io.open(EVID / "new_export" / "live_probe.json", "w", encoding="utf-8").write(
        json.dumps(out, ensure_ascii=False, indent=2))
    print("verdict:", json.dumps(verdict, ensure_ascii=False, indent=1)[:1500])


if __name__ == "__main__":
    main()
