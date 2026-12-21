import json
import time
import urllib.request

B = "http://127.0.0.1:8770"
K = "http://127.0.0.1:4096"


def post(url, data):
    req = urllib.request.Request(
        url, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"}, method="POST"
    )
    return json.load(urllib.request.urlopen(req, timeout=20))


def get(url):
    return json.load(urllib.request.urlopen(url, timeout=10))


s = post(B + "/api/session", {"agent": "eureka"})
sid = (s.get("data") or {}).get("id") or s.get("id") or s.get("sessionID") or s
print("root", json.dumps(s, ensure_ascii=False)[:500])
prompt = (
    "这是一个真实委派测试。请必须调用 task 工具，把以下任务委派给一个子代理："
    '让子代理运行 bash 命令 python -c "import time; time.sleep(30)" 并等待完成；'
    "不要自己直接运行该命令。委派后等待子代理结束，并把结果简要报告给我。"
)
print("prompt", post(B + f"/api/session/{sid}/prompt", {"prompt": {"text": prompt}, "agent": "eureka"}))
for i in range(30):
    ss = get(K + "/session")
    kids = [x for x in ss if x.get("parentID") == sid]
    print(i, "sessions", len(ss), "kids", [(x.get("id"), x.get("agent"), x.get("title")) for x in kids])
    if kids:
        break
    time.sleep(1)
print("root", sid)
