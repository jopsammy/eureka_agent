p=r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafT\leafT_probe.py"
c=open(p,encoding="utf-8").read()
c=c.replace('tool_rows.append({"i": i, "aborted": rec.get("aborted"), "sse_err": rec.get("sse_err")})',
            'tool_rows.append({"i": i, "aborted": rec.get("aborted"), "sse_err": rec.get("sse_err"), "error": rec.get("error")})')
c=c.replace('("session_id", "got_terminal", "sse_err", "prompt_status",\n                         "t_send_epoch_ms", "n_db_frames", "live_frame_types", "aborted")',
            '("session_id", "got_terminal", "sse_err", "prompt_status",\n                         "t_send_epoch_ms", "n_db_frames", "live_frame_types", "aborted", "error")')
open(p,"w",encoding="utf-8").write(c)
print("ok")
