import glob,re
f=glob.glob(r"D:\eureka_agent\modules\*\session\http_api.py")[0]
src=open(f,encoding="utf-8",errors="replace").read()
for kw in ["def _sse_idle_poll_s","def _sse_fast_poll_s","def _sse_active_window_s","sse_heartbeat_ms"]:
    i=src.find(kw)
    if i>=0:
        print("==",kw); print(src[i:i+260])
