# -*- coding: utf-8 -*-
"""1.0.0-c legacy guardian replacement E2E (isolated; port 24459).

Simulates an old kernel_standalone_guard record (no resourcePolicyVersion) whose
pid is a dummy python process with 'kernel_guardian' in cmdline; then runs the
final win-unpacked launcher with --replace-stale-policy --wait-ready 8.
"""
import datetime, json, os, pathlib, socket, subprocess, sys, time, urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"D:\eureka_agent")
FV = ROOT / "test_reports" / "release_1_0_0_d" / "final_verify"
SMOKE = FV / "smoke"
KDIR = SMOKE / "legacy_e2e"
WIN = ROOT / "cherry-studio-v1.9" / "dist" / "win-unpacked"
RT = WIN / "resources" / "runtime"
PY = str(RT / "python" / "python.exe")
NO_WINDOW = 0x08000000
PORT = 24459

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

def http_get(url, timeout=2.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return {"ok": True, "status": r.status, "body": r.read().decode("utf-8", "replace")[:500]}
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
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=20, creationflags=NO_WINDOW)
    raw = r.stdout.decode("utf-8", "replace").strip()
    d = json.loads(raw) if raw else []
    return d if isinstance(d, list) else [d]

def pid_alive_ps(pid):
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"if(Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue){{'ALIVE'}}else{{'DEAD'}}"],
                           capture_output=True, timeout=15, creationflags=NO_WINDOW)
        return b"ALIVE" in r.stdout
    except Exception:
        return False

if not port_free(PORT):
    print(json.dumps({"verdict": "BLOCKED(port_busy)", "port": PORT})); sys.exit(2)

KDIR.mkdir(parents=True, exist_ok=True)
(KDIR / "birth").mkdir(exist_ok=True)
before = snapshot(WIN)
result = {"startedAt": datetime.datetime.now().isoformat(timespec="seconds"), "python": PY, "port": PORT,
          "win_files_before": len(before)}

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

# 1) dummy legacy guard process (cmdline contains kernel_guardian)
dummy_out = open(KDIR / "dummy_stdout.log", "wb")
dummy_err = open(KDIR / "dummy_stderr.log", "wb")
dummy = subprocess.Popen(
    [PY, "-c", "import time; time.sleep(900)", "kernel_guardian_dummy_legacy"],
    cwd=str(SMOKE), env=clean_env(), stdout=dummy_out, stderr=dummy_err,
    stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
dummy_out.close(); dummy_err.close()
time.sleep(0.8)
dummy_pid = dummy.pid
snap = proc_snapshot()
dummy_cmd = next((str(p.get("CommandLine") or "") for p in snap if p.get("ProcessId") == dummy_pid), "")
result["dummy"] = {"pid": dummy_pid, "alive_after_start": pid_alive_ps(dummy_pid),
                   "cmdline_contains_kernel_guardian": "kernel_guardian" in dummy_cmd, "cmdline": dummy_cmd[:400]}

# 2) legacy guard record: no resourcePolicyVersion
now_ms = int(time.time() * 1000)
legacy_rec = {
    "schemaVersion": "1.0.0",
    "kind": "kernel_standalone_guard",
    "pid": dummy_pid,
    "backend": "prokaryon",
    "state": "ready",
    "leaseId": "legacy-guard-1-0-0-c",
    "canonicalPort": PORT,
    "actualPort": PORT,
    "sidecarPath": str(KDIR / "kernel_instance.json"),
    "leasePath": str(KDIR / "kernel_instance.json"),
    "lockPath": str(KDIR / "kernel.lock"),
    "eventsPath": str(KDIR / "guard_events.jsonl"),
    "startedAtMs": now_ms - 60000,
    "heartbeatAtMs": now_ms,
    "asOf": datetime.datetime.now().isoformat(timespec="milliseconds"),
    "pollIntervalMs": 5000,
    "seq": 1,
    "retry": {"fastUsed": 0, "slowUsed": 0, "total": 0, "max": 42, "quiesced": False, "nextDelayS": 0},
    "adopted": False,
    "fallback": {"used": False, "reason": None, "from": None},
    "anomaly": None,
    "quiesced": False,
}
tmp_rec = KDIR / "guard.json.tmp"
tmp_rec.write_text(json.dumps(legacy_rec, ensure_ascii=False, indent=2), encoding="utf-8")
os.replace(tmp_rec, KDIR / "guard.json")
(result_guard) = json.loads((KDIR / "guard.json").read_text(encoding="utf-8"))
result["legacy_record"] = {"has_resourcePolicyVersion": "resourcePolicyVersion" in result_guard,
                           "pid": result_guard.get("pid"), "kind": result_guard.get("kind")}

# 3) run new launcher with --replace-stale-policy --wait-ready 8
launch_args = [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--backend", "prokaryon",
               "--port", str(PORT), "--truth-db", marker,
               "--provider-contract", str(RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"),
               "--replace-stale-policy", "--wait-ready", "8"] + common
result["launch_args"] = launch_args
t0 = time.time()
try:
    r = subprocess.run(launch_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
    lrc = r.returncode
    lout = r.stdout.decode("utf-8", "replace")
    lerr = r.stderr.decode("utf-8", "replace")
except subprocess.TimeoutExpired:
    lrc, lout, lerr = "TIMEOUT(30s)", "", ""
result["launcher"] = {"rc": lrc, "elapsed": round(time.time() - t0, 2), "stdout": lout[:4000], "stderr": lerr[:2000]}
try:
    lp = json.loads(lout)
except Exception:
    lp = {}
new_guard_pid = lp.get("guardPid")
result["launcher_parsed"] = lp
result["dummy_after_launch_alive"] = pid_alive_ps(dummy_pid)

# 4) poll healthz
t0 = time.time(); hres = {"ok": False}; attempts = []
while time.time() - t0 < 60:
    hres = http_get(f"http://127.0.0.1:{PORT}/healthz")
    attempts.append({"t": round(time.time() - t0, 2), "ok": hres.get("ok"), "status": hres.get("status")})
    if hres.get("ok") and hres.get("status") == 200:
        break
    time.sleep(1.2)
result["healthz"] = {"ok": bool(hres.get("ok") and hres.get("status") == 200),
                     "elapsed": round(time.time() - t0, 2), "attempts_tail": attempts[-8:]}

def readj(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None
grec = readj(KDIR / "guard.json")
result["new_guard_record"] = {
    "pid": (grec or {}).get("pid"), "state": (grec or {}).get("state"),
    "resourcePolicyVersion": (grec or {}).get("resourcePolicyVersion"),
    "spawnGateMb": (grec or {}).get("spawnGateMb"),
    "warnBelowMb": (grec or {}).get("warnBelowMb"),
    "kind": (grec or {}).get("kind"),
}
lease = readj(KDIR / "kernel_instance.json")
result["lease_state"] = (lease or {}).get("state")

snap_before_stop = proc_snapshot()
result["own_before_stop"] = [
    {"pid": p.get("ProcessId"), "ppid": p.get("ParentProcessId"), "cmd": str(p.get("CommandLine") or "")[:250]}
    for p in snap_before_stop
    if marker in str(p.get("CommandLine") or "")
    or (new_guard_pid and p.get("ProcessId") == int(new_guard_pid))
]
own_pids = set()
for p in snap_before_stop:
    c = str(p.get("CommandLine") or "")
    if marker in c or (new_guard_pid and p.get("ProcessId") == int(new_guard_pid)):
        own_pids.add(int(p.get("ProcessId")))
# include batch child processes for cleanup fallback (guard/session/shard/f34e)
def collect_tree(snap, roots):
    roots = set(roots); out = set(); changed = True
    while changed:
        changed = False
        for p in snap:
            if p.get("ParentProcessId") in roots and p.get("ProcessId") not in roots and p.get("ProcessId") not in out:
                out.add(int(p.get("ProcessId"))); changed = True
        roots |= out
    return out
own_tree = collect_tree(snap_before_stop, own_pids)

# 5) --stop
stop_args = [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop"] + common
r = subprocess.run(stop_args, cwd=str(SMOKE), env=clean_env(), capture_output=True, timeout=30, creationflags=NO_WINDOW)
result["stop"] = {"rc": r.returncode, "stdout": r.stdout.decode("utf-8", "replace")[:3000],
                  "stderr": r.stderr.decode("utf-8", "replace")[:2000]}
deadline = time.time() + 15
while time.time() < deadline and port_listening(PORT):
    time.sleep(0.5)
result["port_listening_after_stop"] = port_listening(PORT)

# fallback precise kill only own tree
result["fallback_kills"] = []
snap2 = proc_snapshot()
for pid in sorted(own_tree):
    info = next((p for p in snap2 if p.get("ProcessId") == pid), None)
    cmd = str((info or {}).get("CommandLine") or "")
    if info and (marker in cmd or "f34_eureka_guard_standalone" in cmd or "shard_worker" in cmd or "session" in cmd):
        rr = subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=15, creationflags=NO_WINDOW)
        result["fallback_kills"].append({"pid": pid, "rc": rr.returncode, "cmd": cmd[:300]})
        time.sleep(0.3)
# dummy must already be dead; if still alive, kill it precisely (our own child)
if pid_alive_ps(dummy_pid):
    rr = subprocess.run(["taskkill", "/PID", str(dummy_pid), "/F"], capture_output=True, timeout=15, creationflags=NO_WINDOW)
    result["fallback_kills"].append({"pid": dummy_pid, "rc": rr.returncode, "cmd": "dummy_legacy_fallback"})
deadline = time.time() + 10
while time.time() < deadline and port_listening(PORT):
    time.sleep(0.5)

snap3 = proc_snapshot()
result["own_after_stop"] = [
    {"pid": p.get("ProcessId"), "cmd": str(p.get("CommandLine") or "")[:250]}
    for p in snap3 if marker in str(p.get("CommandLine") or "")
    or (new_guard_pid and p.get("ProcessId") == int(new_guard_pid))
]
result["dummy_final_alive"] = pid_alive_ps(dummy_pid)
result["port_listening_final"] = port_listening(PORT)

after = snapshot(WIN)
added = sorted(set(after) - set(before))
removed = sorted(set(before) - set(after))
changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
result["win_added"] = added
result["win_removed"] = removed
result["win_changed"] = changed

cleanup = {"removed_files": [], "removed_dirs": [], "skipped": []}
prefix = os.path.join("resources", "runtime", "test_reports")
for rel in added:
    if rel.replace("/", "\\").lower().startswith(prefix.lower()):
        p = WIN / rel
        try:
            p.unlink(); cleanup["removed_files"].append(rel)
        except Exception as e:
            cleanup["skipped"].append(f"{rel}: {e}")
    else:
        cleanup["skipped"].append(rel)
tr = WIN / "resources" / "runtime" / "test_reports"
if tr.exists():
    for dp, dn, fn in os.walk(tr, topdown=False):
        if not os.listdir(dp):
            try:
                os.rmdir(dp); cleanup["removed_dirs"].append(str(pathlib.Path(dp).relative_to(WIN)))
            except OSError:
                pass
result["cleanup"] = cleanup
after_clean = snapshot(WIN)
result["win_restored"] = (not removed and not changed and set(after_clean) == set(before)
                          and all(after_clean.get(k) == before[k] for k in before))
result["win_files_after_clean"] = len(after_clean)

# make sure our dummy Popen handle reaped
try:
    dummy.poll()
except Exception:
    pass

checks = {
    "dummy_alive_before": result["dummy"]["alive_after_start"],
    "dummy_cmdline_has_kernel_guardian": result["dummy"]["cmdline_contains_kernel_guardian"],
    "legacy_record_no_policy": result["legacy_record"]["has_resourcePolicyVersion"] is False,
    "launcher_rc0": result["launcher"]["rc"] == 0,
    "launcher_launched_true": bool(lp.get("launched") is True),
    "launcher_ready_true": bool(lp.get("ready") is True),
    "new_guard_pid_differs": bool(new_guard_pid and int(new_guard_pid) != dummy_pid),
    "dummy_stopped": result["dummy_after_launch_alive"] is False and result["dummy_final_alive"] is False,
    "new_guard_policy_v2": result["new_guard_record"]["resourcePolicyVersion"] == 2,
    "new_guard_spawn_gate_3072": result["new_guard_record"]["spawnGateMb"] == 3072,
    "healthz_200": result["healthz"]["ok"],
    "stop_rc0": result["stop"]["rc"] == 0,
    "port_closed": not result["port_listening_final"],
    "own_after_zero": len(result["own_after_stop"]) == 0,
    "win_restored": result["win_restored"],
}
result["checks"] = checks
result["verdict"] = "PASS" if all(checks.values()) else "FAIL"
result["finishedAt"] = datetime.datetime.now().isoformat(timespec="seconds")
(FV / "legacy_e2e_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"verdict": result["verdict"], "checks": checks, "dummy_pid": dummy_pid, "new_guard_pid": new_guard_pid,
                  "new_guard_record": result["new_guard_record"], "launcher_parsed": lp,
                  "win_added": added, "win_restored": result["win_restored"],
                  "fallback_kills": result["fallback_kills"]}, ensure_ascii=False, indent=2))
sys.exit(0 if result["verdict"] == "PASS" else 1)
