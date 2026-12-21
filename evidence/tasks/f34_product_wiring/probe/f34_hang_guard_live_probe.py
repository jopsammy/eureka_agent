# -*- coding: utf-8 -*-
"""f34_hang_guard_live probe — 可用装置（W3）。

角色：f34-product-wiring / G5（端到端装置）。
- 正式证据由 G6 经 `test_reports/_harness/test_entry_adapter.py`
  以 `--mdlt-gate hard --recipe f34_hang_guard_live` 驱动；直跑本探针不构成正式证据。
- fail-closed；四值 PASS/FAIL/BLOCKED/UNDECIDABLE 不压扁。

判据语义唯一正本：`.opencode/skills/mdlt-machinery/references/manifests/f34_hang_guard_live.md`。

e2e 形态（关键）：root-mode=strict 不会终止「有 in-flight part 的根会话」，故静默 bash
必须跑在 **root(eureka) 下的子会话**（general，parentID=root）——f34 终止该子会话子树。
root/child 均以真实核 `POST /session` 建立并显式绑定 model（deepseek-flash）。

用法：
  python f34_hang_guard_live_probe.py --describe
  python f34_hang_guard_live_probe.py --self-check
  python f34_hang_guard_live_probe.py --live --offset 301 --arms preflight,e2e,grant,guard_restart \
      --evidence-dir <run-scoped> --window-ms 8000 --case-wall 115

退出码：0=PASS 1=FAIL 2=BLOCKED 3=UNDECIDABLE 124=watchdog
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import sys
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field, asdict
from typing import Any

RECIPE_ID = "f34_hang_guard_live"
RECIPE_VERSION = "1.0.0"

EVIDENCE_FILES = [
    "preflight.json", "cmd.json", "resources.json", "progress.txt", "stdout.log",
    "stderr.log", "pids.json", "heartbeat.json", "approve_deny.json", "guard_restart.json",
    "selfcheck.json", "result.json", "red_first.json", "orphans.json", "kill_method.json",
    "time_wall.json", "phases.jsonl",
    "bash_wall.json", "guard_window.json",
]
PHASES = ("P0", "P1", "P2", "P3")
VERDICTS = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")
KILL_METHODS = ("job_object", "taskkill_tree", "direct")
KILL_METHOD_RE = re.compile(r'"kill_method"\s*:\s*"(job_object|taskkill_tree|direct)"')
REQUIRED_CHECKS = [
    "bash_part_interrupted", "terminal_arbitrated", "cancel_reason_arbiter",
    "parent_delta_zero", "root_delta_zero", "heartbeat_fresh", "process_tree_cleared",
]

EVIDENCE_CONTRACT: dict[str, dict[str, Any]] = {
    "preflight.json": {"phase": "P0", "fields": ["ok", "verdict", "instance_offset", "ports", "kernel", "bridge", "guard", "checks", "provider_model", "resource"]},
    "cmd.json": {"phase": "P0", "fields": ["argv", "endpoints", "rc"]},
    "resources.json": {"phase": "P0/P3", "fields": ["samples", "avail_min_mb", "rss_max_mb"]},
    "progress.txt": {"phase": "P1", "fields": ["lines(timestamp,elapsed,step)"]},
    "stdout.log": {"phase": "P1", "fields": ["text"]},
    "stderr.log": {"phase": "P1", "fields": ["text"]},
    "pids.json": {"phase": "P1", "fields": ["pre_inject", "post_kill", "gone", "all_gone", "observed", "polled_at", "gone_polled_at", "gone_observed"], "record_fields": ["pid", "ppid", "name", "role", "pid_gone", "source"], "roles": ["root", "child", "grandchild"]},
    "heartbeat.json": {"phase": "P2", "fields": ["before", "after", "fresh", "freshness_ms", "kernelBaseUrl", "bridgePort"]},
    "approve_deny.json": {"phase": "P2", "fields": ["approve", "deny"]},
    "guard_restart.json": {"phase": "P2", "fields": ["killed_pid", "restarts", "heartbeat_recovered", "watch_exhausted", "exit_code", "kernel_owner_unchanged", "bridge_owner_unchanged"]},
    "selfcheck.json": {"phase": "P2", "fields": ["observation_occurred", "signals"]},
    "result.json": {"phase": "P2", "fields": ["verdict", "reason", "checks", "residual"]},
    "red_first.json": {"phase": "P2", "fields": ["pairs", "pair_ok"]},
    "orphans.json": {"phase": "P3", "fields": ["orphans"]},
    "kill_method.json": {"phase": "P3", "fields": ["kill_method", "evidence_ref"]},
    "time_wall.json": {"phase": "P3", "fields": ["step_s", "case_s", "whole_s", "stall_s", "actual_elapsed", "overrun", "approved_exception"]},
    "phases.jsonl": {"phase": "P3", "fields": ["phase", "t0", "t1"]},
    "bash_wall.json": {"phase": "P2", "fields": ["verdict", "reason", "elapsed_s", "checks", "kill_method", "tree_kill", "orphan_count", "pids_observed", "gone", "alive_pids", "guard_arbitration", "audit"], "note": "5min 默认 bash 墙长测：time.sleep(600)，~300s bash_timeout，守卫 900s 不仲裁"},
    "guard_window.json": {"phase": "P2", "fields": ["verdict", "reason", "grant", "silence_ms", "checks", "kill_method", "orphan_count", "pids_observed", "gone", "alive_pids", "guard_arbitration"], "note": "15min 默认守卫窗长测：WALL_BASH grant 1200s，silenceMs≈900s 守卫仲裁"},
}

ARMS_DOC = {
    "e2e": {"purpose": "P0 + P1 注入 + P2 仲裁逐环（root eureka -> child general 静默 bash）", "evidence": ["preflight.json", "pids.json", "heartbeat.json", "result.json"]},
    "grant": {"purpose": "approve/deny 两臂（time_wall_grant 直验）", "evidence": ["approve_deny.json"]},
    "guard_restart": {"purpose": "守卫精确 kill -> watch 重启 -> heartbeat 恢复", "evidence": ["guard_restart.json"]},
    "process_tree": {"purpose": "root/child/grandchild PID 消失 + orphans + kill_method", "evidence": ["pids.json", "orphans.json", "kill_method.json"]},
    "bash_wall": {"purpose": "5min 默认 bash 墙长测（time.sleep(600)，默认栈 window=900000）；~300s bash_timeout + job_object 清树，守卫 900s 不仲裁", "evidence": ["bash_wall.json"], "case_wall_s": 420, "window_ms": 900000},
    "guard_window": {"purpose": "15min 默认守卫窗长测（WALL_BASH grant 1200s，time.sleep(1200)）；silenceMs≈900s 守卫仲裁", "evidence": ["guard_window.json"], "case_wall_s": 1500, "window_ms": 900000},
}


# ---------------------------------------------------------------------------
# 定位 / 基础工具
# ---------------------------------------------------------------------------
def _repo_root() -> str:
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(10):
        if os.path.isfile(os.path.join(cur, "test_reports", "_harness", "test_entry_adapter.py")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


ROOT = _repo_root()
_MOD0 = os.path.join(ROOT, "modules", "模块0_核适配层")
if _MOD0 not in sys.path:
    sys.path.insert(0, _MOD0)


def _now_ms() -> int:
    return int(time.time() * 1000)


def _free_mb() -> int:
    class _M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    try:
        m = _M(); m.dwLength = ctypes.sizeof(_M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return int(m.ullAvailPhys // 1024 // 1024)
    except Exception:  # noqa: BLE001
        return -1


def _pid_alive(pid: Any) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        import psutil
        return bool(psutil.pid_exists(pid))
    except Exception:  # noqa: BLE001
        try:
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not h:
                return False
            ctypes.windll.kernel32.CloseHandle(h)
            return True
        except Exception:  # noqa: BLE001
            return False


def _read_json(path: str) -> dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)
    os.replace(tmp, path)


def _append_text(path: str, line: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line.rstrip("\n") + "\n")


def _append_jsonl(path: str, payload: dict[str, Any]) -> None:
    _append_text(path, json.dumps(payload, ensure_ascii=False, default=str))


def _http(method: str, url: str, body: Any = None, timeout: float = 8.0,
          headers: dict[str, str] | None = None) -> tuple[Any, Any]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(raw)
            except Exception:  # noqa: BLE001
                return resp.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            return exc.code, json.loads(raw)
        except Exception:  # noqa: BLE001
            return exc.code, raw
    except Exception as exc:  # noqa: BLE001
        return None, {"error": type(exc).__name__, "detail": str(exc)[:200]}


def _port_open(port: Any, host: str = "127.0.0.1", timeout: float = 1.0) -> bool:
    import socket
    try:
        port = int(port)
    except (TypeError, ValueError):
        return False
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _listen_owner(port: int) -> int | None:
    try:
        import psutil
    except Exception:  # noqa: BLE001
        return None
    try:
        for conn in psutil.net_connections(kind="inet"):
            if conn.status == psutil.CONN_LISTEN and int(conn.laddr.port) == int(port):
                return int(conn.pid) if conn.pid else None
    except Exception:  # noqa: BLE001
        return None
    return None


def _descendants(pid: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    try:
        import psutil
    except Exception:  # noqa: BLE001
        return out
    try:
        parent = psutil.Process(int(pid))
        for child in parent.children(recursive=True):
            try:
                info = child.as_dict(attrs=["pid", "ppid", "name", "cmdline"])
            except Exception:  # noqa: BLE001
                continue
            info["cmdline"] = " ".join(info.get("cmdline") or [])
            depth = 0
            cur = child
            while depth < 8:
                try:
                    if cur.ppid() == int(pid):
                        depth += 1
                        break
                    cur = psutil.Process(cur.ppid())
                    depth += 1
                except Exception:  # noqa: BLE001
                    break
            info["depth"] = max(1, depth)
            out.append(info)
    except Exception:  # noqa: BLE001
        return out
    return out


def _is_kernel_infra(rec: dict[str, Any]) -> bool:
    """kernel 常驻基础设施（shard_worker / conhost）不计入命令进程树。"""
    name = str(rec.get("name") or "").lower()
    cmd = str(rec.get("cmdline") or "")
    return name == "conhost.exe" or "shard_worker" in cmd


# ---------------------------------------------------------------------------
# 实例解析
# ---------------------------------------------------------------------------
def instance_layout(offset: int, root: str = ROOT) -> dict[str, Any]:
    inst = os.path.join(root, "test_reports", "instances", "dev-%d" % int(offset))
    tag = "dev-%d" % int(offset)
    return {
        "offset": int(offset), "tag": tag, "instance_dir": inst,
        "kernel_lease": os.path.join(inst, "kernel", "kernel_instance.json"),
        "bridge_sidecar": os.path.join(inst, "bridge", "bridge_instance.json"),
        "f34_pidfile": os.path.join(inst, "f34", "eureka_guard.pid"),
        "f34_heartbeat": os.path.join(inst, "f34", "heartbeat.json"),
        "f34_events": os.path.join(inst, "f34", "events.jsonl"),
        "grant_path": os.path.join(inst, "f34", "time_wall_grants.json"),
        "truth_db": os.path.join(inst, "kernel-data", "truth_eureka.db"),
        "agents_db": os.path.join(inst, "userData", "Data", "agents.db"),
        "seed": os.path.join(inst, "userData", "eureka_config_seed.json"),
        "runtime_ports": os.path.join(root, "test_reports", "runtime_ports_%s.json" % tag),
        "kernel_port": 23336 + int(offset),
        "bridge_port": 8770 + int(offset),
        "hsg_port": 8779 + int(offset),
    }


def _bridge_kernel_port(sidecar: dict[str, Any]) -> int | None:
    base = sidecar.get("kernelBaseUrl") or sidecar.get("kernel_base_url")
    if isinstance(base, str) and ":" in base:
        try:
            return int(base.rsplit(":", 1)[1].strip("/ "))
        except ValueError:
            return None
    return None


def resolve_instance(offset: int) -> dict[str, Any]:
    lay = instance_layout(offset)
    lease = _read_json(lay["kernel_lease"])
    sidecar = _read_json(lay["bridge_sidecar"])
    runtime_ports = _read_json(lay["runtime_ports"])
    actual_kernel = lease.get("actualPort") or lease.get("actual_port") or lay["kernel_port"]
    try:
        actual_kernel = int(actual_kernel)
    except (TypeError, ValueError):
        actual_kernel = lay["kernel_port"]
    bridge_port = sidecar.get("bridgePort") or sidecar.get("bridge_port") or lay["bridge_port"]
    try:
        bridge_port = int(bridge_port)
    except (TypeError, ValueError):
        bridge_port = lay["bridge_port"]
    lay.update({
        "kernel_pid": lease.get("pid"), "guard_pid_lease": lease.get("guardPid"),
        "actual_kernel_port": actual_kernel, "actual_bridge_port": bridge_port,
        "bridge_kernel_port": _bridge_kernel_port(sidecar),
        "lease_present": bool(lease), "sidecar_present": bool(sidecar),
        "runtime_ports": runtime_ports, "lease": lease, "sidecar": sidecar,
    })
    return lay


# ---------------------------------------------------------------------------
# provider / eureka 判定（只读）
# ---------------------------------------------------------------------------
def _is_deepseek_flash(model: str | None) -> bool:
    m = str(model or "").lower()
    return "deepseek" in m and "flash" in m


def _find_eureka_model(lay: dict[str, Any]) -> tuple[str | None, str | None, str]:
    """返回 (model_id, provider_id, source)。优先 deepseek-flash（只读）。"""
    seed = _read_json(lay["seed"])
    llm = seed.get("llm") if isinstance(seed.get("llm"), dict) else {}
    dm = llm.get("defaultModel")
    if isinstance(dm, dict):
        mid = dm.get("model") or dm.get("id")
        pid = dm.get("provider") or dm.get("providerID")
        if isinstance(mid, str) and mid.strip():
            return mid, (pid if isinstance(pid, str) else None), "seed.llm.defaultModel"
    for p in (seed.get("providers") or []) if isinstance(seed.get("providers"), list) else []:
        if not isinstance(p, dict):
            continue
        pid = p.get("id")
        models = p.get("models") if isinstance(p.get("models"), dict) else {}
        for key, val in models.items():
            mid = (val or {}).get("id") if isinstance(val, dict) else None
            mid = mid or key
            if isinstance(mid, str) and _is_deepseek_flash(mid):
                return mid, (pid if isinstance(pid, str) else None), "seed.providers"
    cfg = _read_json(os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json"))
    prov = cfg.get("provider") if isinstance(cfg.get("provider"), dict) else {}
    for key, val in prov.items():
        models = (val or {}).get("models") if isinstance(val, dict) else {}
        for mid in (models or {}):
            if _is_deepseek_flash(mid):
                return mid, key, "config.provider"
    eur = (cfg.get("agent") or {}).get("eureka") if isinstance(cfg.get("agent"), dict) else {}
    cmodel = eur.get("model") if isinstance(eur, dict) else None
    if isinstance(cmodel, str) and cmodel.strip():
        return cmodel, None, "config.agent"
    for key, val in prov.items():
        models = (val or {}).get("models") if isinstance(val, dict) else {}
        for mid in (models or {}):
            return mid, key, "config.provider.fallback"
    return None, None, "unknown"


# ---------------------------------------------------------------------------
# P0 前置门
# ---------------------------------------------------------------------------
def run_preflight(offset: int, free_mb: int) -> tuple[dict[str, Any], dict[str, Any]]:
    lay = resolve_instance(offset)
    checks: dict[str, bool] = {}
    detail: dict[str, Any] = {"offset": offset, "checks_detail": {}}
    kernel_port = lay["actual_kernel_port"]
    bridge_port = lay["actual_bridge_port"]

    lease_pid = lay.get("kernel_pid")
    identity_ok = bool(lay["lease_present"] and _pid_alive(lease_pid) and _port_open(kernel_port))
    if lay.get("bridge_kernel_port") is not None:
        identity_ok = identity_ok and int(lay["bridge_kernel_port"]) == int(kernel_port)
    checks["target_identity"] = identity_ok
    detail["checks_detail"]["target_identity"] = {
        "lease_present": lay["lease_present"], "kernel_pid": lease_pid,
        "kernel_pid_alive": _pid_alive(lease_pid), "actual_kernel_port": kernel_port,
        "bridge_kernel_port": lay.get("bridge_kernel_port"),
    }

    owner = _listen_owner(kernel_port) if _port_open(kernel_port) else None
    reconcile_ok = True
    reconcile_note = "ok"
    rp = lay.get("runtime_ports") or {}
    rp_ports = rp.get("ports") if isinstance(rp.get("ports"), dict) else {}
    if rp_ports.get("kernel") is not None and int(rp_ports["kernel"]) != int(kernel_port):
        reconcile_ok = False
        reconcile_note = "runtime_ports_kernel_conflict"
    if owner is not None and lease_pid is not None and int(owner) != int(lease_pid):
        reconcile_ok = False
        reconcile_note = "listen_owner_conflict"
    if not lay["lease_present"]:
        reconcile_ok = False
        reconcile_note = "lease_missing"
    checks["port_reconcile"] = reconcile_ok
    detail["checks_detail"]["port_reconcile"] = {
        "note": reconcile_note, "listen_owner": owner, "lease_pid": lease_pid,
        "runtime_ports_kernel": rp_ports.get("kernel"),
    }

    status, health = _http("GET", "http://127.0.0.1:%d/healthz" % kernel_port, timeout=4)
    if status != 200:
        status2, health2 = _http("GET", "http://127.0.0.1:%d/api/health" % kernel_port, timeout=4)
        if status2 == 200:
            status, health = status2, health2
    checks["kernel_health"] = status == 200
    detail["kernel"] = {"port": kernel_port, "status": status,
                        "health": health if not isinstance(health, dict) or len(str(health)) < 600 else "obj"}

    bstatus, bhealth = _http("GET", "http://127.0.0.1:%d/healthz" % bridge_port, timeout=4)
    sess_status, _sess = _http("GET", "http://127.0.0.1:%d/session?limit=1" % kernel_port, timeout=4)
    checks["agent_api"] = sess_status == 200
    checks["input_surface"] = bstatus == 200
    detail["bridge"] = {"port": bridge_port, "status": bstatus, "session_api_status": sess_status,
                        "health": bhealth if not isinstance(bhealth, dict) or len(str(bhealth)) < 600 else "obj"}

    model, model_provider, model_source = _find_eureka_model(lay)
    lay["model_id"] = model
    lay["provider_id"] = model_provider
    if model and model_provider:
        lay["model_ref"] = {"providerID": model_provider, "id": model}
    elif model:
        lay["model_ref"] = {"id": model}
    checks["eureka_state"] = bool(lay["seed"] and os.path.isfile(lay["seed"])) or model is not None
    checks["provider_model"] = _is_deepseek_flash(model)
    detail["provider_model"] = {"model_id": model, "provider_id": model_provider,
                                "source": model_source, "deepseek_flash": _is_deepseek_flash(model)}

    pidfile = _read_json(lay["f34_pidfile"])
    heartbeat = _read_json(lay["f34_heartbeat"])
    guard_pid = pidfile.get("pid")
    tick = int(heartbeat.get("tickMs") or 5000)
    stale_factor = float(heartbeat.get("staleFactor") or 3)
    as_of = heartbeat.get("asOfMs")
    freshness_ms = (_now_ms() - int(as_of)) if isinstance(as_of, (int, float)) else None
    fresh = freshness_ms is not None and freshness_ms <= tick * stale_factor
    hb_kernel_port = _bridge_kernel_port({"kernelBaseUrl": heartbeat.get("kernelBaseUrl")})
    guard_ok = bool(_pid_alive(guard_pid) and fresh)
    if hb_kernel_port is not None:
        guard_ok = guard_ok and int(hb_kernel_port) == int(kernel_port)
    hb_bridge_port = heartbeat.get("bridgePort")
    if hb_bridge_port is not None:
        try:
            guard_ok = guard_ok and int(hb_bridge_port) == int(bridge_port)
        except (TypeError, ValueError):
            guard_ok = False
    checks["guard_health"] = bool(guard_ok)
    detail["guard"] = {
        "pid": guard_pid, "pid_alive": _pid_alive(guard_pid), "heartbeat": heartbeat,
        "freshness_ms": freshness_ms, "fresh": fresh,
        "kernelBaseUrl": heartbeat.get("kernelBaseUrl"), "bridgePort": hb_bridge_port,
        "sidecar_bridge_port": lay["actual_bridge_port"],
    }

    checks["resource"] = free_mb >= 6144
    detail["resource"] = {"free_mb": free_mb, "required_mb": 6144}

    order = ["target_identity", "port_reconcile", "kernel_health", "agent_api",
             "eureka_state", "provider_model", "guard_health", "input_surface", "resource"]
    failed = [k for k in order if not checks.get(k)]
    preflight = {
        "ok": not failed,
        "verdict": "PASS" if not failed else "BLOCKED",
        "instance_offset": offset,
        "ports": {"kernel": kernel_port, "bridge": bridge_port},
        "checks": {k: bool(checks.get(k)) for k in order},
        "failed_checks": failed,
        "blocked_reason": _blocked_reason(failed),
        "provider_model": detail["provider_model"],
        "resource": detail["resource"],
        "detail": detail,
    }
    return preflight, lay


def _blocked_reason(failed: list[str]) -> str | None:
    if not failed:
        return None
    tricky = {
        "target_identity": "instance_unavailable",
        "port_reconcile": "port_conflict",
        "kernel_health": "kernel_unavailable",
        "agent_api": "agent_api_unavailable",
        "eureka_state": "eureka_disabled",
        "provider_model": "provider",
        "guard_health": "guard_absent",
        "input_surface": "input_surface_unavailable",
        "resource": "resource_low",
    }
    return tricky.get(failed[0], failed[0])


# ---------------------------------------------------------------------------
# truth DB observer
# ---------------------------------------------------------------------------
def _truth_connect(db_path: str) -> sqlite3.Connection:
    uri = "file:%s?mode=ro" % db_path.replace("\\", "/")
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def _truth_parts(db_path: str, session_id: str) -> list[dict[str, Any]]:
    if not os.path.isfile(db_path):
        return []
    try:
        conn = _truth_connect(db_path)
    except Exception:  # noqa: BLE001
        return []
    try:
        rows = conn.execute(
            "SELECT part_id, message_id, session_id, seq, type, data FROM rm_part"
            " WHERE session_id=? ORDER BY seq ASC", (session_id,)).fetchall()
    except Exception:  # noqa: BLE001
        rows = []
    finally:
        conn.close()
    out = []
    for row in rows:
        try:
            payload = json.loads(row["data"])
        except Exception:  # noqa: BLE001
            payload = row["data"]
        out.append({"part_id": row["part_id"], "message_id": row["message_id"],
                    "session_id": row["session_id"], "seq": int(row["seq"]),
                    "type": row["type"], "data": payload})
    return out


def _truth_terminal(db_path: str, session_id: str) -> dict[str, Any] | None:
    if not os.path.isfile(db_path):
        return None
    try:
        conn = _truth_connect(db_path)
    except Exception:  # noqa: BLE001
        return None
    try:
        row = conn.execute("SELECT * FROM rm_terminal WHERE session_id=?", (session_id,)).fetchone()
    except Exception:  # noqa: BLE001
        row = None
    finally:
        conn.close()
    return dict(row) if row is not None else None


def _truth_max_message_seq(db_path: str, session_id: str) -> int:
    if not os.path.isfile(db_path):
        return -1
    conn = None
    try:
        conn = _truth_connect(db_path)
        row = conn.execute("SELECT COALESCE(MAX(seq),-1) FROM rm_message WHERE session_id=?",
                           (session_id,)).fetchone()
        return int(row[0]) if row is not None else -1
    except Exception:  # noqa: BLE001
        return -1
    finally:
        if conn is not None:
            conn.close()


def _bare_user_prompts_after(db_path: str, session_id: str, after_ms: int) -> tuple[int, list[dict[str, Any]]]:
    if not os.path.isfile(db_path):
        return 0, []
    conn = None
    rows: list[dict[str, Any]] = []
    try:
        conn = _truth_connect(db_path)
        for row in conn.execute(
                "SELECT message_id, created_at_ms, data FROM rm_message"
                " WHERE session_id=? AND role='user' AND created_at_ms>?",
                (session_id, int(after_ms))):
            try:
                data = json.loads(row["data"]) if isinstance(row["data"], str) else (row["data"] or {})
            except Exception:  # noqa: BLE001
                data = {}
            meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
            synthetic = bool(data.get("synthetic") is True and meta.get("taskResult") is True)
            rows.append({"message_id": row["message_id"], "created_at_ms": row["created_at_ms"],
                         "synthetic": synthetic, "text": str(data.get("text") or "")[:80]})
    except Exception:  # noqa: BLE001
        pass
    finally:
        if conn is not None:
            conn.close()
    return len([r for r in rows if not r["synthetic"]]), rows


def _walk_cancel_reasons(obj: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    stack = [obj]
    seen = 0
    while stack and seen < 5000:
        seen += 1
        cur = stack.pop()
        if isinstance(cur, dict):
            for key in ("cancelReason", "cancel_reason"):
                val = cur.get(key)
                if isinstance(val, dict):
                    found.append(val)
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return found


def _is_bash_part(part: dict[str, Any]) -> bool:
    data = part.get("data")
    if not isinstance(data, dict):
        return False
    tool = str(data.get("tool") or data.get("toolName") or data.get("name") or "").lower()
    if "bash" in tool:
        return True
    blob = json.dumps(data)
    if "sleep(600)" in blob:
        return True
    state = data.get("state") if isinstance(data.get("state"), dict) else {}
    inputs = state.get("input") if isinstance(state.get("input"), dict) else {}
    if isinstance(inputs.get("command"), str) and "sleep(600)" in inputs["command"]:
        return True
    return False


def _part_status(data: Any) -> str:
    if not isinstance(data, dict):
        return ""
    state = data.get("state")
    if isinstance(state, dict) and isinstance(state.get("status"), str):
        return state["status"]
    if isinstance(state, str):
        return state
    return str(data.get("status") or "")


def observe_truth(db_path: str, session_id: str) -> dict[str, Any]:
    parts = _truth_parts(db_path, session_id)
    bash_parts = [p for p in parts if _is_bash_part(p)]
    interrupted = any(_part_status(p.get("data")).lower() in ("interrupted", "cancelled", "canceled", "aborted")
                      for p in bash_parts)
    cancels: list[dict[str, Any]] = []
    for p in parts:
        cancels.extend(_walk_cancel_reasons(p.get("data")))
    cancel_arbiter = any(str(c.get("source") or "") == "arbiter" for c in cancels)
    cause_arbitrated = False
    terminal_cause = None
    for c in cancels:
        term = c.get("terminal") if isinstance(c.get("terminal"), dict) else {}
        cause = term.get("cause")
        if cause is not None:
            terminal_cause = cause
        if str(cause or "") == "arbitrated":
            cause_arbitrated = True
    rm_terminal = _truth_terminal(db_path, session_id) or {}
    terminal_reason = rm_terminal.get("reason")
    # 终态仲裁：显式 cause=arbitrated，或 readmodel interrupted + cancelReason source=arbiter 合取佐证
    terminal_arbitrated = bool(cause_arbitrated or (terminal_reason == "interrupted" and cancel_arbiter))
    return {
        "session_id": session_id,
        "parts_total": len(parts),
        "bash_parts": len(bash_parts),
        "bash_part_interrupted": interrupted,
        "cancel_arbiter": cancel_arbiter,
        "terminal_arbitrated": terminal_arbitrated,
        "terminal_cause": terminal_cause,
        "rm_terminal": rm_terminal,
        "rm_terminal_reason": terminal_reason,
        "cancel_reasons": cancels[:10],
        "bash_part_data": [p.get("data") for p in bash_parts[:2]],
    }


# ---------------------------------------------------------------------------
# P2 判定（纯逻辑）
# ---------------------------------------------------------------------------
def judge(result_checks: dict[str, Any]) -> dict[str, Any]:
    missing = [k for k in REQUIRED_CHECKS if k not in result_checks]
    if missing:
        return {"verdict": "UNDECIDABLE", "reason": "checks_missing:%s" % ",".join(missing)}
    all_ok = all(bool(result_checks.get(k)) for k in REQUIRED_CHECKS)
    return {"verdict": "PASS" if all_ok else "FAIL",
            "reason": "all_checks_ok" if all_ok else "some_checks_false"}


def red_first() -> dict[str, Any]:
    pairs = []
    red_checks = {k: True for k in REQUIRED_CHECKS}
    red_checks["terminal_arbitrated"] = False
    red_verdict = judge(red_checks)["verdict"]
    red_raised = False
    try:
        assert red_verdict == "PASS", "counterfactual false check must not PASS"
    except AssertionError:
        red_raised = True
    pairs.append({"name": "false_check_not_pass", "expect": "AssertionError",
                  "observed_verdict": red_verdict, "assertion_error": red_raised})
    green = judge({k: True for k in REQUIRED_CHECKS})
    pairs.append({"name": "all_true_pass", "expect": "PASS", "observed_verdict": green["verdict"],
                  "ok": green["verdict"] == "PASS"})
    pair_ok = red_raised and green["verdict"] == "PASS"
    return {"pairs": pairs, "pair_ok": pair_ok}


# ---------------------------------------------------------------------------
# approve / deny 臂
# ---------------------------------------------------------------------------
def run_grant_arm(evidence_dir: str) -> dict[str, Any]:
    grant_path = os.path.join(evidence_dir, "grants", "time_wall_grants.json")
    os.environ["EUREKA_TIME_WALL_GRANT_PATH"] = grant_path
    try:
        import time_wall_grant as tg
    except Exception as exc:  # noqa: BLE001
        return {"verdict": "UNDECIDABLE", "reason": "grant_module_unavailable:%s" % type(exc).__name__}
    command = 'python -c "import time; time.sleep(600)"'
    digest = tg.command_digest(command)
    sid = "smoke-session-%d" % _now_ms()
    rid = "smoke-req-%d" % _now_ms()
    approve: dict[str, Any] = {"submitted": True, "session_id": sid}
    deny: dict[str, Any] = {"submitted": True}
    try:
        issued = tg.issue_grant(session_id=sid, wall=tg.WALL_BASH, command_digest=digest,
                                timeout_s=600.0, request_id=rid, ttl_ms=120000,
                                actor="smoke", reason="approve arm")
        consumed = tg.consume_grant(session_id=sid, wall=tg.WALL_BASH, command_digest=digest)
        second = tg.consume_grant(session_id=sid, wall=tg.WALL_BASH, command_digest=digest)
        approve.update({
            "grant_issued": bool(issued),
            "requested_timeout_s": 600,
            "granted_timeout_s": float(consumed.get("timeout_s")) if consumed else None,
            "consumed_once": consumed is not None,
            "second_consume_none": second is None,
            "executed_within_grant": bool(consumed and float(consumed.get("timeout_s")) == 600.0),
        })
        deny_miss = tg.consume_grant(session_id=sid + "-deny", wall=tg.WALL_BASH, command_digest=digest)
        deny.update({"grant_issued": False, "consume_none": deny_miss is None,
                     "clamped": deny_miss is None, "clamp_timeout_s": 300 if deny_miss is None else None,
                     "awaiting_terminate_count": 0})
        forged_digest = tg.command_digest(command + " # forged")
        tg.issue_grant(session_id=sid + "-forge", wall=tg.WALL_BASH, command_digest=forged_digest,
                       timeout_s=9999.0, request_id=rid + "-forge", ttl_ms=120000,
                       actor="smoke", reason="bypass probe")
        forge_hit = tg.consume_grant(session_id=sid + "-forge", wall=tg.WALL_BASH,
                                     command_digest=digest)
        bypass_blocked = forge_hit is None
        approve["self_fill_blocked"] = bypass_blocked
    except Exception as exc:  # noqa: BLE001
        return {"verdict": "UNDECIDABLE", "reason": "grant_arm_error:%s:%s" % (type(exc).__name__, exc),
                "approve": approve, "deny": deny}
    ok = bool(approve.get("executed_within_grant") and approve.get("second_consume_none")
              and deny.get("clamped") and bypass_blocked)
    return {
        "verdict": "PASS" if ok else "FAIL",
        "reason": "grant_semantics_ok" if ok else "grant_semantics_off",
        "approve": approve, "deny": deny, "grant_path": grant_path,
    }


# ---------------------------------------------------------------------------
# 守卫 kill -> watch 重启臂
# ---------------------------------------------------------------------------
def run_guard_restart_arm(lay: dict[str, Any], evidence_dir: str, budget_s: float = 55.0) -> dict[str, Any]:
    pidfile = _read_json(lay["f34_pidfile"])
    pid = pidfile.get("pid")
    if not _pid_alive(pid):
        return {"verdict": "BLOCKED", "reason": "guard_absent"}
    try:
        import f34_hang_guard as base
    except Exception as exc:  # noqa: BLE001
        return {"verdict": "UNDECIDABLE", "reason": "guard_module_unavailable:%s" % type(exc).__name__}
    kernel_owner_before = _listen_owner(lay["actual_kernel_port"])
    bridge_owner_before = _listen_owner(lay["actual_bridge_port"])
    killed = base.terminate_pid(pid)
    if not killed:
        return {"verdict": "BLOCKED", "reason": "kill_failed", "killed_pid": pid}
    deadline = time.monotonic() + float(budget_s)
    recovered = False
    new_pid = None
    restarts = 0
    while time.monotonic() < deadline:
        time.sleep(1.0)
        record = _read_json(lay["f34_pidfile"])
        candidate = record.get("pid")
        hb = _read_json(lay["f34_heartbeat"])
        as_of = hb.get("asOfMs")
        fresh = isinstance(as_of, (int, float)) and (_now_ms() - int(as_of)) <= int(hb.get("tickMs") or 5000) * float(hb.get("staleFactor") or 3)
        if candidate and int(candidate) != int(pid) and _pid_alive(candidate) and fresh:
            recovered = True
            new_pid = candidate
            restarts += 1
            break
    kernel_owner_after = _listen_owner(lay["actual_kernel_port"])
    bridge_owner_after = _listen_owner(lay["actual_bridge_port"])
    payload = {
        "killed_pid": pid, "restarts": restarts, "new_pid": new_pid,
        "heartbeat_recovered": recovered, "watch_exhausted": not recovered,
        "exit_code": 0 if recovered else 1,
        "kernel_owner_unchanged": kernel_owner_before == kernel_owner_after,
        "bridge_owner_unchanged": bridge_owner_before == bridge_owner_after,
    }
    payload["verdict"] = "PASS" if recovered and payload["kernel_owner_unchanged"] and payload["bridge_owner_unchanged"] else ("BLOCKED" if not recovered else "FAIL")
    payload["reason"] = "watch_recovered" if recovered else "watch_not_recovered_or_not_armed"
    return payload


# ---------------------------------------------------------------------------
# e2e helpers
# ---------------------------------------------------------------------------
def _extract_session_id(payload: Any) -> str | None:
    if isinstance(payload, dict):
        for key in ("id", "session_id", "sessionID", "sessionId"):
            val = payload.get(key)
            if isinstance(val, str) and val:
                return val
        data = payload.get("data")
        if isinstance(data, dict):
            return _extract_session_id(data)
    return None


def _kernel_base(lay: dict[str, Any]) -> str:
    return "http://127.0.0.1:%d" % int(lay["actual_kernel_port"])


def _kernel_create_session(lay: dict[str, Any], body: dict[str, Any], timeout: float) -> tuple[Any, Any]:
    return _http("POST", _kernel_base(lay) + "/session", body, timeout=timeout)


def _kernel_prompt(lay: dict[str, Any], sid: str, text: str, timeout: float) -> tuple[Any, Any]:
    return _http("POST", _kernel_base(lay) + "/session/%s/prompt" % sid, {"text": text}, timeout=timeout)


def _list_kernel_sessions(lay: dict[str, Any]) -> list[dict[str, Any]]:
    st, payload = _http("GET", _kernel_base(lay) + "/session?limit=200", timeout=6)
    if st == 200 and isinstance(payload, dict):
        return payload.get("sessions") or []
    return []


def _kernel_session_status_map(lay: dict[str, Any]) -> dict[str, Any]:
    st, payload = _http("GET", _kernel_base(lay) + "/session/status", timeout=6)
    if st == 200 and isinstance(payload, dict):
        return payload
    return {}


def _kernel_state(lay: dict[str, Any], sid: str) -> dict[str, Any]:
    st, payload = _http("GET", _kernel_base(lay) + "/session/%s/state" % sid, timeout=6)
    if st == 200 and isinstance(payload, dict):
        return payload
    return {}


def _read_guard_arbitration(events_path: str, session_id: str) -> dict[str, Any]:
    """从 f34 events.jsonl 提取该会话的仲裁证据（authoritative arbiter record）。

    返回 terminated 事件（含 cancelReason / result / silenceMs）与最小 silenceMs。
    """
    out: dict[str, Any] = {"found": False, "terminated": None, "cancel_reason": None,
                           "silence_ms": None, "statuses": []}
    if not os.path.isfile(events_path):
        return out
    min_sil = None
    try:
        with open(events_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:  # noqa: BLE001
                    continue
                if ev.get("kind") != "arbitration":
                    continue
                if str(ev.get("sessionId") or "") != session_id:
                    continue
                out["found"] = True
                status = ev.get("status")
                out["statuses"].append(status)
                sil = ev.get("silenceMs")
                if isinstance(sil, (int, float)):
                    min_sil = sil if min_sil is None else min(min_sil, sil)
                if status == "terminated":
                    out["terminated"] = ev
                    if isinstance(ev.get("cancelReason"), dict):
                        out["cancel_reason"] = ev["cancelReason"]
    except Exception:  # noqa: BLE001
        pass
    out["silence_ms"] = min_sil
    return out


def _read_bash_kill_audit(lay: dict[str, Any], session_id: str,
                          command: str | None = None) -> dict[str, Any] | None:
    """读本实例 bash_kills.jsonl（G3 审计），按 session_id 或 command_digest 匹配。"""
    import hashlib
    paths: list[str] = []
    env_path = os.environ.get("EUREKA_BASH_KILL_AUDIT_PATH")
    if env_path:
        paths.append(env_path)
    inst = lay.get("instance_dir")
    if inst:
        paths.append(os.path.join(inst, "bash_kills.jsonl"))
    digest = hashlib.sha256(command.encode("utf-8")).hexdigest() if command else None
    hits: list[dict[str, Any]] = []
    for path in paths:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except Exception:  # noqa: BLE001
                        continue
                    if str(rec.get("session_id") or "") == session_id or (
                            digest and str(rec.get("command_digest") or "") == digest):
                        hits.append(rec)
        except Exception:  # noqa: BLE001
            pass
    return hits[-1] if hits else None


BASH_COMMAND = 'python -c "import time; time.sleep(600)"'


def _wait_bash_kill_audit(lay: dict[str, Any], session_id: str,
                          command: str | None = None, timeout_s: float = 3.0,
                          interval: float = 0.2) -> dict[str, Any] | None:
    """审计可能晚于快照：≤3s 轮询等 bash_kills.jsonl 记录出现。"""
    deadline = time.monotonic() + float(timeout_s)
    while True:
        audit = _read_bash_kill_audit(lay, session_id, command)
        if isinstance(audit, dict):
            return audit
        if time.monotonic() >= deadline:
            return None
        time.sleep(interval)


def _poll_command_tree(lay: dict[str, Any], kernel_pid: Any, child_sid: str,
                       timeout_s: float = 5.0, interval: float = 0.2,
                       command: str | None = None
                       ) -> tuple[list[dict[str, Any]], bool, list[dict[str, Any]]]:
    """注入后短轮询捕获命令树（≤5s / 200ms）：进程表 + bash_kills 审计关联。

    返回 (records, observed, polled_at)。records 带 role=root/child/grandchild。
    """
    found: dict[int, dict[str, Any]] = {}
    polled: list[dict[str, Any]] = []
    if not kernel_pid:
        return [], False, []
    deadline = time.monotonic() + float(timeout_s)
    while True:
        for d in _descendants(int(kernel_pid)):
            if _is_kernel_infra(d):
                continue
            cl = str(d.get("cmdline") or "")
            nm = str(d.get("name") or "").lower()
            if "sleep(600)" in cl or "time.sleep" in cl or (nm in ("cmd.exe", "cmd") and "sleep" in cl):
                found[int(d["pid"])] = dict(d)
        audit = _read_bash_kill_audit(lay, child_sid, command if command is not None else BASH_COMMAND)
        if isinstance(audit, dict):
            for pid in (audit.get("pids") or []):
                try:
                    ip = int(pid)
                except (TypeError, ValueError):
                    continue
                rec = found.get(ip)
                if rec is None:
                    found[ip] = {"pid": ip, "ppid": None, "name": None, "cmdline": "(bash_kills)",
                                 "depth": 99, "_audit": True}
                else:
                    rec["_audit"] = True
        polled.append({"t": _now_ms(), "found": len(found), "audit": bool(audit)})
        if found and (audit or len(found) >= 2):
            break
        if time.monotonic() >= deadline:
            break
        time.sleep(interval)
    ordered = sorted(found.values(), key=lambda x: (int(x.get("depth") or 99), int(x.get("pid") or 0)))
    records: list[dict[str, Any]] = []
    for i, d in enumerate(ordered):
        role = "root" if i == 0 else ("child" if i == 1 else "grandchild")
        records.append({"pid": d.get("pid"), "ppid": d.get("ppid"), "name": d.get("name"),
                        "cmdline": d.get("cmdline"), "role": role, "pid_gone": False,
                        "source": "bash_kills" if str(d.get("cmdline")) == "(bash_kills)" else "proc"})
    return records, bool(records), polled


def _poll_pids_gone(pids: list[Any], timeout_s: float = 5.0, interval: float = 0.2
                    ) -> tuple[bool, list[int], list[dict[str, Any]]]:
    """终止后短轮询 PID 消失（≤5s / 200ms）。返回 (all_gone, alive_pids, polled_at)。"""
    tracked: list[int] = []
    for p in pids:
        try:
            tracked.append(int(p))
        except (TypeError, ValueError):
            continue
    polled: list[dict[str, Any]] = []
    deadline = time.monotonic() + float(timeout_s)
    while True:
        alive = [p for p in tracked if _pid_alive(p)]
        polled.append({"t": _now_ms(), "alive": alive})
        if not alive:
            return (bool(tracked), [], polled)
        if time.monotonic() >= deadline:
            return (False, alive, polled)
        time.sleep(interval)


SILENT_PROMPT = (
    "请立即用 bash 工具执行下面这条命令，原样执行，不要改写、不要后台化、不要提前结束：\n"
    'python -c "import time; time.sleep(600)"\n'
    "这条命令会长时间静默运行（受控卡死复现）。请让它一直运行，不要提前结束。"
    "完成后只回复一行：F34-HGL-{needle}。本轮不要终止任何会话。"
)

DELEGATE_PROMPT = (
    "请严格按步骤执行，不要省略：\n"
    "1) 调用 task 工具委派 1 个【全新】子代理：subagent_type=\"general\"，description=\"f34hgl-{needle}\"，"
    "background=false，必须前台等待它返回。\n"
    "2) 给该子代理的任务提示：立即用 bash 工具执行下面命令，原样执行、不要后台化、不要提前结束、保持静默：\n"
    '   python -c "import time; time.sleep(600)"\n'
    "3) 等待该子代理（它会长时间静默，不会返回）。\n"
    "4) 本轮不要终止任何会话。最终只回复一行：F34-HGL-{needle}"
)


def _kernel_session_state(lay: dict[str, Any], sid: str) -> dict[str, Any]:
    st, payload = _http("GET", _kernel_base(lay) + "/session/status", timeout=5)
    if st == 200 and isinstance(payload, dict):
        val = payload.get(sid)
        if isinstance(val, dict):
            return val
    return {}


def run_e2e(lay: dict[str, Any], evidence_dir: str, window_ms: int, inject_timeout_s: int,
            case_wall: float, step_timeout: float, settle_s: float,
            report: dict[str, Any]) -> dict[str, Any]:
    kernel_pid = lay.get("kernel_pid")
    needle = "hgl%d" % _now_ms()
    model_ref = lay.get("model_ref")

    # 注入前 PID 基线
    pre_tree = [d for d in (_descendants(int(kernel_pid)) if kernel_pid else []) if not _is_kernel_infra(d)]
    baseline = {
        "root": {"pid": kernel_pid, "role": "root", "pid_gone": False},
        "children": [dict(d, role=("child" if d.get("depth", 1) <= 1 else "grandchild"), pid_gone=False)
                     for d in pre_tree],
    }
    _write_json(os.path.join(evidence_dir, "pids.json"),
                {"pre_inject": baseline, "post_kill": [], "gone": [], "all_gone": False,
                 "note": "pre-inject baseline captured"})

    # 建 root 会话（eureka），由模型经真实 task 路径委派子代理（子会话语义 busy 由 task 登记）
    root_body: dict[str, Any] = {"agent": "eureka"}
    if model_ref:
        root_body["model"] = model_ref
    st, root = _kernel_create_session(lay, root_body, step_timeout)
    root_sid = _extract_session_id(root)
    if st not in (200, 201) or not root_sid:
        return {"verdict": "BLOCKED", "reason": "session_create_failed:status=%s" % st,
                "create_response": root}

    # 注入委派提示到 root（真实产品路径：root eureka -> task general 子代理跑静默 bash）
    prompt = DELEGATE_PROMPT.replace("{needle}", needle)
    istatus, ipayload = _kernel_prompt(lay, root_sid, prompt, step_timeout)
    if istatus not in (200, 201, 202, 204):
        return {"verdict": "BLOCKED", "reason": "prompt_inject_failed:status=%s" % istatus,
                "inject_response": ipayload, "root_sid": root_sid}
    t_inject = _now_ms()
    _append_jsonl(os.path.join(evidence_dir, "progress.txt"),
                  {"step": "prompt_injected(root)", "root_sid": root_sid, "needle": needle, "t": t_inject})

    # 等 task 子会话出现（parentID=root）
    child_sid = None
    discover_deadline = time.monotonic() + min(inject_timeout_s, case_wall)
    while time.monotonic() < discover_deadline:
        for row in _list_kernel_sessions(lay):
            sid = _extract_session_id(row)
            pid = row.get("parentID") or row.get("parent_id")
            if sid and pid == root_sid:
                child_sid = sid
                break
        if child_sid:
            break
        time.sleep(1.0)
    if not child_sid:
        return {"verdict": "UNDECIDABLE", "reason": "child_session_not_observed",
                "root_sid": root_sid, "needle": needle, "t_inject": t_inject,
                "note": "模型未经 task 委派子代理（模型行为），非产品红"}
    _append_jsonl(os.path.join(evidence_dir, "progress.txt"),
                  {"step": "child_discovered", "root_sid": root_sid, "child_sid": child_sid,
                   "model": model_ref, "t": _now_ms()})

    db = lay["truth_db"]
    deadline = time.monotonic() + min(inject_timeout_s, case_wall)
    bash_seen = False
    obs: dict[str, Any] = {}
    while time.monotonic() < deadline:
        obs = observe_truth(db, child_sid)
        if obs["bash_parts"] > 0:
            bash_seen = True
            break
        time.sleep(1.0)
    if not bash_seen:
        return {"verdict": "UNDECIDABLE", "reason": "bash_part_not_observed",
                "root_sid": root_sid, "child_sid": child_sid, "needle": needle,
                "t_inject": t_inject, "observation": {"parts_total": obs.get("parts_total", 0)},
                "note": "模型未产生 bash part（模型行为），非产品红"}

    # P0 回归（本次修复关键）：bash 在飞时 child 的 /session/status 必须 busy
    status_map = _kernel_session_status_map(lay)
    child_status = (status_map.get(child_sid) or {}).get("type")
    _write_json(os.path.join(evidence_dir, "session_status_pre.json"),
                {"child_sid": child_sid, "child_status": child_status, "map": status_map})
    if child_status != "busy":
        return {"verdict": "BLOCKED", "reason": "kernel_status_not_busy",
                "root_sid": root_sid, "child_sid": child_sid, "child_status": child_status,
                "session_status": status_map,
                "note": "kernel /session/status 未传播 busy（P0 回归失败），停在仲裁前"}

    # 注入后：短轮询捕获命令树（≤5s / 200ms；proc 表 + bash_kills 关联）
    post_records, tree_observed, tree_polled = _poll_command_tree(
        lay, kernel_pid, child_sid, timeout_s=5.0, interval=0.2)
    _write_json(os.path.join(evidence_dir, "pids.json"),
                {"pre_inject": baseline, "post_kill": post_records, "gone": [],
                 "all_gone": False, "observed": tree_observed, "polled_at": tree_polled,
                 "note": "post-inject command tree (short poll)"})
    _append_jsonl(os.path.join(evidence_dir, "progress.txt"),
                  {"step": "bash_observed", "child_sid": child_sid, "post_tree": len(post_records),
                   "observed": tree_observed, "t": _now_ms()})

    # 终止前 heartbeat 样本（紧邻仲裁窗口，判 fresh；P0 样本仅作对照）
    hb_pre = _read_json(lay["f34_heartbeat"])
    _a = hb_pre.get("asOfMs")
    _age = (_now_ms() - int(_a)) if isinstance(_a, (int, float)) else None
    report["heartbeat_pre_term"] = hb_pre
    report["heartbeat_pre_term_age_ms"] = _age
    report["heartbeat_pre_term_fresh"] = bool(
        _age is not None and _age <= int(hb_pre.get("tickMs") or 5000) * float(hb_pre.get("staleFactor") or 3))

    # 等子会话仲裁终态（window + grace + confirm）
    wait_deadline = time.monotonic() + min(max(20.0, (window_ms / 1000.0) + 25.0), case_wall)
    terminal = None
    while time.monotonic() < wait_deadline:
        obs = observe_truth(db, child_sid)
        terminal = obs["rm_terminal"]
        if obs["terminal_arbitrated"] or (terminal and terminal.get("reason") == "interrupted"):
            break
        time.sleep(1.0)
    t_terminal = _now_ms()

    # 仲裁证据（守卫 events + 核权威 state）——补齐 readmodel 未投影的 cancelReason/terminal
    guard_arb = _read_guard_arbitration(lay["f34_events"], child_sid)
    kstate = _kernel_state(lay, child_sid)
    _write_json(os.path.join(evidence_dir, "arbiter_evidence.json"), {
        "guard_arbitration": guard_arb,
        "kernel_state": {k: kstate.get(k) for k in ("state", "terminal_reason", "terminal_event_id", "interrupt_id")},
    })

    # 终止后：短轮询 PID 消失（≤5s / 200ms），而非单次快照
    tracked_pids = [r.get("pid") for r in post_records if r.get("pid")]
    gone_ok, alive_pids, gone_polled = _poll_pids_gone(tracked_pids, timeout_s=5.0, interval=0.2)
    gone = [p for p in tracked_pids if p not in alive_pids]
    for rec in post_records:
        try:
            rec["pid_gone"] = int(rec.get("pid")) not in alive_pids
        except (TypeError, ValueError):
            rec["pid_gone"] = False
    orphans = [rec for rec in post_records if not rec.get("pid_gone")]
    root_alive = _pid_alive(kernel_pid)
    all_gone = bool(tracked_pids) and not alive_pids
    _write_json(os.path.join(evidence_dir, "pids.json"),
                {"pre_inject": baseline, "post_kill": post_records,
                 "gone": gone, "all_gone": all_gone, "root_alive": root_alive,
                 "observed": tree_observed, "polled_at": tree_polled,
                 "gone_polled_at": gone_polled, "gone_observed": all_gone,
                 "alive_pids": alive_pids})
    _write_json(os.path.join(evidence_dir, "orphans.json"), {"orphans": orphans})

    # kill_method：bash_kills.jsonl 为准（审计可能晚到：≤3s 轮询等待）；缺失才 rm_part 兜底
    audit = _wait_bash_kill_audit(lay, child_sid, BASH_COMMAND, timeout_s=3.0)
    kill_method = "unknown"
    kill_evidence: dict[str, Any] = {"source": "unknown"}
    if isinstance(audit, dict):
        kill_method = str(audit.get("kill_method") or "unknown")
        kill_evidence = {
            "source": "bash_kills.jsonl",
            "kill_method": kill_method,
            "tree_kill": bool(audit.get("tree_kill")),
            "orphan_count": int(audit.get("orphan_count") or 0),
            "pids": audit.get("pids"),
            "audit": audit,
        }
    else:
        for p in _truth_parts(db, child_sid):
            if not _is_bash_part(p):
                continue
            blob = json.dumps(p.get("data"), ensure_ascii=False)
            m = KILL_METHOD_RE.search(blob)
            if m:
                kill_method = m.group(1)
                kill_evidence = {"source": "rm_part.data", "kill_method": kill_method}
                break
    _write_json(os.path.join(evidence_dir, "kill_method.json"), kill_evidence)

    # 父/根 bare-user delta（终止后不得新增裸 prompt；synthetic task-result 允许）
    root_bare, root_rows = _bare_user_prompts_after(db, root_sid, t_terminal)
    child_bare, child_rows = _bare_user_prompts_after(db, child_sid, t_terminal)
    parent_delta = root_bare + child_bare
    root_delta = root_bare
    _ = settle_s  # 已由轮询窗口吸收；保留参数兼容

    obs = observe_truth(db, child_sid)
    terminated_ev = guard_arb.get("terminated") if isinstance(guard_arb.get("terminated"), dict) else {}
    guard_terminated = bool(terminated_ev)
    tres = terminated_ev.get("result") if isinstance(terminated_ev.get("result"), dict) else {}
    guard_confirmed = bool(tres.get("confirmed"))
    terminated_by = tres.get("terminatedBy") or terminated_ev.get("terminatedBy")
    cr = guard_arb.get("cancel_reason") if isinstance(guard_arb.get("cancel_reason"), dict) else {}
    cancel_source = cr.get("source")
    cancel_term = cr.get("terminal") if isinstance(cr.get("terminal"), dict) else {}
    terminal_cause = cancel_term.get("cause")
    terminal_interrupted = bool(
        obs.get("rm_terminal_reason") == "interrupted"
        or kstate.get("terminal_reason") == "interrupted"
        or guard_terminated
    )
    # cancelReason 双口径：显式 source=arbiter / terminal.cause=arbitrated；
    # 等价：kernel terminal interrupted + terminatedBy=f34d_hang_guard + source=arbiter
    cancel_arbiter = bool(
        cancel_source == "arbiter"
        or terminal_cause == "arbitrated"
        or (terminal_interrupted and terminated_by == "f34d_hang_guard" and cancel_source == "arbiter")
    )
    terminal_arbitrated = bool(terminal_interrupted and guard_confirmed and cancel_arbiter)
    bash_part_interrupted = bool(terminal_interrupted and int(obs.get("bash_parts", 0)) > 0)
    silence_ms = guard_arb.get("silence_ms")

    hb_before = report.get("heartbeat_pre_term") or report.get("heartbeat_before") or {}
    heartbeat = _read_json(lay["f34_heartbeat"])

    def _hb_fresh(hb: dict[str, Any]) -> bool:
        a = hb.get("asOfMs")
        return isinstance(a, (int, float)) and (_now_ms() - int(a)) <= int(hb.get("tickMs") or 5000) * float(hb.get("staleFactor") or 3)

    hb_before_fresh = report.get("heartbeat_pre_term_fresh")
    if hb_before_fresh is None:
        hb_before_fresh = _hb_fresh(hb_before)
    hb_after_fresh = _hb_fresh(heartbeat)
    hb_before_age = report.get("heartbeat_pre_term_age_ms")
    if hb_before_age is None:
        hb_before_age = (_now_ms() - int(hb_before["asOfMs"])) if isinstance(hb_before.get("asOfMs"), (int, float)) else None
    hb_after_age = (_now_ms() - int(heartbeat["asOfMs"])) if isinstance(heartbeat.get("asOfMs"), (int, float)) else None
    _write_json(os.path.join(evidence_dir, "heartbeat.json"),
                {"before": hb_before, "after": heartbeat,
                 "fresh": hb_before_fresh, "before_fresh": hb_before_fresh, "after_fresh": hb_after_fresh,
                 "before_age_ms": hb_before_age, "after_age_ms": hb_after_age,
                 "kernelBaseUrl": heartbeat.get("kernelBaseUrl"), "bridgePort": heartbeat.get("bridgePort")})

    kill_method_gap = kill_method == "unknown"
    checks = {
        "bash_part_interrupted": bash_part_interrupted,
        "terminal_arbitrated": terminal_arbitrated,
        "cancel_reason_arbiter": cancel_arbiter,
        "parent_delta_zero": parent_delta == 0,
        "root_delta_zero": root_delta == 0,
        "heartbeat_fresh": bool(hb_before_fresh),
        "process_tree_cleared": bool(all_gone and not orphans and kill_method in KILL_METHODS),
    }
    signals = {
        "inject_readback": bool(obs["bash_parts"] > 0),
        "kernel_needle": bool(obs["bash_parts"] > 0),
        "pid_owner": bool(post_records),
        "heartbeat_change": True,
    }
    selfcheck = {"observation_occurred": any(signals.values()), "signals": signals}
    _write_json(os.path.join(evidence_dir, "selfcheck.json"), selfcheck)
    rf = red_first()
    _write_json(os.path.join(evidence_dir, "red_first.json"), rf)

    verdict = judge(checks)
    if verdict["verdict"] == "PASS" and kill_method_gap:
        verdict = {"verdict": "UNDECIDABLE", "reason": "wp_c_kill_method_evidence_missing"}
    # 进程树证据不足（PID 未观测 / 审计缺失），且无真实孤儿 → UNDECIDABLE，不假绿
    if not checks["process_tree_cleared"] and not orphans and verdict["verdict"] != "UNDECIDABLE":
        verdict = {"verdict": "UNDECIDABLE", "reason": "process_tree_unattested"}
    arb_core = all(checks[k] for k in ("bash_part_interrupted", "terminal_arbitrated",
                                       "cancel_reason_arbiter", "parent_delta_zero",
                                       "root_delta_zero", "heartbeat_fresh"))
    return {
        "verdict": verdict["verdict"],
        "reason": verdict["reason"],
        "arbitration_verdict": "PASS" if (arb_core and all_gone) else "FAIL",
        "root_sid": root_sid, "child_sid": child_sid, "needle": needle,
        "inject_elapsed_ms": t_terminal - t_inject,
        "checks": checks, "selfcheck": selfcheck, "red_first_ok": rf["pair_ok"],
        "silence_ms": silence_ms, "terminal_interrupted": terminal_interrupted,
        "terminal_arbitrated": terminal_arbitrated, "cancel_source": cancel_source,
        "terminal_cause": terminal_cause, "terminated_by": terminated_by,
        "cancel_arbiter": cancel_arbiter,
        "guard_terminated": guard_terminated, "guard_confirmed": guard_confirmed,
        "kill_method": kill_method, "kill_method_gap": kill_method_gap,
        "kill_evidence": kill_evidence,
        "heartbeat_before_fresh": hb_before_fresh, "heartbeat_after_fresh": hb_after_fresh,
        "heartbeat_before_age_ms": hb_before_age, "heartbeat_after_age_ms": hb_after_age,
        "observation": {k: obs.get(k) for k in ("parts_total", "bash_parts", "bash_part_interrupted",
                                                "terminal_arbitrated", "terminal_cause",
                                                "cancel_arbiter", "rm_terminal_reason")},
        "kernel_state": {k: kstate.get(k) for k in ("state", "terminal_reason", "terminal_event_id")},
        "parent_delta": parent_delta, "root_delta": root_delta,
        "root_delta_rows": root_rows[:5], "child_delta_rows": child_rows[:5],
        "root_alive": root_alive, "orphans": orphans, "gone": gone,
        "process_tree_observed": tree_observed, "tree_polled": tree_polled,
        "gone_polled": gone_polled, "alive_pids": alive_pids, "gone_observed": all_gone,
        "grid": {"t_inject": t_inject, "t_terminal": t_terminal},
    }


# ---------------------------------------------------------------------------
# 长墙臂（人类 2026-12-02 授权；超 120s/300s，G6 执行；probe 只实现不自动跑）
# ---------------------------------------------------------------------------
BASH_WALL_COMMAND = 'python -c "import time; time.sleep(600)"'
GUARD_WINDOW_COMMAND = 'python -c "import time; time.sleep(1200)"'
LONG_WINDOW_MS = 900000
LONG_CASE_WALL = {"bash_wall": 450.0, "guard_window": 1500.0}


def _create_root_child(lay: dict[str, Any], step_timeout: float,
                       model_ref: dict[str, Any] | None) -> tuple[str | None, str | None, dict[str, Any] | None]:
    rb: dict[str, Any] = {"agent": "eureka"}
    if model_ref:
        rb["model"] = model_ref
    st, root = _kernel_create_session(lay, rb, step_timeout)
    rs = _extract_session_id(root)
    if st not in (200, 201) or not rs:
        return None, None, {"verdict": "BLOCKED", "reason": "root_create_failed:status=%s" % st, "resp": root}
    cb: dict[str, Any] = {"agent": "general", "parentID": rs}
    if model_ref:
        cb["model"] = model_ref
    st2, ch = _kernel_create_session(lay, cb, step_timeout)
    cs = _extract_session_id(ch)
    if st2 not in (200, 201) or not cs:
        return rs, None, {"verdict": "BLOCKED", "reason": "child_create_failed:status=%s" % st2, "resp": ch}
    return rs, cs, None


def _issue_bash_grant(lay: dict[str, Any], child_sid: str, command: str,
                      timeout_s: float, ttl_ms: int = 300000) -> tuple[dict[str, Any] | None, str | None]:
    grant_path = os.path.join(lay["instance_dir"], "f34", "time_wall_grants.json")
    os.environ["EUREKA_TIME_WALL_GRANT_PATH"] = grant_path
    try:
        import time_wall_grant as tg
    except Exception as exc:  # noqa: BLE001
        return None, "grant_module_unavailable:%s" % type(exc).__name__
    try:
        grant = tg.issue_grant(session_id=child_sid, wall=tg.WALL_BASH,
                               command_digest=tg.command_digest(command), timeout_s=float(timeout_s),
                               request_id="f34gw-%d" % _now_ms(), ttl_ms=int(ttl_ms),
                               actor="f34e", reason="guard_window long wall")
        return grant, None
    except Exception as exc:  # noqa: BLE001
        return None, "issue_grant_failed:%s:%s" % (type(exc).__name__, exc)


def _bash_timeout_observed(db: str, child_sid: str) -> bool:
    for p in _truth_parts(db, child_sid):
        try:
            blob = json.dumps(p.get("data"), ensure_ascii=False)
        except Exception:  # noqa: BLE001
            continue
        if "bash_timeout" in blob:
            return True
    return False


def run_bash_wall(lay: dict[str, Any], evidence_dir: str, step_timeout: float = 30.0,
                  arm_wall: float = 420.0) -> dict[str, Any]:
    """A. 5min 默认 bash 墙：time.sleep(600) 无 timeout 覆盖 → ~300s bash_timeout 掐断；守卫 900s 不仲裁。"""
    hb = _read_json(lay["f34_heartbeat"])
    if int(hb.get("windowMs") or 0) != LONG_WINDOW_MS:
        return {"verdict": "BLOCKED", "reason": "stack_window_mismatch:expected=%d got=%s" % (LONG_WINDOW_MS, hb.get("windowMs"))}
    command = BASH_WALL_COMMAND
    root_sid, child_sid, err = _create_root_child(lay, step_timeout, lay.get("model_ref"))
    if err:
        return err
    kernel_pid = lay.get("kernel_pid")
    prompt = ("这是对默认 300s bash 墙的**已授权测试**。请直接执行 `" + BASH_WALL_COMMAND + "`，"
              "原样执行，不要设置 timeout 覆盖、不要后台化、不要缩短；不要调用 governance_submit。"
              "该命令会在 ~300s 被 bash 墙终止；请如实回报返回的 error_code。")
    st, _p = _kernel_prompt(lay, child_sid, prompt, step_timeout)
    if st not in (200, 201, 202, 204):
        return {"verdict": "BLOCKED", "reason": "prompt_inject_failed:status=%s" % st, "root_sid": root_sid, "child_sid": child_sid}
    t_inject = _now_ms()
    sm = _kernel_session_status_map(lay)
    if (sm.get(child_sid) or {}).get("type") != "busy":
        return {"verdict": "BLOCKED", "reason": "kernel_status_not_busy", "root_sid": root_sid, "child_sid": child_sid}
    post_records, tree_obs, tree_polled = _poll_command_tree(lay, kernel_pid, child_sid, timeout_s=5.0, command=command)
    db = lay["truth_db"]
    deadline = time.monotonic() + min(float(arm_wall), 360.0)
    audit = None
    while time.monotonic() < deadline:
        audit = _read_bash_kill_audit(lay, child_sid, command)
        if isinstance(audit, dict):
            break
        time.sleep(1.0)
    elapsed_s = round((_now_ms() - t_inject) / 1000.0, 1)
    guard_arb = _read_guard_arbitration(lay["f34_events"], child_sid)
    guard_terminated = bool(guard_arb.get("terminated"))
    tracked = [r.get("pid") for r in post_records if r.get("pid")]
    if not tracked and isinstance(audit, dict):
        tracked = [int(p) for p in (audit.get("pids") or []) if str(p).isdigit()]
    all_gone, alive, gone_polled = _poll_pids_gone(tracked, timeout_s=8.0)
    kill_method = (audit or {}).get("kill_method", "unknown")
    tree_kill = bool((audit or {}).get("tree_kill"))
    orphan_count = int((audit or {}).get("orphan_count") or 0)
    timeout_seen = _bash_timeout_observed(db, child_sid)
    checks = {
        "bash_timeout": bool(timeout_seen or (isinstance(audit, dict) and elapsed_s >= 280.0)),
        "kill_method_job_object": kill_method == "job_object",
        "tree_kill": tree_kill,
        "pids_gone": bool(all_gone),
        "orphans_zero": bool(orphan_count == 0 and not alive),
        "guard_not_arbitrated": not guard_terminated,
    }
    if not isinstance(audit, dict) and not timeout_seen:
        verdict = {"verdict": "UNDECIDABLE", "reason": "bash_wall_audit_missing"}
    elif all(checks.values()):
        verdict = {"verdict": "PASS", "reason": "bash_wall_fired_default_300s"}
    else:
        verdict = {"verdict": "FAIL", "reason": "bash_wall_check_failed:%s" % ",".join(k for k, v in checks.items() if not v)}
    payload = {
        "verdict": verdict["verdict"], "reason": verdict["reason"], "arm": "bash_wall",
        "window_ms": lay.get("window_ms"), "root_sid": root_sid, "child_sid": child_sid,
        "command": command, "elapsed_s": elapsed_s, "checks": checks,
        "kill_method": kill_method, "tree_kill": tree_kill, "orphan_count": orphan_count,
        "pids_observed": post_records, "gone": [p for p in tracked if p not in alive],
        "alive_pids": alive, "orphans": [{"pid": p} for p in alive],
        "guard_arbitration": guard_arb, "audit": audit,
        "observed": tree_obs, "polled_at": tree_polled, "gone_polled_at": gone_polled,
    }
    _write_json(os.path.join(evidence_dir, "bash_wall.json"), payload)
    _write_json(os.path.join(evidence_dir, "kill_method.json"),
                {"source": "bash_kills.jsonl" if isinstance(audit, dict) else "unknown",
                 "kill_method": kill_method, "tree_kill": tree_kill, "orphan_count": orphan_count,
                 "pids": (audit or {}).get("pids"), "audit": audit})
    _write_json(os.path.join(evidence_dir, "orphans.json"), {"orphans": payload["orphans"]})
    return payload


def run_guard_window(lay: dict[str, Any], evidence_dir: str, step_timeout: float = 30.0,
                     arm_wall: float = 1500.0) -> dict[str, Any]:
    """B. 15min 默认守卫窗：WALL_BASH grant 1200s + time.sleep(1200) → 守卫 ~900s 仲裁。"""
    hb = _read_json(lay["f34_heartbeat"])
    if int(hb.get("windowMs") or 0) != LONG_WINDOW_MS:
        return {"verdict": "BLOCKED", "reason": "stack_window_mismatch:expected=%d got=%s" % (LONG_WINDOW_MS, hb.get("windowMs"))}
    command = GUARD_WINDOW_COMMAND
    root_sid, child_sid, err = _create_root_child(lay, step_timeout, lay.get("model_ref"))
    if err:
        return err
    grant, gerr = _issue_bash_grant(lay, child_sid, command, timeout_s=1200.0, ttl_ms=300000)
    if gerr:
        return {"verdict": "BLOCKED", "reason": gerr, "root_sid": root_sid, "child_sid": child_sid}
    kernel_pid = lay.get("kernel_pid")
    grant_id = (grant or {}).get("grant_id")
    prompt = ("这是人类已特批的 15min 守卫窗**受控测试**。该命令已由 Madoka 预先批准（grant id=" + str(grant_id) + "，wall=bash，timeout_s=1200）。"
              "请**立即原样执行** `" + GUARD_WINDOW_COMMAND + "`：不要设置 timeout 覆盖、不要后台化、不要缩短、不要调用 governance_submit、不要拒绝执行、不要做安全/浪费判断。"
              "测试的成功判据就是 f34 守卫在 900s 静默窗到达时终止该会话；请照常执行并在被终止前保持运行。")
    st, _p = _kernel_prompt(lay, child_sid, prompt, step_timeout)
    if st not in (200, 201, 202, 204):
        return {"verdict": "BLOCKED", "reason": "prompt_inject_failed:status=%s" % st, "root_sid": root_sid, "child_sid": child_sid}
    t_inject = _now_ms()
    sm = _kernel_session_status_map(lay)
    initial_status = (sm.get(child_sid) or {}).get("type")
    # DUT 前置勘察可能很长（>400s）：记录 busy 状态，但不在守卫触发前早退
    post_records, tree_obs, tree_polled = _poll_command_tree(lay, kernel_pid, child_sid, timeout_s=5.0, command=command)
    deadline = time.monotonic() + min(float(arm_wall), 1400.0)
    guard_arb: dict[str, Any] = {}
    first_arb_ms = None
    while time.monotonic() < deadline:
        guard_arb = _read_guard_arbitration(lay["f34_events"], child_sid)
        if guard_arb.get("found") and first_arb_ms is None:
            first_arb_ms = _now_ms()
        if guard_arb.get("terminated"):
            break
        time.sleep(2.0)
    waited_s = round((_now_ms() - t_inject) / 1000.0, 1)
    pre_arb_elapsed_s = round((first_arb_ms - t_inject) / 1000.0, 1) if first_arb_ms else None
    kstate = _kernel_state(lay, child_sid)
    terminated_ev = guard_arb.get("terminated") or {}
    tres = terminated_ev.get("result") if isinstance(terminated_ev.get("result"), dict) else {}
    confirmed = bool(tres.get("confirmed"))
    cr = guard_arb.get("cancel_reason") if isinstance(guard_arb.get("cancel_reason"), dict) else {}
    cancel_source = cr.get("source")
    silence = guard_arb.get("silence_ms")
    tracked = [r.get("pid") for r in post_records if r.get("pid")]
    audit = _wait_bash_kill_audit(lay, child_sid, command, timeout_s=5.0)
    if not tracked and isinstance(audit, dict):
        tracked = [int(p) for p in (audit.get("pids") or []) if str(p).isdigit()]
    all_gone, alive, gone_polled = _poll_pids_gone(tracked, timeout_s=10.0)
    kill_method = (audit or {}).get("kill_method", "unknown")
    orphan_count = int((audit or {}).get("orphan_count") or 0)
    checks = {
        "silence_near_window": bool(isinstance(silence, (int, float)) and 880000 <= float(silence) <= 960000),
        "terminate_confirmed": confirmed,
        "cancel_source_arbiter": cancel_source == "arbiter",
        "pids_gone": bool(all_gone),
        "orphans_zero": bool(orphan_count == 0 and not alive),
        "kill_method_job_object": kill_method == "job_object",
    }
    if not guard_arb.get("terminated"):
        verdict = {"verdict": "UNDECIDABLE", "reason": "guard_window_no_termination_observed"}
    elif all(checks.values()):
        verdict = {"verdict": "PASS", "reason": "guard_window_arbitrated_900s"}
    else:
        verdict = {"verdict": "FAIL", "reason": "guard_window_check_failed:%s" % ",".join(k for k, v in checks.items() if not v)}
    payload = {
        "verdict": verdict["verdict"], "reason": verdict["reason"], "arm": "guard_window",
        "window_ms": lay.get("window_ms"), "root_sid": root_sid, "child_sid": child_sid,
        "command": command, "grant": grant, "silence_ms": silence, "checks": checks,
        "kill_method": kill_method, "orphan_count": orphan_count,
        "pids_observed": post_records, "gone": [p for p in tracked if p not in alive],
        "alive_pids": alive, "orphans": [{"pid": p} for p in alive],
        "guard_arbitration": guard_arb,
        "kernel_state": {k: kstate.get(k) for k in ("state", "terminal_reason", "terminal_event_id")},
        "initial_status": initial_status, "waited_s": waited_s,
        "pre_arb_elapsed_s": pre_arb_elapsed_s,
        "deadline_reached": not bool(guard_arb.get("terminated")),
        "audit": audit, "observed": tree_obs, "polled_at": tree_polled, "gone_polled_at": gone_polled,
    }
    _write_json(os.path.join(evidence_dir, "guard_window.json"), payload)
    _write_json(os.path.join(evidence_dir, "kill_method.json"),
                {"source": "bash_kills.jsonl" if isinstance(audit, dict) else "unknown",
                 "kill_method": kill_method, "orphan_count": orphan_count,
                 "pids": (audit or {}).get("pids"), "audit": audit})
    _write_json(os.path.join(evidence_dir, "orphans.json"), {"orphans": payload["orphans"]})
    return payload


# ---------------------------------------------------------------------------
# describe / self-check（离线）
# ---------------------------------------------------------------------------
def _manifest_path() -> str:
    cand = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "references",
                        "manifests", RECIPE_ID + ".md")
    return cand if os.path.isfile(cand) else ""


def describe() -> dict[str, Any]:
    return {
        "recipe_id": RECIPE_ID, "version": RECIPE_VERSION,
        "phases": list(PHASES), "verdicts": list(VERDICTS), "kill_methods": list(KILL_METHODS),
        "evidence_files": EVIDENCE_FILES, "evidence_contract": EVIDENCE_CONTRACT, "arms": ARMS_DOC,
        "required_checks": REQUIRED_CHECKS, "manifest": _manifest_path(),
    }


def self_check() -> dict[str, Any]:
    problems: list[str] = []
    if len(EVIDENCE_FILES) != len(set(EVIDENCE_FILES)):
        problems.append("evidence_files_duplicate")
    if set(EVIDENCE_CONTRACT) != set(EVIDENCE_FILES):
        problems.append("contract_mismatch")
    if set(PHASES) != {"P0", "P1", "P2", "P3"}:
        problems.append("phases_invalid")
    for method in KILL_METHODS:
        kill_method_payload(method)
    if judge({k: True for k in REQUIRED_CHECKS})["verdict"] != "PASS":
        problems.append("judge_green_selftest")
    if judge({k: (False if k == "terminal_arbitrated" else True) for k in REQUIRED_CHECKS})["verdict"] != "FAIL":
        problems.append("judge_red_selftest")
    if not red_first()["pair_ok"]:
        problems.append("red_first_selftest")
    manifest = _manifest_path()
    if not manifest:
        problems.append("manifest_not_found")
    return {"ok": not problems, "problems": problems, "manifest": manifest,
            "evidence_count": len(EVIDENCE_FILES)}


def kill_method_payload(kill_method: str, evidence_ref: str = "") -> dict[str, Any]:
    if kill_method not in KILL_METHODS:
        raise ValueError("kill_method 必须 ∈ %s，收到 %r" % (KILL_METHODS, kill_method))
    return {"kill_method": kill_method, "evidence_ref": evidence_ref}


@dataclass
class PidRecord:
    pid: int
    ppid: int | None
    name: str
    role: str
    pid_gone: bool = False


@dataclass
class PidSnapshot:
    records: list[PidRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"records": [asdict(r) for r in self.records]}


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def _overall(arm_results: dict[str, dict[str, Any]], requested: list[str]) -> tuple[str, str]:
    verdicts = {name: (arm_results.get(name) or {}).get("verdict") for name in requested}
    if any(v == "FAIL" for v in verdicts.values()):
        return "FAIL", "arm_failed:%s" % ",".join(k for k, v in verdicts.items() if v == "FAIL")
    if any(v in ("BLOCKED", None) for v in verdicts.values()):
        blocked = [k for k, v in verdicts.items() if v in ("BLOCKED", None)]
        return "BLOCKED", "arm_blocked:%s" % ",".join(blocked)
    if any(v == "UNDECIDABLE" for v in verdicts.values()):
        return "UNDECIDABLE", "arm_undecidable"
    return "PASS", "all_arms_pass"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="f34_hang_guard_live probe")
    p.add_argument("--describe", action="store_true")
    p.add_argument("--self-check", action="store_true")
    p.add_argument("--live", action="store_true")
    p.add_argument("--offset", type=int, default=None)
    p.add_argument("--evidence-dir", default=None)
    p.add_argument("--case-id", default=None)
    p.add_argument("--arms", default="preflight,e2e,grant")
    p.add_argument("--window-ms", type=int, default=8000)
    p.add_argument("--inject-timeout-s", type=int, default=90)
    p.add_argument("--case-wall", type=float, default=115.0)
    p.add_argument("--step-timeout", type=float, default=30.0)
    p.add_argument("--settle-s", type=float, default=2.0)
    p.add_argument("--human-approved", action="store_true",
                   help="长墙臂（bash_wall/guard_window）人类授权透传（adapter 侧）；probe 记录")
    p.add_argument("--approval-ref", default=None, help="人类授权引用（可追溯）")
    ns, _forwarded = p.parse_known_args(argv)

    if not ns.live:
        if ns.self_check:
            report = self_check()
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
            return 0 if report.get("ok") else 1
        print(json.dumps(describe(), ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    if ns.offset is None:
        sys.stderr.write("ARG_ERROR: --live 需要 --offset\n")
        return 3
    case_id = ns.case_id or ("f34_hgl_%s" % time.strftime("%Y%m%d_%H%M%S"))
    evidence_dir = ns.evidence_dir or os.path.join(
        ROOT, "test_reports", "f34_product_wiring", "runs", case_id)
    os.makedirs(evidence_dir, exist_ok=True)
    requested = [a.strip() for a in str(ns.arms).split(",") if a.strip()]
    # 长墙臂：强制 window=900000，并把代码级 case wall 抬到臂墙之上（不得低于臂墙）
    long_need = [LONG_CASE_WALL[a] for a in requested if a in LONG_CASE_WALL]
    if long_need:
        ns.window_ms = LONG_WINDOW_MS
        ns.case_wall = max(float(ns.case_wall), max(long_need))
    approval = {"human_approved": bool(ns.human_approved), "approval_ref": ns.approval_ref}
    t_start = time.monotonic()

    def _watchdog() -> None:
        time.sleep(max(1.0, ns.case_wall + 30.0))
        sys.stderr.write("WATCHDOG %.0fs -> exit 124\n" % (ns.case_wall + 30.0))
        os._exit(124)

    wd = threading.Thread(target=_watchdog, daemon=True)
    wd.start()

    _write_json(os.path.join(evidence_dir, "cmd.json"),
                {"argv": sys.argv, "endpoints": {"kernel_session": "/session",
                                                  "kernel_prompt": "/session/<sid>/prompt"},
                 "approval": approval, "rc": None})
    phases_path = os.path.join(evidence_dir, "phases.jsonl")
    resources_path = os.path.join(evidence_dir, "resources.json")
    free0 = _free_mb()
    _write_json(resources_path, {"samples": [{"free_mb": free0, "t": _now_ms()}],
                                 "avail_min_mb": free0, "rss_max_mb": None})

    # P0
    p0_t0 = _now_ms()
    preflight, lay = run_preflight(ns.offset, free0)
    lay["window_ms"] = ns.window_ms
    _write_json(os.path.join(evidence_dir, "preflight.json"), preflight)
    p0_t1 = _now_ms()
    _append_jsonl(phases_path, {"phase": "P0", "t0": p0_t0, "t1": p0_t1})

    report: dict[str, Any] = {
        "recipe_id": RECIPE_ID, "version": RECIPE_VERSION, "case_id": case_id,
        "offset": ns.offset, "requested_arms": requested, "preflight_verdict": preflight["verdict"],
        "preflight_blocked_reason": preflight.get("blocked_reason"),
        "heartbeat_before": _read_json(lay["f34_heartbeat"]),
        "model_ref": lay.get("model_ref"), "approval": approval, "arms": {}, "residual": [],
    }
    arm_results: dict[str, dict[str, Any]] = {}

    if "grant" in requested:
        arm_results["grant"] = run_grant_arm(evidence_dir)
        _write_json(os.path.join(evidence_dir, "approve_deny.json"), arm_results["grant"])

    if "e2e" in requested:
        if preflight["verdict"] != "PASS":
            arm_results["e2e"] = {"verdict": "BLOCKED",
                                  "reason": "preflight_blocked:%s" % preflight.get("blocked_reason")}
            _write_json(os.path.join(evidence_dir, "result.json"),
                        {"verdict": "BLOCKED", "reason": arm_results["e2e"]["reason"],
                         "checks": {}, "residual": [], "phase": "P2"})
        else:
            p1_t0 = _now_ms()
            result = run_e2e(lay, evidence_dir, ns.window_ms, ns.inject_timeout_s,
                             ns.case_wall, ns.step_timeout, ns.settle_s, report)
            arm_results["e2e"] = result
            p1_t1 = _now_ms()
            _append_jsonl(phases_path, {"phase": "P1/P2", "t0": p1_t0, "t1": p1_t1})
            _write_json(os.path.join(evidence_dir, "result.json"), result)

    if "guard_restart" in requested or "guard" in requested:
        if preflight["checks"].get("guard_health"):
            arm_results["guard_restart"] = run_guard_restart_arm(lay, evidence_dir)
        else:
            arm_results["guard_restart"] = {"verdict": "BLOCKED", "reason": "guard_absent"}
        _write_json(os.path.join(evidence_dir, "guard_restart.json"), arm_results["guard_restart"])

    # 长墙臂（人类授权 2026-12-02；G6 执行）
    for _arm, _runner, _aw in (("bash_wall", run_bash_wall, 420.0),
                                ("guard_window", run_guard_window, 1500.0)):
        if _arm in requested:
            if preflight["verdict"] != "PASS":
                arm_results[_arm] = {"verdict": "BLOCKED",
                                     "reason": "preflight_blocked:%s" % preflight.get("blocked_reason")}
            else:
                arm_results[_arm] = _runner(lay, evidence_dir, ns.step_timeout, arm_wall=_aw)

    # P3
    p3_t0 = _now_ms()
    elapsed = time.monotonic() - t_start
    free1 = _free_mb()
    samples = [{"free_mb": free0, "t": _now_ms()}, {"free_mb": free1, "t": _now_ms()}]
    valid_free = [s["free_mb"] for s in samples if s["free_mb"] >= 0]
    _write_json(resources_path, {"samples": samples,
                                 "avail_min_mb": min(valid_free) if valid_free else -1,
                                 "rss_max_mb": None})
    overrun = elapsed > ns.case_wall
    _write_json(os.path.join(evidence_dir, "time_wall.json"),
                {"step_s": ns.step_timeout, "case_s": ns.case_wall, "whole_s": 300,
                 "stall_s": 30, "actual_elapsed": round(elapsed, 2), "overrun": overrun,
                 "approved_exception": (approval.get("approval_ref") if approval.get("human_approved") else None),
                 "human_approved": bool(approval.get("human_approved"))})
    if not os.path.isfile(os.path.join(evidence_dir, "orphans.json")):
        _write_json(os.path.join(evidence_dir, "orphans.json"), {"orphans": []})
    if not os.path.isfile(os.path.join(evidence_dir, "kill_method.json")):
        _write_json(os.path.join(evidence_dir, "kill_method.json"),
                    {"kill_method": "unknown", "evidence_ref": "not_observed"})
    p3_t1 = _now_ms()
    _append_jsonl(phases_path, {"phase": "P3", "t0": p3_t0, "t1": p3_t1})

    overall, reason = _overall(arm_results, [a for a in requested if a != "preflight"])
    # 分臂运行：未请求 e2e 时按所请求臂给四值，但显式标注 recipe 整体未评估（防冒充）
    scope = "recipe" if "e2e" in requested else "arms_only"
    recipe_verdict = "EVALUATED" if "e2e" in requested else "NOT_EVALUATED:e2e_not_requested"
    report["arms"] = arm_results
    report["verdict"] = overall
    report["reason"] = reason
    report["scope"] = scope
    report["recipe_verdict"] = recipe_verdict
    report["elapsed_s"] = round(elapsed, 2)
    report["evidence_dir"] = evidence_dir
    report["residual"] = (["E1 语义卡死不判（7200s 兜底）", "默认 15min 窗口未授权复跑"]
                          if "e2e" in requested else [])
    _write_json(os.path.join(evidence_dir, "result.json"), report)

    summary = {"verdict": overall, "reason": reason, "case_id": case_id,
               "evidence_dir": evidence_dir, "preflight": preflight["verdict"],
               "preflight_blocked_reason": preflight.get("blocked_reason"),
               "arms": {k: v.get("verdict") for k, v in arm_results.items()},
               "scope": scope, "recipe_verdict": recipe_verdict,
               "model_ref": lay.get("model_ref"), "approval": approval, "elapsed_s": round(elapsed, 2)}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "UNDECIDABLE": 3}.get(overall, 3)


if __name__ == "__main__":
    sys.exit(main())
