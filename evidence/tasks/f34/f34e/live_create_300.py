import json
import time
import urllib.request

B = "http://127.0.0.1:8770"
K = "http://127.0.0.1:4096"


def post(url, data):
    req = urllib.request.Request(
        url, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


s = post(B + "/api/session", {"agent": "eureka"})
sid = (s.get("data") or {}).get("id")
print("root", sid)
prompt = (
    "Use the task tool to delegate to one general subagent. "
    'The subagent must run bash command: python -c "import time; time.sleep(300)" '
    "with timeout 600000, and wait for it. Do not run it yourself. "
    "After the subagent returns, report briefly."
)
print("prompt", post(B + f"/api/session/{sid}/prompt", {"prompt": {"text": prompt}, "agent": "eureka"})["data"]["id"])
for i in range(40):
    sessions = json.load(urllib.request.urlopen(K + "/session", timeout=10))
    kids = [x for x in sessions if x.get("parentID") == sid]
    print(i, len(sessions), [(x.get("id"), x.get("agent")) for x in kids])
    if kids:
        break
    time.sleep(1)
