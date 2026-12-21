# -*- coding: utf-8 -*-
"""MDLT bridge-direct reply-arm live driver for prokaryon question fix.

Proves: question.v2.asked (written by shard process) -> reply via U0 bridge
POST /api/session/<sid>/question/<rid>/reply -> question.v2.replied (no timeout),
i.e. no more 404 question_not_found / 502 across the two-process boundary.

Bounded polls, run-scoped evidence, never prints secrets.
"""
import os
import sys
import json
import time
import sqlite3
import urllib.request
import urllib.error

BRIDGE = "http://127.0.0.1:8770"
KERNEL = "http://127.0.0.1:23336"
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
EVDIR = os.path.dirname(os.path.abspath(__file__))

PROMPT = (
    "你必须调用 question 工具（而不是用普通文本）向我提出一个只能回答『是』或『否』的问题，"
    "选项正好两个：『是』和『否』。问题随意（例如：是否继续本次验证？）。"
    "请现在立即调用 question 工具，不要做别的事，不要用文字代替工具调用。"
)


def http_json(method, url, body=None, timeout=20):
    data = None
    headers = {"Content-Type": "application/json"}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            try:
                return r.status, json.loads(raw)
            except Exception:
                return r.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw
    except Exception as e:
        return None, "ERR:%s" % e


def q_rows(sid, kind=None, after_seq=-1):
    c = sqlite3.connect(DB, timeout=5)
    try:
        if kind:
            cur = c.execute(
                "select seq,type,data,appended_at_ms from event "
                "where aggregate_id=? and type=? and seq>? order by seq asc",
                (sid, kind, after_seq))
        else:
            cur = c.execute(
                "select seq,type,data,appended_at_ms from event "
                "where aggregate_id=? and type like 'question.v2.%' and seq>? order by seq asc",
                (sid, after_seq))
        out = []
        for seq, typ, data, ts in cur:
            try:
                d = json.loads(data)
            except Exception:
                d = {"_raw": data}
            out.append({"seq": seq, "type": typ, "data": d, "appended_at_ms": ts})
        return out
    finally:
        c.close()


def max_seq(sid):
    c = sqlite3.connect(DB, timeout=5)
    try:
        r = list(c.execute("select coalesce(max(seq),0) from event where aggregate_id=?", (sid,)))
        return int(r[0][0]) if r else 0
    finally:
        c.close()


def healthz(base):
    try:
        with urllib.request.urlopen(base + "/healthz", timeout=3) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


result = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": {}}

# ---- P0 ----
result["steps"]["p0_kernel_healthz"] = healthz(KERNEL)
result["steps"]["p0_bridge_healthz"] = healthz(BRIDGE)
st, bh = http_json("GET", BRIDGE + "/healthz")
kb = {}
if isinstance(bh, dict):
    kb = (bh.get("data") or {}).get("kernel_backend") or {}
result["steps"]["p0_bridge_backend"] = kb
if not (result["steps"]["p0_kernel_healthz"] and result["steps"]["p0_bridge_healthz"]
        and kb.get("backend") == "prokaryon"):
    result["verdict"] = "BLOCKED"
    result["reason"] = "P0 preflight failed (kernel/bridge health or backend!=prokaryon)"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0)

# ---- create session ----
st, cbody = http_json("POST", BRIDGE + "/api/session",
                      {"title": "mdlt-q-reply-arm", "agent": "eureka",
                       "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
sid = None
if isinstance(cbody, dict):
    sid = cbody.get("id") or cbody.get("session_id") or (cbody.get("data") or {}).get("id")
result["steps"]["create_session"] = {"status": st, "sid": sid, "body": cbody}
if not sid:
    result["verdict"] = "BLOCKED"
    result["reason"] = "session create failed"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0)

# ---- prompt + poll asked (retry up to 2 attempts) ----
asked = None
baseline = max_seq(sid)
attempts = []
for attempt in range(1, 3):
    st, pbody = http_json("POST", BRIDGE + "/api/session/%s/prompt" % sid,
                          {"prompt": {"text": PROMPT}}, timeout=30)
    attempts.append({"attempt": attempt, "prompt_status": st, "prompt_body": pbody, "baseline_seq": baseline})
    deadline = time.time() + 75
    while time.time() < deadline:
        rows = q_rows(sid, "question.v2.asked", after_seq=baseline)
        if rows:
            asked = rows[-1]
            break
        time.sleep(2)
    if asked:
        break
    baseline = max_seq(sid)
result["steps"]["prompt_attempts"] = attempts
result["steps"]["asked"] = asked
if not asked:
    result["verdict"] = "UNDECIDABLE"
    result["reason"] = "no question.v2.asked observed after 2 prompt attempts (model did not call question tool)"
    with open(os.path.join(EVDIR, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0)

rid = asked["data"].get("id")
result["steps"]["rid"] = rid
baseline_after_asked = asked["seq"]

# ---- reply via bridge (the fixed path) ----
t0 = time.time()
st, rbody = http_json("POST", BRIDGE + "/api/session/%s/question/%s/reply" % (sid, rid),
                      {"answers": [["是"]]}, timeout=20)
reply_elapsed_ms = int((time.time() - t0) * 1000)
result["steps"]["reply"] = {"status": st, "body": rbody, "elapsed_ms": reply_elapsed_ms}

# ---- poll replied / rejected ----
replied = None
rejected = None
deadline = time.time() + 30
while time.time() < deadline:
    rows = q_rows(sid, after_seq=baseline_after_asked)
    for r in rows:
        if r["type"] == "question.v2.replied" and \
                (r["data"].get("requestID") == rid or r["data"].get("id") == rid):
            replied = r
        if r["type"] == "question.v2.rejected" and \
                (r["data"].get("requestID") == rid):
            rejected = r
    if replied or rejected:
        break
    time.sleep(1.5)
result["steps"]["replied"] = replied
result["steps"]["rejected"] = rejected

# ---- verdict for reply arm ----
ok = (st == 200 and replied is not None and
      not (rejected and rejected["data"].get("reason") == "timeout"))
result["verdict"] = "PASS" if ok else "FAIL"
result["reason"] = ("asked persisted (seq %s) + bridge reply HTTP %s + question.v2.replied (seq %s), no timeout"
                    % (asked["seq"], st, replied["seq"] if replied else None)) if ok else \
                   ("bridge reply status=%s replied=%s rejected=%s" % (st, bool(replied), rejected))

with open(os.path.join(EVDIR, "result.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
print(json.dumps(result, ensure_ascii=False, indent=2))
