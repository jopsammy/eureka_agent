import sys, os, json, math, datetime
sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
ERR = ["无法连接", "fetch failed", "前往设置", "已按中断结算", "收到终态", "检查网络或代理设置"]
SEG = ["ensureReadyMs", "ensureModelMs", "providerFetchMs", "configReadMs",
       "sessionCreateMs", "waitConnectMs", "beforeHookMs", "sendPromptMs", "firstVisibleMainMs"]


def pct(vals, q):
    vals = [v for v in vals if isinstance(v, (int, float))]
    if not vals:
        return None
    v = sorted(vals)
    if len(v) == 1:
        return v[0]
    k = (len(v) - 1) * q; f = math.floor(k); c = math.ceil(k)
    return round(v[f] + (v[c] - v[f]) * (k - f), 2) if f != c else v[int(k)]


def summ(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return {"n": len(vals), "p50": pct(vals, .5), "p95": pct(vals, .95),
            "min": round(min(vals), 2) if vals else None, "max": round(max(vals), 2) if vals else None,
            "mean": round(sum(vals) / len(vals), 2) if vals else None}


def err_of(t):
    txt = (t.get("end_state") or {}).get("tail") or ""
    hits = [k for k in ERR if k in txt]
    return hits


def seg_of(t, k):
    tr = (t.get("segments") or {}).get("trace") or {}
    fv = (t.get("segments") or {}).get("first_visible") or {}
    return fv.get(k) if k == "firstVisibleMainMs" else tr.get(k)


def block(turns):
    return {
        "valid_n": len(turns),
        "first_answer_ms": summ([t["first_answer_ms"] for t in turns]),
        "first_answer_raw_ms": summ([t["first_answer_raw_ms"] for t in turns]),
        "first_think_ms": summ([t["first_think_ms"] for t in turns]),
        "first_think_present": sum(1 for t in turns if t.get("first_think_ms") is not None),
        "local_echo_ms": summ([t["local_echo_ms"] for t in turns]),
        "incremental_yes": sum(1 for t in turns if t.get("incremental")),
        "incremental_ratio": (round(sum(1 for t in turns if t.get("incremental")) / len(turns), 3) if turns else None),
        "grow_events": summ([t.get("grow_events") for t in turns]),
    }


ev = json.load(open(EVID, encoding="utf-8"))
# classify every turn
for t in ev["cold"] + ev["warm"]:
    hits = err_of(t)
    t["error_hits"] = hits
    t["is_error_card"] = bool(hits)
    t["valid_answer"] = bool(t.get("success") and not hits and (t.get("local_echo_ms") is not None or t.get("send_registered")))

cold_valid = [t for t in ev["cold"] if t.get("valid_answer")]
warm_all = ev["warm"]
warm_cf = [t for t in warm_all if t.get("_is_cold_first")]
warm_valid = [t for t in warm_all if t.get("valid_answer") and not t.get("_is_cold_first")]

# early cold-safe subset (first 5 cold were captured while provider healthy)
cold_note = "cold turns captured ~22:03 when provider healthy; tails contain Tokens / 已深度思考"

warm_fail_detail = []
for t in warm_all:
    if t.get("_is_cold_first"):
        continue
    if t.get("valid_answer"):
        continue
    if t.get("local_echo_ms") is None and not t.get("send_registered"):
        r = "no_submit"
    elif "fetch failed" in (t.get("error_hits") or []):
        r = "provider_fetch_failed"
    elif any(k in (t.get("error_hits") or []) for k in ["已按中断结算", "收到终态"]):
        r = "interrupt_settled_15s"
    else:
        r = t.get("fail_reason")
    warm_fail_detail.append({"tag": t["tag"], "reason": r, "error_hits": t.get("error_hits"), "local_echo": t.get("local_echo_ms")})

# segments: cold valid only; warm cold-first reference
cold_seg = {k: summ([seg_of(t, k) for t in cold_valid]) for k in SEG}
cf_seg = None
if warm_cf:
    cf_seg = {k: seg_of(warm_cf[0], k) for k in SEG}

ev["summary"] = {
    "cold": block(cold_valid),
    "warm": {
        "valid_n": len(warm_valid),
        "attempts": len([t for t in warm_all if not t.get("_is_cold_first")]),
        "status": ("BLOCKED" if len(warm_valid) < 10 else "OK"),
        "first_answer_ms": block(warm_valid)["first_answer_ms"] if warm_valid else {"n": 0, "p50": None, "p95": None},
        "first_think_ms": block(warm_valid)["first_think_ms"] if warm_valid else {"n": 0, "p50": None, "p95": None},
        "local_echo_ms": block(warm_valid)["local_echo_ms"] if warm_valid else {"n": 0, "p50": None},
        "incremental": block(warm_valid)["incremental_ratio"] if warm_valid else None,
        "fail_breakdown": {
            "no_submit": sum(1 for d in warm_fail_detail if d["reason"] == "no_submit"),
            "provider_fetch_failed": sum(1 for d in warm_fail_detail if d["reason"] == "provider_fetch_failed"),
            "interrupt_settled_15s": sum(1 for d in warm_fail_detail if d["reason"] == "interrupt_settled_15s"),
        },
        "fail_detail": warm_fail_detail,
    },
    "warm_cold_first_valid": bool(warm_cf and warm_cf[0].get("valid_answer")),
    "segments_cold": cold_seg,
    "segments_warm_cold_first": cf_seg,
    "segments_warm_rounds": "UNAVAILABLE: continuing-session sends emitted no 'Eureka invoke perf trace'",
    "F02R9B_available": False,
}

ev["anomalies"] = {
    "after_provider_outage": {
        "window": "cold ok ~22:03; warm attempts 22:04-22:05 then re-probe 22:10 all failed",
        "symptoms": ["2x interrupt settled after 15s", "8x fetch failed (无法连接到服务器/检查网络或代理)"],
        "bridge_port_8770_listening": True, "kernel_port_23336_listening": True,
        "note": "kernel submission trace present for failing cold re-probe (22:10:43) but assistant rendered provider fetch-failed card => failure at provider/model fetch stage, not UI send",
    },
    "innertext_gt0_counts_error_cards": "baseline method flaw (counts error/notice cards as 'answer'); reclassified via error keywords in message tail",
    "warm_continuing_session_render": "before outage, warm continuing turns rendered as single non-incremental full render with no thinking block; cold fresh turns incremental + thinking block",
    "warm_segments_unavailable": "continuing-session path emitted no perf trace",
}
ev["meta"]["reclassified_at"] = datetime.datetime.now().isoformat(timespec="seconds")
ev["meta"]["detection_method"] = ("recorder MutationObserver on .message nodes; first_answer = first new assistant node with non-thinking text>0; "
    "error cards (fetch failed / 已按中断结算) excluded from valid samples via tail keyword check")
json.dump(ev, open(EVID, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(ev["summary"], ensure_ascii=False, indent=1))
