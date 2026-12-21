import json
import os
from datetime import datetime, timezone, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "db_probe_output.json"), encoding="utf-8") as fh:
    d = json.load(fh)

SID_FAIL = "ses_5k3arfba3ujii2sir75nvzax"
SID_OK = "ses_fxrzxhimry5rx47kgtihbmc2"
OUT = os.path.join(BASE, "db_analyze.txt")
lines = []


def out(s=""):
    lines.append(s)


def ts(ms):
    if ms is None:
        return "None"
    try:
        return datetime.fromtimestamp(int(ms) / 1000.0, tz=timezone(timedelta(hours=8))).strftime("%H:%M:%S.%f")[:-3]
    except Exception:  # noqa: BLE001
        return str(ms)


def trunc(v, n=240):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + "...<trunc>"


out("=== rm_session ===")
for r in d["rm_session"]:
    out(json.dumps(r, ensure_ascii=False))

out("\n=== rm_terminal ===")
for r in d["rm_terminal"]:
    out(json.dumps(r, ensure_ascii=False))

for sid in (SID_FAIL, SID_OK):
    out("\n=== EVENTS %s ===" % sid)
    rows = [r for r in d["event"] if r["aggregate_id"] == sid]
    rows.sort(key=lambda r: r["seq"])
    out("count: %d" % len(rows))
    for r in rows:
        try:
            parsed = json.loads(r["data"])
        except Exception:  # noqa: BLE001
            parsed = r["data"]
        out("seq=%-3s %s type=%-26s t=%s data=%s" % (
            r["seq"], r["event_id"][:18], r["type"], ts(r["appended_at_ms"]), trunc(parsed)))
    out("--- messages ---")
    for r in [x for x in d["rm_message"] if x["session_id"] == sid]:
        out("msg seq=%s role=%s t=%s content=%s data=%s" % (
            r["seq"], r["role"], ts(r["created_at_ms"]), trunc(r["content"], 160), trunc(r["data"], 700)))
    out("--- parts ---")
    for r in [x for x in d["rm_part"] if x["session_id"] == sid]:
        out("part seq=%s type=%s mid=%s data=%s" % (
            r["seq"], r["type"], r["message_id"], trunc(r["data"], 400)))

out("\n=== window sessions (top 15) ===")
for r in d["window_sessions"]:
    out(json.dumps(r, ensure_ascii=False))

with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("[ok] wrote", OUT, "lines", len(lines))
