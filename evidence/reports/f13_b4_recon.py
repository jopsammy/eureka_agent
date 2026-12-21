"""f13 B4 案组A 勘察：端口存活 / U1 与 submission 行结构 / 悬空上交定位 / 核权限配置。
只读勘察，零写入账本。产出 JSON 落 evidence/B4/_recon/。
"""
import json
import os
import socket
import urllib.request

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4\_recon"
U1 = r"d:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
LEDGER = r"d:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"

out = {}

# 1) 端口存活
def port_ok(p):
    s = socket.socket()
    s.settimeout(2)
    try:
        s.connect(("127.0.0.1", p))
        return True
    except Exception:
        return False
    finally:
        s.close()

out["ports"] = {p: port_ok(p) for p in (5173, 8770, 4096, 9333)}

# 2) U1 尾部样本 + 统计事件类型
u1_lines = open(U1, encoding="utf-8").read().splitlines()
out["u1_total"] = len(u1_lines)
types = {}
for ln in u1_lines:
    try:
        e = json.loads(ln)
        types[e.get("event_type") or e.get("type") or "?"] = types.get(e.get("event_type") or e.get("type") or "?", 0) + 1
    except Exception:
        pass
out["u1_types"] = types
out["u1_tail3"] = [json.loads(x) for x in u1_lines[-3:] if x.strip()]

# permission_裁决 样本
perm_rows = []
for ln in u1_lines:
    try:
        e = json.loads(ln)
        if (e.get("event_type") or e.get("type")) in ("permission_裁决", "permission_verdict"):
            perm_rows.append(e)
    except Exception:
        pass
out["u1_perm_count"] = len(perm_rows)
out["u1_perm_tail2"] = perm_rows[-2:]

# 3) submission 账本：全部 pending + 尾部样本
entries = {}
with open(LEDGER, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except Exception:
            continue
        entries.setdefault(e.get("submission_id"), []).append(e)

pendings = []
for sid, evs in entries.items():
    has_q = any(e.get("event_type") == "question_asked" for e in evs)
    has_d = any(e.get("event_type") in ("decided", "human_decision", "expired") for e in evs)
    if has_q and not has_d:
        pendings.append({"submission_id": sid, "n_events": len(evs),
                         "types": [e.get("event_type") for e in evs],
                         "first": evs[0], "last": evs[-1]})
out["ledger_total_submissions"] = len(entries)
out["ledger_pendings"] = pendings
all_lines = open(LEDGER, encoding="utf-8").read().splitlines()
out["ledger_total_lines"] = len(all_lines)
out["ledger_tail2"] = [json.loads(x) for x in all_lines[-2:] if x.strip()]

# STARTUP.md 悬空上交精确定位（含上下文）
startup_hits = []
for i, ln in enumerate(all_lines):
    if "STARTUP" in ln:
        try:
            e = json.loads(ln)
            e["_line_no"] = i + 1
            startup_hits.append(e)
        except Exception:
            startup_hits.append({"_line_no": i + 1, "raw": ln[:400]})
out["startup_hits_n"] = len(startup_hits)
out["startup_hits_tail3"] = startup_hits[-3:]

# 4) 核权限配置
cfg_paths = [
    os.path.expanduser("~/.config/opencode/opencode.json"),
    os.path.expanduser("~/AppData/Roaming/opencode/opencode.json"),
]
for p in cfg_paths:
    if os.path.exists(p):
        try:
            out.setdefault("opencode_configs", []).append({"path": p, "content": json.loads(open(p, encoding="utf-8").read())})
        except Exception as ex:
            out.setdefault("opencode_configs", []).append({"path": p, "err": str(ex)})
if "opencode_configs" not in out:
    out["opencode_configs"] = "NOT_FOUND_AT_KNOWN_PATHS"

# 5) 核日志尾部 deny 样本
logp = os.path.expanduser(r"~\.local\share\opencode\log\opencode.log")
if os.path.exists(logp):
    with open(logp, encoding="utf-8", errors="replace") as f:
        tail = f.readlines()[-400:]
    deny = [l.rstrip()[:500] for l in tail if "deny" in l.lower() and "permission" in l.lower()]
    out["log_deny_tail5"] = deny[-5:]
    out["log_perm_tail5"] = [l.rstrip()[:500] for l in tail if "permission" in l.lower()][-5:]
else:
    out["log"] = "MISSING"

os.makedirs(EV, exist_ok=True)
with open(os.path.join(EV, "recon.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("saved", os.path.join(EV, "recon.json"))
print(json.dumps({k: out[k] for k in ("ports", "u1_total", "u1_types", "u1_perm_count",
                                      "ledger_total_submissions", "ledger_total_lines",
                                      "startup_hits_n")}, ensure_ascii=False, indent=1))
print("pendings:", [p["submission_id"] for p in out.get("ledger_pendings", [])])
