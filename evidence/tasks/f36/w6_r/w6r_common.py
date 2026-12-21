# -*- coding: utf-8 -*-
"""f36 W6-R · R1~R8 破坏性 R 轮公共装置（证据域，非产品代码）。

纪律：
- 只用精确单 PID；不按名杀、不树杀共享面。
- 所有等待有代码级 deadline；无无界循环。
- 每个脚本 finally 必须恢复 canonical 4096（guard + 核）。
- 桥 8770 只观测；人类 Cherry 23333 不触。
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = r"D:\eureka_agent"
MODULES = os.path.join(ROOT, "modules")
MOD_DIR = os.path.join(MODULES, "模块0_核适配层")
LEASE = os.path.join(MOD_DIR, "data", "logs", "kernel_instance.json")
GUARD = os.path.join(ROOT, "test_reports", "kernel_standalone_guard.json")
EVENTS = os.path.join(ROOT, "test_reports", "kernel_standalone_events.log")
BIRTH_DIR = os.path.join(ROOT, "test_reports", "kernel_birth")
OUT_DIR = os.path.join(ROOT, "test_reports", "f36", "w6_r")
LOG_DIR = os.path.join(OUT_DIR, "logs")
CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")

for _p in (MOD_DIR, MODULES, ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import kernel_guardian as kg  # noqa: E402
except Exception as _exc:  # noqa: BLE001
    kg = None
    KG_IMPORT_ERROR = repr(_exc)
else:
    KG_IMPORT_ERROR = None

try:
    import psutil  # noqa: E402
except Exception as _exc:  # noqa: BLE001
    psutil = None
    PSUTIL_IMPORT_ERROR = repr(_exc)
else:
    PSUTIL_IMPORT_ERROR = None

NO_WINDOW = 0x08000000
KERNEL_EXE = os.path.join(ROOT, "opencode", "packages", "opencode", "dist",
                          "opencode-windows-x64", "bin", "opencode.exe")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def progress(msg: str) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(
                {"t": round(time.time(), 3), "msg": msg}, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def read_json(path: str):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def write_json(path: str, payload) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def remove_file(path: str) -> bool:
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False
    except Exception:  # noqa: BLE001
        return False


def netstat_listeners() -> dict:
    out: dict = {}
    try:
        raw = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace",
                             creationflags=NO_WINDOW).stdout
    except Exception:  # noqa: BLE001
        return out
    for line in raw.splitlines():
        p = line.split()
        if len(p) >= 5 and p[0] == "TCP" and p[3] == "LISTENING":
            try:
                lp = int(p[1].rsplit(":", 1)[1])
            except Exception:  # noqa: BLE001
                continue
            out.setdefault(lp, set()).add(int(p[4]))
    return {k: sorted(v) for k, v in out.items()}


def owners(port: int) -> list:
    return list(netstat_listeners().get(int(port), []))


def proc_info(pid):
    if psutil is None or not pid:
        return None
    try:
        p = psutil.Process(int(pid))
        with p.oneshot():
            return {
                "pid": int(pid),
                "ppid": p.ppid(),
                "name": p.name(),
                "exe": p.exe() or "",
                "cmdline": " ".join(p.cmdline() or [])[:400],
                "createTime": p.create_time(),
                "status": p.status(),
            }
    except Exception:  # noqa: BLE001
        return None


def alive(pid) -> bool:
    if not pid or psutil is None:
        return False
    try:
        p = psutil.Process(int(pid))
        return p.is_running() and p.status() != psutil.STATUS_ZOMBIE
    except Exception:  # noqa: BLE001
        return False


def is_guard(pid) -> bool:
    info = proc_info(pid)
    if not info:
        return False
    return "kernel_guardian" in (info.get("cmdline") or "")


def is_eureka_kernel(pid) -> bool:
    info = proc_info(pid)
    if not info:
        return False
    exe = (info.get("exe") or "").lower()
    cmd = (info.get("cmdline") or "").lower()
    return ("eureka_agent" in exe and "opencode" in exe and " serve" in cmd)


def eureka_kernels() -> list:
    if psutil is None:
        return []
    found = []
    listeners = netstat_listeners()
    port_by_pid: dict = {}
    for port, pids in listeners.items():
        for pid in pids:
            port_by_pid.setdefault(pid, []).append(port)
    for p in psutil.process_iter(["pid", "name"]):
        try:
            name = (p.info.get("name") or "").lower()
            if "opencode" not in name:
                continue
            pid = int(p.info["pid"])
            info = proc_info(pid)
            if not info:
                continue
            exe = (info.get("exe") or "").lower()
            cmd = (info.get("cmdline") or "").lower()
            if "eureka_agent" in exe and "opencode" in exe and " serve" in cmd:
                found.append({
                    "pid": pid,
                    "ppid": info.get("ppid"),
                    "exe": info.get("exe"),
                    "cmdline": info.get("cmdline"),
                    "ports": sorted(port_by_pid.get(pid, [])),
                })
        except Exception:  # noqa: BLE001
            continue
    return found


def kernel_count() -> int:
    return len(eureka_kernels())


def http_json(url: str, timeout: float = 3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            try:
                return {"code": resp.status, "json": json.loads(body), "body": body}
            except Exception:  # noqa: BLE001
                return {"code": resp.status, "json": None, "body": body}
    except urllib.error.HTTPError as exc:
        return {"code": exc.code, "json": None, "body": ""}
    except Exception as exc:  # noqa: BLE001
        return {"code": 0, "json": None, "body": "", "error": str(exc)[:200]}


def health(port: int) -> bool:
    return http_json("http://127.0.0.1:%d/api/health" % int(port), timeout=2.5).get("code") == 200


def bridge_healthz() -> dict:
    r = http_json("http://127.0.0.1:8770/healthz", timeout=3.0)
    data = {}
    if isinstance(r.get("json"), dict):
        data = r["json"].get("data") or {}
    return {"code": r.get("code"), "data": data}


def mem_avail_mb():
    class MEM(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MEM()
    m.dwLength = ctypes.sizeof(MEM)
    try:
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys // (1024 * 1024)
    except Exception:  # noqa: BLE001
        return None


class Deadline:
    def __init__(self, seconds: float, label: str):
        self.label = label
        self.end = time.monotonic() + float(seconds)
        self.seconds = float(seconds)

    def remaining(self) -> float:
        return max(0.0, self.end - time.monotonic())

    def expired(self) -> bool:
        return time.monotonic() >= self.end

    def check(self, step: str = "") -> None:
        if self.expired():
            raise TimeoutError("%s hard_deadline_exceeded step=%s" % (self.label, step))


def wait(pred, timeout: float, label: str, interval: float = 0.5,
         deadline: Deadline | None = None):
    end = time.monotonic() + float(timeout)
    last = None
    last_progress = 0.0
    while time.monotonic() < end:
        if deadline is not None:
            deadline.check(label)
        try:
            last = pred()
            if last:
                return last
        except Exception as exc:  # noqa: BLE001
            last = exc
        now = time.monotonic()
        if now - last_progress >= 5.0:
            progress("wait:%s last=%r" % (label, str(last)[:120]))
            last_progress = now
        time.sleep(interval)
    raise TimeoutError("%s timeout %.1fs last=%r" % (label, timeout, last))


def red_first(condition: bool) -> bool:
    """反事实断言：断言一个应为假的命题；抛 AssertionError => 判据可红。"""
    try:
        assert condition, "red counterfactual"
    except AssertionError:
        return True
    return False


def _env() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = MODULES
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_cmd(cmd, timeout: float = 60.0, cwd: str | None = None):
    return subprocess.run(cmd, cwd=cwd or ROOT, env=_env(), capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, creationflags=NO_WINDOW)


def _last_json_line(text: str):
    for line in reversed((text or "").splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                return json.loads(line)
            except Exception:  # noqa: BLE001
                continue
    return None


def cli_stop(timeout: float = 45.0) -> dict:
    try:
        r = run_cmd([sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop"],
                    timeout=timeout)
        return {"rc": r.returncode, "json": _last_json_line(r.stdout),
                "stdout": r.stdout[-1000:], "stderr": r.stderr[-500:]}
    except Exception as exc:  # noqa: BLE001
        return {"rc": None, "error": repr(exc)}


def cli_start(wait_ready: int = 30, timeout: float = 50.0) -> dict:
    try:
        r = run_cmd([sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone",
                     "--wait-ready", str(int(wait_ready))], timeout=timeout)
        return {"rc": r.returncode, "json": _last_json_line(r.stdout),
                "stdout": r.stdout[-1000:], "stderr": r.stderr[-500:]}
    except Exception as exc:  # noqa: BLE001
        return {"rc": None, "error": repr(exc)}


def kill_pid(pid, timeout: float = 6.0) -> bool:
    """精确单 PID 停止；先 terminate，超时再 kill。绝不做树杀。"""
    if not pid or psutil is None:
        return False
    try:
        p = psutil.Process(int(pid))
    except Exception:  # noqa: BLE001
        return True
    if not p.is_running():
        return True
    try:
        p.terminate()
    except Exception:  # noqa: BLE001
        pass
    try:
        p.wait(timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        pass
    try:
        p.kill()
        p.wait(timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        return not alive(pid)


def stop_all(timeout: float = 45.0) -> dict:
    """停 guard + 其核；只按 guard record / lease 中的精确 PID。"""
    guard_before = read_json(GUARD) or {}
    lease_before = read_json(LEASE) or {}
    cli = cli_stop(timeout=timeout)
    result = {"cli": cli, "guardBefore": guard_before, "leaseBefore": lease_before}
    gp = guard_before.get("pid")
    if gp and alive(gp) and is_guard(gp):
        result["guardKilledFallback"] = kill_pid(gp)
    lease2 = read_json(LEASE) or {}
    lp = lease2.get("pid")
    lg = lease2.get("guardPid")
    if lp and alive(lp):
        old_guard_dead = (not lg) or (not alive(lg)) or (lg == gp)
        if old_guard_dead:
            result["kernelKilledFallback"] = kill_pid(lp)
    if lease2:
        lg2 = lease2.get("guardPid")
        if (not lg2) or (not alive(lg2)) or (lg2 == gp):
            result["leaseRemoved"] = remove_file(LEASE)
    g2 = read_json(GUARD) or {}
    if g2:
        p2 = g2.get("pid")
        if (not p2) or (not alive(p2)):
            remove_file(GUARD)
    result["guardAfter"] = read_json(GUARD) or {}
    result["leaseAfter"] = read_json(LEASE) or {}
    return result


def start_guard(wait_ready: int = 30, timeout: float = 55.0) -> dict:
    res = cli_start(wait_ready=wait_ready, timeout=timeout)
    if res.get("rc") not in (0, 3):
        raise RuntimeError("start_guard failed rc=%r %r" % (res.get("rc"), res.get("stdout")))
    guard = read_json(GUARD) or {}
    gp = guard.get("pid")
    if not gp or not alive(gp):
        raise RuntimeError("guard record missing/unreadable after start: %r" % (res,))
    return {"cli": res, "guard": guard}


def lease_ready(expected_port: int | None = None, deadline: Deadline | None = None):
    lease = read_json(LEASE)
    if not lease or lease.get("kind") != "kernel_lease":
        return None
    if lease.get("state") != "ready":
        return None
    port = lease.get("actualPort")
    pid = lease.get("pid")
    if not isinstance(port, int) or not pid or not alive(pid):
        return None
    if expected_port is not None and port != int(expected_port):
        return None
    if owners(port) != [pid]:
        return None
    if not health(port):
        return None
    if deadline is not None:
        deadline.check("lease_ready")
    return lease


def wait_lease(expected_port: int | None = None, timeout: float = 60.0,
               deadline: Deadline | None = None) -> dict:
    lease = wait(lambda: lease_ready(expected_port, deadline), timeout,
                 "lease_ready(port=%s)" % expected_port, deadline=deadline)
    if not isinstance(lease, dict):
        raise RuntimeError("lease_ready returned non-dict")
    return lease


def canonical_state() -> dict:
    lease = read_json(LEASE) or {}
    guard = read_json(GUARD) or {}
    gp = guard.get("pid")
    lp = lease.get("pid")
    port = lease.get("actualPort")
    kernels = eureka_kernels()
    checks = {
        "lease_kind": lease.get("kind") == "kernel_lease",
        "lease_ready": lease.get("state") == "ready",
        "lease_actual_4096": port == 4096,
        "lease_canonical_4096": lease.get("canonicalPort") == 4096,
        "lease_fallback_unused": (lease.get("fallback") or {}).get("used") is False,
        "guard_alive": bool(gp) and alive(gp) and is_guard(gp),
        "lease_guard_matches": bool(gp) and lease.get("guardPid") == gp,
        "kernel_alive": bool(lp) and alive(lp),
        "owner_4096_is_lease_pid": owners(4096) == [lp] if lp else False,
        "kernel_parent_is_guard": (proc_info(lp) or {}).get("ppid") == gp if (lp and gp) else False,
        "health_4096": health(4096),
        "owner_4097_empty": owners(4097) == [],
        "owner_4098_empty": owners(4098) == [],
        "kernel_count_1": len(kernels) == 1,
        "kernel_is_lease_pid": len(kernels) == 1 and kernels[0].get("pid") == lp,
    }
    return {"ok": all(checks.values()), "checks": checks, "lease": lease,
            "guard": guard, "kernels": kernels,
            "owners": {str(p): owners(p) for p in (4096, 4097, 4098, 8770, 23333)}}


def ensure_canonical(extra_pids=None, budget_s: float = 60.0) -> dict:
    """恢复 canonical 4096 ready；只按精确 PID。返回 before/after 与重启次数。"""
    deadline = Deadline(budget_s, "ensure_canonical")
    extra = [int(p) for p in (extra_pids or []) if p]
    before = canonical_state()
    restarts = 0
    killed = []
    if before["ok"]:
        return {"restored": True, "restarts": 0, "before": before, "after": before,
                "killed": killed}
    # 先精确停 guard+kernel；再清 extra/回退口上的本工程核；再起 guard。
    stop_all(timeout=min(45.0, max(10.0, deadline.remaining())))
    restarts += 1
    for pid in extra:
        if pid and alive(pid) and not is_guard(pid):
            kill_pid(pid)
            killed.append(pid)
    for port in (4097, 4098):
        for pid in owners(port):
            if is_eureka_kernel(pid):
                kill_pid(pid)
                killed.append(pid)
    # 清残留 lease（若仍指向已死 guard/核）
    lease = read_json(LEASE) or {}
    if lease:
        lg = lease.get("guardPid")
        lp = lease.get("pid")
        if (not lg or not alive(lg)) and (not lp or not alive(lp)):
            remove_file(LEASE)
    start_guard(wait_ready=30, timeout=min(55.0, max(15.0, deadline.remaining())))
    after = wait(lambda: (canonical_state() if canonical_state()["ok"] else None),
                 deadline.remaining(), "canonical_restore", deadline=deadline)
    return {"restored": True, "restarts": restarts, "before": before, "after": after,
            "killed": killed}


def start_dummy(port: int, tag: str) -> dict:
    os.makedirs(LOG_DIR, exist_ok=True)
    log_path = os.path.join(LOG_DIR, "dummy_%s_%d.log" % (tag, int(port)))
    lf = open(log_path, "a", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(int(port)), "--bind", "127.0.0.1"],
        cwd=OUT_DIR, env=_env(), stdin=subprocess.DEVNULL,
        stdout=lf, stderr=lf, creationflags=NO_WINDOW,
    )
    try:
        wait(lambda: owners(port), 20, "dummy_owner_%d" % port)
    finally:
        lf.close()
    if proc.poll() is not None:
        raise RuntimeError("dummy %d exited early rc=%r" % (port, proc.returncode))
    if proc.pid not in owners(port):
        raise RuntimeError("dummy %d owner mismatch: %r" % (port, owners(port)))
    if is_eureka_kernel(proc.pid):
        raise RuntimeError("dummy %d classified as eureka kernel" % port)
    return {"proc": proc, "pid": proc.pid, "port": int(port), "log": log_path}


def stop_dummy(dummy) -> dict:
    if not dummy:
        return {"stopped": False}
    proc = dummy.get("proc")
    pid = dummy.get("pid") or (proc.pid if proc else None)
    out = {"pid": pid, "port": dummy.get("port")}
    if pid and alive(pid):
        out["killed"] = kill_pid(pid)
    if proc is not None:
        try:
            proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
        out["rc"] = proc.poll()
    return out


def events_offset() -> int:
    try:
        return os.path.getsize(EVENTS)
    except Exception:  # noqa: BLE001
        return 0


def events_since(offset: int) -> list:
    out = []
    try:
        size = os.path.getsize(EVENTS)
        if size <= offset:
            return out
        with open(EVENTS, "rb") as fh:
            fh.seek(offset)
            raw = fh.read()
        for line in raw.decode("utf-8", "replace").splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                out.append(json.loads(line))
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        pass
    return out


def write_birth(pid: int, port: int, lease_id: str) -> dict:
    info = proc_info(pid) or {}
    payload = {
        "pid": int(pid),
        "createdAtMs": int(round(float(info.get("createTime") or 0) * 1000)),
        "exePath": info.get("exe") or KERNEL_EXE,
        "configPath": CONFIG_PATH,
        "xdgRoots": {
            "XDG_CONFIG_HOME": os.environ.get("XDG_CONFIG_HOME", ""),
            "XDG_DATA_HOME": os.environ.get("XDG_DATA_HOME", ""),
            "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME", ""),
            "XDG_STATE_HOME": os.environ.get("XDG_STATE_HOME", ""),
        },
        "configHash": kg.sha256_file(CONFIG_PATH) if kg else None,
        "leaseId": lease_id,
        "canonicalPort": 4096,
        "actualPort": int(port),
    }
    os.makedirs(BIRTH_DIR, exist_ok=True)
    path = os.path.join(BIRTH_DIR, "%d.json" % int(pid))
    if kg:
        kg.atomic_write_json(path, payload)
    else:
        write_json(path, payload)
    return {"path": path, "payload": payload}


def remove_birth(pid: int) -> bool:
    return remove_file(os.path.join(BIRTH_DIR, "%d.json" % int(pid)))


def guard_processes() -> list:
    if psutil is None:
        return []
    found = []
    for p in psutil.process_iter(["pid", "name"]):
        try:
            name = (p.info.get("name") or "").lower()
            if "python" not in name:
                continue
            info = proc_info(p.info["pid"])
            if info and "kernel_guardian" in (info.get("cmdline") or ""):
                found.append(info)
        except Exception:  # noqa: BLE001
            continue
    return found


def snapshot() -> dict:
    lease = read_json(LEASE) or {}
    guard = read_json(GUARD) or {}
    lp = lease.get("pid")
    gp = guard.get("pid") or lease.get("guardPid")
    kernels = eureka_kernels()
    return {
        "ts": now_iso(),
        "avail_mb": mem_avail_mb(),
        "owners": {str(p): owners(p) for p in (4096, 4097, 4098, 8770, 23333)},
        "lease": {k: lease.get(k) for k in (
            "kind", "state", "actualPort", "canonicalPort", "pid", "guardPid",
            "generation", "adopted", "fallback", "leaseId", "asOf")},
        "guard": {k: guard.get(k) for k in (
            "pid", "state", "asOf", "heartbeatAtMs", "pollIntervalMs", "quiesced",
            "leaseId", "seq", "anomaly")},
        "kernel": proc_info(lp) if lp else None,
        "guard_proc": proc_info(gp) if gp else None,
        "eureka_kernels": kernels,
        "bridge": bridge_healthz(),
        "events_size": events_offset(),
        "guard_processes": [{"pid": g.get("pid"), "cmdline": g.get("cmdline")}
                            for g in guard_processes()],
    }


def result_base(round_id: str, hard_deadline_s: float) -> dict:
    return {
        "round": round_id,
        "started_at": now_iso(),
        "hard_deadline_s": hard_deadline_s,
        "value": "UNDECIDABLE",
        "checks": {},
        "red_first": {},
        "red_all": False,
        "selfcheck": {},
        "detail": {},
        "recovery_errors": [],
    }


def finalize_result(res: dict, path: str, t0: float) -> int:
    res["finished_at"] = now_iso()
    res["wall_s"] = round(time.monotonic() - t0, 3)
    if res.get("value") not in ("PASS", "FAIL", "UNDECIDABLE", "BLOCKED"):
        res["value"] = "UNDECIDABLE"
    write_json(path, res)
    print(json.dumps({"round": res.get("round"), "value": res.get("value"),
                      "checks": res.get("checks"), "red_all": res.get("red_all"),
                      "selfcheck": res.get("selfcheck"), "out": path,
                      "recovery_errors": res.get("recovery_errors")},
                     ensure_ascii=False)[:4000])
    return 0 if res.get("value") == "PASS" else 1
