import sys, os, json, math, datetime
sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
SEG = ["ensureReadyMs", "ensureModelMs", "providerFetchMs", "configReadMs",
       "sessionCreateMs", "waitConnectMs", "beforeHookMs", "sendPromptMs"]


def pct(vals, q):
    vals = [v for v in vals if isinstance(v, (int, float))]
    if not vals:
        return None
    v = sorted(vals)
    if len(v) == 1:
        return v[0]
    k = (len(v) - 1) * q
    f = math.floor(k); c = math.ceil(k)
    return round(v[f] + (v[c] - v[f]) * (k - f), 2) if f != c else v[int(k)]


def summ(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return {"n": len(vals), "p50": pct(vals, .5), "p95": pct(vals, .95),
            "min": round(min(vals), 2) if vals else None,
            "max": round(max(vals), 2) if vals else None,
            "mean": round(sum(vals) / len(vals), 2) if vals else None}


def collections(ev):
    cold_ok = [t for t in ev["cold"] if t.get("success")]
    warm_all = ev["warm"]
    warm_ok = [t for t in warm_all if t.get("success") and not t.get("_is_cold_first")]
    warm_fail = [t for t in warm_all if not t.get("success")]
    return cold_ok, warm_ok, warm_fail


def seg_values(turn, key):
    tr = turn.get("segments", {}).get("trace") or {}
    if key == "firstVisibleMainMs":
        fv = turn.get("segments", {}).get("first_visible") or {}
        return fv.get("firstVisibleMainMs")
    return tr.get(key)


def main():
    ev = json.load(open(EVID, encoding="utf-8"))
    cold_ok, warm_ok, warm_fail = collections(ev)

    def block(turns):
        return {
            "n": len(turns),
            "first_answer_ms": summ([t["first_answer_ms"] for t in turns]),
            "first_answer_raw_ms": summ([t["first_answer_raw_ms"] for t in turns]),
            "first_think_ms": summ([t["first_think_ms"] for t in turns]),
            "first_think_n_present": sum(1 for t in turns if t.get("first_think_ms") is not None),
            "local_echo_ms": summ([t["local_echo_ms"] for t in turns]),
            "incremental_yes": sum(1 for t in turns if t.get("incremental")),
            "incremental_ratio": (round(sum(1 for t in turns if t.get("incremental")) / len(turns), 3) if turns else None),
            "grow_events": summ([t.get("grow_events") for t in turns]),
        }

    cold_blk = block(cold_ok)
    warm_blk = block(warm_ok)

    # segments across cold_ok + warm_ok (+ cold_first of warm session? include as it is a real submission; mark separately)
    all_turns = cold_ok + warm_ok
    seg_summary = {}
    for k in SEG + ["firstVisibleMainMs"]:
        seg_summary[k] = summ([seg_values(t, k) for t in all_turns])
    cold_seg = {k: summ([seg_values(t, k) for t in cold_ok]) for k in SEG + ["firstVisibleMainMs"]}
    warm_seg = {k: summ([seg_values(t, k) for t in warm_ok]) for k in SEG + ["firstVisibleMainMs"]}

    fails = []
    for t in ev["cold"]:
        if not t.get("success"):
            fails.append({"phase": "cold", "tag": t["tag"], "reason": t.get("fail_reason")})
    for t in warm_fail:
        fails.append({"phase": "warm", "tag": t["tag"], "reason": t.get("fail_reason"),
                      "first_think": t.get("first_think_ms"), "elapsed": t.get("elapsed_s")})

    ev["summary"] = {
        "cold": cold_blk,
        "warm": warm_blk,
        "failed": {"n": len(fails), "detail": fails},
        "segments_all": seg_summary,
        "segments_cold": cold_seg,
        "segments_warm": warm_seg,
        "seg_note": "segments parsed from app.2026-12-01*.log per-turn delta (Eureka invoke perf trace / first visible trace); F02R9B absent",
        "F02R9B_available": False,
    }
    # per-turn segment table
    ev["segment_table"] = [{
        "tag": t["tag"], "phase": ("cold" if t in cold_ok else "warm"),
        "cherry": (t.get("segments", {}) or {}).get("cherry"),
        **{k: seg_values(t, k) for k in SEG + ["firstVisibleMainMs"]},
        "trace_ts": (t.get("segments", {}).get("trace") or {}).get("timestamp"),
    } for t in all_turns]
    ev["meta"]["postprocessed_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    json.dump(ev, open(EVID, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ev["summary"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
