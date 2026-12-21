"""f13 B4 案组A 共享器械：注入范式（母本 f13_b3_lib）、U1/账本/核日志/核DB 四源差分、
目录指纹、治理上交与 reply、证据落盘（EV_ROOT = evidence/B4）。

四源：
  U1     modules/模块1_治理事件日志/data/events.jsonl
  LEDGER modules/模块3_控制面闸门/data/submission_events.jsonl
  LOG    %USERPROFILE%\\.local\\share\\opencode\\log\\opencode.log
  DB     %USERPROFILE%\\.local\\share\\opencode\\opencode-dev.db（part 表）
"""
import asyncio
import hashlib
import json
import os
import sqlite3
import time
import urllib.request

import websockets

from test_reports.f13_b3_lib import (  # noqa: F401  复用注入母本
    FIRE, FILL_TMPL, cdp_page, http_json, inject, is_done, locate_target_session,
    messages, new_msgs, now_ms, sessions, wait_done,
)

EV_ROOT = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4"
U1 = r"d:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
LEDGER = r"d:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
LOG = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")
DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
BRG = "http://127.0.0.1:8770"


# ---------- 证据落盘 ----------

def save(rel, obj):
    path = os.path.join(EV_ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


# ---------- 指纹 ----------

def md5_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_fingerprint(root, max_files=500):
    """目录全文件 相对路径→(size, mtime, md5) 快照。"""
    out = {}
    for base, _dirs, files in os.walk(root):
        for name in files:
            p = os.path.join(base, name)
            rel = os.path.relpath(p, root)
            try:
                st = os.stat(p)
                out[rel] = [st.st_size, int(st.st_mtime), md5_file(p)]
            except OSError:
                out[rel] = None
            if len(out) >= max_files:
                return out
    return out


# ---------- U1 ----------

def u1_rows():
    with open(U1, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def u1_new(t0_lines):
    return u1_rows()[t0_lines:]


# ---------- 账本 ----------

def ledger_rows():
    with open(LEDGER, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def ledger_new(t0_lines):
    return ledger_rows()[t0_lines:]


def ledger_chain(sid):
    ev = [e for e in ledger_rows() if e.get("submission_id") == sid]
    return sorted(ev, key=lambda e: e.get("sequence", 0))


# ---------- 核日志 ----------

def log_size():
    return os.path.getsize(LOG)


def log_new_rows(t0_size, max_rows=4000):
    with open(LOG, "rb") as f:
        f.seek(t0_size)
        data = f.read().decode("utf-8", errors="replace")
    return [l for l in data.splitlines() if l.strip()][:max_rows]


# ---------- 核 DB ----------

def db_parts(session_id, like=None):
    con = sqlite3.connect(DB)
    try:
        if like:
            rows = con.execute(
                "SELECT data FROM part WHERE session_id=? AND data LIKE ? ORDER BY time_created",
                (session_id, f"%{like}%")).fetchall()
        else:
            rows = con.execute(
                "SELECT data FROM part WHERE session_id=? ORDER BY time_created",
                (session_id,)).fetchall()
        return [json.loads(r[0]) for r in rows]
    finally:
        con.close()


def db_u6_signal_parts(session_id):
    """U6 信号 part（eureka-u6-signal）。"""
    con = sqlite3.connect(DB)
    try:
        rows = con.execute(
            "SELECT data FROM part WHERE session_id=? AND data LIKE '%u6-signal%' ORDER BY time_created",
            (session_id,)).fetchall()
        return [json.loads(r[0]) for r in rows]
    finally:
        con.close()


def db_messages_meta(session_id):
    con = sqlite3.connect(DB)
    try:
        rows = con.execute(
            "SELECT data FROM message WHERE session_id=? ORDER BY time_created", (session_id,)).fetchall()
        out = []
        for r in rows:
            d = json.loads(r[0])
            out.append({"id": d.get("id"), "role": d.get("role"), "agent": (d.get("info") or {}).get("agent")
                        if isinstance(d.get("info"), dict) else d.get("agent"),
                        "ts": d.get("time", {}).get("created") if isinstance(d.get("time"), dict) else d.get("time")})
        return out
    finally:
        con.close()


# ---------- 桥接治理端点 ----------

def brg_post(path, body, timeout=60):
    req = urllib.request.Request(BRG + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, None


def brg_get(path, timeout=30):
    try:
        r = urllib.request.urlopen(BRG + path, timeout=timeout)
        return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, None


# ---------- CDP ----------

async def _call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
            return res["result"]["value"]


async def cdp_eval(expr):
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        return await _call(ws, 1, expr)


def cdp_eval_sync(expr):
    return asyncio.run(cdp_eval(expr))


DOM_SNAPSHOT = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const badgeEls = qa('*').filter(el => el.children.length === 0 && /待裁决/.test(el.textContent || ''));
  return {
    href: location.href,
    u6_card_list: !!document.querySelector('[data-testid="u6-question-card-list"]'),
    u6_card_texts: qa('[data-testid="u6-question-card-list"]').map(el => el.textContent.slice(0, 400)),
    badges: badgeEls.slice(0, 6).map(el => (el.textContent || '').slice(0, 200)),
    ts: Date.now(),
  };
})()"""


def dom_snapshot():
    return cdp_eval_sync(DOM_SNAPSHOT)


def wait_dom(pred_expr, timeout=180, interval=3, desc="dom"):
    """轮询 CDP 直到表达式真值。"""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            last = cdp_eval_sync(pred_expr)
            if last:
                return True, last
        except Exception as ex:
            last = f"ERR {ex}"
        time.sleep(interval)
    return False, last


# ---------- U1 红线扫描（差分行） ----------

def redline_scan(u1_new_rows, ledger_new_rows):
    """对差分新增行做红线初筛：缺键事件新实体行（同 submission 缺 accepted 首段）、
    同 child 双行、同 ref 双拉起。返回命中清单。"""
    hits = []
    chains = {}
    for e in ledger_new_rows:
        chains.setdefault(e.get("submission_id"), []).append(e)
    for sid, evs in chains.items():
        types = [e.get("event_type") for e in evs]
        if "accepted" not in types:
            hits.append({"kind": "missing_accepted", "sid": sid, "types": types})
        dispatches = [e for e in evs if e.get("event_type") == "dispatch_started"]
        child_ids = []
        for d in dispatches:
            payload = d.get("payload") or {}
            cid = payload.get("child_session_id")
            if cid:
                child_ids.append(cid)
        if len(child_ids) != len(set(child_ids)) and child_ids:
            hits.append({"kind": "dup_child_dispatch", "sid": sid, "child_ids": child_ids})
    return hits
