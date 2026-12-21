import sys, os, json, datetime
sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
SEG = ["ensureReadyMs", "ensureModelMs", "providerFetchMs", "configReadMs",
       "sessionCreateMs", "waitConnectMs", "beforeHookMs", "sendPromptMs", "firstVisibleMainMs"]

ev = json.load(open(EVID, encoding="utf-8"))

# fix warm_1 classification: composer never submitted
for t in ev["warm"]:
    if not t.get("success") and t.get("local_echo_ms") is None and not t.get("send_registered"):
        t["fail_reason"] = "no_submit"
        t["fail_detail"] = "composer retained text (ta_val!=0), Enter + send-icon click did not submit; no user echo"

# warm cold-first segments (new-session path DID emit trace)
cf = [t for t in ev["warm"] if t.get("_is_cold_first")]
ev["summary"]["segments_warm_cold_first"] = (cf[0].get("segments") if cf else None)

# counts of thinking presence
cold_ok = [t for t in ev["cold"] if t.get("success")]
warm_ok = [t for t in ev["warm"] if t.get("success") and not t.get("_is_cold_first")]

ev["meta"]["detection_method"] = ("Recorder (MutationObserver) on .message nodes; first_answer = first new assistant node whose text "
    "excluding descendant thinking blocks becomes >0 (page clock - t_send); first_think = first visible thinking/reasoning/details "
    "element with text>0 created after send; 100ms poll")
ev["meta"]["notes"] = ("read-only GUI measurement after code changes; no code edits / no dev-kernel-bridge restart / no process kill; "
    "varied prompts rotated to avoid self-convergence; send uses Enter only, fallback clicks the explicit [aria-label=发送] icon.")

ev["anomalies"] = {
    "warm_failed_attempts": {"n": len([t for t in ev["warm"] if not t.get("success")]),
                             "detail": [{"tag": t["tag"], "reason": t.get("fail_reason")} for t in ev["warm"] if not t.get("success")]},
    "warm_no_thinking_block": {"n_warm_with_think": sum(1 for t in warm_ok if t.get("first_think_ms") is not None),
                               "note": "warm continuing-session turns rendered answer with NO thinking/reasoning block (first_think n=0); "
                                       "only fresh-session (cold) first turns and the warm session's cold-first produced thinking blocks."},
    "warm_non_incremental_render": {"incremental_yes": sum(1 for t in warm_ok if t.get("incremental")),
                                    "note": "warm continuing-session answers appeared as a single full render (growEvents=0); "
                                            "cold first turns grew incrementally (incl. thinking-panel expansion)."},
    "warm_segments_unavailable": "Eureka invoke perf trace emitted only on new-session path; warm continuing-session sends emitted no trace, so per-round 9-segment values are unavailable for warm rounds (cold available).",
    "F02R9B": "absent from app.2026-12-01*.log during run",
    "cold_one_turn_no_thinking": "cold attempt #3 prompt produced no thinking block (normal variation)"
}

# final segment table with cold + warm cold-first
rows = []
for t in cold_ok:
    tr = (t.get("segments") or {}).get("trace") or {}
    fv = (t.get("segments") or {}).get("first_visible") or {}
    rows.append({"tag": t["tag"], "phase": "cold", **{k: (fv.get(k) if k == "firstVisibleMainMs" else tr.get(k)) for k in SEG},
                 "trace_ts": tr.get("timestamp")})
if cf:
    tr = (cf[0].get("segments") or {}).get("trace") or {}
    fv = (cf[0].get("segments") or {}).get("first_visible") or {}
    rows.append({"tag": cf[0]["tag"], "phase": "warm_cold_first",
                 **{k: (fv.get(k) if k == "firstVisibleMainMs" else tr.get(k)) for k in SEG},
                 "trace_ts": tr.get("timestamp")})
ev["segment_table"] = rows

ev["meta"]["finalized_at"] = datetime.datetime.now().isoformat(timespec="seconds")
json.dump(ev, open(EVID, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"anomalies": ev["anomalies"], "n_seg_rows": len(rows)}, ensure_ascii=False, indent=1))
