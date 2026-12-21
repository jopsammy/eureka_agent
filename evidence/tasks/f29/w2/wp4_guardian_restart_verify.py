# -*- coding: utf-8 -*-
"""WP4 受控重启 + 双证验证（2026-11-03）。

只做：settings 变体校验 -> guardian/kernel 受控重启 -> /global/health + lease + spawn.maskEnvKeys + GET /config。
不重启桥 8770；不碰 23333。
最后恢复：删除 .eureka/config/settings.json 并再重启一次（compat/default）。

用法：
  python test_reports/f29/w2/wp4_guardian_restart_verify.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = r"D:\eureka_agent"
MODULES = os.path.join(ROOT, "modules")
SETTINGS = os.path.join(ROOT, ".eureka", "config", "settings.json")
EVIDENCE = os.path.join(ROOT, "test_reports", "f29", "w2", "wp4_guardian_restart_verify.json")
EVENTS = os.path.join(ROOT, "test_reports", "kernel_standalone_events.log")
LEASE = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "kernel_instance.json")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
BASE = "http://127.0.0.1:4096"
DEADLINE_TOTAL_S = 290

START = time.time()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def left() -> float:
    return DEADLINE_TOTAL_S - (time.time() - START)


def emit(payload: dict) -> None:
    os.makedirs(os.path.dirname(EVIDENCE), exist_ok=True)
    with open(EVIDENCE, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def avail_mb() -> int:
    try:
        import psutil  # type: ignore
        return int(psutil.virtual_memory().available / (1024 * 1024))
    except Exception:
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return int(stat.ullAvailPhys / (1024 * 1024))


def listeners() -> list:
    out = []
    try:
        import psutil  # type: ignore
        for c in psutil.net_connections(kind="tcp"):
            if c.status == psutil.CONN_LISTEN and c.laddr:
                out.append((int(c.laddr.port), int(c.pid or -1)))
    except Exception:
        try:
            raw = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True,
                                 timeout=10, creationflags=NO_WINDOW).stdout
            for line in raw.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[3] == "LISTENING":
                    port = int(parts[1].rsplit(":", 1)[-1])
                    out.append((port, int(parts[4])))
        except Exception:
            pass
    return sorted(set(out))


def dev_listeners() -> list:
    bad = []
    for port, pid in listeners():
        if 5100 <= port <= 5299 or 9300 <= port <= 9499 or 23000 <= port <= 23999:
            if port == 23333:
                continue
            bad.append({"port": port, "pid": pid})
    return bad


def get_json(url: str, timeout: float = 3.0):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def wait_health(deadline_s: float = 60.0) -> dict:
    end = time.time() + min(deadline_s, max(5.0, left() - 20))
    last = None
    while time.time() < end:
        try:
            return {"ok": True, "health": get_json(BASE + "/global/health", 2.0), "at": now()}
        except Exception as exc:  # noqa: BLE001
            last = repr(exc)[:200]
            time.sleep(1.0)
    return {"ok": False, "error": last, "at": now()}


def wait_lease(deadline_s: float = 30.0) -> dict:
    end = time.time() + min(deadline_s, max(5.0, left() - 15))
    last = None
    while time.time() < end:
        try:
            with open(LEASE, "r", encoding="utf-8") as fh:
                lease = json.load(fh)
            if lease.get("state") == "ready" and lease.get("pid"):
                return {"ok": True, "lease": lease, "at": now()}
            last = {"state": lease.get("state"), "pid": lease.get("pid")}
        except Exception as exc:  # noqa: BLE001
            last = repr(exc)[:200]
        time.sleep(1.0)
    return {"ok": False, "last": last, "at": now()}


def read_last_spawn() -> dict:
    """返回 events 中最后一条 spawn 事件的 maskEnvKeys / pid / port。"""
    try:
        with open(EVENTS, "r", encoding="utf-8", errors="ignore") as fh:
            lines = fh.readlines()[-200:]
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": repr(exc)[:200]}
    for line in reversed(lines):
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if rec.get("event") == "spawn":
            return {"ok": True, "record": rec}
    return {"ok": False, "error": "no spawn event in tail"}


def run_cli(args: list, env_extra: dict | None = None) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = MODULES
    if env_extra:
        env.update(env_extra)
    try:
        p = subprocess.run([sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone", *args],
                           cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=max(10, int(left())), creationflags=NO_WINDOW)
        return {"rc": p.returncode, "stdout": (p.stdout or "")[-1200:], "stderr": (p.stderr or "")[-1200:]}
    except subprocess.TimeoutExpired:
        return {"rc": None, "error": "timeout"}


def validate_variant(doc: dict) -> list:
    try:
        import jsonschema  # type: ignore
        with open(os.path.join(ROOT, ".eureka", "config", "settings.schema.json"), "r", encoding="utf-8") as fh:
            schema = json.load(fh)
        return [f"{'/'.join(str(x) for x in e.path) or '<root>'}: {e.message}"
                for e in sorted(jsonschema.Draft7Validator(schema).iter_errors(doc), key=lambda e: list(e.path))]
    except Exception as exc:  # noqa: BLE001
        return [f"validator-unavailable: {exc!r}"]


def base_doc(migration_mode: str, mask_mode: str) -> dict:
    return {
        "schema_version": "1.0.0",
        "scope": "project",
        "eureka": {"initialized": True},
        "migration": {
            "mode": migration_mode,
            "sources": ["trae", "opencode"],
            "migrated_pairs": ["rules", "skills"] if migration_mode == "migrated" else [],
        },
        "mask": {"mode": mask_mode, "targets": ["trae", "opencode"]},
        "anchor_hotload": {"mode": "off", "anchors": []},
        "naming": {"auto": False, "prompt_ref": "config/naming-prompt.md"},
    }


def fetch_config() -> dict:
    for path in ("/config", "/api/config"):
        try:
            doc = get_json(BASE + path + "?directory=" + urllib.parse.quote(ROOT), 5.0)
            return {"ok": True, "path": path, "instructions": doc.get("instructions")}
        except Exception as exc:  # noqa: BLE001
            last = repr(exc)[:200]
    return {"ok": False, "error": last}


def fetch_skills() -> dict:
    try:
        doc = get_json(BASE + "/skill", 5.0)
        names = []
        if isinstance(doc, list):
            for item in doc:
                if isinstance(item, dict):
                    names.append(item.get("name") or item.get("id"))
        elif isinstance(doc, dict):
            names = list(doc.keys())[:50]
        return {"ok": True, "names": names}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": repr(exc)[:200]}


def restart_and_probe(state: str, doc: dict | None, *, kill_switch: bool = False) -> dict:
    rec = {"state": state, "startedAt": now(), "availBefore": avail_mb()}
    if doc is None:
        if os.path.isfile(SETTINGS):
            os.remove(SETTINGS)
        rec["settings"] = None
    else:
        errs = validate_variant(doc)
        rec["schemaErrors"] = errs
        with open(SETTINGS, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
        rec["settings"] = doc
    env_extra = {"EUREKA_MASK_DISABLE": "1"} if kill_switch else {}
    rec["stop"] = run_cli(["--stop"], env_extra)
    time.sleep(1.0)
    rec["restart"] = run_cli(["--restart", "--wait-ready", "60"], env_extra)
    rec["health"] = wait_health(60.0 if state != "restore" else 60.0)
    rec["lease"] = wait_lease(30.0)
    rec["spawn"] = read_last_spawn()
    rec["config"] = fetch_config()
    rec["skills"] = fetch_skills()
    rec["availAfter"] = avail_mb()
    rec["endedAt"] = now()
    return rec


def main() -> int:
    payload = {"title": "WP4 guardian restart verify", "startedAt": now(),
               "precheck": {}, "states": [], "errors": [], "restored": False}
    payload["precheck"]["availMB"] = avail_mb()
    payload["precheck"]["devListeners"] = dev_listeners()
    payload["precheck"]["allListenersSample"] = [
        {"port": p, "pid": pid} for p, pid in listeners() if p in (4096, 8770, 23333)]
    if payload["precheck"]["availMB"] < 8500:
        payload["errors"].append(f"avail {payload['precheck']['availMB']} < 8500; abort")
        emit(payload)
        print(json.dumps({"abort": "avail<8500"}, ensure_ascii=False))
        return 2
    if payload["precheck"]["devListeners"]:
        payload["errors"].append("other offset dev active; abort (coordination required)")
        emit(payload)
        print(json.dumps({"abort": "dev-active", "list": payload["precheck"]["devListeners"]}, ensure_ascii=False))
        return 3

    variants = [
        ("mask", base_doc("migrated", "mask")),
        ("dual_projection", base_doc("migrated", "dual_projection")),
        ("compat", base_doc("compat", "compat")),
        ("invalid", base_doc("compat", "mask")),
    ]

    try:
        for state, doc in variants:
            if left() < 60:
                payload["errors"].append(f"deadline near; skip {state}")
                break
            payload["states"].append(restart_and_probe(state, doc))
            emit(payload)
    finally:
        # 恢复：删除 settings -> 再重启一次（default compat），带 kill-switch 兜底仅当失败
        try:
            rec = restart_and_probe("restore", None)
            payload["states"].append(rec)
            ok = bool(rec.get("health", {}).get("ok") and rec.get("lease", {}).get("ok"))
            if not ok:
                payload["errors"].append("restore without settings failed; try kill-switch")
                rec2 = restart_and_probe("restore_kill_switch", None, kill_switch=True)
                payload["states"].append(rec2)
                ok = bool(rec2.get("health", {}).get("ok") and rec2.get("lease", {}).get("ok"))
            payload["restored"] = ok
            payload["finalAvailMB"] = avail_mb()
        except Exception as exc:  # noqa: BLE001
            payload["errors"].append(f"restore failed: {exc!r}")
        emit(payload)

    print(json.dumps({
        "restored": payload.get("restored"),
        "states": [{"state": s.get("state"),
                    "health": bool(s.get("health", {}).get("ok")),
                    "lease": bool(s.get("lease", {}).get("ok")),
                    "maskEnvKeys": (s.get("spawn", {}).get("record", {}) or {}).get("maskEnvKeys"),
                    "instructions": (s.get("config", {}) or {}).get("instructions"),
                    "availAfter": s.get("availAfter")} for s in payload["states"]],
        "errors": payload["errors"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
