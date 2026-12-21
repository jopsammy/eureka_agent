# -*- coding: utf-8 -*-
"""Independent isolated kernel smoke for release_1_0_0_d final win-unpacked."""
import datetime, json, os, pathlib, socket, subprocess, sys, time, urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"D:\eureka_agent")
FV = ROOT / "test_reports" / "release_1_0_0_d" / "final_verify"
SMOKE = FV / "smoke"
KDIR = SMOKE / "kernel_d"
WIN = ROOT / "cherry-studio-v1.9" / "dist" / "win-unpacked"
RT = WIN / "resources" / "runtime"
PY = str(RT / "python" / "python.exe")
NO_WINDOW = 0x08000000
PORT = 24458

def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port)); return True
    except OSError:
        return False
    finally:
        s.close()

def port_listening(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()

def http_request(method, url, body=None, timeout=10.0):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"ok": True, "status": r.status, "body": r.read().decode("utf-8", "replace")[:4000]}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}

def clean_env():
    return {k: v for k, v in os.environ.items()
            if not k.upper().startswith("EUREKA_") and k.upper() not in ("PYTHONPATH", "PYTHONHOME")}

def snapshot(base):
    out = {}
    for dp, dn, fn in os.walk(base):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                st = os.stat(p)
                out[os.path.relpath(p, base)] = (st.st_size, st.st_mtime_ns)
            except OSError:
                pass
    return out

def proc_snapshot():
    ps = "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress"
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=20, creationflags=NO_WINDOW)
        raw = r.stdout.decode("utf-8", "replace").strip()
        d = json.loads(raw) if raw else []
        return d if isinstance(d, list) else [d]
    except Exception:
        return []

def descendants(snap, roots):
    roots = set(int(x) for x in roots if x)
    out = set()
    changed = True
    while changed:
        changed = False
        for p in snap:
            pid, ppid = p.get("ProcessId"), p.get("ParentProcessId")
            if pid and ppid in roots and pid not in roots and pid not in out:
                out.add(int(pid)); changed = True
        roots |= out
    return sorted(out)

if not port_free(PORT):
    print(json.dumps({"verdict": "BLOCKED(port_busy)", "port": PORT})); sys.exit(2)

KDIR.mkdir(parents=True, exist_ok=True)
before = snapshot(WIN)
result = {"startedAt": datetime.datetime.now().isoformat(timespec="seconds"), "python": PY, "port": PORT,
          "version": "1.0.0-d", "win_files_before": len(before)}

marker = str(KDIR / "truth_eureka.db")
common = [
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
launch_args = [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--backend", "prokaryon",
               "--port", str(PORT), "--truth-db", marker,
               "--provider-contract", str(RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json")] + common
res = {"args": launch_args}
t0 = time.time()
try:
    r = subprocess.run(launch_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    res["launch_rc"] = r.returncode
    res["launch_stdout"] = r.stdout.decode("utf-8", "replace")[:6000]
    res["launch_stderr"] = r.stderr.decode("utf-8", "replace")[:4000]
except subprocess.TimeoutExpired as e:
    res["launch_rc"] = "TIMEOUT(30s)"
res["launch_elapsed"] = round(time.time() - t0, 2)
guard_pid = None
try:
    guard_pid = json.loads(res.get("launch_stdout") or "{}").get("guardPid")
except Exception:
    pass
res["guardPid"] = guard_pid

# poll healthz
t0 = time.time(); attempts = []
while time.time() - t0 < 60:
    hr = http_request("GET", f"http://127.0.0.1:{PORT}/healthz", timeout=2.0)
    attempts.append({"t": round(time.time() - t0, 2), "status": hr.get("status"), "ok": hr.get("ok")})
    if hr.get("ok") and hr.get("status") == 200:
        break
    time.sleep(1.2)
res["healthz"] = {"ok": bool(hr.get("ok") and hr.get("status") == 200), "elapsed": round(time.time() - t0, 2),
                  "status": hr.get("status"), "attempts_tail": attempts[-8:]}
res["session_create"] = http_request("POST", f"http://127.0.0.1:{PORT}/session",
                                     body={"agent": "eureka", "model": {"provider": "deepseek", "model_id": "deepseek-flash"}}, timeout=15.0)
res["session_status"] = http_request("GET", f"http://127.0.0.1:{PORT}/session/status", timeout=10.0)

def readj(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None
guard_rec = readj(KDIR / "guard.json")
lease_rec = readj(KDIR / "kernel_instance.json")
res["guard_record"] = guard_rec
res["lease_record_state"] = (lease_rec or {}).get("state")
res["guard_policy"] = {
    "resourcePolicyVersion": (guard_rec or {}).get("resourcePolicyVersion"),
    "spawnGateMb": (guard_rec or {}).get("spawnGateMb"),
    "warnBelowMb": (guard_rec or {}).get("warnBelowMb"),
    "state": (guard_rec or {}).get("state"),
}
res["port_listening_before_stop"] = port_listening(PORT)

snap = proc_snapshot()
own_before = [{"pid": p.get("ProcessId"), "ppid": p.get("ParentProcessId"), "cmd": str(p.get("CommandLine") or "")[:300]}
              for p in snap if marker in str(p.get("CommandLine") or "") or (guard_pid and p.get("ProcessId") == int(guard_pid))]
own_tree = descendants(snap, [guard_pid] + [p["pid"] for p in own_before if "session" in p["cmd"].lower() or "shard_worker" in p["cmd"]])
res["own_before_stop"] = [{"pid": p["pid"], "cmd": p["cmd"][:200]} for p in own_before]
res["own_tree_before_stop"] = own_tree
res["shard_children"] = [{"pid": p.get("ProcessId"), "cmd": str(p.get("CommandLine") or "")[:250]}
                        for p in snap if p.get("ProcessId") in own_tree and "shard_worker" in str(p.get("CommandLine") or "")]

stop_args = [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop"] + common
r = subprocess.run(stop_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
res["stop_rc"] = r.returncode
res["stop_stdout"] = r.stdout.decode("utf-8", "replace")[:4000]
res["stop_stderr"] = r.stderr.decode("utf-8", "replace")[:2000]

deadline = time.time() + 15
while time.time() < deadline and port_listening(PORT):
    time.sleep(0.5)

# fallback exact cleanup only of own tree if still alive
res["fallback_kills"] = []
snap2 = proc_snapshot()
for pid in own_tree:
    info = next((p for p in snap2 if p.get("ProcessId") == pid), None)
    cmd = str((info or {}).get("CommandLine") or "")
    if info and (marker in cmd or ("shard_worker" in cmd and pid in own_tree)):
        rr = subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=15, creationflags=NO_WINDOW)
        res["fallback_kills"].append({"pid": pid, "rc": rr.returncode, "cmd": cmd[:300]})
        time.sleep(0.3)
deadline = time.time() + 10
while time.time() < deadline and port_listening(PORT):
    time.sleep(0.5)

res["port_listening_after_stop"] = port_listening(PORT)
snap3 = proc_snapshot()
res["own_after_stop"] = [{"pid": p.get("ProcessId"), "cmd": str(p.get("CommandLine") or "")[:250]}
                         for p in snap3 if marker in str(p.get("CommandLine") or "") or (guard_pid and p.get("ProcessId") == int(guard_pid))]

after = snapshot(WIN)
added = sorted(set(after) - set(before))
removed = sorted(set(before) - set(after))
changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
res["win_added"] = added
res["win_removed"] = removed
res["win_changed"] = changed

# precise cleanup: only files added under runtime\test_reports created by this run's f34 guard
cleanup = {"removed_files": [], "removed_dirs": [], "skipped_outside_test_reports": []}
prefix = os.path.join("resources", "runtime", "test_reports")
for rel in added:
    if rel.replace("/", "\\").lower().startswith(prefix.lower()):
        p = WIN / rel
        try:
            p.unlink(); cleanup["removed_files"].append(rel)
        except Exception as e:
            cleanup["skipped_outside_test_reports"].append(f"{rel}: {e}")
    else:
        cleanup["skipped_outside_test_reports"].append(rel)
# remove now-empty dirs under runtime\test_reports only
tr = WIN / "resources" / "runtime" / "test_reports"
if tr.exists():
    for dp, dn, fn in os.walk(tr, topdown=False):
        if not os.listdir(dp):
            try:
                os.rmdir(dp); cleanup["removed_dirs"].append(str(pathlib.Path(dp).relative_to(WIN)))
            except OSError:
                pass
res["cleanup"] = cleanup

after_clean = snapshot(WIN)
res["win_restored"] = (not removed and not changed and set(after_clean) == set(before)
                       and all(after_clean.get(k) == before[k] for k in before))
res["win_files_after_clean"] = len(after_clean)

res["checks"] = {
    "launch_rc0": res.get("launch_rc") == 0,
    "healthz_200": res["healthz"]["ok"],
    "session_201": res["session_create"].get("status") == 201,
    "policy_v2": res["guard_policy"]["resourcePolicyVersion"] == 2,
    "spawn_gate_3072": res["guard_policy"]["spawnGateMb"] == 3072,
    "warn_below_6144": res["guard_policy"]["warnBelowMb"] == 6144,
    "stop_rc0": res["stop_rc"] == 0,
    "port_closed": not res["port_listening_after_stop"],
    "no_own_after": len(res["own_after_stop"]) == 0,
    "port_closed_after": not port_listening(PORT),
    "win_restored": res["win_restored"],
}
res["verdict"] = "PASS" if all(res["checks"].values()) else "FAIL"
result["kernel"] = res
result["verdict"] = res["verdict"]
result["finishedAt"] = datetime.datetime.now().isoformat(timespec="seconds")
(FV / "smoke_kernel_d_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
summary = {"verdict": result["verdict"], "port": PORT, "guardPid": guard_pid, "checks": res["checks"],
           "guard_policy": res["guard_policy"], "session_status": res["session_create"].get("status"),
           "stop_rc": res["stop_rc"], "win_added": added, "cleanup": cleanup, "win_restored": res["win_restored"],
           "fallback_kills": res["fallback_kills"], "own_after": len(res["own_after_stop"])}
print(json.dumps(summary, ensure_ascii=False, indent=2))
sys.exit(0 if result["verdict"] == "PASS" else 1)
