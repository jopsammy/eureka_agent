import json, urllib.request, time
sid="ses_eb564517bffec2v01jFfXtA1Ev"
for i in range(12):
    try:
        msgs=json.load(urllib.request.urlopen(f"http://127.0.0.1:4096/session/{sid}/message", timeout=10))
        last=msgs[-1] if msgs else {}
        info=last.get("info",{})
        parts=last.get("parts",[])
        txt=" | ".join(f"{p.get('type')}:{str(p.get('text',''))[:100]}" for p in parts)
        print(i, "msgs",len(msgs), "last", info.get("role"), str(info.get("time",{})), "finish", info.get("finish"), "::", txt[:300])
        if info.get("role")=="assistant" and any(p.get("type")=="text" and p.get("text") for p in parts) and info.get("finish"):
            break
    except Exception as e: print("err",e)
    time.sleep(3)
