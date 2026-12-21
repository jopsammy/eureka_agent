import json
p=r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafT\run-tool\leafT_tool.json"
d=json.load(open(p,encoding="utf-8"))
for key in ("tool_rows","tool_slow_rows"):
    for r in d.get(key,[]):
        print("=====",key,"i=",r.get("i"),"sid=",r.get("session_id"))
        print("  exec_seg_ms",r.get("exec_seg_ms"),"deliver_result",r.get("deliver_tool_result_ms"),
              "deliver_call",r.get("deliver_tool_call_ms"),"deliver_a2",r.get("deliver_turn2_assistant_ms"))
        print("  client_toolcall_seen_before_result_append_ms",r.get("client_toolcall_seen_before_result_append_ms"),
              "gap_call_result_recv",r.get("client_gap_call_to_result_recv_ms"))
        for f in r.get("timeline",[]):
            print("    seq=%s %-22s app_rel=%-9s recv_lag=%s"%(f.get("seq"),f.get("type"),f.get("app_rel"),f.get("recv_lag")))
