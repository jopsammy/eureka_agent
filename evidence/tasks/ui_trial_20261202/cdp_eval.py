"""Read-only CDP evaluator. Usage: python cdp_eval.py <expr_file> [out_file]
Connects to the Eureka Agent page target, runs one awaitPromise expression,
prints the JSON result. Does NOT click or mutate anything unless expr does.
"""
import json, sys, hashlib, time
from websockets.sync.client import connect

CDP_HTTP = "http://127.0.0.1:9564/json"

def get_ws():
    import urllib.request
    with urllib.request.urlopen(CDP_HTTP, timeout=8) as r:
        targets = json.load(r)
    for t in targets:
        if t.get("type") == "page" and "5404" in (t.get("url") or ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("no page target with 5404")

def main():
    expr_file = sys.argv[1]
    out_file = sys.argv[2] if len(sys.argv) > 2 else None
    expr = open(expr_file, encoding="utf-8").read()
    ws_url = get_ws()
    result = None
    with connect(ws_url, max_size=64*1024*1024, open_timeout=10, close_timeout=5) as ws:
        mid = 0
        def send(method, params=None):
            nonlocal mid
            mid += 1
            ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            return mid
        # enable runtime
        send("Runtime.enable")
        rid = send("Runtime.evaluate", {
            "expression": expr,
            "awaitPromise": True,
            "returnByValue": True,
            "userGesture": False,
        })
        deadline = time.time() + 25
        while time.time() < deadline:
            raw = ws.recv(timeout=20)
            msg = json.loads(raw)
            if msg.get("id") == rid:
                result = msg
                break
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if out_file:
        open(out_file, "w", encoding="utf-8").write(text)
    print(text)

if __name__ == "__main__":
    main()
