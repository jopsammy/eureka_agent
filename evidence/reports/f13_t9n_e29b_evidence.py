# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：帧预算 + 隐私 + I7 器械自检（DOM/reload/注入类）。

产出：
  evidence/T9N/e29/beta/frame_privacy.json
  evidence/T9N/e29/beta/i7_instrument.json
"""
import glob
import io
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_t9n_e29b_cdp import ev  # noqa: E402

EVID = r"d:\eureka_agent\evidence\T9N\e29\beta"
FRAME_BUDGET = 49152  # cadence.ts FRAME_PAYLOAD_MAX_BYTES

DOM_JS = r"""JSON.stringify({
  inputShell: document.querySelectorAll('[data-testid=agent-session-inputbar-shell]').length,
  textarea: document.querySelectorAll('[data-testid=agent-session-inputbar-shell] textarea').length,
  navPresent: !!document.querySelector('.agent-navbar'),
  bbNodes: document.querySelectorAll('[data-blackbox]').length,
  timeOrigin: performance.timeOrigin,
  navType: (performance.getEntriesByType('navigation')[0] || {}).type || null
})"""

RELOAD_JS = r"""(async () => {
  const before = performance.timeOrigin;
  location.reload();
  return JSON.stringify({ before });
})()"""

AFTER_RELOAD_JS = r"""(async () => {
  await new Promise(r => setTimeout(r, 6000));
  return JSON.stringify({
    timeOrigin: performance.timeOrigin,
    navType: (performance.getEntriesByType('navigation')[0] || {}).type || null,
    navPresent: !!document.querySelector('.agent-navbar'),
    inputShell: document.querySelectorAll('[data-testid=agent-session-inputbar-shell]').length,
    bbSnapshotApi: !!(window.api && window.api.blackbox && window.api.blackbox.getSnapshot)
  });
})()"""

INJECT_RETRIEVE_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  const r = await bb.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    seqCursor: s.eventTail.seqCursor,
    hasTurnEvents: (s.eventTail.events || []).some(e => e.type === 'session.next.step.ended'),
    suppressedCount: s.eventTail.suppressedCount
  });
})()"""


def analyze_package():
    d = sorted(glob.glob(os.path.join(EVID, "new_export", "blackbox_*")))[-1]
    files = {os.path.basename(f): os.path.getsize(f) for f in glob.glob(os.path.join(d, "*"))}
    path_re = re.compile(r"[A-Za-z]:[\\/][^\s\"'|]+")
    privacy = {}
    secrets = {}
    for name in files:
        txt = io.open(os.path.join(d, name), encoding="utf-8", errors="replace").read()
        privacy[name] = {"path_leaks": sorted(set(path_re.findall(txt)))[:10], "path_leak_count": len(path_re.findall(txt))}
        secrets[name] = {"PROMPT_SECRET": "PROMPT_SECRET" in txt}
    return {
        "package": d,
        "files_bytes": files,
        "frame_budget_bytes": FRAME_BUDGET,
        "snapshot_json_bytes": files.get("snapshot.json"),
        "snapshot_under_budget": (files.get("snapshot.json") or 0) <= FRAME_BUDGET,
        "largest_file": max(files.items(), key=lambda kv: kv[1]),
        "privacy": privacy,
        "prompt_secret_absent_all": all(not v["PROMPT_SECRET"] for v in secrets.values()),
        "prompt_secret_detail": secrets,
    }


if __name__ == "__main__":
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["frame_privacy"] = analyze_package()
    with open(os.path.join(EVID, "frame_privacy.json"), "w", encoding="utf-8") as f:
        json.dump(out["frame_privacy"], f, ensure_ascii=False, indent=2)
    print("frame/privacy:", json.dumps({"snapshot_bytes": out["frame_privacy"]["snapshot_json_bytes"],
                                        "under_budget": out["frame_privacy"]["snapshot_under_budget"],
                                        "largest": out["frame_privacy"]["largest_file"],
                                        "prompt_secret_absent": out["frame_privacy"]["prompt_secret_absent_all"],
                                        "path_leaks_total": sum(v["path_leak_count"] for v in out["frame_privacy"]["privacy"].values())},
                                       ensure_ascii=False))

    # ---- I7 DOM 类（reload 前）----
    i7 = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    i7["dom_before"] = ev(DOM_JS, timeout=60)
    print("dom_before", json.dumps(i7["dom_before"], ensure_ascii=False))
    i7["dom_anchor_hit_gt0"] = bool(i7["dom_before"] and i7["dom_before"].get("inputShell", 0) > 0)
    # 注入类：CDP 注入的提示已在核侧产生回合（黑盒 seq 可检索）
    i7["inject_retrieve"] = ev(INJECT_RETRIEVE_JS, timeout=60)
    i7["inject_retrievable"] = bool(i7["inject_retrieve"] and i7["inject_retrieve"].get("hasTurnEvents"))
    # reload 类：timeOrigin 变 + nav_type=reload
    t0 = (i7["dom_before"] or {}).get("timeOrigin")
    ev(RELOAD_JS, timeout=20)
    time.sleep(2)
    i7["dom_after_reload"] = ev(AFTER_RELOAD_JS, timeout=60)
    t1 = (i7["dom_after_reload"] or {}).get("timeOrigin")
    i7["reload_timeOrigin_before"] = t0
    i7["reload_timeOrigin_after"] = t1
    i7["reload_timeOrigin_changed"] = bool(t0 is not None and t1 is not None and t0 != t1)
    i7["reload_nav_type"] = (i7["dom_after_reload"] or {}).get("navType")
    i7["reload_ok"] = bool(i7["reload_timeOrigin_changed"] and i7["reload_nav_type"] == "reload")
    with open(os.path.join(EVID, "i7_instrument.json"), "w", encoding="utf-8") as f:
        json.dump(i7, f, ensure_ascii=False, indent=2)
    print("i7:", json.dumps({k: i7[k] for k in ("dom_anchor_hit_gt0", "inject_retrievable",
                                                "reload_timeOrigin_changed", "reload_nav_type", "reload_ok")}, ensure_ascii=False))
