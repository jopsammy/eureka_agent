#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总：读 run JSON + 核 truth DB（只读）的事件 appended_at_ms，做逐跳归因。"""
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "run-baseline_20261201")
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
TEXT_TYPES = ("part.text", "part.text.started", "part.text.delta", "part.text.ended")


def pct(vals, p):
    s = sorted(v for v in vals if v is not None)
    if not s:
        return None
    if len(s) == 1:
        return float(s[0])
    k = (len(s) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return float(s[f]) if f == c else float(s[f] + (s[c] - s[f]) * (k - f))


def st(vals):
    s = [v for v in vals if v is not None]
    if not s:
        return None
    return {"n": len(s), "p50": round(pct(s, 50), 1), "p95": round(pct(s, 95), 1),
            "mean": round(sum(s) / len(s), 1), "min": round(min(s), 1), "max": round(max(s), 1)}


def load_events(conn, sid):
    cur = conn.cursor()
    rows = cur.execute("select seq,type,data,appended_at_ms from event where aggregate_id=? order by seq",
                       (sid,)).fetchall()
    ev = []
    for seq, typ, data, ts in rows:
        try:
            d = json.loads(data) if data else {}
        except Exception:
            d = {}
        ev.append({"seq": seq, "type": typ, "data": d, "ts": ts})
    return ev


def derive(row, ev, t_send):
    def first(typ):
        for e in ev:
            if e["type"] == typ:
                return e
        return None

    u = first("message.user")
    a = None
    for e in ev:
        if e["type"] == "message.assistant":
            a = e
    texts = [e for e in ev if e["type"] in TEXT_TYPES]
    reasoning = [e for e in ev if e["type"] in ("part.reasoning", "part.reasoning.started",
                                                "part.reasoning.delta", "part.reasoning.ended")]
    term = None
    for e in ev:
        if e["type"] == "session.terminal":
            term = e
    started = any(e["type"] == "part.text.started" for e in ev)
    delta = any(e["type"] == "part.text.delta" for e in ev)
    adata = (a or {}).get("data", {}) or {}
    outp = {
        "session_id": row.get("session_id"),
        "delta_frames": bool(started or delta),
        "has_started": started, "has_delta": delta,
        "n_text_events": len(texts),
        "user_ms": round(u["ts"] - t_send, 1) if u else None,
        "assistant_ms": round(a["ts"] - t_send, 1) if a else None,
        "reasoning_ms": round(reasoning[0]["ts"] - t_send, 1) if reasoning else None,
        "first_text_ms": round(texts[0]["ts"] - t_send, 1) if texts else None,
        "last_text_ms": round(texts[-1]["ts"] - t_send, 1) if texts else None,
        "terminal_ms": round(term["ts"] - t_send, 1) if term else None,
        "client_terminal_ms": row.get("t_terminal_client_ms"),
        "model_ttft_ms": adata.get("ttft_ms"),
        "model_latency_ms": adata.get("latency_ms"),
        "model_chunks": adata.get("chunks"),
        "model_stream": adata.get("stream"),
        "prompt_tokens": (adata.get("usage") or {}).get("prompt_tokens"),
        "completion_tokens": (adata.get("usage") or {}).get("completion_tokens"),
        "reasoning_tokens": (adata.get("usage") or {}).get("reasoning_tokens"),
        "text_len": len(adata.get("text") or ""),
        "terminal_reason": ((term or {}).get("data") or {}).get("cause") if term else None,
        "terminal_error": ((term or {}).get("data") or {}).get("error_code") if term else None,
    }
    # 分段
    if outp["assistant_ms"] is not None and outp["model_latency_ms"] is not None and u:
        model_start = outp["assistant_ms"] - outp["model_latency_ms"]
        outp["assembly_ms"] = round(model_start - outp["user_ms"], 1)
    if outp["first_text_ms"] is not None and outp["assistant_ms"] is not None:
        outp["append_ms"] = round(outp["first_text_ms"] - outp["assistant_ms"], 1)
    if outp["terminal_ms"] is not None and outp["last_text_ms"] is not None:
        outp["terminal_gap_ms"] = round(outp["terminal_ms"] - outp["last_text_ms"], 1)
    return outp


def main():
    conn = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
    result = {}
    for name in ("kernel", "bridge"):
        path = os.path.join(RUN, name + ".json")
        d = json.load(open(path, encoding="utf-8"))
        derived = []
        for row in d["rows"]:
            sid = row.get("session_id")
            if not sid:
                continue
            t_send = row.get("t_send_epoch_ms")
            ev = load_events(conn, sid)
            derived.append(derive(row, ev, t_send))
        result[name] = {"rows": derived, "raw_summary": d.get("summary")}
    conn.close()
    # 汇总
    for name in ("kernel", "bridge"):
        rows = result[name]["rows"]
        ok = [r for r in rows if r.get("terminal_reason") not in ("failed", "model_timeout")]
        agg = {}
        for k in ("user_ms", "assembly_ms", "model_ttft_ms", "model_latency_ms",
                  "append_ms", "first_text_ms", "last_text_ms", "terminal_ms",
                  "terminal_gap_ms", "client_terminal_ms", "prompt_tokens",
                  "completion_tokens", "reasoning_tokens", "text_len"):
            agg[k] = st([r.get(k) for r in ok])
        result[name]["agg_ok"] = agg
        result[name]["n_ok"] = len(ok)
        result[name]["n_total"] = len(rows)
        result[name]["delta_any"] = any(r.get("delta_frames") for r in ok)
    # direct
    dd = json.load(open(os.path.join(RUN, "direct.json"), encoding="utf-8"))
    result["direct"] = dd
    out = os.path.join(RUN, "analysis.json")
    json.dump(result, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("WROTE", out)
    for name in ("kernel", "bridge"):
        print("\n==", name, "n_ok", result[name]["n_ok"], "/", result[name]["n_total"],
              "delta_any", result[name]["delta_any"])
        for k, v in result[name]["agg_ok"].items():
            print("  %-20s %s" % (k, json.dumps(v, ensure_ascii=False)))
        for r in result[name]["rows"]:
            if r.get("terminal_reason") in ("failed", "model_timeout"):
                print("  [FAILED]", r["session_id"], r.get("terminal_reason"), r.get("terminal_error"))


if __name__ == "__main__":
    main()
