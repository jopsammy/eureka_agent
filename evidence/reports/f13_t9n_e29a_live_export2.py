# -*- coding: utf-8 -*-
"""E29-α 通道 B 第二轮：完整链路取证（agents 路由 + 渲染层上报 + watcher host + tier3 + 导出）。"""
import asyncio
import io
import json
import pathlib
import re
import sys
import time
import urllib.request

CDP_BASE = "http://127.0.0.1:9333"
EVID = pathlib.Path(r"d:\eureka_agent\evidence\T9N\e29\alpha")
OUT_DIR = str(EVID / "new_export")

GOTO_JS = """(async () => {
  if (!location.hash.includes('/agents')) location.hash = '#/agents';
  await new Promise(r => setTimeout(r, 4000));
  return JSON.stringify({
    href: location.href,
    navPresent: !!document.querySelector('.agent-navbar'),
    bbNodes: document.querySelectorAll('[data-blackbox]').length,
    renderReportApi: typeof (window.api && window.api.blackbox ? window.api.blackbox.renderReport : 'no-api')
  });
})()"""

WATCH_JS = """(async () => {
  try {
    const r = await window.api.idePanel.watchRoots(['d:\\\\eureka_agent\\\\public']);
    await new Promise(rs => setTimeout(rs, 3500));
    return JSON.stringify({ ok: true, resultKeys: Object.keys(r || {}), atMs: Date.now() });
  } catch (e) { return JSON.stringify({ ok: false, error: String(e) }); }
})()"""

TIER3_JS = """(async () => {
  try {
    const r = await window.api.blackbox.panelVisibility(true);
    await new Promise(rs => setTimeout(rs, 2500));
    return JSON.stringify({ ok: true, applied: r.applied });
  } catch (e) { return JSON.stringify({ ok: false, error: String(e) }); }
})()"""

SNAP_JS = """(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    version: s.meta.schemaVersion,
    hasRendererProbe: 'rendererProbe' in s,
    rendererProbe: s.rendererProbe || null,
    chainLine: s.chainLine,
    m8: s.moduleMatrix.cells.find(c => c.unitId === 'M8'),
    wch: (s.processBus.find(r2 => r2.member === 'WCH') || {}).detail || null,
    governance: { pendingCount: s.governance.pendingCount, pendingList: (s.governance.pendingList || []).slice(0, 3), reason: s.governance.reason || null },
    delegation: s.delegation || null,
    snapshotBytes: JSON.stringify(s).length
  });
})()"""

EXPORT_JS = """(async () => {
  try {
    const r = await window.api.blackbox.exportDiagnostics(%s);
    return JSON.stringify({ ok: true, exportPath: r.exportPath });
  } catch (e) { return JSON.stringify({ ok: false, error: String(e) }); }
})()""" % json.dumps(OUT_DIR)


async def _eval(ws_url, expr):
    import websockets

    async with websockets.connect(ws_url, max_size=1 << 26) as sock:
        await sock.send(json.dumps({
            "id": 1, "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": True, "userGesture": True},
        }))
        reply = json.loads(await sock.recv())
        result = reply.get("result", {})
        if "exceptionDetails" in result:
            return {"cdpException": str(result["exceptionDetails"])[:400]}
        v = result.get("result", {}).get("value")
        try:
            return json.loads(v)
        except (TypeError, ValueError):
            return {"raw": v}


def verify_package(export_root):
    dirs = sorted([d for d in pathlib.Path(export_root).iterdir() if d.is_dir() and d.name.startswith("blackbox_")])
    pkg = dirs[-1]
    files = {f.name: f.stat().st_size for f in pkg.iterdir()}
    snap = json.loads(io.open(pkg / "snapshot.json", encoding="utf-8").read())
    readme = io.open(pkg / "README.txt", encoding="utf-8").read()
    snap_text = json.dumps(snap, ensure_ascii=False)
    path_leak = re.findall(r"[A-Za-z]:\\\\[\w\\\\.-]+\\\\", snap_text)
    return {
        "package": str(pkg), "files": files,
        "schemaVersion": snap["meta"]["schemaVersion"],
        "chainLine": snap["chainLine"],
        "rendererProbe": snap.get("rendererProbe"),
        "delegation": snap.get("delegation"),
        "pendingCount": snap["governance"]["pendingCount"],
        "pendingList_sample": (snap["governance"].get("pendingList") or [])[:3],
        "m8_cell": [c for c in snap["moduleMatrix"]["cells"] if c["unitId"] == "M8"],
        "wch_detail": next((r.get("detail") for r in snap["processBus"] if r["member"] == "WCH"), None),
        "readme_has_renderProbe": "渲染层观测" in readme,
        "readme_has_delegation": "委派子会话" in readme,
        "privacy_path_leak_count": len(path_leak),
        "privacy_prompt_secret": "PROMPT_SECRET" in snap_text,
    }


def main():
    pages = [t for t in json.load(urllib.request.urlopen(f"{CDP_BASE}/json", timeout=5)) if t.get("type") == "page"]
    ws_url = pages[0]["webSocketDebuggerUrl"]
    out = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
    for name, js, wait in [("goto_agents", GOTO_JS, 0), ("watchRoots", WATCH_JS, 0), ("tier3_panelVisibility", TIER3_JS, 0), ("snapshot_probe", SNAP_JS, 0)]:
        out[name] = asyncio.run(_eval(ws_url, js))
        print(name, "->", json.dumps(out[name], ensure_ascii=False)[:700])
        time.sleep(wait)
    out["export"] = asyncio.run(_eval(ws_url, EXPORT_JS))
    print("export ->", json.dumps(out["export"], ensure_ascii=False))
    time.sleep(1)
    out["verdict"] = verify_package(OUT_DIR)
    print("verdict ->", json.dumps(out["verdict"], ensure_ascii=False, indent=1)[:2600])
    io.open(EVID / "new_export" / "live_probe_round2.json", "w", encoding="utf-8").write(
        json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
