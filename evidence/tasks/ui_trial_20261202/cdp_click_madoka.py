"""Read-only-ish: clicks the Madoka switch via CDP and records console events.
Does not modify files/processes. Uses Input.dispatchMouseEvent on real coordinates.
Usage: python cdp_click_madoka.py [out_json]
"""
import json, sys, time, urllib.request
from websockets.sync.client import connect

CDP_HTTP = "http://127.0.0.1:9564/json"

def get_ws():
    with urllib.request.urlopen(CDP_HTTP, timeout=8) as r:
        targets = json.load(r)
    for t in targets:
        if t.get("type") == "page" and "5404" in (t.get("url") or ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("no page target")

def main():
    out_file = sys.argv[1] if len(sys.argv) > 1 else None
    ws_url = get_ws()
    events = []
    phases = []
    result = {"ok": False}
    with connect(ws_url, max_size=64*1024*1024, open_timeout=10, close_timeout=5) as ws:
        mid = 0
        pending = {}
        def send(method, params=None):
            nonlocal mid
            mid += 1
            ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            pending[mid] = True
            return mid
        def wait_id(rid, timeout=10):
            end = time.time() + timeout
            while time.time() < end:
                msg = json.loads(ws.recv(timeout=timeout))
                if msg.get("id") == rid:
                    return msg
                handle_event(msg)
            return None
        def handle_event(msg):
            m = msg.get("method")
            if m == "Runtime.consoleAPICalled":
                p = msg["params"]
                args = []
                for a in p.get("args", []):
                    if "value" in a:
                        args.append(a["value"])
                    else:
                        args.append(a.get("description") or a.get("type"))
                events.append({"t": time.time(), "kind": "console." + p.get("type", ""), "args": args})
            elif m == "Runtime.exceptionThrown":
                d = msg["params"].get("exceptionDetails", {})
                events.append({"t": time.time(), "kind": "exception",
                               "text": d.get("text"),
                               "desc": (d.get("exception") or {}).get("description")})
            elif m == "Log.entryAdded":
                e = msg["params"].get("entry", {})
                events.append({"t": time.time(), "kind": "log." + str(e.get("level")),
                               "text": e.get("text"), "url": e.get("url")})
            elif m == "Runtime.executionContextCreated":
                pass

        for m in ("Runtime.enable", "Log.enable", "Page.enable"):
            wait_id(send(m), timeout=6)

        sel = '[data-madoka-switch] [role="switch"]'
        expr = (
            "(() => { const el = document.querySelector(" + json.dumps(sel) + ");"
            " if (!el) return {found:false}; const r = el.getBoundingClientRect();"
            " const wrap = document.querySelector('[data-madoka-switch]');"
            " return {found:true, x: r.left + r.width/2, y: r.top + r.height/2, w: r.width, h: r.height,"
            " phase: wrap ? wrap.getAttribute('data-madoka-phase') : null,"
            " state: wrap ? wrap.getAttribute('data-madoka-state') : null}; })()"
        )
        r = wait_id(send("Runtime.evaluate", {"expression": expr, "returnByValue": True}), timeout=8)
        rect = r["result"]["result"].get("value") if r else None
        result["rect"] = rect
        result["phase_before"] = rect.get("phase") if rect else None
        result["state_before"] = rect.get("state") if rect else None

        if rect and rect.get("found") and rect.get("w", 0) > 0:
            x, y = rect["x"], rect["y"]
            send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
            send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
            send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})
            result["clicked"] = True
            # drain + poll phase
            end = time.time() + 10
            while time.time() < end:
                try:
                    msg = json.loads(ws.recv(timeout=0.25))
                except Exception:
                    msg = None
                if msg is not None:
                    handle_event(msg)
                try:
                    pr = send("Runtime.evaluate", {"expression":
                        "(() => { const w=document.querySelector('[data-madoka-switch]');"
                        " const t=document.querySelectorAll('[class*=ant-message]');"
                        " return {phase: w?w.getAttribute('data-madoka-phase'):null,"
                        " state: w?w.getAttribute('data-madoka-state'):null,"
                        " toast: Array.from(t).map(e=>e.innerText).join(' | ')}; })()",
                        "returnByValue": True})
                    pm = wait_id(pr, timeout=5)
                    if pm:
                        v = pm["result"]["result"].get("value") or {}
                        last = phases[-1] if phases else None
                        if not last or last.get("phase") != v.get("phase") or last.get("state") != v.get("state"):
                            phases.append({"t": time.time(), **v})
                except Exception:
                    pass
        else:
            result["clicked"] = False

        # final
        rf = wait_id(send("Runtime.evaluate", {"expression":
            "(() => { const w=document.querySelector('[data-madoka-switch]');"
            " const t=document.querySelectorAll('[class*=ant-message]');"
            " return {phase: w?w.getAttribute('data-madoka-phase'):null,"
            " state: w?w.getAttribute('data-madoka-state'):null,"
            " toast: Array.from(t).map(e=>e.innerText).join(' | ')}; })()",
            "returnByValue": True}), timeout=6)
        result["final"] = (rf["result"]["result"].get("value") if rf else None)
        result["phases"] = phases
        # keep last 200 events
        result["events"] = events[-200:]
        result["ok"] = True

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if out_file:
        open(out_file, "w", encoding="utf-8").write(text)
    print(text)

if __name__ == "__main__":
    main()
