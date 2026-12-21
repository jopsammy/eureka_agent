"""小步验证：经桥 POST /api/session 带 location.directory=D:/eureka_agent 建会话，
并核对 session.created / 核 GET /session 的 workspace_root。只读+创建（不改代码）。"""
import json, sys, time, urllib.request
if hasattr(sys.stdout,"reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
BRIDGE="http://127.0.0.1:8770"; KERNEL="http://127.0.0.1:23336"

def post(url, body, timeout=20):
    data=json.dumps(body).encode("utf-8")
    req=urllib.request.Request(url, data=data, method="POST", headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8","replace")
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def get(url, timeout=8):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8","replace")
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

body={"agent":"eureka","model":{"provider":"deepseek","model_id":"deepseek-flash"},
      "location":{"directory":"D:/eureka_agent"},
      "title":"activation_root evidence"}
st,txt=post(BRIDGE+"/api/session", body)
print("CREATE http",st)
print("CREATE resp:",txt[:800])
sid=None
try:
    j=json.loads(txt)
    sid=j.get("session_id") or j.get("id") or (j.get("data") or {}).get("session_id")
except Exception: pass
print("session_id=",sid)
if sid:
    time.sleep(0.3)
    ks,kt=get(KERNEL+f"/session/{sid}")
    print("KERNEL GET http",ks)
    print(kt[:800])
