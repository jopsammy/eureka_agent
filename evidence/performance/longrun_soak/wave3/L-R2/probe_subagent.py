# -*- coding: utf-8 -*-
"""Bounded subagent/delegation probe: stub emits an OpenAI tool_call `task`; observe whether
kernel spawns a child session (parentID) and whether the cluster tree shows delegates.

Best-effort only; separate session; <=45s. Does not kill the stack. Writes subagent_probe.json.
"""
import json
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2')
import drive, soak, cdp

HERE = r'D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2'
KERNEL = 23678
out = {"started": time.strftime('%Y-%m-%dT%H:%M:%S')}


def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=4) as r:
            return json.loads(r.read().decode('utf-8', 'replace'))
    except Exception as e:
        return {"_error": repr(e)}


def sessions():
    r = fetch(f"http://127.0.0.1:{KERNEL}/session")
    if isinstance(r, dict) and isinstance(r.get("sessions"), list):
        return r["sessions"]
    return []


def cluster_attr(name):
    return drive.ev(r"""(function(n){const e=document.querySelector('[data-cluster-panel-root]');return e?e.getAttribute(n):null;})(%s)""" % json.dumps(name))


ctx = {"start": time.monotonic(), "log_lines": []}
if not soak.ensure_eureka(ctx):
    out["error"] = "eureka_mode_failed"
    json.dump(out, open(os.path.join(HERE, "subagent_probe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False)); raise SystemExit(1)

before = sessions()
out["sessions_before"] = len(before)
children_before = [s for s in before if s.get("parentID")]
out["children_before"] = len(children_before)

# open cluster tree so delegate count is observable
drive.click_text_contains('集群树')
time.sleep(1.0)
out["cluster_delegates_before"] = cluster_attr('data-cluster-delegates')

# add session + send tool-call prompt
soak.add_session(ctx)
nonce = "sub%d" % (int(time.time()) % 100000)
text = "eureka soak subagent uid=%s TOOLCALL:task" % nonce
drive.set_input(text)
time.sleep(0.2)
drive.click_send()
out["sent_text"] = text

found_child = None
seen_max = len(before)
t0 = time.monotonic()
while time.monotonic() - t0 < 45:
    time.sleep(2.0)
    ss = sessions()
    seen_max = max(seen_max, len(ss))
    kids = [s for s in ss if s.get("parentID")]
    if len(kids) > len(children_before):
        found_child = kids
        break
    # also read body for error/subtask markers
    body = drive.body_text() or ""
    if "TurnConvergenceError" in body or "回合中断" in body:
        out["conv_error_seen"] = True

out["elapsed_s"] = round(time.monotonic() - t0, 1)
out["sessions_after"] = len(sessions())
kids = [s for s in sessions() if s.get("parentID")]
out["children_after"] = len(kids)
out["child_sessions"] = [{k: s.get(k) for k in ("session_id", "parentID", "agent", "state", "title")} for s in kids[:8]]
out["found_child"] = bool(found_child)
out["cluster_delegates_after"] = cluster_attr('data-cluster-delegates')
out["cluster_nodes_after"] = cluster_attr('data-cluster-node-count')
out["metrics"] = drive.page_metrics()
out["body_tail"] = (drive.body_text() or "")[-500:]
json.dump(out, open(os.path.join(HERE, "subagent_probe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({k: out[k] for k in ("sessions_before", "children_before", "found_child", "children_after", "cluster_delegates_before", "cluster_delegates_after", "cluster_nodes_after", "elapsed_s", "conv_error_seen") if k in out}, ensure_ascii=False))
