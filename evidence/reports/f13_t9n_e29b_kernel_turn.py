# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：核 /event 原始流 × 真实回合 联合取证（一次运行内）。

- 线程A：raw socket 订阅 4096/event，收集事件类型。
- 线程B：走 proven 发送序列（textarea setter + Enter）。
- 主线程：轮询 blackbox getSnapshot 确认回合真实发生（seq 增长 + step.ended）。

产出：evidence/T9N/e29/beta/kernel_turn_probe.json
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
WINDOW_S = 90

SEND_JS = r"""((msg) => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  if (!shell) return { ok: false, why: 'no shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, msg);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, step: 'typed' };
})"""

SEND_CLICK_JS = r"""(() => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no ta' };
  const kd = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true });
  ta.dispatchEvent(kd);
  return { ok: true, at: Date.now(), via: 'enter' };
})()"""

SNAP_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  const r = await bb.getSnapshot();
  const s = r.snapshot;
  return { seqCursor: s.eventTail.seqCursor, n: s.eventTail.events.length,
           turnTrace_count: s.turnTrace ? s.turnTrace.turns.length : null,
           last: (s.eventTail.events || []).slice(-4).map(e => e.type + '|' + e.summary.slice(0,40)) };
})()"""

MSG = "请只回复四个字：回合自检。不要调用任何工具，不要做其他事。"

collected = []
stop = {"v": False}
status_holder = {}


def reader():
    s = socket.create_connection((HOST, PORT), timeout=10)
    s.settimeout(5)
    s.sendall((("GET /event HTTP/1.1\r\nHost: %s:%d\r\nAccept: text/event-stream\r\n"
                "Cache-Control: no-cache\r\nConnection: close\r\n\r\n") % (HOST, PORT)).encode())
    buf = b""
    deadline = time.time() + WINDOW_S + 10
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
            if text.startswith("HTTP/"):
                status_holder["status"] = text.split("\r\n")[0]
                if "\r\n\r\n" in text:
                    text = text.split("\r\n\r\n", 1)[1]
            for line in text.splitlines():
                if line.startswith("data:"):
                    try:
                        e = json.loads(line[5:].strip())
                    except Exception:
                        continue
                    collected.append({"t": time.strftime("%H:%M:%S"), "type": e.get("type")})
    s.close()


if __name__ == "__main__":
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    threading.Thread(target=reader, daemon=True).start()
    time.sleep(2)
    out["seq_before"] = ev(SNAP_JS, timeout=60)
    typed = ev(SEND_JS + "(" + json.dumps(MSG) + ")", timeout=60)
    out["typed"] = typed
    time.sleep(1.2)
    sent = ev(SEND_CLICK_JS, timeout=60)
    out["sent"] = sent
    print("typed=", typed, "sent=", sent)
    # 轮询确认回合
    deadline = time.time() + 150
    last = None
    while time.time() < deadline:
        time.sleep(4)
        try:
            last = ev(SNAP_JS, timeout=60)
        except Exception as e:
            out.setdefault("errs", []).append(str(e)[:100]); continue
        if last and last.get("seqCursor") and (out["seq_before"] or {}).get("seqCursor") is not None \
           and last["seqCursor"] > (out["seq_before"] or {}).get("seqCursor", 0):
            break
    out["snap_after"] = last
    stop["v"] = True
    time.sleep(2)
    types = {}
    for c in collected:
        if "type" in c:
            types[c["type"]] = types.get(c["type"], 0) + 1
    out["kernel_sse"] = {
        "status": status_holder.get("status"),
        "total": len([c for c in collected if "type" in c]),
        "type_histogram": types,
        "prompt_events_seen": [c for c in collected if isinstance(c.get("type"), str) and "prompt" in c["type"]],
        "sample": [c for c in collected if c.get("type") not in ("server.heartbeat",)][:30],
    }
    with open(EVID + r"\kernel_turn_probe.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out["kernel_sse"], ensure_ascii=False, indent=1))
