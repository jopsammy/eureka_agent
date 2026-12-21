import glob,re
f=glob.glob(r"D:\eureka_agent\modules\*\session\http_api.py")[0]
src=open(f,encoding="utf-8",errors="replace").read()
# find the sse/live handler block around after_seq + fetch_events
i=src.find("has_after_seq")
print(src[i-2500:i+2600])
