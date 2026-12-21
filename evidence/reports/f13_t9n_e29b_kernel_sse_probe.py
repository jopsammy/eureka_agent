# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：raw socket 订阅**核 4096 /event**（原始源），观察一次真实回合的事件类型。

判定：核是否真发出 session.next.prompt.admitted / session.next.prompted（或其 .1 变体）。
产出：evidence/T9N/e29/beta/kernel_sse_probe.json
"""
import json
import socket
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_t9n_e29b_cdp import ev  # noqa: E402

EVID = r"d:\eureka_agent\evidence\T9N\e29\beta"
HOST, PORT = "127.0.0.1", 4096
WINDOW_S = 60

SEND_JS = r"""((msg) => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no ta' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, msg);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true };
})"""

SEND_CLICK_JS = r"""(() => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  if (!ta) return { ok: false };
  ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true }));
  return { ok: true, at: Date.now() };
})"""

MSG = "请只回复四个字：核流自检。不要调用任何工具，不要做其他事。"

collected = []
stop = {"v": False}
status_holder = {}


def reader():
    s = socket.create_connection((HOST, PORT), timeout=10)
    s.settimeout(5)
    req = ("GET /event HTTP/1.1\r\nHost: %s:%d\r\nAccept: text/event-stream\r\n"
           "Cache-Control: no-cache\r\nConnection: close\r\n\r\n") % (HOST, PORT)
    s.sendall(req.encode())
    buf = b""
    deadline = time.time() + WINDOW_S + 8
    while time.time() < deadline and not stop["v"]:
        try:
            chunk = s.recv(65536)
        except socket.timeout:
            continue
        except OSError:
            break
        if not chunk:
            break
        buf += chunk
        while b"\n\n" in buf:
            frame, buf = buf.split(b"\n\n", 1)
            text = frame.decode("utf-8", "replace")
            if text.startswith("HTTP/") and "200" in text.split("\r\n")[0]:
                status_holder["status"] = text.split("\r\n")[0]
                if "\r\n\r\n" in text:
                    text = text.split("\r\n\r\n", 1)[1]
            for line in text.splitlines():
                if line.startswith("data:"):
                    try:
                        e = json.loads(line[5:].strip())
                    except Exception:
                        continue
                    data = e.get("properties") if isinstance(e.get("properties"), dict) else e.get("data")
                    collected.append({"t": time.strftime("%H:%M:%S"), "type": e.get("type"),
                                      "data_keys": sorted(data.keys()) if isinstance(data, dict) else None})
    s.close()


def trigger():
    time.sleep(6)
    typed = ev(SEND_JS + "(" + json.dumps(MSG) + ")", timeout=60)
    time.sleep(1.2)
    sent = ev(SEND_CLICK_JS, timeout=60)
    print("trigger typed=", typed, "sent=", sent)


if __name__ == "__main__":
    threading.Thread(target=reader, daemon=True).start()
    threading.Thread(target=trigger, daemon=True).start()
    time.sleep(WINDOW_S)
    stop["v"] = True
    time.sleep(1)
    types = {}
    for c in collected:
        if "type" in c:
            types[c["type"]] = types.get(c["type"], 0) + 1
    out = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kernel_sse": f"http://{HOST}:{PORT}/event",
        "window_s": WINDOW_S,
        "status": status_holder.get("status"),
        "total_events": len([c for c in collected if "type" in c]),
        "type_histogram": types,
        "prompt_events_seen": [c for c in collected if isinstance(c.get("type"), str) and "prompt" in c["type"]],
        "sample_first30": collected[:30],
    }
    with open(EVID + r"\kernel_sse_probe.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": out["status"], "total": out["total_events"], "types": types,
                      "prompt_events_seen": out["prompt_events_seen"]}, ensure_ascii=False, indent=1))
