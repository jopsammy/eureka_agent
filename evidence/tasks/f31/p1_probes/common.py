# -*- coding: utf-8 -*-
"""f31 P1 3-probe shared helpers (offset 13 / tag dev-13-p1).

Scope: evidence only. No product code / anchor mutation.
"""
from __future__ import annotations

import ctypes
import json
import os
import pathlib
import socket
import sqlite3
import time
import urllib.error
import urllib.request
from ctypes import wintypes

ROOT = pathlib.Path(r"D:\eureka_agent")
PROBES = pathlib.Path(__file__).resolve().parent
OFFSET = int(os.environ.get("EUREKA_P1_OFFSET") or 13)
TAG = os.environ.get("EUREKA_P1_TAG") or "dev-13-p1"
VITE = 5173 + OFFSET
CDP = 9333 + OFFSET
API = 23333 + OFFSET
KERNEL = 4096
BRIDGE = 8770


def probe_dir(name: str) -> pathlib.Path:
    return PROBES / name


def write_json(path: pathlib.Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path: pathlib.Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def avail_mb() -> int:
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return int(m.ullAvailPhys // 1048576)


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.5) -> bool:
    s = socket.socket()
    s.settimeout(timeout)
    try:
        return s.connect_ex((host, port)) == 0
    finally:
        s.close()


def http_json(method: str, url: str, payload=None, timeout: float = 30.0):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            try:
                return resp.status, json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                return resp.status, raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            return exc.code, raw.decode("utf-8", "replace")


def kernel_lease() -> dict:
    p = ROOT / "modules" / "模块0_核适配层" / "data" / "logs" / "kernel_instance.json"
    return read_json(p) or {}


def kernel_port() -> int:
    lease = kernel_lease()
    port = lease.get("actualPort") or KERNEL
    return int(port)


def kernel_healthy() -> bool:
    try:
        code, body = http_json("GET", "http://127.0.0.1:%d/api/health" % kernel_port(), timeout=5)
        return code == 200 and bool(body)
    except Exception:
        return False


def uniq(values):
    out = []
    for v in values:
        if v not in out:
            out.append(v)
    return out


def kernel_db() -> pathlib.Path:
    return pathlib.Path(os.path.expanduser("~")) / ".local" / "share" / "opencode" / "opencode-dev.db"


def sqlite_parts(sid: str) -> list[dict]:
    p = kernel_db()
    if not p.exists():
        return []
    con = sqlite3.connect("file:%s?mode=ro" % p.as_posix(), uri=True, timeout=10)
    try:
        rows = con.execute(
            "select id, message_id, data, time_created from part where session_id=? order by time_created",
            (sid,),
        ).fetchall()
    finally:
        con.close()
    out = []
    for pid, mid, data, t in rows:
        try:
            obj = json.loads(data)
        except ValueError:
            continue
        out.append({"id": pid, "message_id": mid, "data": obj, "time_created": t})
    return out


def sqlite_session_exists(sid: str) -> bool:
    p = kernel_db()
    if not p.exists():
        return False
    con = sqlite3.connect("file:%s?mode=ro" % p.as_posix(), uri=True, timeout=10)
    try:
        return bool(con.execute("select 1 from session where id=?", (sid,)).fetchone())
    finally:
        con.close()


def session_messages(sid: str) -> list[dict]:
    for path in ("/api/session/%s/message" % sid, "/session/%s/message" % sid):
        try:
            code, body = http_json("GET", "http://127.0.0.1:%d%s" % (kernel_port(), path), timeout=15)
        except Exception:
            continue
        if code == 200:
            if isinstance(body, dict) and isinstance(body.get("data"), list):
                return body["data"]
            if isinstance(body, list):
                return body
    return []


def message_text(msgs: list[dict]) -> str:
    chunks = []
    for m in msgs:
        for p in (m.get("parts") or []):
            if isinstance(p, dict) and p.get("type") == "text":
                chunks.append(p.get("text") or "")
    return "\n".join(chunks)


def message_tool_parts(msgs: list[dict]) -> list[dict]:
    out = []
    for m in msgs:
        role = (m.get("info") or {}).get("role") or m.get("role")
        for p in (m.get("parts") or []):
            if not isinstance(p, dict):
                continue
            state = p.get("state") if isinstance(p.get("state"), dict) else {}
            tool = p.get("tool") or p.get("name") or state.get("tool")
            if p.get("type") == "tool" or tool:
                out.append({
                    "message_id": (m.get("info") or {}).get("id") or m.get("id"),
                    "role": role,
                    "part_id": p.get("id"),
                    "type": p.get("type"),
                    "tool": tool,
                    "call_id": p.get("callID") or p.get("call_id") or state.get("callID"),
                    "status": state.get("status"),
                })
    return out


def sqlite_tool_parts(sid: str) -> list[dict]:
    out = []
    for row in sqlite_parts(sid):
        d = row["data"]
        if not isinstance(d, dict):
            continue
        state = d.get("state") if isinstance(d.get("state"), dict) else {}
        tool = d.get("tool") or d.get("name") or state.get("tool")
        if d.get("type") == "tool" or tool:
            out.append({
                "part_id": row["id"],
                "message_id": row["message_id"],
                "type": d.get("type"),
                "tool": tool,
                "call_id": d.get("callID") or d.get("call_id") or state.get("callID"),
                "status": state.get("status"),
            })
    return out


DISPLAY, NO_WINDOW, DETACHED, NEW_GROUP = 0x00000000, 0x08000000, 0x00000008, 0x00000200
FLAGS = DETACHED | NEW_GROUP | NO_WINDOW


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def append_registry(row: str) -> None:
    p = ROOT / "test_reports" / "instances" / "OFFSET_REGISTRY.md"
    with p.open("a", encoding="utf-8", newline="\n") as f:
        f.write(row)
