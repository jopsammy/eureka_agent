p=r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafT\leafT_probe.py"
c=open(p,encoding="utf-8").read()

# 1) add wait_core_alive after core_alive
anchor='''def safe_run(prompt, deadline_mono, run_timeout_s):'''
helper='''def wait_core_alive(max_wait_s=45.0, deadline_mono=None):
    tw = time.monotonic()
    while time.monotonic() - tw < max_wait_s:
        if deadline_mono is not None and time.monotonic() > deadline_mono:
            return False
        if core_alive():
            return True
        time.sleep(2.0)
    return core_alive()


'''
if 'def wait_core_alive' not in c:
    c=c.replace(anchor, helper+anchor, 1)

old_tool='''    if args.mode in ("smoke", "tool", "all"):
        n = 1 if args.mode == "smoke" else args.n_tool
        for i in range(n):
            if time.monotonic() > deadline or avail_mb() < 6144 or not core_alive():
                tool_rows.append({"i": i, "aborted": "deadline_avail_or_core_down"}); break
            rec = safe_run(PROMPT_TOOL_FAST, deadline, args.run_timeout_s)
            rec["i"] = i
            if rec.get("session_id"):
                t_send = rec.get("t_send_epoch_ms") or rec.get("_t_send0")
                parsed = parse_turn(rec, rec.get("t_send_epoch_ms"))
                parsed.update({k: rec.get(k) for k in
                               ("got_terminal", "sse_err", "n_db_frames", "live_frame_types", "prompt_status")})
                tool_rows.append(parsed)
            else:
                tool_rows.append({"i": i, "aborted": rec.get("aborted"), "sse_err": rec.get("sse_err"), "error": rec.get("error")})
            pr = tool_rows[-1]
            print("[tool %d] a1=%s tc=%s exec=%s a2=%s term=%s frames=%s"
                  % (i, pr.get("turn1_first_delta_rel") or pr.get("turn1_assistant_append_rel"),
                     pr.get("tool_call_append_rel"), pr.get("exec_seg_ms"),
                     pr.get("turn2_first_delta_after_result_ms") or pr.get("turn2_assistant_append_after_result_ms"),
                     pr.get("terminal_reason"), pr.get("n_db_frames")), flush=True)
'''
new_tool='''    if args.mode in ("smoke", "tool", "all"):
        n = 1 if args.mode == "smoke" else args.n_tool
        got = 0; attempts = 0
        while got < n and attempts < n * 6 and time.monotonic() < deadline and avail_mb() >= 6144:
            attempts += 1
            if not core_alive():
                if not wait_core_alive(45, deadline):
                    tool_rows.append({"i": attempts, "aborted": "core_down_after_wait", "valid": False}); break
            rec = safe_run(PROMPT_TOOL_FAST, deadline, args.run_timeout_s)
            ok = bool(rec.get("session_id")) and bool(rec.get("got_terminal"))
            if ok:
                parsed = parse_turn(rec, rec.get("t_send_epoch_ms"))
                parsed.update({k: rec.get(k) for k in
                               ("got_terminal", "sse_err", "n_db_frames", "live_frame_types", "prompt_status")})
                parsed["i"] = got; parsed["attempt"] = attempts; parsed["valid"] = True
                tool_rows.append(parsed); got += 1
                print("[tool %d (att %d)] a1=%s tc=%s exec=%s a2=%s term=%s frames=%s"
                      % (got - 1, attempts, parsed.get("turn1_first_delta_rel") or parsed.get("turn1_assistant_append_rel"),
                         parsed.get("tool_call_append_rel"), parsed.get("exec_seg_ms"),
                         parsed.get("turn2_first_delta_after_result_ms") or parsed.get("turn2_assistant_append_after_result_ms"),
                         parsed.get("terminal_reason"), parsed.get("n_db_frames")), flush=True)
            else:
                tool_rows.append({"i": attempts, "attempt": attempts, "aborted": rec.get("aborted"),
                                  "error": rec.get("error"), "sse_err": rec.get("sse_err"), "valid": False})
                print("[tool attempt %d] FAILED aborted=%s err=%s" % (attempts, rec.get("aborted"),
                      (rec.get("error") or rec.get("sse_err"))), flush=True)
                if not core_alive():
                    if not wait_core_alive(45, deadline):
                        break
'''
if old_tool in c:
    c=c.replace(old_tool,new_tool,1); print("tool loop replaced")
else:
    print("TOOL OLD NOT FOUND")
open(p,"w",encoding="utf-8").write(c)
