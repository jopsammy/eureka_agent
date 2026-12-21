# -*- coding: utf-8 -*-
"""F02-R11 live (MDLT) shared helpers — R11 harness copy of f02deep6/f02deep_common.py.

Identity change (only): dev-45 -> dev-51 (offset 51: vite 5224 / cdp 9384 / api 23384).
Everything else is byte-compatible with the R10 helper so R10 behavior is preserved.

Scope: read-only observation of dev-51 + shared kernel 4096 / bridge 8770 attach;
prompt injection via CDP. Writes only under test_reports/f34/r11/harness/.
Discipline: AGENTS 4.13 (MDLT v2 preflight / read-back / deadline / four-valued) and 4.16.
No product code / public / notes / current-note writes. No dev / kernel / bridge restart.
"""
from __future__ import annotations

import asyncio
import ctypes
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import time
import urllib.request
from typing import Any

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "r17")
PROBES = os.path.join(ROOT, "test_reports", "f27", "r9", "probes")
R6_DIR = os.path.join(ROOT, "test_reports", "f27", "w1", "live", "r6")
for p in (PROBES, R6_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

# R17-A3 W16 (offset-71 leaf): env-driven site for a fresh isolated instance.
# Defaults reproduce dev-70 byte-identically so W12 evidence stays reproducible.
R17_OFFSET = int(os.environ.get("R17_OFFSET", "70"))
CDP_PORT = int(os.environ.get("R17_CDP_PORT", str(9333 + R17_OFFSET)))
VITE_PORT = int(os.environ.get("R17_VITE_PORT", str(5173 + R17_OFFSET)))
API_PORT = int(os.environ.get("R17_API_PORT", str(23333 + R17_OFFSET)))
API_PLUS1 = int(os.environ.get("R17_API_PLUS1", str(API_PORT + 1)))
BRIDGE_PORT = int(os.environ.get("R17_BRIDGE_PORT", "8781"))
KERNEL_PORT = int(os.environ.get("R17_KERNEL_PORT", "23342"))
INSTANCE_TAG = os.environ.get("R17_INSTANCE_TAG", "dev-%d" % R17_OFFSET)
# ---------------------------------------------------------------- F34-R13.5 P7 configurable kernel face
# Defaults keep the R11 old-kernel behavior byte-identical (shared kernel 4096 + opencode-dev.db).
# The same helpers can observe the prokaryon stack without touching product code:
#   F34_KERNEL_BASE     default http://127.0.0.1:4096
#   F34_KERNEL_DB       default ~/.local/share/opencode/opencode-dev.db
#   F34_KERNEL_BACKEND  opencode (default) | prokaryon
KERNEL_BACKEND = (os.environ.get("F34_KERNEL_BACKEND") or "opencode").strip().lower()
if KERNEL_BACKEND not in ("opencode", "prokaryon"):
    KERNEL_BACKEND = "opencode"
KERNEL = (os.environ.get("F34_KERNEL_BASE") or "http://127.0.0.1:4096").rstrip("/")
KDB = (os.environ.get("F34_KERNEL_DB")
       or os.path.expanduser(r"~/.local/share/opencode/opencode-dev.db"))
BRIDGE = os.environ.get("R17_BRIDGE_URL", "http://127.0.0.1:%d" % BRIDGE_PORT)
INSTANCE = INSTANCE_TAG
# R15.5c: the instance userData is a junction onto arms/<arm>/userData; the
# per-arm path is passed in via R155F_AGENTS_DB (set by run_r17.py).
CHERRY_DB = (os.environ.get("R155F_AGENTS_DB")
             or os.path.join(ROOT, "test_reports", "instances", INSTANCE, "userData", "Data", "agents.db"))
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_%s.json" % INSTANCE)
LAUNCHER_PID_FILE = os.path.join(ROOT, "test_reports", "instances", INSTANCE, "launcher_pid.txt")
ROOT_QUERY = "?directory=" + urllib.parse.quote(ROOT)

os.environ.setdefault("R9_CDP_PORT", str(CDP_PORT))
os.environ.setdefault("R9_VITE_PORT", str(VITE_PORT))
os.environ.setdefault("R9_KERNEL_BASE", KERNEL)
os.environ.setdefault("R9_CHERRY_DB", CHERRY_DB)

import cdp_common as C  # noqa: E402

CREATE_NO_WINDOW = 0x08000000
DEADLINE_CAP_S = 300.0


# ---------------------------------------------------------------- basic io / time
def now_ms() -> int:
    return int(time.time() * 1000)


def write_json(name: str, payload: Any) -> str:
    os.makedirs(OUT, exist_ok=True)
    path = name if os.path.isabs(name) else os.path.join(OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return path


def read_json(path: str) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def free_mb() -> int:
    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    st = M()
    st.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return int(st.ullAvailPhys / (1024 * 1024))


def free_mb_readings(n: int = 5, interval_s: float = 0.04) -> list[int]:
    """Short burst of OS available-memory reads (ullAvailPhys).

    R17-RERUN-3 (2026-11-20): a single instant read was treated as authoritative and a
    transient reclaim/compression dip falsely blocked sampling (6138.8MB). Burst + median
    rejects a sub-burst transient while a sustained low stays low at the caller's hard floor.
    """
    out = []
    for i in range(max(1, int(n))):
        out.append(free_mb())
        if i + 1 < int(n) and interval_s > 0:
            time.sleep(interval_s)
    return out


def free_mb_stable(n: int = 5, interval_s: float = 0.04) -> int:
    """Median of a short burst (calibration: 5 x 40ms = ~160ms window)."""
    vals = sorted(free_mb_readings(n, interval_s))
    return vals[len(vals) // 2]


# ---------------------------------------------------------------- process / ports
def netstat_listen(port: int) -> list[dict]:
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=20,
                             creationflags=CREATE_NO_WINDOW)
    except Exception as exc:  # noqa: BLE001
        return [{"error": str(exc)[:200]}]
    rows = []
    needle = ":%d " % port
    for line in (out.stdout or "").splitlines():
        if "LISTENING" not in line.upper():
            continue
        if needle not in line:
            continue
        parts = line.split()
        if len(parts) < 5:
            continue
        local, remote, state, pid = parts[1], parts[2], parts[3], parts[4]
        rows.append({"local": local, "remote": remote, "state": state, "pid": int(pid)})
    # dedupe IPv4/IPv6 owners
    seen = {}
    for r in rows:
        seen[r["pid"]] = r
    return list(seen.values())


def pid_alive(pid: Any) -> bool:
    try:
        pid = int(pid)
    except Exception:
        return False
    import ctypes
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if h:
        ctypes.windll.kernel32.CloseHandle(h)
        return True
    return False


def proc_rss_mb(pid: int) -> float | None:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process -Id %d -ErrorAction SilentlyContinue).WorkingSet64" % int(pid)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20, creationflags=CREATE_NO_WINDOW)
        s = (out.stdout or "").strip()
        return round(int(s) / (1024 * 1024), 1) if s else None
    except Exception:
        return None


def instance_tree_rss_mb() -> dict:
    """Sum RSS for the launcher/app tree (single read; bounded)."""
    ps = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$all=Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,WorkingSetSize;"
        "$roots=@(24728,29196,30092);"
        "$seen=New-Object System.Collections.Generic.HashSet[int];"
        "$q=New-Object System.Collections.Queue;"
        "foreach($r in $roots){$q.Enqueue($r)};"
        "while($q.Count -gt 0){$p=$q.Dequeue(); if($seen.Add([int]$p)){ foreach($c in $all | Where-Object {$_.ParentProcessId -eq $p}){$q.Enqueue([int]$c.ProcessId)} }};"
        "$rows=$all | Where-Object { $seen.Contains([int]$_.ProcessId) };"
        "($rows | Measure-Object -Property WorkingSetSize -Sum).Sum"
    )
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, text=True, encoding="utf-8", errors="replace",
                             timeout=30, creationflags=CREATE_NO_WINDOW)
        s = (out.stdout or "").strip()
        return {"tree_total_mb": round(int(s) / (1024 * 1024), 1) if s else None}
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)[:200]}


# ---------------------------------------------------------------- HTTP
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_json(method: str, url: str, payload: Any = None, timeout: float = 12.0) -> dict:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            try:
                return {"code": int(getattr(resp, "status", 200)), "json": json.loads(body) if body else None, "body": body}
            except Exception:
                return {"code": int(getattr(resp, "status", 200)), "json": None, "body": body}
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return {"code": int(exc.code), "json": None, "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"code": 0, "json": None, "body": "%s: %s" % (type(exc).__name__, exc)}


def _truth_ro():
    """Read-only sqlite connection to the configured kernel truth DB (WAL aware)."""
    return sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True)


def _truth_events_by_type(sid: str, etype: str, limit: int = 20) -> list:
    """Truth DB rows for one aggregate/type (newest first). Empty on any failure."""
    if not os.path.isfile(KDB) or not sid:
        return []
    try:
        con = _truth_ro()
        try:
            rows = list(con.execute(
                "SELECT seq, appended_at_ms, data FROM event WHERE aggregate_id=? AND type=? "
                "ORDER BY seq DESC LIMIT ?", (sid, etype, int(limit))))
        finally:
            con.close()
    except Exception:
        return []
    out = []
    for seq, at, data in rows:
        try:
            payload = json.loads(data) if data else {}
        except Exception:
            payload = {}
        out.append({"seq": seq, "appended_at_ms": int(at or 0), "data": payload})
    return out


def truth_db_session_exists(sid: str) -> bool:
    if not os.path.isfile(KDB) or not sid:
        return False
    try:
        con = _truth_ro()
        try:
            row = con.execute("SELECT 1 FROM event WHERE aggregate_id=? LIMIT 1", (sid,)).fetchone()
        finally:
            con.close()
        return bool(row)
    except Exception:
        return False


def truth_db_terminal_ms(sid: str):
    """(appended_at_ms, reason, source) of `session.terminal` for sid (prokaryon truth DB).

    Returns (None, None, reason_str) when unavailable — never a fabricated timestamp.
    """
    rows = _truth_events_by_type(sid, "session.terminal", limit=1)
    if not rows:
        return None, None, ("db_missing" if not os.path.isfile(KDB) else "no_session_terminal_event")
    row = rows[0]
    reason = (row["data"] or {}).get("reason")
    return row["appended_at_ms"], reason, "truth.event.session.terminal"


def truth_db_last_assistant_ms(sid: str):
    """(created_at_ms|appended_at_ms, source) of the newest `message.assistant` event."""
    rows = _truth_events_by_type(sid, "message.assistant", limit=1)
    if not rows:
        return None, ("db_missing" if not os.path.isfile(KDB) else "no_message_assistant_event")
    row = rows[0]
    at = (row["data"] or {}).get("created_at_ms")
    if not isinstance(at, (int, float)) or isinstance(at, bool):
        at = row["appended_at_ms"]
    return int(at), "truth.event.message.assistant"


def truth_db_texts(sid: str) -> list:
    """[(role, text)] for the session, oldest first (user text / assistant text)."""
    if not os.path.isfile(KDB) or not sid:
        return []
    try:
        con = _truth_ro()
        try:
            rows = list(con.execute(
                "SELECT type, data FROM event WHERE aggregate_id=? AND type IN "
                "('message.user','message.assistant') ORDER BY seq ASC", (sid,)))
        finally:
            con.close()
    except Exception:
        return []
    out = []
    for etype, data in rows:
        try:
            payload = json.loads(data) if data else {}
        except Exception:
            payload = {}
        role = "user" if etype == "message.user" else "assistant"
        out.append((role, str((payload or {}).get("text") or "")))
    return out


def truth_db_session_has_text(sid: str, needle: str) -> bool:
    if not needle:
        return False
    return any(needle in text for _role, text in truth_db_texts(sid))


def truth_db_last_assistant_text(sid: str) -> str:
    for role, text in reversed(truth_db_texts(sid)):
        if role == "assistant" and text:
            return text
    return ""


def prokaryon_nonce_sessions(nonce: str, since_ms: int, limit: int = 120) -> list:
    """Sessions whose user text contains `nonce` (exact per-sample marker) and are recent.

    Parent links are absent from the prokaryon truth DB, so the nonce is the only
    non-guessing discriminator. Returns [{sessionId, created, texts_head, has_nonce}].
    """
    if KERNEL_BACKEND != "prokaryon" or not nonce:
        return []
    hits = []
    for s in kernel_sessions(limit):
        sid = s.get("id")
        if not sid:
            continue
        created = int(((s.get("time") or {}).get("created")) or 0)
        if created and created < since_ms:
            continue
        texts = truth_db_texts(sid)
        if not any(nonce in text for _r, text in texts):
            continue
        hits.append({"sessionId": sid, "created": created,
                     "texts_head": [t[:160] for _r, t in texts[:3]]})
    return hits


def _pk_session_rows(limit: int = 200) -> list:
    """Synthesize opencode-like session rows from the prokaryon truth DB `event` table.

    There is no `part` table and no persisted parent link on the prokaryon side:
      * id/title/agent/time are derived from `session.created` + the newest event;
      * `parentID` is explicitly null with `parent_source='absent_in_truth_db'`
        (never guessed — child discovery uses the per-sample nonce instead).
    """
    if not os.path.isfile(KDB):
        return []
    out = []
    try:
        con = _truth_ro()
        try:
            rows = list(con.execute(
                "SELECT aggregate_id, appended_at_ms, data FROM event WHERE type='session.created' "
                "ORDER BY appended_at_ms DESC LIMIT ?", (int(max(1, limit)),)))
            for sid, at, data in rows:
                try:
                    payload = json.loads(data) if data else {}
                except Exception:
                    payload = {}
                upd = con.execute(
                    "SELECT max(appended_at_ms) FROM event WHERE aggregate_id=?", (sid,)).fetchone()[0]
                out.append({
                    "id": sid,
                    "parentID": None,
                    "parent_source": "absent_in_truth_db",
                    "title": None,
                    "agent": (payload or {}).get("agent"),
                    "model": {"providerID": (payload or {}).get("model_provider"),
                              "id": (payload or {}).get("model_id")},
                    "time": {"created": int((payload or {}).get("created_at_ms") or at or 0),
                             "updated": int(upd or at or 0)},
                })
        finally:
            con.close()
    except Exception:
        return []
    return out


def kernel_map_status(sid: str | None = None):
    """Status map (no arg) or single-session status (arg).

    opencode: unchanged (`GET /session/status`, values as returned).
    prokaryon: `GET /session/status` -> busy/idle map; single sid -> `GET /session/:id`
               mapped to busy/terminal/idle, 404 -> 'absent'.
    """
    if KERNEL_BACKEND == "prokaryon":
        if sid:
            r = http_json("GET", KERNEL + "/session/%s" % sid, timeout=8)
            if int(r.get("code") or 0) == 404:
                return "absent"
            j = r.get("json") if isinstance(r.get("json"), dict) else {}
            state = str((j or {}).get("state") or "")
            return {"busy": "busy", "terminal": "terminal", "idle": "idle"}.get(state, state or "unknown")
        r = http_json("GET", KERNEL + "/session/status" + ROOT_QUERY, timeout=8)
        raw = r.get("json")
        if isinstance(raw, dict):
            out = {}
            for k, v in raw.items():
                typ = v if isinstance(v, str) else str((v or {}).get("type") or "")
                out[str(k)] = "busy" if typ == "busy" else ("idle" if typ else "")
            return out
        # fallback: truth DB ids + bounded per-session GET (still no guessing)
        out = {}
        for s in _pk_session_rows(200):
            st = kernel_map_status(s["id"])
            out[s["id"]] = st
        return out
    r = http_json("GET", KERNEL + "/session/status" + ROOT_QUERY, timeout=8)
    raw = r.get("json")
    out = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            out[str(k)] = v if isinstance(v, str) else str((v or {}).get("type") or "")
    return out


def kernel_sessions(limit: int = 200) -> list:
    if KERNEL_BACKEND == "prokaryon":
        return _pk_session_rows(limit)
    r = http_json("GET", KERNEL + "/session" + ROOT_QUERY, timeout=10)
    data = r.get("json")
    if isinstance(data, list):
        return data[:limit]
    return []


def _pk_normalize_message(msg: dict) -> dict:
    """prokaryon MessageNode dict -> opencode-ish {info, parts[{'type','text'}]}."""
    parts = []
    for p in (msg.get("parts") or []):
        if not isinstance(p, dict):
            continue
        data = p.get("data") if isinstance(p.get("data"), dict) else {}
        parts.append({"type": p.get("type"), "text": data.get("text") or p.get("text")})
    return {"info": {"id": msg.get("message_id"), "role": msg.get("role"),
                     "time": {"created": msg.get("created_at_ms")}},
            "parts": parts}


def kernel_messages(sid: str) -> list:
    if KERNEL_BACKEND == "prokaryon":
        r = http_json("GET", KERNEL + "/session/%s/message?limit=200" % sid, timeout=12)
        j = r.get("json")
        msgs = j.get("messages") if isinstance(j, dict) else None
        if isinstance(msgs, list):
            return [_pk_normalize_message(m) for m in msgs if isinstance(m, dict)]
        # HTTP face unavailable -> truth DB projection (no fabrication of fields)
        return [{"info": {"role": role}, "parts": [{"type": "text", "text": text}]}
                for role, text in truth_db_texts(sid)]
    r = http_json("GET", KERNEL + "/session/%s/message%s" % (sid, ROOT_QUERY), timeout=12)
    return r.get("json") if isinstance(r.get("json"), list) else []


def kernel_children(sid: str) -> list:
    if KERNEL_BACKEND == "prokaryon":
        # no /children endpoint and no persisted parent link in the truth DB
        return []
    r = http_json("GET", KERNEL + "/session/%s/children%s" % (sid, ROOT_QUERY), timeout=8)
    data = r.get("json")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("data", "children", "items"):
            if isinstance(data.get(k), list):
                return data[k]
    return []


def truth_db_tables() -> list:
    if not os.path.isfile(KDB):
        return []
    try:
        con = _truth_ro()
        try:
            return [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        finally:
            con.close()
    except Exception:
        return []


def classify_kernel_face(expect: str, evidence: dict) -> dict:
    """Pure two-run oracle for the configurable kernel face (no I/O).

    Discriminators that actually separate the two servers (status codes alone do not:
    opencode serves an SPA for unknown GET paths):
      * prokaryon `/api/health` JSON carries `role='executor'` + `pool`; opencode's is
        `{"healthy": true}` only;
      * prokaryon truth DB has `event` but **no `part` table**; opencode-dev.db has both
        `event` and `part` (v2 kernel). `part` is the discriminator, not `event`.
    A wrong base (backend=prokaryon + 4096) must be reported as a mismatch, never
    silently accepted.
    """
    ev = evidence or {}
    expect = (expect or "opencode").strip().lower()
    api_role = ev.get("api_health_role")
    db_event = ev.get("db_has_event_table")
    db_part = ev.get("db_has_part_table")
    if expect == "prokaryon":
        ok = bool(api_role == "executor" and db_event is True and db_part is False)
        if ev.get("session_http_code") is not None:
            ok = bool(ok and ev.get("session_http_code") == 200)
    else:
        ok = bool(api_role != "executor" and db_part is True)
    return {"expect": expect, "ok": ok, "evidence": ev}


def _http_probe(url: str, timeout: float = 6.0) -> dict:
    """GET with status/headers/body (bounded), used only by the instrument self-check."""
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with _OPENER.open(req, timeout=max(0.5, timeout)) as resp:
            body = resp.read(4000).decode("utf-8", "replace")
            return {"code": int(getattr(resp, "status", 200)),
                    "server": resp.headers.get("Server"),
                    "body": body}
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(2000).decode("utf-8", "replace")
        except Exception:
            body = ""
        return {"code": int(exc.code), "server": None, "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"code": 0, "server": None, "body": "%s: %s" % (type(exc).__name__, exc)}


def kernel_face_evidence(sample_sid: str | None = None) -> dict:
    """Instrument self-check for the configured kernel face (bounded; no product writes)."""
    tables = truth_db_tables()
    ev = {"backend": KERNEL_BACKEND, "kernel_base": KERNEL, "kernel_db": KDB,
          "db_exists": os.path.isfile(KDB),
          "db_has_event_table": ("event" in tables) if tables else None,
          "db_has_part_table": ("part" in tables) if tables else None,
          "db_tables": tables}
    h = _http_probe(KERNEL + "/api/health")
    try:
        hj = json.loads(h.get("body") or "null")
    except Exception:
        hj = None
    ev["api_health_code"] = h.get("code")
    ev["server_header"] = h.get("server")
    if isinstance(hj, dict):
        ev["api_health_healthy"] = bool(hj.get("healthy"))
        ev["api_health_role"] = hj.get("role")
        ev["api_health_has_pool"] = isinstance(hj.get("pool"), dict)
    sid = sample_sid
    if not sid and KERNEL_BACKEND == "prokaryon":
        st = http_json("GET", KERNEL + "/session/status" + ROOT_QUERY, timeout=6)
        if isinstance(st.get("json"), dict) and st["json"]:
            sid = sorted(st["json"])[0]  # live session in this process (if any)
    ev["sample_sid"] = sid
    if sid:
        s = _http_probe(KERNEL + "/session/%s" % sid)
        o = _http_probe("http://127.0.0.1:4096/session/%s" % sid)
        ev["session_http_code"] = s.get("code")
        ev["old_kernel_http_code"] = o.get("code")
        ev["terminal_ms"], ev["terminal_reason"], ev["terminal_source"] = truth_db_terminal_ms(sid)
    return ev


def bridge_healthz() -> dict:
    r = http_json("GET", BRIDGE + "/healthz", timeout=8)
    return r.get("json") if isinstance(r.get("json"), dict) else {"code": r.get("code"), "body": r.get("body", "")[:400]}


def kernel_sessions_by_id() -> dict:
    return {s.get("id"): s for s in kernel_sessions() if isinstance(s, dict) and s.get("id")}


# ---------------------------------------------------------------- CDP helpers
NAV_AGENTS_JS = "(location.hash='#/agents', true)"
NAV_ROOT_JS = "(location.hash='#/', true)"

MADOKA_JS = r"""
(() => {
  const sw = document.querySelector('[data-madoka-switch]');
  const root = sw ? sw.querySelector('[role=switch]') : null;
  return {
    present: !!sw,
    state: sw ? sw.getAttribute('data-madoka-state') : null,
    phase: sw ? sw.getAttribute('data-madoka-phase') : null,
    visual: root ? root.getAttribute('data-madoka-visual') : null,
    disabled: root ? (root.getAttribute('aria-disabled') || null) : null,
    label: root ? root.getAttribute('aria-label') : null,
    href: location.href,
    timeOrigin: performance.timeOrigin,
    textareas: document.querySelectorAll('textarea').length
  };
})()
"""

CLICK_MADOKA_JS = r"""
(() => {
  const sw = document.querySelector('[data-madoka-switch]');
  const root = sw ? sw.querySelector('[role=switch]') : null;
  if (!root) return { ok: false, reason: 'no_switch' };
  root.click();
  return { ok: true };
})()
"""

UI_STATE_JS = r"""
(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const attr = (el, k) => (el ? el.getAttribute(k) : null);
  const trigger = document.querySelector('[data-cluster-tree-trigger]');
  const panel = document.querySelector('[data-cluster-panel-root]');
  const areas = qa('textarea');
  const ta = areas.find(t => (t.getAttribute('placeholder') || '').includes('输入消息'))
    || areas.find(t => (t.getAttribute('placeholder') || '').includes('输入'))
    || areas[0] || null;
  const nodes = qa('[data-cluster-node]').map(el => ({
    id: attr(el, 'data-cluster-node'),
    sid: attr(el, 'data-r9-session-id'),
    state: attr(el, 'data-state') || attr(el, 'data-cluster-state'),
    nodeActivity: attr(el, 'data-node-activity'),
    runId: attr(el, 'data-run-id'),
    bucket: attr(el, 'data-cluster-bucket'),
    terminated: attr(el, 'data-cluster-terminated'),
    canAct: attr(el, 'data-cluster-can-act'),
    role: attr(el, 'data-cluster-role'),
    instanceId: attr(el, 'data-r9-instance-id'),
    usageInstance: attr(el, 'data-r9-usage-instance'),
    usageOrigin: attr(el, 'data-r9-usage-origin'),
    usageReuse: attr(el, 'data-r9-usage-reuse'),
    depth: attr(el, 'data-cluster-depth')
  }));
  const terminateEntries = qa('[data-terminate-entry]');
  const scopeCtrls = qa('[data-terminate-scope]');
  const modal = document.querySelector('[data-terminate-modal]');
  return {
    href: location.href,
    timeOrigin: performance.timeOrigin,
    navType: (performance.getEntriesByType('navigation')[0] || {}).type || null,
    triggerPresent: !!trigger,
    panelOpen: !!panel,
    panelRootCount: qa('[data-cluster-panel-root]').length,
    textareas: areas.length,
    textareaPresent: !!ta,
    textareaDisabled: ta ? !!ta.disabled : null,
    textareaValueLen: ta ? ta.value.length : null,
    sendButtons: qa('button').filter(b => /send|发送/i.test((b.getAttribute('aria-label')||'') + (b.className||'') + (b.getAttribute('data-testid')||''))).map(b => ({label:b.getAttribute('aria-label'), disabled:!!b.disabled, cls:String(b.className).slice(0,60)})),
    nodes,
    nodeCount: nodes.length,
    terminateEntryCount: terminateEntries.length,
    terminateScopeCount: scopeCtrls.length,
    terminateModalOpen: !!modal,
    modalText: modal ? String(modal.innerText || '').slice(0, 500) : null,
    modalSubtreeActive: attr(modal, 'data-terminate-subtree-active'),
    modalActivityUnknown: attr(modal, 'data-terminate-activity-unknown'),
    bodyHasEureka: /Eureka|eureka/.test(document.body ? document.body.innerText || '' : '')
  };
})()
"""

CLICK_TRIGGER_JS = r"""
(() => {
  const t = document.querySelector('[data-cluster-tree-trigger]');
  if (!t) return { ok: false, reason: 'no_trigger' };
  t.click();
  return { ok: true };
})()
"""

CLOSE_PANEL_JS = r"""
(() => {
  const t = document.querySelector('[data-cluster-tree-trigger]');
  const panel = document.querySelector('[data-cluster-panel-root]');
  if (panel && t) { t.click(); return { ok: true, closed: true }; }
  return { ok: true, closed: false };
})()
"""

# open NodeActionPanel of a given node via the row/action button; return what was clicked
def open_node_action_js(node_id: str) -> str:
    return r"""
(() => {
  const id = %s;
  const btn = document.querySelector('[data-cluster-action="terminate"][data-cluster-action-target="' + id + '"]');
  if (!btn) return { ok: false, reason: 'no_action_button', nodes: Array.from(document.querySelectorAll('[data-cluster-action="terminate"]')).map(b => b.getAttribute('data-cluster-action-target')) };
  btn.click();
  return { ok: true, disabled: !!btn.disabled, text: (btn.innerText||'').slice(0,60), title: btn.getAttribute('title') };
})()
""" % json.dumps(node_id)


def click_terminate_confirm_js() -> str:
    return r"""
(() => {
  const btn = document.querySelector('[data-terminate-entry="true"]')
    || document.querySelector('[data-terminate-confirm="true"]');
  if (!btn) return { ok: false, reason: 'no_confirm' };
  const disabled = !!btn.disabled;
  btn.click();
  return { ok: true, disabled, text: (btn.innerText||'').slice(0,40) };
})()
"""


async def snap(cdp: C.Cdp) -> dict:
    return await cdp.eval(UI_STATE_JS) or {}


async def eval_async(cdp: C.Cdp, expression: str, timeout: float = 20.0) -> Any:
    """Runtime.evaluate with awaitPromise (for renderer APIs returning Promises)."""
    res = await cdp.cmd("Runtime.evaluate", {
        "expression": expression,
        "awaitPromise": True,
        "returnByValue": True,
        "userGesture": True,
    }, timeout=timeout)
    if "exceptionDetails" in res:
        return {"__exception": res.get("exceptionDetails")}
    return (res.get("result") or {}).get("value")


SUBTREE_ACTIVITY_CALL_JS = r"""
(async () => {
  const api = window.api && window.api.agentSessionStream;
  if (!api || typeof api.clusterSubtreeActivity !== 'function') return { ok: false, reason: 'api_missing' };
  try {
    const v = await api.clusterSubtreeActivity(%s);
    return { ok: true, value: v };
  } catch (e) {
    return { ok: false, reason: String(e && e.message || e) };
  }
})()
"""


async def subtree_activity_of(cdp: C.Cdp, cherry_id: str) -> dict:
    return await eval_async(cdp, SUBTREE_ACTIVITY_CALL_JS % json.dumps(cherry_id)) or {}


async def ensure_agents(cdp: C.Cdp, budget_s: float = 20.0) -> dict:
    await cdp.eval(NAV_AGENTS_JS)
    start = time.monotonic()
    last = {}
    while time.monotonic() - start < budget_s:
        last = await cdp.eval(MADOKA_JS) or {}
        if last.get("present") and last.get("textareas", 0) > 0:
            return {"ok": True, "madoka": last, "waited_ms": round((time.monotonic() - start) * 1000, 1)}
        await asyncio.sleep(0.2)
    return {"ok": False, "madoka": last, "waited_ms": round((time.monotonic() - start) * 1000, 1)}


async def ensure_madoka_eureka(cdp: C.Cdp, budget_s: float = 120.0) -> dict:
    cur = await cdp.eval(MADOKA_JS) or {}
    out = {"before": cur, "clicked": False}
    if cur.get("state") == "eureka" and cur.get("phase") == "idle":
        out.update({"ok": True, "after": cur})
        return out
    if cur.get("state") == "chatbox":
        out["clicked"] = await cdp.eval(CLICK_MADOKA_JS) or {}
    start = time.monotonic()
    last = cur
    while time.monotonic() - start < budget_s:
        last = await cdp.eval(MADOKA_JS) or {}
        if last.get("state") == "eureka" and last.get("phase") == "idle":
            out.update({"ok": True, "after": last, "waited_ms": round((time.monotonic() - start) * 1000, 1)})
            return out
        await asyncio.sleep(0.4)
    out.update({"ok": False, "after": last, "waited_ms": round((time.monotonic() - start) * 1000, 1)})
    return out


async def ensure_panel_open(cdp: C.Cdp, budget_s: float = 15.0) -> dict:
    st = await snap(cdp)
    if st.get("panelOpen"):
        return {"ok": True, "already": True}
    click = await cdp.eval(CLICK_TRIGGER_JS) or {}
    start = time.monotonic()
    while time.monotonic() - start < budget_s:
        st = await snap(cdp)
        if st.get("panelOpen"):
            return {"ok": True, "already": False, "click": click, "waited_ms": round((time.monotonic() - start) * 1000, 1)}
        await asyncio.sleep(0.2)
    return {"ok": False, "click": click, "state": st}


# ---------------------------------------------------------------- prompt injection
FOCUS_CLEAR_JS = r"""
(() => {
  const areas = Array.from(document.querySelectorAll('textarea'));
  const ta = areas.find(t => (t.getAttribute('placeholder') || '').includes('输入消息'))
    || areas.find(t => (t.getAttribute('placeholder') || '').includes('输入'))
    || areas.find(t => !t.disabled && !t.readOnly) || areas[0] || null;
  if (!ta) return { ok: false, reason: 'no_textarea' };
  ta.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, '');
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, disabled: !!ta.disabled, readOnly: !!ta.readOnly };
})()
"""


async def inject_prompt(cdp: C.Cdp, text: str) -> dict:
    focus = await cdp.eval(FOCUS_CLEAR_JS) or {}
    if not focus.get("ok"):
        return {"ok": False, "focus": focus}
    await cdp.cmd("Input.insertText", {"text": text}, timeout=15.0)
    await asyncio.sleep(0.25)
    before = await cdp.eval(C.COMPOSER_STATE_JS) or {}
    for kind, extra in (
        ("rawKeyDown", {"text": "\r", "unmodifiedText": "\r"}),
        ("char", {"text": "\r", "unmodifiedText": "\r"}),
        ("keyUp", {}),
    ):
        params = {"type": kind, "key": "Enter", "code": "Enter",
                  "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
        params.update(extra)
        await cdp.cmd("Input.dispatchKeyEvent", params, timeout=15.0)
    await asyncio.sleep(0.5)
    after = await cdp.eval(C.COMPOSER_STATE_JS) or {}
    return {"ok": after.get("value_empty") is not False, "focus": focus, "before": before, "after": after}


# ---------------------------------------------------------------- kernel side lookups
def text_of_message(msg: dict) -> str:
    info = msg.get("info") if isinstance(msg.get("info"), dict) else msg
    parts = msg.get("parts") or []
    return "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict) and p.get("type") == "text")


def find_nonce_sessions(nonce: str, since_ms: int, max_sessions: int = 40) -> dict:
    hits = []
    scanned = 0
    for s in kernel_sessions(max_sessions * 3):
        sid = s.get("id")
        upd = int((s.get("time") or {}).get("updated") or 0)
        if not sid or upd < since_ms:
            continue
        scanned += 1
        if scanned > max_sessions:
            break
        if KERNEL_BACKEND == "prokaryon":
            # exact match on the per-sample nonce carried in the user text (no part table)
            if not truth_db_session_has_text(sid, nonce):
                continue
        else:
            blob = json.dumps(kernel_messages(sid), ensure_ascii=False)
            if nonce not in blob:
                continue
        hits.append({"sessionId": sid, "parentID": s.get("parentID"), "title": s.get("title"), "updated": upd})
    return {"nonce": nonce, "scanned": scanned, "hits": hits, "found": len(hits) > 0}


def wait_nonce_sessions(nonce: str, since_ms: int, budget_s: float = 30.0, min_count: int = 1) -> dict:
    start = time.monotonic()
    last = {"found": False, "hits": []}
    while time.monotonic() - start < budget_s:
        last = find_nonce_sessions(nonce, since_ms)
        if len(last.get("hits") or []) >= min_count:
            return dict(last, waited_ms=round((time.monotonic() - start) * 1000, 1))
        time.sleep(1.0)
    return dict(last, waited_ms=round((time.monotonic() - start) * 1000, 1))


def session_tree(root_sid: str, depth: int = 6) -> dict:
    """Kernel session subtree via /session/:id/children BFS (bounded)."""
    seen = {root_sid}
    edges = {}
    queue = [(root_sid, 0)]
    while queue:
        sid, d = queue.pop(0)
        if d >= depth:
            continue
        kids = kernel_children(sid)
        ids = []
        for k in kids:
            cid = k.get("id") if isinstance(k, dict) else (k if isinstance(k, str) else None)
            if cid and cid not in seen:
                seen.add(cid)
                ids.append(cid)
                queue.append((cid, d + 1))
        edges[sid] = ids
    return {"root": root_sid, "edges": edges, "sessions": sorted(seen)}


def cherry_rows_for_kernel(kernel_ids: list, db_path: str = CHERRY_DB) -> dict:
    """Map kernel session ids -> cherry session rows (read-only)."""
    import sqlite3
    out = {}
    if not os.path.isfile(db_path):
        return {"error": "db_missing"}
    con = sqlite3.connect("file:%s?mode=ro" % db_path.replace("\\", "/"), uri=True)
    try:
        con.execute("PRAGMA query_only=ON")
        for kid in kernel_ids:
            rows = con.execute(
                "SELECT id, parent_session_id, agent_session_id FROM sessions WHERE agent_session_id=?",
                (kid,)).fetchall()
            out[kid] = [{"cherry": r[0], "cherryParent": r[1], "agentSessionId": r[2]} for r in rows]
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)[:200], "rows": out}
    finally:
        con.close()
    return {"rows": out}


def db_session_row(sid: str) -> dict | None:
    """Kernel session row (read-only). prokaryon: truth DB projection (no parent link)."""
    if KERNEL_BACKEND == "prokaryon":
        rows = _truth_events_by_type(sid, "session.created", limit=1)
        if not rows:
            return None
        d = rows[0]["data"] or {}
        return {"id": sid, "parent_id": None, "title": None, "agent": d.get("agent"),
                "source": "truth.event.session.created"}
    if not os.path.isfile(KDB):
        return None
    con = sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True)
    try:
        row = con.execute("SELECT id, parent_id, title, agent FROM session WHERE id=?", (sid,)).fetchone()
        return {"id": row[0], "parent_id": row[1], "title": row[2], "agent": row[3]} if row else None
    finally:
        con.close()


def db_part_hits(sids: list, needle: str = "") -> list:
    """Read-only scan of kernel `part` table for tool status / needle (opencode only)."""
    out = []
    if KERNEL_BACKEND == "prokaryon":
        # prokaryon exposes no `part` table; tool results live in `tool.result` events.
        return out
    if not os.path.isfile(KDB) or not sids:
        return out
    con = sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True)
    try:
        ph = ",".join("?" for _ in sids)
        for pid, sid, blob in con.execute(
                "SELECT id, session_id, data FROM part WHERE session_id IN (%s)" % ph, tuple(sids)):
            if needle and needle not in (blob or ""):
                continue
            out.append({"partId": pid, "sessionId": sid, "data": (blob or "")[:400]})
    finally:
        con.close()
    return out


def kernel_to_cherry_map(db_path: str = CHERRY_DB) -> dict:
    """kernel session id -> {cherry, cherryParent} (read-only)."""
    import sqlite3
    out = {}
    if not os.path.isfile(db_path):
        return out
    con = sqlite3.connect("file:%s?mode=ro" % db_path.replace("\\", "/"), uri=True)
    try:
        con.execute("PRAGMA query_only=ON")
        for cid, kid, parent in con.execute("SELECT id, agent_session_id, parent_session_id FROM sessions"):
            if kid:
                out[kid] = {"cherry": cid, "cherryParent": parent}
    finally:
        con.close()
    return out


def kernel_ids_for(cherry_ids: list, db_path: str = CHERRY_DB) -> dict:
    """cherry session id -> kernel session id (read-only)."""
    import sqlite3
    out = {}
    if not cherry_ids or not os.path.isfile(db_path):
        return out
    con = sqlite3.connect("file:%s?mode=ro" % db_path.replace("\\", "/"), uri=True)
    try:
        con.execute("PRAGMA query_only=ON")
        for cid in cherry_ids:
            row = con.execute("SELECT agent_session_id FROM sessions WHERE id=?", (cid,)).fetchone()
            if row and row[0]:
                out[cid] = row[0]
    finally:
        con.close()
    return out
