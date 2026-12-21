# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测 · 面2 数据面 r1 补测（器械修正：children 路由 /v1 前缀缺失 404）。

r1 回合产物已成立（子会话 ses_f263b8214ffd8iyG8a3bC0M3wR 已登记，parent=session_1790359577335_pn840249p）。
本探针只做修正后的数据面测量：GET /v1/agents/:agentId/sessions/:sessionId/children → n 与 source 列。
父会话为当轮新建（t0 前无任何子会话），基线 n=0 由 r1.json baseline.deleg_dom/bogus 佐证；
修正后直接测终态 n 与条目结构。
证据 → evidence/B8/d1_live/face2_f5/r1_dataplane_fix.json
"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live"

GET_CFG = r"""
(() => {
  const rootEl = document.getElementById('root');
  const fkey = rootEl && Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));
  if (!fkey) return JSON.stringify({err: 'no container'});
  let f = rootEl[fkey]; let store = null; let hop = 0;
  while (f && hop < 4000 && !store) {
    if (f.memoizedProps && f.memoizedProps.store && typeof f.memoizedProps.store.getState === 'function') { store = f.memoizedProps.store; break; }
    f = f.child ?? f.sibling ?? (f.return ? f.return.sibling : null);
    hop++;
  }
  if (!store) return JSON.stringify({err: 'no store'});
  const apisrv = (store.getState().settings || {}).apiServer || {};
  return JSON.stringify({port: apisrv.port || null, apiKey: apisrv.apiKey || null});
})()"""


def main():
    parent_cherry = "session_1790359577335_pn840249p"
    agent_id = "agent_1786455138768_4d2dad0c"
    child_kernel = "ses_f263b8214ffd8iyG8a3bC0M3wR"
    cfg = json.loads(cdp_eval_sync(GET_CFG))
    rec = {"case": "b8_d1_face2_r1_dataplane_fix", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
           "parent_cherry": parent_cherry, "child_kernel": child_kernel,
           "cfg_ok": bool(cfg.get("port") and cfg.get("apiKey"))}
    url = f"http://127.0.0.1:{cfg['port']}/v1/agents/{agent_id}/sessions/{parent_cherry}/children"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {cfg['apiKey']}"})
    try:
        r = urllib.request.urlopen(req, timeout=15)
        body = json.loads(r.read().decode("utf-8"))
        data = body.get("data") if isinstance(body, dict) else body
        rec["http"] = r.status
        rec["n"] = len(data) if isinstance(data, list) else None
        rec["items"] = [{"id": c.get("id"), "name": c.get("name"),
                         "agent_session_id": c.get("agent_session_id"),
                         "source": c.get("source"),
                         "governance_type": c.get("governance_type")} for c in (data or [])]
        rec["child_present"] = any(c.get("agent_session_id") == child_kernel for c in (data or []))
    except Exception as e:
        rec["err"] = str(e)[:200]
    path = os.path.join(EV, "face2_f5", "r1_dataplane_fix.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
