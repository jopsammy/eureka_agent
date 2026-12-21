# -*- coding: utf-8 -*-
"""Independent isolated kernel smoke against final win-unpacked runtime.

Reuses the isolated smoke method from runtime_pth_fix_1_0_0_c (temporary port,
truth db/guard/lease/contract paths under final_verify/smoke_kernel, no
PYTHONPATH/PYTHONHOME, precise cleanup of own PID tree / port owner only).
"""
import datetime
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = pathlib.Path(r"D:\eureka_agent\test_reports\release_1_0_0_d")
SMOKE = BASE / "smoke_tmp"
KDIR = SMOKE / "kernel"
WU = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked")
RT = WU / "resources" / "runtime"
PY = str(RT / "python" / "python.exe")
NO_WINDOW = 0x08000000

result = {"startedAt": datetime.datetime.now().isoformat(timespec="seconds"), "python": PY, "runtime": str(RT), "version": "1.0.0-d"}


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def port_listening(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def http_request(method, url, body=None, timeout=10.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return {"ok": True, "status": resp.status, "body": raw[:6000]}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return {"ok": False, "status": exc.code, "body": raw[:6000], "error": f"HTTPError: {exc}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def poll_healthz(port, deadline_s):
    t0 = time.time()
    attempts = []
    while time.time() - t0 < deadline_s:
        r = http_request("GET", f"http://127.0.0.1:{port}/healthz", timeout=2.0)
        attempts.append({"t": round(time.time() - t0, 2), "status": r.get("status"), "ok": r.get("ok"), "error": r.get("error")})
        if r.get("ok") and r.get("status") == 200:
            return {"ok": True, "elapsed": round(time.time() - t0, 2), "response": r, "attempts": attempts}
        time.sleep(1.2)
    return {"ok": False, "elapsed": round(time.time() - t0, 2), "attempts": attempts[-12:]}


def read_text(path, limit=8000):
    p = pathlib.Path(path)
    if not p.exists():
        return None
    return p.read_text(encoding="utf-8", errors="replace")[-limit:]


def clean_env():
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def proc_snapshot():
    ps = "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress"
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=20, creationflags=NO_WINDOW)
        raw = r.stdout.decode("utf-8", errors="replace").strip()
        if not raw:
            return []
        data = json.loads(raw)
        return data if isinstance(data, list) else [data]
    except Exception:  # noqa: BLE001
        return []


def descendants(snapshot, roots):
    roots = {int(x) for x in roots if x}
    out = set()
    changed = True
    while changed:
        changed = False
        for p in snapshot:
            pid = p.get("ProcessId")
            ppid = p.get("ParentProcessId")
            if pid and ppid in roots and pid not in roots and pid not in out:
                out.add(int(pid))
                changed = True
        roots |= out
    return sorted(out)


def runtime_file_listing():
    out = []
    for dp, dn, fn in os.walk(RT):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                st = os.stat(p)
                out.append((os.path.relpath(p, RT), st.st_size, st.st_mtime_ns))
            except OSError:
                pass
    return out


before_listing = runtime_file_listing()
result["runtime_files_before"] = len(before_listing)

selected_port = None
for port in [24457] + [p for p in range(24456, 24476) if p != 24457]:
    if port_free(port):
        selected_port = port
        break
if selected_port is None:
    result["verdict"] = "BLOCKED(no_free_port)"
    SMOKE.mkdir(parents=True, exist_ok=True)
    (SMOKE / "smoke_kernel_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(2)
result["port"] = selected_port
KDIR.mkdir(parents=True, exist_ok=True)
truth_db = KDIR / "truth_eureka.db"
marker = str(truth_db)

common_paths = [
    "--lease", str(KDIR / "kernel_instance.json"),
    "--guard-path", str(KDIR / "guard.json"),
    "--lock", str(KDIR / "kernel.lock"),
    "--launch-lock", str(KDIR / "launch.lock"),
    "--reset-flag", str(KDIR / "reset.flag"),
    "--events", str(KDIR / "guard_events.jsonl"),
    "--birth-dir", str(KDIR / "birth"),
    "--stdout", str(KDIR / "kernel_stdout.log"),
    "--stderr", str(KDIR / "kernel_stderr.log"),
    "--guard-stdout", str(KDIR / "guard_stdout.log"),
    "--guard-stderr", str(KDIR / "guard_stderr.log"),
]
launch_args = [
    PY, "-m", "模块0_核适配层.u0_kernel_standalone",
    "--backend", "prokaryon",
    "--port", str(selected_port),
    "--truth-db", marker,
    "--provider-contract", str(RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"),
] + common_paths
res = {"args": launch_args, "cwd": str(SMOKE), "truth_db": marker}
t0 = time.time()
try:
    r = subprocess.run(launch_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    res["launch_rc"] = r.returncode
    res["launch_stdout"] = r.stdout.decode("utf-8", errors="replace")[:6000]
    res["launch_stderr"] = r.stderr.decode("utf-8", errors="replace")[:6000]
except subprocess.TimeoutExpired as exc:
    res["launch_rc"] = "TIMEOUT(30s)"
    res["launch_stdout"] = (exc.stdout or b"").decode("utf-8", errors="replace")[:6000] if isinstance(exc.stdout, bytes) else str(exc.stdout)[:6000]
    res["launch_stderr"] = (exc.stderr or b"").decode("utf-8", errors="replace")[:6000] if isinstance(exc.stderr, bytes) else str(exc.stderr)[:6000]
res["launch_elapsed"] = round(time.time() - t0, 2)

guard_pid = None
try:
    parsed = json.loads(res.get("launch_stdout") or "{}")
    guard_pid = parsed.get("guardPid")
except Exception:  # noqa: BLE001
    pass
res["guardPid"] = guard_pid

res["healthz"] = poll_healthz(selected_port, 60)
res["session_create"] = None
res["session_status"] = None
if res["healthz"].get("ok"):
    res["session_create"] = http_request(
        "POST",
        f"http://127.0.0.1:{selected_port}/session",
        body={"agent": "eureka", "model": {"provider": "deepseek", "model_id": "deepseek-flash"}},
        timeout=15.0,
    )
    res["session_status"] = http_request(
        "GET", f"http://127.0.0.1:{selected_port}/session/status", timeout=10.0
    )

res["lease_exists"] = (KDIR / "kernel_instance.json").exists()
res["guard_exists"] = (KDIR / "guard.json").exists()
res["lease_raw"] = read_text(KDIR / "kernel_instance.json")
res["guard_raw"] = read_text(KDIR / "guard.json")
res["kernel_stdout_tail"] = read_text(KDIR / "kernel_stdout.log")
res["kernel_stderr_tail"] = read_text(KDIR / "kernel_stderr.log")
res["guard_stdout_tail"] = read_text(KDIR / "guard_stdout.log")
res["guard_stderr_tail"] = read_text(KDIR / "guard_stderr.log")
res["kernel_log_tail"] = read_text(KDIR / "logs" / "kernel.log")
res["birth_files"] = sorted(p.name for p in (KDIR / "birth").glob("*.json")) if (KDIR / "birth").exists() else []
res["port_listening_before_stop"] = port_listening(selected_port)

snap = proc_snapshot()
own = []
for p in snap:
    cmd = str(p.get("CommandLine") or "")
    if marker in cmd or (guard_pid and p.get("ProcessId") == int(guard_pid)) or ('smoke_tmp' in cmd and str(RT) in cmd):
        own.append({"pid": p.get("ProcessId"), "ppid": p.get("ParentProcessId"), "cmdline": cmd[:500]})
kernel_pids = [int(p["pid"]) for p in own if marker in (p.get("cmdline") or "") and "session" in (p.get("cmdline") or "").lower()]
own_roots = [int(x) for x in ([guard_pid] if guard_pid else []) + kernel_pids]
own_tree = descendants(snap, own_roots)
res["own_processes_before_stop"] = own
res["own_tree_pids_before_stop"] = own_tree
res["shard_like_children"] = [
    {"pid": p.get("ProcessId"), "ppid": p.get("ParentProcessId"), "cmdline": str(p.get("CommandLine") or "")[:400]}
    for p in snap
    if p.get("ProcessId") in own_tree and "shard_worker" in str(p.get("CommandLine") or "")
]

stop_args = [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop"] + common_paths
try:
    r = subprocess.run(stop_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    res["stop_rc"] = r.returncode
    res["stop_stdout"] = r.stdout.decode("utf-8", errors="replace")[:6000]
    res["stop_stderr"] = r.stderr.decode("utf-8", errors="replace")[:6000]
except subprocess.TimeoutExpired:
    res["stop_rc"] = "TIMEOUT(30s)"

deadline = time.time() + 15
while time.time() < deadline and port_listening(selected_port):
    time.sleep(0.5)

res["fallback_kills"] = []
snap2 = proc_snapshot()
by_pid = {int(p.get("ProcessId")): p for p in snap2 if p.get("ProcessId")}
candidates = set()
for p in snap2:
    cmd = str(p.get("CommandLine") or "")
    pid = int(p.get("ProcessId") or 0)
    if pid and marker in cmd:
        candidates.add(pid)
if port_listening(selected_port):
    ps = f"(Get-NetTCPConnection -LocalPort {selected_port} -State Listen).OwningProcess"
    try:
        rp = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=15, creationflags=NO_WINDOW)
        for tok in rp.stdout.decode("utf-8", errors="replace").split():
            if tok.strip().isdigit():
                candidates.add(int(tok.strip()))
    except Exception:  # noqa: BLE001
        pass
for pid in sorted(candidates | set(own_tree)):
    info = by_pid.get(pid)
    cmd = str((info or {}).get("CommandLine") or "")
    related = marker in cmd or ("shard_worker" in cmd and pid in own_tree) or ("session" in cmd and "server.py" in cmd and pid in own_tree)
    if not info or not related:
        continue
    rr = subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=15, creationflags=NO_WINDOW)
    res["fallback_kills"].append({
        "pid": pid, "taskkill_rc": rr.returncode, "cmdline": cmd[:500],
        "stdout": rr.stdout.decode("utf-8", errors="replace")[:300],
    })
    time.sleep(0.3)
deadline = time.time() + 10
while time.time() < deadline and port_listening(selected_port):
    time.sleep(0.5)

res["port_listening_after_stop"] = port_listening(selected_port)
snap3 = proc_snapshot()
res["own_processes_after_stop"] = [
    {"pid": p.get("ProcessId"), "ppid": p.get("ParentProcessId"), "cmdline": str(p.get("CommandLine") or "")[:400]}
    for p in snap3
    if marker in str(p.get("CommandLine") or "")
]

after_listing = runtime_file_listing()
before_set = {x[0] for x in before_listing}
after_set = {x[0] for x in after_listing}
added = sorted(after_set - before_set)
removed = sorted(before_set - after_set)
changed = sorted(x[0] for x in after_listing if x[0] in before_set and x not in before_listing)
res["runtime_files_before_count"] = len(before_listing)
res["runtime_files_after_count"] = len(after_listing)
res["runtime_added_files"] = added[:100]
res["runtime_removed_files"] = removed[:100]
res["runtime_changed_files"] = changed[:100]
res["runtime_unchanged"] = not added and not removed and not changed

session_ok = bool(res["session_create"] and res["session_create"].get("status") in (200, 201))
health_ok = bool(res["healthz"].get("ok") and res["healthz"].get("response", {}).get("status") == 200)
res["healthz_ok"] = health_ok
res["session_ok"] = session_ok
res["kernel_ok"] = bool(res.get("launch_rc") == 0 and health_ok and session_ok and not res["port_listening_after_stop"])
result["kernel"] = res
result["verdict"] = "PASS" if res["kernel_ok"] else "FAIL"
result["finishedAt"] = datetime.datetime.now().isoformat(timespec="seconds")
(SMOKE / "smoke_kernel_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "verdict": result["verdict"],
    "port": selected_port,
    "launch_rc": res.get("launch_rc"),
    "guardPid": guard_pid,
    "healthz_ok": health_ok,
    "healthz_elapsed": res["healthz"].get("elapsed"),
    "session_create_status": (res["session_create"] or {}).get("status"),
    "session_status_status": (res["session_status"] or {}).get("status"),
    "lease_exists": res["lease_exists"],
    "guard_exists": res["guard_exists"],
    "port_before_stop": res["port_listening_before_stop"],
    "stop_rc": res.get("stop_rc"),
    "fallback_kills": [k["pid"] for k in res["fallback_kills"]],
    "port_after_stop": res["port_listening_after_stop"],
    "own_after": len(res["own_processes_after_stop"]),
    "shard_like_children": len(res["shard_like_children"]),
    "runtime_unchanged": res["runtime_unchanged"],
    "runtime_files_before": res["runtime_files_before_count"],
    "runtime_files_after": res["runtime_files_after_count"],
    "runtime_added": res["runtime_added_files"],
}, ensure_ascii=False, indent=2))
sys.exit(0 if res["kernel_ok"] else 1)
