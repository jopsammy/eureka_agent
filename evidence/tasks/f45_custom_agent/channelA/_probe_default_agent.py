# -*- coding: utf-8 -*-
import json, urllib.request, urllib.error, uuid

def req(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method,
                               headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=8) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")
    except Exception as e:
        return None, {"_err": str(e)}

K = "http://127.0.0.1:23643"
B = "http://127.0.0.1:9077"

sid = "f45t-probe-" + uuid.uuid4().hex[:12]
st, body = req("POST", K + "/session", {"session_id": sid, "model": {"provider": "p", "model_id": "m"}})
print("KERNEL POST /session (no agent) ->", st)
print(json.dumps(body, ensure_ascii=False)[:600])

st2, body2 = req("POST", B + "/session", {"session_id": sid + "b", "model": {"provider": "p", "model_id": "m"}})
print("BRIDGE POST /session (no agent) ->", st2)
print(json.dumps(body2, ensure_ascii=False)[:600])
