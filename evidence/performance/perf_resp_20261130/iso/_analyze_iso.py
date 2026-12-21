# -*- coding: utf-8 -*-
"""汇总 OFF / ON-default / ON-aggr 三轮实测：首可见、total、写放大、尾部冻结、token 正确性。"""
import json
import os
import sqlite3
import statistics

BASE = r"D:\eureka_agent\test_reports\perf_resp_20261130\iso"
RUNS = {
    "off": ("run_off.json", "truth_off.db"),
    "on_default": ("run_on_default.json", "truth_on_default.db"),
    "on_aggr": ("run_on_aggr.json", "truth_on_aggr.db"),
}
VIS = ("part.text", "part.text.started", "part.text.delta", "part.text.ended",
       "part.reasoning", "part.reasoning.started", "part.reasoning.delta",
       "part.reasoning.ended")


def pct(v, p):
    if not v:
        return None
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
            "mean": round(statistics.fmean(v), 1), "min": round(min(v), 1), "max": round(max(v), 1)}


def load_db(db):
    conn = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    conn.row_factory = sqlite3.Row
    ev = {}
    for r in conn.execute("select aggregate_id,seq,type,data,appended_at_ms from event order by aggregate_id,seq"):
        ev.setdefault(r["aggregate_id"], []).append(dict(r))
    conn.close()
    return ev


def analyze_run(name, runfile, dbfile):
    data = json.load(open(os.path.join(BASE, runfile), encoding="utf-8"))
    evs = load_db(os.path.join(BASE, dbfile))
    out = {"name": name, "long": [], "short": []}
    for kind, rows in (("long", data.get("rows_long") or []), ("short", data.get("rows_short") or [])):
        for rec in rows:
            sid = rec.get("session_id")
            t_send = rec.get("t_send_ms")
            events = evs.get(sid) or []
            if not events or not isinstance(t_send, (int, float)):
                continue
            vis = [e for e in events if e["type"] in VIS and e.get("appended_at_ms")]
            first = vis[0] if vis else None
            term = [e for e in events if e["type"] == "session.terminal"]
            asst = [e for e in events if e["type"] == "message.assistant"]
            ad = json.loads(asst[-1]["data"]) if asst else {}
            # 文本生命周期
            text_life = [e for e in events if e["type"] in
                         ("part.text.started", "part.text.delta", "part.text.ended")]
            text_deltas = [e for e in events if e["type"] == "part.text.delta"]
            text_ended = [e for e in events if e["type"] == "part.text.ended"]
            reason_deltas = [e for e in events if e["type"] == "part.reasoning.delta"]
            reason_ended = [e for e in events if e["type"] == "part.reasoning.ended"]
            d = {
                "sid": sid,
                "first_ms": round(first["appended_at_ms"] - t_send, 1) if first else None,
                "first_type": first["type"] if first else None,
                "total_ms": round(term[-1]["appended_at_ms"] - t_send, 1) if term else None,
                "n_events": len(events),
                "n_text_lifecycle": len(text_life),
                "n_text_delta": len(text_deltas),
                "n_reason_delta": len(reason_deltas),
                "streaming": bool(text_life),
                "usage": ad.get("usage"),
                "latency_ms": ad.get("latency_ms"),
                "ttft_ms": ad.get("ttft_ms"),
                "asst_text_len": len(ad.get("text") or "") if isinstance(ad.get("text"), str) else None,
                "asst_reason_len": len(ad.get("reasoning") or "") if isinstance(ad.get("reasoning"), str) else None,
                "terminal_reason": (json.loads(term[-1]["data"]).get("reason") if term else None),
            }
            # ended 全文长度（快照）与 delta 累计（不含 ended）
            if text_ended:
                td = json.loads(text_ended[-1]["data"])
                d["text_ended_len"] = len(td.get("text") or "")
                d["text_ended_chunks"] = td.get("chunks")
            if reason_ended:
                rd = json.loads(reason_ended[-1]["data"])
                d["reason_ended_len"] = len(rd.get("text") or "")
            # 尾部冻结：最后一个 delta 与 ended 的时间差
            if text_deltas and text_ended:
                d["text_tail_gap_ms"] = round(
                    text_ended[-1]["appended_at_ms"] - text_deltas[-1]["appended_at_ms"], 1)
            if reason_deltas and reason_ended:
                d["reason_tail_gap_ms"] = round(
                    reason_ended[-1]["appended_at_ms"] - reason_deltas[-1]["appended_at_ms"], 1)
            out[kind].append(d)
    return out


def main():
    allres = {}
    for name, (rf, db) in RUNS.items():
        allres[name] = analyze_run(name, rf, db)
    summary = {}
    for name, r in allres.items():
        L, S = r["long"], r["short"]
        summary[name] = {
            "long": {
                "n": len(L),
                "first_ms": st([x["first_ms"] for x in L]),
                "total_ms": st([x["total_ms"] for x in L]),
                "n_events": st([x["n_events"] for x in L]),
                "n_text_lifecycle": st([x["n_text_lifecycle"] for x in L]),
                "streaming_ratio": "%d/%d" % (sum(1 for x in L if x["streaming"]), len(L)),
                "text_tail_gap_ms": st([x.get("text_tail_gap_ms") for x in L]),
                "reason_tail_gap_ms": st([x.get("reason_tail_gap_ms") for x in L]),
                "text_ended_len": st([x.get("text_ended_len") for x in L]),
                "asst_text_len": st([x.get("asst_text_len") for x in L]),
                "completion_tokens": st([(x.get("usage") or {}).get("completion_tokens") for x in L]),
                "reasoning_tokens": st([(x.get("usage") or {}).get("reasoning_tokens") for x in L]),
            },
            "short": {
                "n": len(S),
                "first_ms": st([x["first_ms"] for x in S]),
                "total_ms": st([x["total_ms"] for x in S]),
                "n_events": st([x["n_events"] for x in S]),
                "n_text_lifecycle": st([x["n_text_lifecycle"] for x in S]),
                "streaming_ratio": "%d/%d" % (sum(1 for x in S if x["streaming"]), len(S)),
                "text_ended_len": st([x.get("text_ended_len") for x in S]),
            },
        }
    # token/length 一致性（ON 下 ended 全文 == assistant.text 长度）
    consistency = {}
    for name, r in allres.items():
        pairs = [(x.get("text_ended_len"), x.get("asst_text_len")) for x in r["long"]]
        ok = all(a == b for a, b in pairs if a is not None and b is not None)
        rpairs = [(x.get("reason_ended_len"), x.get("asst_reason_len")) for x in r["long"]]
        rok = all((a is None and b in (0, None)) or a == b for a, b in rpairs)
        consistency[name] = {"text_ended_eq_asst": ok,
                             "reason_ended_eq_asst": rok,
                             "pairs_text": pairs,
                             "pairs_reason": rpairs}
    result = {"summary": summary, "consistency": consistency, "rows": allres}
    out = os.path.join(BASE, "analysis_iso.json")
    json.dump(result, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print("CONSISTENCY", json.dumps(consistency, ensure_ascii=False)[:1200])
    print("WROTE", out)


if __name__ == "__main__":
    main()
