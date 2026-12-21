# -*- coding: utf-8 -*-
"""R15.5c arm provisioning (clean | storm) - DATA ONLY, no measurement.

Sources (READ-ONLY, never modified):
  * userData   : test_reports/instances/dev-64/userData
  * kernel-data: test_reports/r15/w1/e14/kernel-data

Targets (the only write face of this file):
  * test_reports/r15_5d/arms/<arm>/userData/**
  * test_reports/r15_5d/arms/<arm>/kernel-data/**
  * test_reports/instances/dev-65/userData  = junction onto the arm userData
    (target dir only; single physical copy. Fallback = copy 3 files, recorded.)

Arms (frozen by CONTRACT.md):
  clean : new agents.db (sessions / session_messages / channel_task_subscriptions
          emptied; agents table + config preserved), NO blackbox_ring, kernel-data
          gets settings.json only (truth DB absent -> kernel creates a new one).
  storm : agents.db copied verbatim (199 sessions), kernel-data copied verbatim
          (truth_eureka.db + -wal/-shm) -> reproduces the E14 session load.

Secrets: config.json is copied byte-for-byte and NEVER opened/printed. provision.json
records only paths, counts and hashes; "api_key_logged": false is asserted by design.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
R155C = ROOT / "test_reports" / "r15_5d"
ARMS = R155C / "arms"
SRC_USER_DATA = ROOT / "test_reports" / "instances" / "dev-64" / "userData"
SRC_AGENTS_DB = SRC_USER_DATA / "Data" / "agents.db"
SRC_KERNEL_DATA = ROOT / "test_reports" / "r15" / "w1" / "e14" / "kernel-data"

LINK_PARENT = ROOT / "test_reports" / "instances" / "dev-65"
LINK_USER_DATA = LINK_PARENT / "userData"

UD_FILES = ("config.json", "api-server-config-cache.json")
CLEAN_TABLES = ("session_messages", "channel_task_subscriptions", "sessions")
# instance ports only: the dedicated bridge port is NOT part of provisioning (data only)
API_PORT = 23398
INSTANCE_PORTS = (5239, 9398, API_PORT, 23335)
NO_WINDOW = 0x08000000
T0 = time.monotonic()


class Blocked(Exception):
    pass


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, str(path))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ro(path):
    return sqlite3.connect("file:" + str(path).replace("\\", "/") + "?mode=ro", uri=True)


def counts(db_path):
    """Row counts; a failed query is recorded as an error string, NEVER as 0."""
    out = {"db": str(db_path), "sessions": None, "session_messages": None,
           "channel_task_subscriptions": None, "agents": None,
           "truth_events": None, "truth_sessions": None, "errors": {}}
    if not pathlib.Path(db_path).is_file():
        out["errors"]["db"] = "missing"
        return out
    try:
        con = _ro(db_path)
        try:
            tabs = {r[0] for r in con.execute(
                "select name from sqlite_master where type='table'")}
            for t in ("sessions", "session_messages", "channel_task_subscriptions", "agents"):
                if t in tabs:
                    out[t] = list(con.execute("select count(*) from " + t))[0][0]
            if "event" in tabs:
                out["truth_events"] = list(con.execute("select count(*) from event"))[0][0]
                try:
                    out["truth_sessions"] = list(con.execute(
                        "select count(distinct aggregate_id) from event "
                        "where type='session.created'"))[0][0]
                except Exception as exc:  # noqa: BLE001
                    out["errors"]["truth_sessions"] = str(exc)[:160]
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out["errors"]["open"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
    return out


def port_open(port):
    import socket
    s = socket.socket()
    s.settimeout(0.3)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def _is_linkish(p):
    p = pathlib.Path(p)
    try:
        if os.path.islink(p):
            return True
        return bool(getattr(p, "is_junction", lambda: False)())
    except OSError:
        return False


def _link_points_to(link, target):
    try:
        return (os.path.normcase(os.path.realpath(str(link)))
                == os.path.normcase(os.path.realpath(str(target))))
    except OSError:
        return False


def _reset_dir(p):
    p = pathlib.Path(p)
    if p.exists() and not _is_linkish(p):
        shutil.rmtree(p)
    p.mkdir(parents=True, exist_ok=True)


def _ensure_link(target):
    """instances/dev-65/userData -> arms/<arm>/userData (junction; fallback = copy)."""
    LINK_PARENT.mkdir(parents=True, exist_ok=True)
    marker = pathlib.Path(target) / ".r155c_provision_marker"
    marker.write_text("arm=%s\n" % pathlib.Path(target).parent.name, encoding="utf-8")
    if os.path.lexists(LINK_USER_DATA):
        if _is_linkish(LINK_USER_DATA) and _link_points_to(LINK_USER_DATA, target):
            ok = pathlib.Path(LINK_USER_DATA) / marker.name
            return {"mode": "junction", "reused": True, "verified": ok.is_file()}
        if _is_linkish(LINK_USER_DATA):
            os.rmdir(LINK_USER_DATA)
        elif LINK_USER_DATA.is_dir() and not any(LINK_USER_DATA.iterdir()):
            os.rmdir(LINK_USER_DATA)
        else:
            raise Blocked(
                "user_data_dir_occupied:%s (real non-empty dir; refusing to delete another "
                "instance's data - move it manually)" % LINK_USER_DATA)
    def _ascii(raw):
        # cmd.exe mklink prints in the OEM codepage; keep evidence ASCII-safe only.
        return raw.decode("mbcs", "replace").encode("ascii", "replace").decode("ascii")[:200]

    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(LINK_USER_DATA), str(target)],
                       capture_output=True, timeout=30, creationflags=NO_WINDOW)
    if r.returncode == 0 and _link_points_to(LINK_USER_DATA, target):
        ok = pathlib.Path(LINK_USER_DATA) / marker.name
        return {"mode": "junction", "reused": False, "verified": ok.is_file(),
                "stdout": _ascii(r.stdout or b"").strip()}
    # explicit, recorded fallback (never silent): copy the prepared files instead.
    LINK_USER_DATA.mkdir(parents=True, exist_ok=True)
    (LINK_USER_DATA / "Data").mkdir(parents=True, exist_ok=True)
    for name in UD_FILES:
        src = pathlib.Path(target) / name
        if src.is_file():
            shutil.copy2(src, LINK_USER_DATA / name)
    src_db = pathlib.Path(target) / "Data" / "agents.db"
    if src_db.is_file():
        shutil.copy2(src_db, LINK_USER_DATA / "Data" / "agents.db")
    return {"mode": "copied_to_instance_dir", "reused": False, "verified": True,
            "mklink_rc": r.returncode, "mklink_err": _ascii(r.stderr or b"").strip()}


def provision(arm):
    arm = (arm or "").strip().lower()
    if arm not in ("clean", "storm"):
        raise Blocked("arm_invalid:%r" % arm)
    busy = [p for p in INSTANCE_PORTS if port_open(p)]
    if busy:
        raise Blocked("arm_provision_instance_running:%s" % busy)
    if not SRC_AGENTS_DB.is_file():
        raise Blocked("source_agents_db_missing:%s" % SRC_AGENTS_DB)

    arm_root = ARMS / arm
    ud = arm_root / "userData"
    kd = arm_root / "kernel-data"

    # 1) reset ONLY data subtrees (cases/out/logs/evidence are preserved)
    _reset_dir(ud)
    (ud / "Data").mkdir(parents=True, exist_ok=True)
    _reset_dir(kd)

    # 2) userData: config + cache (byte copy, never opened) + agents.db
    copied_ud, missing_ud = [], []
    for name in UD_FILES:
        src = SRC_USER_DATA / name
        if not src.is_file():
            missing_ud.append(name)
            continue
        shutil.copy2(src, ud / name)
        copied_ud.append({"name": name, "bytes": src.stat().st_size})
    src_sha = sha256_file(SRC_AGENTS_DB)
    src_counts = counts(SRC_AGENTS_DB)
    shutil.copy2(SRC_AGENTS_DB, ud / "Data" / "agents.db")

    # 3) arm-specific agents.db state
    con = sqlite3.connect(str(ud / "Data" / "agents.db"))
    try:
        con.execute("PRAGMA foreign_keys=OFF")
        if arm == "clean":
            tabs = {r[0] for r in con.execute(
                "select name from sqlite_master where type='table'")}
            deleted = {}
            for t in CLEAN_TABLES:
                if t in tabs:
                    deleted[t] = con.execute("delete from " + t).rowcount
            con.commit()
        else:
            deleted = {}
    finally:
        con.close()
    dst_sha = sha256_file(ud / "Data" / "agents.db")
    dst_counts = counts(ud / "Data" / "agents.db")

    # 4) kernel-data
    kernel_files = []
    settings_copied = False
    if arm == "clean":
        src_settings = SRC_KERNEL_DATA / "settings.json"
        if src_settings.is_file():
            shutil.copy2(src_settings, kd / "settings.json")
            settings_copied = True
            kernel_files.append({"name": "settings.json", "bytes": src_settings.stat().st_size})
        truth_before = None
    else:
        excluded = []
        for item in sorted(SRC_KERNEL_DATA.iterdir(), key=lambda p: p.name):
            if item.name == "kernel_pid.json":
                # SAFETY: a stale PID record could point at an unrelated process after reuse.
                excluded.append("kernel_pid.json (stale runtime PID)")
                continue
            if item.is_dir():
                shutil.copytree(item, kd / item.name, dirs_exist_ok=True)
            else:
                shutil.copy2(item, kd / item.name)
            kernel_files.append({"name": item.name,
                                 "bytes": item.stat().st_size if item.is_file() else None,
                                 "is_dir": item.is_dir()})
        truth_before = counts(kd / "truth_eureka.db")

    # 4b) D-T3 fixture fix: the copied api-server disk cache carries the SOURCE instance's
    # API port (23397). At boot the Redux store is not ready yet, so the app falls back to
    # this cache and binds the wrong port -> dev never reaches the frozen API port.
    # Rewrite ONLY port/host; apiKey is preserved byte-for-byte and never logged.
    api_cache = ud / "api-server-config-cache.json"
    api_cache_info = {"present": api_cache.is_file()}
    if api_cache.is_file():
        try:
            cache = json.loads(api_cache.read_text(encoding="utf-8"))
            api_cache_info["port_before"] = cache.get("port")
            cache["port"] = API_PORT
            cache["host"] = "127.0.0.1"
            api_cache.write_text(json.dumps(cache, ensure_ascii=False, indent=2),
                                 encoding="utf-8")
            api_cache_info["port_after"] = API_PORT
            api_cache_info["ok"] = True
        except Exception as exc:  # noqa: BLE001
            api_cache_info["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
            api_cache_info["ok"] = False
    if not api_cache_info.get("ok"):
        raise Blocked("api_config_cache_not_rewritable:%s" % api_cache_info)

    # 5) dev-65 userData -> arm userData (single physical copy)
    link = _ensure_link(ud)

    out = {
        "value": "PROVISIONED",
        "ts": now(), "arm": arm, "wall_s": round(time.monotonic() - T0, 1),
        "sources": {"user_data": str(SRC_USER_DATA), "agents_db": str(SRC_AGENTS_DB),
                    "kernel_data": str(SRC_KERNEL_DATA)},
        "targets": {"arm_root": str(arm_root), "user_data": str(ud),
                    "kernel_data": str(kd), "instance_user_data_link": str(LINK_USER_DATA)},
        "user_data_link": link,
        "user_data_files": copied_ud, "user_data_missing": missing_ud,
        "api_server_config_cache": api_cache_info,
        "blackbox_ring_copied": (ud / "blackbox_ring").exists(),
        "agents_db": {
            "sha256_before": src_sha, "sha256_after": dst_sha,
            "counts_before": src_counts, "counts_after": dst_counts,
            "deleted_rows": deleted if arm == "clean" else "verbatim_copy",
        },
        "kernel_data": {"files": kernel_files, "settings_json_copied": settings_copied,
                        "excluded": excluded if arm == "storm" else [],
                        "truth_db_absent_by_design": arm == "clean",
                        "truth_counts_after_copy": truth_before},
        "expected": {"clean": {"sessions": 0}, "storm": {"sessions": 199}}[arm],
        "api_key_logged": False,
        "note": ("agents.db / config.json copied byte-for-byte; config.json never opened; "
                 "no secret is written to provision.json"),
    }
    # hard assertions (a silent 0/None is never accepted as success)
    if arm == "clean" and dst_counts.get("sessions") != 0:
        raise Blocked("clean_sessions_not_zero:%s" % dst_counts.get("sessions"))
    if arm == "storm" and dst_counts.get("sessions") != src_counts.get("sessions"):
        raise Blocked("storm_sessions_mismatch:%s!=%s" % (
            dst_counts.get("sessions"), src_counts.get("sessions")))
    if (ud / "blackbox_ring").exists():
        raise Blocked("blackbox_ring_copied_unexpectedly")
    write_json(arm_root / "provision.json", out)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    arm = None
    if "--arm" in argv:
        i = argv.index("--arm")
        if i + 1 < len(argv):
            arm = argv[i + 1]
    try:
        out = provision(arm)
    except Blocked as exc:
        print(json.dumps({"value": "BLOCKED", "reason": str(exc), "arm": arm},
                         ensure_ascii=False, indent=1))
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
