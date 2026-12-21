# -*- coding: utf-8 -*-
"""f13 B7 案60 前置诊断：gate fresh source_unavailable 瞬态判定——
连续求值收敛性（案46 口径：连续 getGateState 后服务端收敛）+ 桥 busy 端点应答时延
+ 面板 DOM 呈现（watchRoot 轮询接线前提）。
"""
import json
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: r.reason});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 180)});
  }
})"""


def gate_fresh(root):
    t0 = time.time()
    try:
        v = json.loads(cdp_eval_sync(f"({GATE_FRESH})({root!r})"))
    except Exception as e:
        v = {"err": str(e)[:150]}
    v["rtt_s"] = round(time.time() - t0, 2)
    return v


def busy_endpoint():
    t0 = time.time()
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/api/session/status", timeout=10) as r:
            body = json.loads(r.read().decode("utf-8"))
        return {"ok": True, "rtt_s": round(time.time() - t0, 2),
                "n": len(body.get("data") or [])}
    except Exception as e:
        return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:100]}",
                "rtt_s": round(time.time() - t0, 2)}


PANEL_DOM = r"""
(() => {
  const gates = [...document.querySelectorAll('[data-testid="ide-panel-gate"]')];
  const bar = document.querySelector('[data-testid="ide-panel-status-bar"]');
  return JSON.stringify({gateRows: gates.map(g => ({root: g.getAttribute('data-root'),
    locked: g.getAttribute('data-locked'), cause: (g.getAttribute('data-cause')||'').slice(0,80)})),
    statusBar: !!bar});
})()"""


def panel_dom():
    try:
        return json.loads(cdp_eval_sync(PANEL_DOM))
    except Exception as e:
        return {"err": str(e)[:120]}


rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
rec["busy_endpoint"] = [busy_endpoint() for _ in range(3)]
rec["panel_dom"] = panel_dom()
samples = []
for i in range(8):
    samples.append({"i": i, "ws": gate_fresh("d:/eureka_agent")})
    time.sleep(2)
rec["gate_convergence"] = samples
p = save("case60_x7_multiroot_lock/prediag.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:1800])
print("saved:", p)
