# -*- coding: utf-8 -*-
"""L-P 聚合：把各档 gen/direct/materialize/http 结果汇总为 bench.json + samples.jsonl。"""
from __future__ import annotations

import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
SCALES = [10000, 100000, 1000000]


def load(name):
    p = os.path.join(BASE, name)
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main():
    bench = {"meta": {
        "role": "L-P 投影/性能增长",
        "campaign": "eureka longrun soak wave1a",
        "disclaimer": "隔离实验；EUREKA_COLD_CONSUMER=0（HTTP 段）；非正式 MDLT 证据",
        "sessions_per_scale": 1100,
        "chmod": "event-only 副本；rm_* 由 projector 派生",
        "note": "事件在 ~1100 会话内累积（长会话形态），非会话数爆炸",
    }, "scales": {}}
    samples = []

    for s in SCALES:
        gen = load(os.path.join("db", "s%d" % s, "gen_meta.json"))
        direct = load("direct_%d.json" % s)
        mat = load("materialize_%d.json" % s)
        http = load("http_%d.json" % s)

        row = {"scale": s}
        if gen:
            row["event_count"] = gen.get("actual_events")
            row["turns_per_session"] = gen.get("turns_per_session")
            row["gen_db_bytes"] = gen.get("db_bytes")
            row["gen_seconds"] = gen.get("gen_seconds")
        if direct:
            row["catch_up"] = {
                "status": direct.get("status"),
                "cold_ms": (direct.get("cold_catch_up") or {}).get("ms"),
                "cold_rss_delta_mb": (direct.get("cold_catch_up") or {}).get("rss_delta_mb"),
                "cold_peak_rss_mb": (direct.get("cold_catch_up") or {}).get("peak_rss_mb"),
                "noop_ms": (direct.get("noop_catch_up") or {}).get("ms"),
                "noop_peak_rss_mb": (direct.get("noop_catch_up") or {}).get("peak_rss_mb"),
                "ledger_sig_ms": (direct.get("ledger_signature") or {}).get("ms"),
                "peak_rss_mb": direct.get("peak_rss_mb"),
                "wal_after_cold": (direct.get("sizes_after_cold") or {}).get("wal_bytes"),
                "wal_checkpoint": direct.get("wal_checkpoint_truncate"),
                "wal_after_checkpoint": (direct.get("sizes_after_checkpoint") or {}).get("wal_bytes"),
                "aborted_phase": direct.get("phase") if direct.get("status") == "aborted_rss" else None,
            }
        if mat:
            row["materialize_only"] = mat
        if http:
            row["http"] = {
                "status": http.get("status"),
                "port": http.get("port"),
                "healthz_cold": (http.get("summary") or {}).get("healthz_cold"),
                "healthz_warm": (http.get("summary") or {}).get("healthz_warm"),
                "session_status": (http.get("summary") or {}).get("status"),
                "session_list": (http.get("summary") or {}).get("list"),
                "server_rss_peak_mb": (http.get("rss") or {}).get("peak_mb"),
                "server_rss_killed": (http.get("rss") or {}).get("killed"),
                "port_still_listening": (http.get("cleanup") or {}).get("port_still_listening"),
            }
            # 展平样本
            for ep, arr in (http.get("measurements") or {}).items():
                for smp in arr:
                    samples.append({"scale": s, "endpoint": ep,
                                    "round": smp.get("round"), "ms": smp.get("ms"),
                                    "status": smp.get("status"), "timeout": smp.get("timeout"),
                                    "error": smp.get("error"),
                                    "server_rss_mb": smp.get("server_rss_mb")})
        bench["scales"][str(s)] = row

    bench["probe_h13_h36_h37"] = load("probe_h_h36.json")

    with open(os.path.join(BASE, "bench.json"), "w", encoding="utf-8") as fh:
        json.dump(bench, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(BASE, "samples.jsonl"), "w", encoding="utf-8") as fh:
        for smp in samples:
            fh.write(json.dumps(smp, ensure_ascii=False) + "\n")
    print("bench.json + samples.jsonl written; scales=%s samples=%d" % (
        list(bench["scales"].keys()), len(samples)))


if __name__ == "__main__":
    main()
