# -*- coding: utf-8 -*-
"""Compose evidence_summary.json: log counts + bridge/kernel healthz + surfaces + DB totals."""
import sys, json, os, re, sqlite3, urllib.request, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import drive

HERE = r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2'
LOG = r'D:\eureka_agent\test_reports\instances\dev-342\userData\logs\app.2026-12-05.log'
DB = r'D:\eureka_agent\test_reports\instances\dev-342\kernel-data\truth_eureka.db'
out = {"generated": time.strftime('%Y-%m-%dT%H:%M:%S')}


def fetch(u):
    try:
        with urllib.request.urlopen(u, timeout=4) as r:
            return json.loads(r.read().decode('utf-8', 'replace'))
    except Exception as e:
        return {"_error": repr(e)}


# main-process log authoritative counts
counts = {"DROPPED_settled": 0, "TurnConvergenceError": 0, "stream_finished": 0,
          "text_started": 0, "text_delta": 0, "text_ended": 0, "step_ended": 0, "lines": 0}
if os.path.isfile(LOG):
    with open(LOG, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            counts["lines"] += 1
            if "DROPPED(settled)" in line: counts["DROPPED_settled"] += 1
            if "TurnConvergenceError" in line: counts["TurnConvergenceError"] += 1
            if "Eureka stream finished" in line: counts["stream_finished"] += 1
            if "session.next.text.started" in line: counts["text_started"] += 1
            if "session.next.text.delta" in line: counts["text_delta"] += 1
            if "session.next.text.ended" in line: counts["text_ended"] += 1
            if "session.next.step.ended" in line: counts["step_ended"] += 1
out["main_log"] = counts

# DB ground truth totals
db = {"exists": os.path.isfile(DB)}
if db["exists"]:
    c = sqlite3.connect(DB, timeout=5); c.execute("PRAGMA busy_timeout=3000")
    db["sessions"] = [{"sid": r[0], "state": r[1], "updated": r[2]}
                      for r in c.execute("select session_id,state,updated_at_ms from rm_session order by updated_at_ms desc")]
    db["roles"] = {}
    for sid, role, n in c.execute("select session_id,role,count(1) from rm_message group by session_id,role"):
        db["roles"].setdefault(sid, {})[role] = n
    db["total_messages"] = list(c.execute("select count(1) from rm_message"))[0][0]
    out["db"] = db

# surfaces
def attr(name):
    return drive.ev(r"""(function(n){const e=document.querySelector('[data-cluster-panel-root]');return e?e.getAttribute(n):null;})(%s)""" % json.dumps(name))

out["surfaces"] = {
    "metrics": drive.page_metrics(),
    "cluster_nodes": attr('data-cluster-node-count'),
    "cluster_root_phase": attr('data-r9-root-phase'),
    "body_has_delegated": 'Delegated' in (drive.body_text() or ''),
    "body_has_subagent_label": 'soak subagent probe' in (drive.body_text() or ''),
    "cluster_trigger_text": drive.ev(r"""(()=>{const b=[...document.querySelectorAll('[data-cluster-tree-trigger]')][0];return b?b.getAttribute('data-cluster-tree-tip-text'):null;})()"""),
}
out["bridge_healthz"] = fetch("http://127.0.0.1:9112/healthz")
out["kernel_healthz"] = {k: v for k, v in (fetch("http://127.0.0.1:23678/healthz") or {}).items() if k in ("ok", "role", "ready", "pool")}

json.dump(out, open(os.path.join(HERE, "evidence_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"main_log": counts, "db_sessions": len(db.get("sessions", [])), "total_messages": db.get("total_messages"),
                  "surfaces": {k: out["surfaces"][k] for k in ("cluster_nodes", "cluster_root_phase", "body_has_delegated", "body_has_subagent_label")},
                  "bridge_sse": {k: (out["bridge_healthz"].get("data", {}).get("bridgeCounters", {}) or {}).get(k) for k in ("sseWriteDrops", "sseDeltaDrops", "sseWriteFailures")}}, ensure_ascii=False, indent=2))
