# -*- coding: utf-8 -*-
"""f13 B7 案组A 共享器械（X-1/X-4/X-5 组合案）：B7 证据落盘 / 核 permission pending
机判（sessionID 归属）/ 嵌套链构造（案29 工艺复用）/ 反查接口（案30 器械复用）。

复用：f13_b3_lib（核底座）/ f13_b4_lib（U1/账本/核DB/核日志/CDP/桥接）/
f13_b4b_lib（治理信封/submit/reply/prompt 通路）/ f13_b5_lib（ask 抓取/核 reply/DB）。
纪律：注入一律桥接 prompt 通路（OB-8）；判据八类；每案 ≥2 复跑。
"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import CORE, http_json, messages, now_ms  # noqa: E402
from test_reports.f13_b5_lib import (  # noqa: E402
    core_permission_reply, log_asks, wait_ask,
)

EV_ROOT = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B7"


def save(rel, obj):
    path = os.path.join(EV_ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


# ---------- 核 permission pending（ask 归属机判锚：每项含 sessionID） ----------

def core_permission_pending_raw():
    """GET /permission 原始列表（PermissionV1.Request[]，含 id/sessionID/payload）。"""
    return json.loads(urllib.request.urlopen(f"{CORE}/permission", timeout=10).read())


def pending_by_session(session_id):
    return [p for p in core_permission_pending_raw() if p.get("sessionID") == session_id]


def pending_summary():
    # PermissionV1.Request 字段（schema/src/v1/permission.ts:27-35）：
    # {id, sessionID, permission, patterns, ...} 顶层平铺。
    return [{"id": p.get("id"), "sessionID": p.get("sessionID"),
             "permission": p.get("permission") or "",
             "patterns": p.get("patterns") or []}
            for p in core_permission_pending_raw()]


def wait_pending_for(session_id, permission=None, timeout=240, interval=3):
    """轮询核 pending 直到出现 sessionID==session_id 的 ask（可加 permission 过滤）。
    窗口标定：GN-004/eureka 子代理 spawn→模型决定调 todowrite 实测底噪 ~30-90s
    （案25/27 子会话执行窗），×3 安全余量 → 240s。"""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            hits = pending_by_session(session_id)
            if permission:
                hits = [h for h in hits if str(h.get("permission") or "") == permission]
            if hits:
                return hits[0], pending_summary()
            last = pending_summary()
        except Exception:
            pass
        time.sleep(interval)
    return None, last


# ---------- 核 DB permission 表（案58 求值记录锚） ----------

def db_permission_rows(t0_rowid=0, permission=None, limit=50):
    import sqlite3
    dbp = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode",
                       "opencode-dev.db")
    con = sqlite3.connect(dbp)
    try:
        rows = con.execute(
            "select rowid, * from permission where rowid > ? order by rowid limit ?",
            (t0_rowid, limit * 4)).fetchall()
        names = [d[0] for d in con.execute("select * from permission limit 0").description]
        out = []
        for r in rows:
            d = dict(zip(["rowid"] + names, r))
            if permission and permission not in str(d):
                continue
            out.append(d)
        return out[:limit], names
    finally:
        con.close()


def db_permission_max_rowid():
    import sqlite3
    dbp = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode",
                       "opencode-dev.db")
    con = sqlite3.connect(dbp)
    try:
        return con.execute("select max(rowid) from permission").fetchone()[0] or 0
    finally:
        con.close()


# ---------- 反查接口（案30 器械复用） ----------

def child_status(sid):
    from test_reports.f13_b4_lib import brg_get
    code, body = brg_get(f"/api/governance/child/{sid}/status")
    return {"http": code, "body": (body or {}).get("data", body) if isinstance(body, dict) else body}


def recall_hit_id(body):
    """反查命中体中的 child_session_id（未命中返回 None）。"""
    if not isinstance(body, dict) or body.get("ok") is not True:
        return None
    d = body.get("dispatch") or {}
    return d.get("child_session_id") or body.get("child_session_id")


def is_unknown(body):
    return isinstance(body, dict) and body.get("ok") is False and body.get("status") == "unknown"
