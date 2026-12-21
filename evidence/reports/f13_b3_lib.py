"""B3 案组共享库：CDP 注入（母本范式 bb_fire_session_20260921.py）、核 4096 会话定位/完成等待、证据落盘。

定位策略：注入时刻 t0 时间窗差分——目标会话 = 含 t0 之后新建 user 消息的会话（新建或旧会话追加均可）。
"""
import asyncio
import json
import os
import time
import urllib.request

import websockets

CORE = "http://127.0.0.1:4096"
EV_ROOT = os.path.join(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3")

FIRE = """(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return 'NO_TEXTAREA';
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return 'ENTER_SENT';
})()"""

FILL_TMPL = """(() => {{
  const ta = document.querySelector('textarea');
  if (!ta) return 'NO_TEXTAREA';
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, {payload});
  ta.dispatchEvent(new Event('input', {{ bubbles: true }}));
  return 'FILLED';
}})()"""


def now_ms() -> int:
    return int(time.time() * 1000)


def http_json(path: str):
    return json.loads(urllib.request.urlopen(CORE + path, timeout=20).read())


def sessions():
    return http_json("/session")


def messages(sid: str):
    return http_json(f"/session/{sid}/message")


def cdp_page():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    return [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
            return res["result"]["value"]


async def inject(ws, next_id, text):
    """母本三段中的前两段：setter 注入 textarea + Enter 发送。"""
    fill = await call(ws, next_id, FILL_TMPL.format(payload=json.dumps(text, ensure_ascii=False)))
    await asyncio.sleep(0.5)
    fire = await call(ws, next_id + 1, FIRE)
    return fill, fire


def new_msgs(msgs, t0, slack=2500):
    return [m for m in msgs if m["info"].get("time", {}).get("created", 0) >= t0 - slack]


def locate_target_session(t0, timeout=90):
    """轮询核 /session：找含 t0 后 user 消息的会话 id。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            lst = sessions()
        except Exception:
            time.sleep(2)
            continue
        for s in lst:
            if s.get("time", {}).get("updated", 0) < t0 - 2500:
                continue
            try:
                msgs = messages(s["id"])
            except Exception:
                continue
            if any(m["info"].get("role") == "user" and m["info"]["time"]["created"] >= t0 - 2500 for m in msgs):
                return s["id"]
        time.sleep(2)
    return None


def _state(p):
    st = p.get("state")
    if isinstance(st, str):
        try:
            st = json.loads(st)
        except Exception:
            return {}
    return st if isinstance(st, dict) else {}


def is_done(new_list):
    """完成判据：末条新增消息为 assistant，无 running/pending 工具，且含 text part。"""
    if not new_list:
        return False
    last = new_list[-1]
    if last["info"].get("role") != "assistant":
        return False
    parts = last.get("parts", [])
    if not parts:
        return False
    for p in parts:
        if _state(p).get("status") in ("running", "pending"):
            return False
    return any(p.get("type") == "text" for p in parts)


def wait_done(sid, t0, timeout=240, stable_k=3, interval=3):
    """轮询至新增消息稳定完成。返回 (msgs, done, snaps)。"""
    snaps, stable, last_key = [], 0, None
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            msgs = messages(sid)
        except Exception:
            time.sleep(interval)
            continue
        m0 = new_msgs(msgs, t0)
        tail = (len(m0[-1].get("parts", [])), (m0[-1].get("parts") or [{}])[-1].get("id")) if m0 else None
        key = (len(msgs), len(m0), tail)
        snaps.append({"t": round(time.time(), 1), "n_new": len(m0), "tail": list(tail) if tail else None})
        if key == last_key and is_done(m0):
            stable += 1
            if stable >= stable_k:
                return msgs, True, snaps
        else:
            stable = 0
        last_key = key
        time.sleep(interval)
    try:
        return messages(sid), False, snaps
    except Exception:
        return [], False, snaps


def save(rel, obj):
    path = os.path.join(EV_ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


def tool_parts(msgs):
    """产出 (tool_name, state, part) 列表。"""
    out = []
    for m in msgs:
        for p in m.get("parts", []):
            if p.get("type") == "tool":
                out.append((p.get("tool"), _state(p), p))
    return out


def tool_output_text(state):
    out = state.get("output")
    if isinstance(out, str):
        return out
    if isinstance(out, dict):
        return json.dumps(out, ensure_ascii=False)
    return ""
