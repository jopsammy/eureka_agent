# -*- coding: utf-8 -*-
"""D-B6-E 复合面复验：重启后面板 fail-closed 锁的轮询自愈轨迹（DOM cause + fresh IPC 双源）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync
from test_reports.f13_b6_lib import save

GATE_DOM = r"""
(() => {
  const gates = [...document.querySelectorAll('[data-testid="ide-panel-gate"]')];
  return JSON.stringify({gates: gates.map(g => ({root: g.getAttribute('data-root'),
    locked: g.getAttribute('data-locked'), cause: (g.getAttribute('data-cause') || '').slice(0, 80),
    text: (g.textContent || '').trim().slice(0, 40)}))});
})()"""

GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: r.reason});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 140)});
  }
})"""


def main():
    samples = []
    t0 = time.time()
    for i in range(18):  # ~180s 窗（10s 轮询 ×收敛轮数 + 余量）
        dom = json.loads(cdp_eval_sync(GATE_DOM))
        fresh = json.loads(cdp_eval_sync(f"({GATE_FRESH})('d:/eureka_agent')"))
        locked_dom = any(g.get("locked") == "true" for g in dom.get("gates") or [])
        samples.append({
            "t": round(time.time() - t0, 1),
            "locked_dom": locked_dom,
            "cause_dom": (dom.get("gates") or [{}])[0].get("cause"),
            "locked_fresh": fresh.get("locked"),
            "reason_kind": (fresh.get("reason") or {}).get("kind"),
        })
        print(json.dumps(samples[-1], ensure_ascii=False))
        if not locked_dom and fresh.get("locked") is False:
            break
        time.sleep(10)
    rec = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "samples": samples,
        "self_healed": (not samples[-1]["locked_dom"]) and samples[-1]["locked_fresh"] is False,
        "heal_seconds": samples[-1]["t"] if (not samples[-1]["locked_dom"]) else None,
    }
    path = save("d_b6ef_fix/restart_convergence_v2.json", rec)
    print("self_healed:", rec["self_healed"], "heal_seconds:", rec["heal_seconds"])
    print("saved:", path)


if __name__ == "__main__":
    main()
