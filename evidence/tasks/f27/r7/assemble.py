import json, datetime, os, statistics

R=r"d:/eureka_agent/test_reports/f27/r7"
def load(n):
    with open(os.path.join(R,n),encoding="utf-8") as f: return json.load(f)

api=load("speed_baseline.json")
deleg=load("_db_delegation_full.json")
frames=load("_db_terminate_frames.json")
bg=load("_bg_truncation.json")

def pct(vals,p):
    if not vals: return None
    s=sorted(vals)
    if len(s)==1: return s[0]
    k=(len(s)-1)*p; lo=int(k); hi=min(lo+1,len(s)-1); f=k-lo
    return round(s[lo]+(s[hi]-s[lo])*f,2)
def stats(v):
    return {"n":len(v),"p50":pct(v,.5),"p95":pct(v,.95),"max":max(v) if v else None,"min":min(v) if v else None}

bgpairs=bg["all_pairs_data"]
# human-terminated child sessions
human=[f for f in frames if (f.get("terminal") or {}).get("confirmedAt") and f.get("child_session")]
human_sessions={f["child_session"] for f in human}
# background pairs = cancel->abort whose session is NOT a human-terminated child
bg_only=[p for p in bgpairs if p["session"] not in human_sessions]
bg_deltas=[p["delta_ms"] for p in bg_only]

ter_cases=[]
for f in human:
    term=f["terminal"]
    cms=f["terminal_confirmedAt_ms"]
    # match log pair for this session near confirmed (window -2s..+60s)
    best=None
    for p in bgpairs:
        if p["session"]!=f["child_session"]: continue
        c=datetime.datetime.fromisoformat(p["cancel_utc"]).timestamp()*1000
        a=datetime.datetime.fromisoformat(p["aborted_utc"]).timestamp()*1000
        if -2000 <= (c-cms) <= 60000:
            if best is None or abs(c-cms) < abs(best["cancel_ms"]-cms):
                best={"cancel_ms":c,"abort_ms":a,"src":p}
    endms=None
    if f.get("state_time_end"):
        endms=int(datetime.datetime.fromisoformat(f["state_time_end"]).timestamp()*1000)
    rec={"child_session":f["child_session"],"frame":term.get("frameId"),"cause":term.get("cause"),
         "note":term.get("note"),"confirmed_at":f["terminal_confirmedAt_iso_local"],
         "request_to_confirmed_ms":None,
         "confirmed_to_core_cancel_ms": (best["cancel_ms"]-cms) if best else None,
         "core_cancel_to_abort_ms": (best["abort_ms"]-best["cancel_ms"]) if best else None,
         "confirmed_to_abort_ms": (best["abort_ms"]-cms) if best else None,
         "confirmed_to_db_end_ms": (endms-cms) if endms else None}
    ter_cases.append(rec)
ter_cases=[t for t in ter_cases if t["confirmed_to_abort_ms"] is not None]

c2c=[t["confirmed_to_core_cancel_ms"] for t in ter_cases if t["confirmed_to_core_cancel_ms"] is not None]
cab=[t["core_cancel_to_abort_ms"] for t in ter_cases if t["core_cancel_to_abort_ms"] is not None]
c2a=[t["confirmed_to_abort_ms"] for t in ter_cases if t["confirmed_to_abort_ms"] is not None]
c2e=[t["confirmed_to_db_end_ms"] for t in ter_cases if t["confirmed_to_db_end_ms"] is not None]

# specific R6 live case
r6=[t for t in ter_cases if t["frame"]=="trm_227959c9-db1a-47a3-a2e0-482824ca657c"]

api_k=api["kernel_session_api"]; api_b=api["bridge_healthz"]
ag=deleg["aggregates"]
def ratio(v, base): return round(v/base,3) if (v and base) else None

summary={
 "api_kernel_session_p50_ms":api_k["p50_ms"],
 "api_bridge_healthz_p50_ms":api_b["p50_ms"],
 "delegation_spawn_firstrow_p50_ms":ag["first_response_firstrow_ms"]["p50"],
 "delegation_spawn_first_assistant_p50_ms":ag["first_response_assistant_ms"]["p50"],
 "delegation_parent_msg_to_child_p50_ms":ag["d_parenttask_to_child_ms"]["p50"],
 "delegation_root_to_child_p50_ms":ag["d_root_to_child_ms"]["p50"],
 "first_assistant_gen_p50_ms":ag["assistant_gen_ms"]["p50"],
 "exec_span_p50_ms":ag["exec_span_ms"]["p50"],
 "terminate_confirmed_to_abort_p50_ms":pct(c2a,.5),
 "terminate_confirmed_to_dbend_p50_ms":pct(c2e,.5),
 "bg_truncation_cancel_to_abort_p50_ms":pct(bg_deltas,.5),
 "ratios_vs_api_kernel_session":{
   "delegation_spawn_firstrow":ratio(ag["first_response_firstrow_ms"]["p50"],api_k["p50_ms"]),
   "delegation_first_assistant":ratio(ag["first_response_assistant_ms"]["p50"],api_k["p50_ms"]),
   "terminate_confirmed_to_abort":ratio(pct(c2a,.5),api_k["p50_ms"]),
   "bg_truncation_cancel_to_abort":ratio(pct(bg_deltas,.5),api_k["p50_ms"]),
 },
}

out={
 "measured_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
 "environment":{"dev":"5173/9333/23333","kernel":"4096","bridge":"8770","restarted_dev":False,"touched_shared_core_or_bridge":False},
 "1_api_baseline":{
   "kernel_session_api":api_k,
   "bridge_healthz":api_b,
   "selfcheck":{"kernel_status_present":api_k["selfcheck_http_status_present"],"kernel_ok":api_k["ok_count"],
                "bridge_status_present":api_b["selfcheck_http_status_present"],"bridge_ok":api_b["ok_count"]},
   "note":"15 GETs each, 3s timeout; samples in this file"
 },
 "2_delegation_baseline":{
   "selfcheck":deleg["selfcheck"],
   "aggregates_ms":ag,
   "metric_notes":{
     "d_root_to_child_ms":"root session.created -> child session.created (REQUESTED definition; includes user think time / long-lived root age, NOT pure spawn latency)",
     "d_parenttask_to_child_ms":"parent assistant message containing task call .created -> child.created (includes model generation time before tool emission)",
     "first_response_firstrow_ms":"child.created -> first message/part row (session provisioning + initial prompt write)",
     "first_response_assistant_ms":"child.created -> first assistant message row created (first model turn begins)",
     "first_assistant_text_ms":"child.created -> first assistant text part (after model/tool work; n<40)",
     "assistant_gen_ms":"first assistant message created -> completed (model generation span)",
     "exec_span_ms":"first message/part -> last part (execution span)"
   },
   "details":deleg["details"]
 },
 "3_terminate_latency":{
   "selfcheck":{"human_terminate_frames_total":len(human),"cases_with_log_cancel_abort_pair":len(ter_cases),
                "db_cancel_frames_total":len(frames),"log_cancel_lines":bg["selfcheck"]["cancel_lines"],
                "log_aborted_lines":bg["selfcheck"]["aborted_process_lines"]},
   "cases":ter_cases,
   "aggregate_ms":{"confirmed_to_core_cancel":stats(c2c),"core_cancel_to_abort":stats(cab),
                   "confirmed_to_abort":stats(c2a),"confirmed_to_db_end":stats(c2e)},
   "r6_live_case":r6[0] if r6 else None,
   "request_to_confirmed":"不可判定 — 无请求(点击/调用)时间戳；现有最早证据为 terminal.confirmedAt（治理确认时刻）。缺: terminate 请求发起时刻",
   "sources_checked":{"governance_terminate_live_r6.json":"有 at(案例起点) 与 confirmed 相关描述，无请求时刻",
       "U1_events.jsonl":"terminate 关键词 0 命中","submission_events.jsonl":"terminate 关键词 0 命中",
       "opencode.log":"无 terminate 帧记录；仅有 cancel/Aborted 行"}
 },
 "4_background_truncation":{
   "definition":"opencode.log 中 message=cancel 行 -> 同 run+session 的 process error=Aborted 行；排除 human-terminated 子会话",
   "selfcheck":{"total_cancel_abort_pairs":bg["all_pairs"],"excluded_stale_pairing_gt60s":bg["excluded_stale_pairing_ms_gt_60000"],
                "human_terminate_sessions_excluded":len(human_sessions),"background_pairs_used":len(bg_only),
                "total_lines_scanned":bg["total_lines_scanned"]},
   "aggregate_ms":stats(bg_deltas),
   "all_pair_aggregate_ms":bg["recent_since_2026_10_01"],
   "samples_last40":bg["recent_samples"],
   "note":"cancel 行=核内取消动作发起；Aborted 行=该轮处理终止。这是请求(取消已发起)->终态的真实时间。"
 },
 "5_conclusion":summary
}
with open(os.path.join(R,"speed_baseline.json"),"w",encoding="utf-8") as f:
    json.dump(out,f,ensure_ascii=False,indent=2)
print(json.dumps(out["5_conclusion"],ensure_ascii=False,indent=2))
print("terminate cases:",len(ter_cases),"r6:",json.dumps(r6[0] if r6 else None,ensure_ascii=False))
print("bg only:",json.dumps(stats(bg_deltas),ensure_ascii=False))
print("terminate agg:",json.dumps(out["3_terminate_latency"]["aggregate_ms"],ensure_ascii=False))
