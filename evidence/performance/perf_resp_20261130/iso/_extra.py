# -*- coding: utf-8 -*-
"""补充核对：尾部 finalize 块大小（max_delta_rows 影响）+ OFF 单条 part 长度 == assistant 长度。"""
import json
import os
import sqlite3
import statistics

BASE = r"D:\eureka_agent\test_reports\perf_resp_20261130\iso"


def pct(v, p):
    s = sorted(v)
    if len(s) == 1:
        return float(s[0])
    k = (len(s) - 1) * p / 100.0
    f = int(k); c = min(f + 1, len(s) - 1)
    return float(s[f]) if f == c else float(s[f] + (s[c] - s[f]) * (k - f))


def st(v):
    v = [x for x in v if x is not None]
    if not v:
        return {"n": 0}
    return {"n": len(v), "p50": round(pct(v, 50), 1), "p95": round(pct(v, 95), 1),
            "min": round(min(v), 1), "max": round(max(v), 1)}


def load(db):
    c = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    c.row_factory = sqlite3.Row
    ev = {}
    for r in c.execute("select aggregate_id,seq,type,data from event order by aggregate_id,seq"):
        ev.setdefault(r["aggregate_id"], []).append(dict(r))
    c.close()
    return ev


def text_of(e):
    try:
        d = json.loads(e["data"])
    except Exception:
        return None
    t = d.get("text")
    return len(t) if isinstance(t, str) else None


def run(db):
    evs = load(os.path.join(BASE, db))
    rows = []
    for sid, ev in evs.items():
        asst = [e for e in ev if e["type"] == "message.assistant"]
        ad = json.loads(asst[-1]["data"]) if asst else {}
        r = {"sid": sid,
             "asst_text": len(ad.get("text") or "") if isinstance(ad.get("text"), str) else None,
             "asst_reason": len(ad.get("reasoning") or "") if isinstance(ad.get("reasoning"), str) else None}
        for kind in ("text", "reasoning"):
            deltas = [e for e in ev if e["type"] == "part.%s.delta" % kind]
            ended = [e for e in ev if e["type"] == "part.%s.ended" % kind]
            single = [e for e in ev if e["type"] == "part.%s" % kind]
            dsum = sum((text_of(e) or 0) for e in deltas)
            r["n_%s_delta" % kind] = len(deltas)
            r["%s_ended" % kind] = text_of(ended[-1]) if ended else None
            r["%s_single" % kind] = text_of(single[-1]) if single else None
            r["%s_delta_sum" % kind] = dsum if deltas else None
            if ended and deltas:
                r["%s_finalize_chunk" % kind] = (text_of(ended[-1]) or 0) - dsum
        rows.append(r)
    return rows


def agg(rows, key):
    return st([r.get(key) for r in rows])


for label, db in (("off", "truth_off.db"), ("on_default", "truth_on_default.db"),
                  ("on_aggr", "truth_on_aggr.db")):
    rs = run(db)
    print("=== %s (n=%d) ===" % (label, len(rs)))
    print("  OFF单条 part.text == asst.text :",
          [(r.get("text_single"), r.get("asst_text")) for r in rs][:8])
    print("  OFF单条 part.reasoning == asst.reasoning :",
          [(r.get("reasoning_single"), r.get("asst_reason")) for r in rs][:8])
    for k in ("n_text_delta", "n_reasoning_delta", "text_ended", "reasoning_ended",
              "text_delta_sum", "reasoning_delta_sum", "text_finalize_chunk", "reasoning_finalize_chunk"):
        print("  %-24s" % k, agg(rs, k))
