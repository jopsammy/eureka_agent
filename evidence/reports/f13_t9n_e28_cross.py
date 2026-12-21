# -*- coding: utf-8 -*-
"""E28 绿判据4 后半：E29-α 新观测放大器交叉验证——blackbox snapshot delegation 节含活测条目。

手法：CDP 调 window.api.blackbox.getSnapshot()（只读，不触碰模块8/blackbox 代码——
E25-复验域保护），断言 delegation 节含 R4 活测主会话的 Homura 委派条目；
exportDiagnostics 导出完整包留档（新观测面真值 ↔ DOM/DB 双源交叉）。
产出：evidence/T9N/e28/o44_cross_blackbox.json（delegation 摘录）+ 导出包目录。
"""
import asyncio
import io
import json
import pathlib
import sys

import requests
import websockets

CDP = "http://127.0.0.1:9333"
EVID = pathlib.Path(r"d:\eureka_agent\evidence\T9N\e28")
OUT_DIR = str(EVID / "blackbox_export")

SNAP_JS = """(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({ version: s.meta && s.meta.schemaVersion, delegation: s.delegation || null,
                          pendingCount: s.governance ? s.governance.pendingCount : null });
})()"""

EXPORT_JS = """(async () => {
  try {
    const r = await window.api.blackbox.exportDiagnostics(%s);
    return JSON.stringify({ ok: true, exportPath: r.exportPath });
  } catch (e) { return JSON.stringify({ ok: false, error: String(e) }); }
})()""" % json.dumps(OUT_DIR)


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到")


async def _eval(ws_url, expr):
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


async def main():
    ws = get_page_ws()
    live = json.loads(io.open(EVID / "live_delegation_dom.json", encoding="utf-8").read())
    r4_session = live.get("session", {}).get("id", "")

    # delegation 节按渲染层 activeSessionId 采样——先激活 R4 活测会话（JS_ACTIVATE 同款器械）
    ACT_JS = """(() => { const rootEl = document.getElementById('root');
      const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
      const seen = new Set(); const stack = [rootEl[key]]; let store = null;
      while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);
        const v = f.memoizedProps && f.memoizedProps.value;
        if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null); if (s) { store = s; break; } }
        if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); }
      if (!store) return JSON.stringify({ ok: false });
      store.dispatch({type:'runtime/setActiveAgentId', payload:'agent_1786455138768_4d2dad0c'});
      store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'agent_1786455138768_4d2dad0c', sessionId:'%s'}});
      return JSON.stringify({ ok: true }); })()""" % r4_session
    act = await _eval(ws, ACT_JS)
    await asyncio.sleep(3)

    snap = await _eval(ws, SNAP_JS)
    exp = await _eval(ws, EXPORT_JS)

    r4_children = live.get("db_main_session_children") or []
    r4_child_kernel_ids = {c.get("agent_session_id") for c in r4_children}

    delegation = snap.get("delegation") if isinstance(snap, dict) else None
    deleg_text = json.dumps(delegation, ensure_ascii=False)
    cross_hit = any(kid in deleg_text for kid in r4_child_kernel_ids if kid)

    out = {
        "t": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "r4_live_session": r4_session,
        "r4_child_kernel_ids": sorted(r4_child_kernel_ids),
        "snapshot_delegation": delegation,
        "export": exp,
        "verdict": {
            "CROSS_delegation_contains_r4_child": bool(cross_hit),
            "note": "blackbox snapshot delegation 节（新观测面）与 DOM/DB 双源交叉：含 R4 活测 Homura 子行即一致",
        },
    }
    (EVID / "o44_cross_blackbox.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "delegation": delegation,
        "export": exp,
        "r4_child_kernel_ids": sorted(r4_child_kernel_ids),
        "CROSS_delegation_contains_r4_child": bool(cross_hit),
    }, ensure_ascii=False, indent=2))
    return 0 if cross_hit else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(asyncio.run(main()))
