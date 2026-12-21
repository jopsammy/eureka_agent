import sys, os, json, math, datetime
sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
ERR = ["无法连接", "fetch failed", "前往设置", "已按中断结算", "收到终态", "检查网络或代理设置"]
SEG = ["ensureReadyMs", "ensureModelMs", "providerFetchMs", "configReadMs",
       "sessionCreateMs", "waitConnectMs", "beforeHookMs", "sendPromptMs", "firstVisibleMainMs"]


def pct(vals, q):
    vals = [v for v in vals if isinstance(v, (int, float))]
    if not vals: return None
    v = sorted(vals)
    if len(v) == 1: return v[0]
    k = (len(v) - 1) * q; f = math.floor(k); c = math.ceil(k)
    return round(v[f] + (v[c] - v[f]) * (k - f), 2) if f != c else v[int(k)]


def summ(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return {"n": len(vals), "p50": pct(vals, .5), "p95": pct(vals, .95),
            "min": round(min(vals), 2) if vals else None, "max": round(max(vals), 2) if vals else None,
            "mean": round(sum(vals) / len(vals), 2) if vals else None}


def tail(t):
    return (t.get("end_state") or {}).get("tail") or ""


def errs(t):
    txt = (t.get("answer_tail") or "") + " " + (t.get("last_asst_tail") or "") + " " + tail(t)
    return [k for k in ERR if k in txt]


def seg_of(t, k):
    tr = (t.get("segments") or {}).get("trace") or {}
    fv = (t.get("segments") or {}).get("first_visible") or {}
    return fv.get(k) if k == "firstVisibleMainMs" else tr.get(k)


def blk(turns):
    return {
        "valid_n": len(turns),
        "first_answer_ms": summ([t["first_answer_ms"] for t in turns]),
        "first_think_ms": summ([t["first_think_ms"] for t in turns]),
        "first_think_present": sum(1 for t in turns if t.get("first_think_ms") is not None),
        "local_echo_ms": summ([t["local_echo_ms"] for t in turns]),
        "incremental_yes": sum(1 for t in turns if t.get("incremental")),
        "incremental_ratio": (round(sum(1 for t in turns if t.get("incremental")) / len(turns), 3) if turns else None),
        "grow_events": summ([t.get("grow_events") for t in turns]),
    }


ev = json.load(open(EVID, encoding="utf-8"))

def valid_cold(t):
    return bool(t.get("success")) and not errs(t) and t.get("first_answer_ms") is not None

def valid_warm(t):
    return (bool(t.get("success")) and not errs(t) and (t.get("grow_events") or 0) >= 1
            and not t.get("_is_cold_first") and t.get("first_answer_ms") is not None)

for t in ev["cold"] + ev["warm"]:
    t["error_hits"] = errs(t)
    if t in ev["cold"]:
        t["valid_answer"] = valid_cold(t)
    else:
        t["valid_answer"] = valid_warm(t)

cold_v = [t for t in ev["cold"] if t["valid_answer"]]
warm_all = ev["warm"]
warm_cf = [t for t in warm_all if t.get("_is_cold_first")]
warm_v = [t for t in warm_all if t["valid_answer"]]

wb = {"no_submit": 0, "interrupt_settled_15s": 0, "provider_fetch_failed": 0, "no_output": 0, "other": 0}
for t in warm_all:
    if t.get("_is_cold_first") or t["valid_answer"]:
        continue
    e = t.get("error_hits") or []
    if t.get("fail_fast") == "no_submit" or (t.get("local_echo_ms") is None and not t.get("send_registered")):
        wb["no_submit"] += 1
    elif "fetch failed" in e or "无法连接" in e:
        wb["provider_fetch_failed"] += 1
    elif "已按中断结算" in e or "收到终态" in e:
        wb["interrupt_settled_15s"] += 1
    elif t.get("fail_reason") == "no_output_60s":
        wb["no_output"] += 1
    else:
        wb["other"] += 1

cold_seg = {k: summ([seg_of(t, k) for t in cold_v]) for k in SEG}
cf_seg = {k: seg_of(warm_cf[0], k) for k in SEG} if warm_cf else None

# archived valid warm counts
arch_valid = 0
for run in ev.get("warm_partial_runs", []):
    for t in run:
        if not t.get("_is_cold_first") and t.get("success") and not errs(t) and (t.get("grow_events") or 0) >= 1:
            arch_valid += 1

ev["summary"] = {
    "cold": blk(cold_v),
    "warm": {
        "valid_n": len(warm_v), "attempts": len([t for t in warm_all if not t.get("_is_cold_first")]),
        "status": "BLOCKED",
        "first_answer_ms": blk(warm_v)["first_answer_ms"] if warm_v else {"n": 0, "p50": None, "p95": None},
        "first_think_ms": blk(warm_v)["first_think_ms"] if warm_v else {"n": 0},
        "local_echo_ms": blk(warm_v)["local_echo_ms"] if warm_v else {"n": 0},
        "incremental_ratio": blk(warm_v)["incremental_ratio"] if warm_v else None,
        "fail_breakdown": wb,
        "archived_runs_valid_warm_total": arch_valid,
    },
    "warm_cold_first_valid": bool(warm_cf and warm_cf[0].get("valid_answer")),
    "segments_cold": cold_seg,
    "segments_warm_cold_first": cf_seg,
    "segments_warm_rounds": "UNAVAILABLE: continuing-session sends emitted no 'Eureka invoke perf trace'",
    "F02R9B_available": False,
    "overall": "cold PASS (n=5 valid); warm BLOCKED (unable to reach n=10 valid due to env/build instability)",
}

ev["anomalies"] = {
    "warm_instability": {
        "symptoms": ["frequent no_submit: composer retained text (ta_val 26/31), Enter + [aria-label=发送] click ignored",
                     "submitted turns rendered interrupt cards: 收到终态（持续 15s 以上），已按中断结算",
                     "provider fetch-failed cards: 无法连接到服务器 / fetch failed / 前往设置",
                     "log: 'Failed to fetch kernel session messages fetch failed', 'Error listing models'"],
        "kernel_bridge": "ports 8770/23336/23334 listening; kernelChannel up (intermittent provider fetch failures)",
        "valid_warm_observed": "latest run n=1; an earlier window yielded 5 valid before instability; never reached n=10",
    },
    "innertext_gt0_counts_error_cards": "corrected: error/notice cards excluded via answer_tail/last_asst_tail keyword check",
    "dom_virtualization": "message list virtualized; answer candidate requires novel tailText (not seen before) to avoid stale re-insert; cold fresh sessions unaffected",
    "warm_segments_unavailable": "continuing-session path emitted no perf trace; per-round 9 segments only available for cold (new-session path)",
    "F02R9B": "absent from app.2026-12-01*.log",
}
ev["meta"]["reclassified_at"] = datetime.datetime.now().isoformat(timespec="seconds")
json.dump(ev, open(EVID, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(ev["summary"], ensure_ascii=False, indent=1))
print("archived_valid_warm_total", arch_valid)
