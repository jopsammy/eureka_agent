# -*- coding: utf-8 -*-
"""T9-N6c/E29-β 观测层纠偏探针：**同一次真实回合**内并列订阅核 4096 两个事件端点——

  * GET /event      （legacy V1 事件模型：message.updated / message.part.updated /
                      session.status / session.idle / session.diff …）
  * GET /api/event  （V2 native 事件模型：session.next.prompt.admitted / session.next.prompted /
                      session.next.text.* / session.next.step.* …）

目的：一次受控对照，判定
  (a) session.next.prompt.admitted / session.next.prompted（含 .1 变体）在哪个端点在场；
  (b) 本工程事件管道（桥 connect_event_stream 当前订阅的是 /event）实际看不到这些事件是否成立。

I7 器械自检三器证（每端点独立评估）：
  ① 收到 server.connected（就绪证明帧）；
  ② 收到 ≥1 条 session.next.* 文本/步骤类事件（证明确实在该事件模型流上）；
  ③ 注入内容核侧可检索（唯一 marker 在流载荷内被命中）。
任一不成立 → 该端点结论填「当前不可判定」。

产出：evidence/T9N/e29/beta/kernel_v2_probe.json
注意：本探针**不改既有** f13_t9n_e29b_kernel_sse_probe.py（保留原档做对照）。
"""
import json
import random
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
  const kd = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true });
  ta.dispatchEvent(kd);
  return { ok: true, at: Date.now(), via: 'enter' };
})()"""

# 黑盒快照（I7 器证③ 加强：回合真实发生的独立证据 = seqCursor 增长 + turnTrace）
SNAP_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || !bb.getSnapshot) return { err: 'no blackbox api' };
  const r = await bb.getSnapshot();
  const s = r.snapshot;
  return { seqCursor: s.eventTail.seqCursor, n: s.eventTail.events.length,
           turnTrace_count: s.turnTrace ? s.turnTrace.turns.length : null,
           turnTrace: s.turnTrace ? s.turnTrace.turns.slice(-4) : null,
           last: (s.eventTail.events || []).slice(-6).map(e => e.type + '|' + (e.summary || '').slice(0, 40)) };
})()"""

# 唯一 marker：避免与历史消息串味，用于 I7 器证③
TOKEN = "KV2" + "".join(random.choice("0123456789ABCDEF") for _ in range(6))
MSG = f"请只回复以下标记，不要调用任何工具，不要做其他事：{TOKEN}"

PROMPT_HINTS = ("prompt",)  # prompt 类事件类型判别（子串）
V2_STREAM_MARK = "session.next."


def _reader(path: str, sink: dict, stop: dict) -> None:
    events = []
    raw_first = []
    status_holder = {}
    try:
        s = socket.create_connection((HOST, PORT), timeout=10)
        s.settimeout(5)
        req = (f"GET {path} HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nAccept: text/event-stream\r\n"
               "Cache-Control: no-cache\r\nConnection: close\r\n\r\n")
        s.sendall(req.encode())
    except Exception as exc:  # noqa: BLE001
        sink[path] = {"connect_error": f"{type(exc).__name__}: {exc}", "events": []}
        return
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
            if text.startswith("HTTP/") and "\r\n" in text:
                head = text.split("\r\n", 1)[0]
                status_holder["status"] = head
                if "\r\n\r\n" in text:
                    text = text.split("\r\n\r\n", 1)[1]
            for line in text.splitlines():
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                try:
                    e = json.loads(raw)
                except Exception:  # noqa: BLE001
                    continue
                data = e.get("properties") if isinstance(e.get("properties"), dict) else e.get("data")
                rec = {
                    "t": time.strftime("%H:%M:%S"),
                    "type": e.get("type"),
                    "data_keys": sorted(data.keys()) if isinstance(data, dict) else None,
                    "marker_hit": TOKEN in raw,
                }
                # prompt 类或 message.updated：保留全文（需细看载荷/角色）
                if isinstance(e.get("type"), str) and (
                    any(h in e["type"] for h in PROMPT_HINTS) or e["type"] == "message.updated"
                ):
                    rec["payload"] = e
                events.append(rec)
                if len(raw_first) < 6:
                    raw_first.append({"t": rec["t"], "type": e.get("type"), "raw": raw[:1200]})
    try:
        s.close()
    except Exception:  # noqa: BLE001
        pass
    sink[path] = {"status": status_holder.get("status"), "events": events, "raw_first": raw_first}


def _trigger(blackbox: dict) -> None:
    time.sleep(6)
    try:
        blackbox["before"] = ev(SNAP_JS, timeout=60)
    except Exception as exc:  # noqa: BLE001
        blackbox["before_err"] = f"{type(exc).__name__}: {exc}"[:200]
    typed = ev(SEND_JS + "(" + json.dumps(MSG) + ")", timeout=60)
    time.sleep(1.2)
    sent = ev(SEND_CLICK_JS, timeout=60)
    print("trigger typed=", typed, "sent=", sent)
    blackbox["typed"] = typed
    blackbox["sent"] = sent
    # 轮询确认回合真实发生（seqCursor 增长）
    deadline = time.time() + 40
    last = None
    while time.time() < deadline and not stop["v"]:
        time.sleep(4)
        try:
            last = ev(SNAP_JS, timeout=60)
        except Exception:  # noqa: BLE001
            continue
        if last and last.get("seqCursor") and (blackbox.get("before") or {}).get("seqCursor") is not None \
           and last["seqCursor"] > (blackbox["before"] or {}).get("seqCursor", 0):
            break
    blackbox["after"] = last


def _summarize(entry: dict) -> dict:
    events = entry.get("events", []) if isinstance(entry, dict) else []
    types: dict = {}
    for c in events:
        if c.get("type"):
            types[c["type"]] = types.get(c["type"], 0) + 1
    prompt_events = [c for c in events if isinstance(c.get("type"), str) and any(h in c["type"] for h in PROMPT_HINTS)]
    session_next = [c for c in events if isinstance(c.get("type"), str) and c["type"].startswith(V2_STREAM_MARK)]
    text_step = [c for c in session_next if any(
        k in c["type"] for k in ("text.", "reasoning.", "step.", "tool."))]
    return {
        "status": entry.get("status") if isinstance(entry, dict) else None,
        "connect_error": entry.get("connect_error") if isinstance(entry, dict) else None,
        "raw_first": entry.get("raw_first") if isinstance(entry, dict) else None,
        "total_events": len([c for c in events if c.get("type")]),
        "type_histogram": types,
        "prompt_events": prompt_events,
        "prompt_type_count": len(prompt_events),
        "session_next_count": len(session_next),
        "session_next_text_step_count": len(text_step),
        "server_connected_seen": types.get("server.connected", 0) > 0,
        "marker_hit": any(c.get("marker_hit") for c in events),
        "message_updated_samples": [c.get("payload") for c in events if c.get("type") == "message.updated"][:3],
    }


def _i7(summary: dict) -> dict:
    c1 = bool(summary.get("server_connected_seen"))
    c2 = int(summary.get("session_next_text_step_count", 0)) > 0
    c3 = bool(summary.get("marker_hit"))
    ok = c1 and c2 and c3
    return {"①server_connected": c1, "②session_next_text_or_step": c2, "③marker_in_stream": c3,
            "i7_ok": ok,
            "note": None if ok else "器械自检不成立 → 该端点结论只能「当前不可判定」"}


if __name__ == "__main__":
    sink: dict = {}
    blackbox: dict = {}
    stop = {"v": False}
    paths = ["/event", "/api/event", "/global/event"]
    for p in paths:
        threading.Thread(target=_reader, args=(p, sink, stop), daemon=True).start()
    threading.Thread(target=_trigger, args=(blackbox,), daemon=True).start()
    time.sleep(WINDOW_S)
    stop["v"] = True
    time.sleep(1)

    turn_seen = bool(
        (blackbox.get("after") or {}).get("seqCursor") is not None
        and (blackbox.get("before") or {}).get("seqCursor") is not None
        and blackbox["after"]["seqCursor"] > blackbox["before"]["seqCursor"]
    )
    out = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kernel": f"http://{HOST}:{PORT}",
        "window_s": WINDOW_S,
        "marker_token": TOKEN,
        "prompt_text_len": len(MSG),
        "blackbox": blackbox,
        "turn_confirmed_by_blackbox": turn_seen,
        "streams": {},
    }
    for p in paths:
        summary = _summarize(sink.get(p, {}))
        summary["i7"] = _i7(summary)
        out["streams"][p] = summary

    with open(EVID + r"\kernel_v2_probe.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    brief = {"turn_confirmed_by_blackbox": turn_seen,
             "turnTrace_after": (blackbox.get("after") or {}).get("turnTrace"),
             "streams": {p: {"status": s["status"], "total": s["total_events"],
                             "prompt_types": [c["type"] for c in s["prompt_events"]],
                             "session_next": s["session_next_count"], "i7": s["i7"],
                             "type_histogram": s["type_histogram"]}
                         for p, s in out["streams"].items()}}
    print(json.dumps(brief, ensure_ascii=False, indent=1))
