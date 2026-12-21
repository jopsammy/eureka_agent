# -*- coding: utf-8 -*-
"""W4 independent acceptance (A'): isolated adopt/respawn + bridge respawn/re-attach + W3 helpers.

Isolation only: kernel 24336/24337, bridge 8870/8871, all paths under
test_reports/guardian_land/live2. Never touches the in-use stack
(start_dev 21988 / kernel 30760:23336 / bridge 31192:8770 / HSG 20780:8779).

Every spawned child is no-window (0x08000000). Cleanup is exact-PID only
(never `taskkill /T`, never by process name).

Usage: python w4_acceptance.py --phase ab | --phase c
"""
import argparse
import io
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULES = os.path.join(ROOT, "modules")
LIVE = os.path.join(ROOT, "test_reports", "guardian_land", "live2")
RESULTS = os.path.join(LIVE, "w4_results.json")
TRUTH = os.path.join(LIVE, "truth_w4.db")
CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
MODEL_REF = "Cherry-deepseek/deepseek-v4-flash"

KPORT = 24336
BPORT = 8870
CPORT = 24337
CBPORT = 8871
CBPORT_FALLBACKS = (8872, 8873, 8874)

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PHASE_WALL_S = 110.0

sys.path.insert(0, MODULES)
sys.path.insert(0, ROOT)


class Deadline:
    def __init__(self, seconds):
        self.end = time.monotonic() + float(seconds)

    def left(self):
        return max(0.0, self.end - time.monotonic())

    def expired(self):
        return time.monotonic() >= self.end


def _read_json(path):
    try:
        with io.open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _write_results(section, payload):
    merged = _read_json(RESULTS) or {}
    merged[section] = payload
    merged.setdefault("meta", {})["updatedAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
    os.makedirs(LIVE, exist_ok=True)
    tmp = RESULTS + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(merged, ensure_ascii=False, indent=2))
    os.replace(tmp, RESULTS)


def http_json(url, timeout=2.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace") or "{}"
            return int(resp.status), json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s: %s" % (type(exc).__name__, exc)}


def kernel_health(port):
    status, body = http_json("http://127.0.0.1:%d/api/health" % int(port), timeout=2.0)
    ok = bool(status and 200 <= status < 300 and isinstance(body, dict)
              and body.get("ok") and body.get("ready"))
    return ok, body, status


def bridge_health(port):
    status, body = http_json("http://127.0.0.1:%d/healthz" % int(port), timeout=2.0)
    if not status or not (200 <= status < 300) or not isinstance(body, dict):
        return None
    data = body.get("data") if isinstance(body.get("data"), dict) else body
    return data if isinstance(data, dict) else None


def port_listening(port):
    try:
        import psutil
        for conn in psutil.net_connections(kind="inet"):
            if (conn.status == psutil.CONN_LISTEN
                    and conn.laddr and int(conn.laddr.port) == int(port)):
                return True
    except Exception:
        return False
    return False


def probe_bindable(port, host="127.0.0.1"):
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind((host, int(port)))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def alive(pid):
    try:
        import psutil
        return bool(pid) and psutil.pid_exists(int(pid))
    except Exception:
        return False


def cmdline(pid):
    try:
        import psutil
        return psutil.Process(int(pid)).cmdline()
    except Exception:
        return []


def descendants(pid):
    try:
        import psutil
        return [p.pid for p in psutil.Process(int(pid)).children(recursive=True)]
    except Exception:
        return []


def kill_exact(pid):
    """Terminate one exact PID (never tree-kill)."""
    try:
        import psutil
        proc = psutil.Process(int(pid))
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except psutil.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
    except Exception:
        pass


def _spawn(cmd, cwd, env, stdout_path, stderr_path):
    os.makedirs(os.path.dirname(stdout_path), exist_ok=True)
    out = open(stdout_path, "a", encoding="utf-8")
    err = open(stderr_path, "a", encoding="utf-8")
    try:
        return subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=out, stderr=err, creationflags=NO_WINDOW)
    finally:
        out.close()
        err.close()


def _events_tail(path, n=40):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
        return lines[-n:]
    except Exception:
        return []


def _clean_isolated_files(paths):
    for key in ("lease", "guard", "lock", "launch_lock", "reset"):
        try:
            os.remove(paths[key])
        except OSError:
            pass


def phase_ab(env):
    deadline = Deadline(PHASE_WALL_S)
    paths = {
        "lease": os.path.join(LIVE, "kernel_instance.json"),
        "guard": os.path.join(LIVE, "kernel_standalone_guard.json"),
        "lock": os.path.join(LIVE, "kernel_shared.lock"),
        "launch_lock": os.path.join(LIVE, "kernel_launch.lock"),
        "reset": os.path.join(LIVE, "kernel_reset.request"),
        "events": os.path.join(LIVE, "kernel_guardian_events.log"),
        "birth": os.path.join(LIVE, "birth"),
        "stdout": os.path.join(LIVE, "kernel_stdout.log"),
        "stderr": os.path.join(LIVE, "kernel_stderr.log"),
        "guard_out": os.path.join(LIVE, "guard_stdout.log"),
        "guard_err": os.path.join(LIVE, "guard_stderr.log"),
    }
    bpaths = {
        "guard": os.path.join(LIVE, "bridge_standalone_guard.json"),
        "sidecar": os.path.join(LIVE, "bridge_instance.json"),
        "log_dir": os.path.join(LIVE, "bridge_logs"),
        "stderr": os.path.join(LIVE, "bridge_stderr.log"),
        "events": os.path.join(LIVE, "bridge_standalone_events.log"),
    }
    os.makedirs(LIVE, exist_ok=True)
    os.makedirs(paths["birth"], exist_ok=True)
    os.makedirs(bpaths["log_dir"], exist_ok=True)

    from 模块0_核适配层 import kernel_guardian as kg

    result = {"phase": "AB", "verdict": "UNDECIDABLE", "steps": {}, "pids": {}}
    manual = None
    guardian = None
    bridge_guard_pid = None
    kernel_pids = []

    def teardown():
        evidence = {}
        # 1) stop bridge via exact guard pidfile path (CLI --stop), then exact PIDs
        try:
            subprocess.run(
                [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
                 "--stop", "--port", str(BPORT), "--guard-path", bpaths["guard"],
                 "--sidecar", bpaths["sidecar"]],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=25,
                creationflags=NO_WINDOW)
        except Exception as exc:  # noqa: BLE001
            evidence["bridgeStopError"] = repr(exc)
        # 2) stop guardian + its kernel (isolated paths)
        try:
            subprocess.run(
                [sys.executable, "-m", "模块0_核适配层.kernel_guardian",
                 "--stop", "--lease", paths["lease"], "--guard-path", paths["guard"],
                 "--lock", paths["lock"], "--launch-lock", paths["launch_lock"],
                 "--reset-flag", paths["reset"], "--events", paths["events"],
                 "--birth-dir", paths["birth"], "--stdout", paths["stdout"],
                 "--stderr", paths["stderr"], "--guard-stdout", paths["guard_out"],
                 "--guard-stderr", paths["guard_err"]],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=25,
                creationflags=NO_WINDOW)
        except Exception as exc:  # noqa: BLE001
            evidence["kernelStopError"] = repr(exc)
        time.sleep(1.0)
        final_lease = _read_json(paths["lease"]) or {}
        b_guard = _read_json(bpaths["guard"]) or {}
        bridge_info = bridge_health(BPORT) or {}
        candidates = [manual.pid if manual else None, guardian.pid if guardian else None,
                      bridge_guard_pid, b_guard.get("pid"), final_lease.get("pid"),
                      bridge_info.get("pid")]
        candidates += kernel_pids + result["pids"].get("kernelDescendants", [])
        cleaned = []
        for pid in candidates:
            if alive(pid):
                kill_exact(pid)
                cleaned.append(int(pid))
        time.sleep(0.8)
        evidence["cleanedPids"] = cleaned
        evidence["portKernelListening"] = port_listening(KPORT)
        evidence["portBridgeListening"] = port_listening(BPORT)
        return evidence

    try:
        if port_listening(KPORT) or port_listening(BPORT):
            result["verdict"] = "BLOCKED"
            result["reason"] = "isolated port occupied before start"
            return result

        _clean_isolated_files(paths)

        # ---- A1: manual prokaryon server (argv identical to start_dev spawn) ----
        strategy = kg.build_strategy(
            "prokaryon", canonical_port=KPORT,
            paths=kg.GuardPaths(
                lease=paths["lease"], guard_record=paths["guard"], lock=paths["lock"],
                launch_lock=paths["launch_lock"], reset_flag=paths["reset"],
                events=paths["events"], birth_dir=paths["birth"],
                stdout=paths["stdout"], stderr=paths["stderr"],
                guard_stdout=paths["guard_out"], guard_stderr=paths["guard_err"]),
            truth_db=TRUTH, provider_contract=CONTRACT, model_ref=MODEL_REF, host="127.0.0.1")
        manual_env = strategy.prepare_env(env, KPORT)
        manual_cmd = strategy.spawn_cmd(KPORT)
        manual = _spawn(manual_cmd, kg.PROKARYON_MODULE_DIR, manual_env,
                        os.path.join(LIVE, "manual_stdout.log"),
                        os.path.join(LIVE, "manual_stderr.log"))
        kernel_pids.append(manual.pid)
        t0 = time.time()
        ready = False
        health_body = None
        while time.time() - t0 < 45 and not deadline.expired():
            ok, health_body, _status = kernel_health(KPORT)
            if ok:
                ready = True
                break
            time.sleep(0.5)
        result["steps"]["A1_manual_server"] = {
            "ok": ready, "manualPid": manual.pid, "cmd": manual_cmd,
            "cwd": kg.PROKARYON_MODULE_DIR, "elapsedS": round(time.time() - t0, 2),
            "health": health_body,
            "cmdline": cmdline(manual.pid)}
        if not ready:
            result["verdict"] = "BLOCKED"
            result["reason"] = "manual prokaryon server not ready"
            return result

        # ---- A2: guardian (adopt path) ----
        guard_cmd = [sys.executable, "-m", "模块0_核适配层.kernel_guardian",
                     "--backend", "prokaryon", "--port", str(KPORT),
                     "--truth-db", TRUTH, "--provider-contract", CONTRACT,
                     "--model-ref", MODEL_REF,
                     "--lease", paths["lease"], "--guard-path", paths["guard"],
                     "--lock", paths["lock"], "--launch-lock", paths["launch_lock"],
                     "--reset-flag", paths["reset"], "--events", paths["events"],
                     "--birth-dir", paths["birth"], "--stdout", paths["stdout"],
                     "--stderr", paths["stderr"], "--guard-stdout", paths["guard_out"],
                     "--guard-stderr", paths["guard_err"],
                     "--poll-interval", "1.0", "--miss-threshold", "2"]
        guardian = _spawn(guard_cmd, ROOT, env, paths["guard_out"], paths["guard_err"])
        t1 = time.time()
        lease0 = None
        adopted = False
        while time.time() - t1 < 45 and not deadline.expired():
            lease0 = _read_json(paths["lease"])
            ok, health_body, _s = kernel_health(KPORT)
            if (lease0 and lease0.get("state") == "ready"
                    and int(lease0.get("pid") or 0) == int(manual.pid)
                    and lease0.get("adopted") is True and ok):
                adopted = True
                break
            time.sleep(0.5)
        result["steps"]["A2_guardian_adopt"] = {
            "ok": adopted, "guardPid": guardian.pid, "elapsedS": round(time.time() - t1, 2),
            "lease": lease0, "health": health_body,
            "guardCmdline": cmdline(guardian.pid)}
        if not adopted:
            result["verdict"] = "FAIL"
            result["reason"] = "guardian did not adopt manually started kernel"
            return result

        # ---- A3: kill manual kernel -> respawn ----
        old_pid = int(lease0["pid"])
        old_lease_id = lease0.get("leaseId")
        old_gen = lease0.get("generation")
        kill_exact(old_pid)
        t2 = time.time()
        lease1 = None
        recovered = False
        while time.time() - t2 < 75 and not deadline.expired():
            lease1 = _read_json(paths["lease"])
            ok, health_body, _s = kernel_health(KPORT)
            if (lease1 and lease1.get("state") == "ready"
                    and lease1.get("pid") and int(lease1["pid"]) != old_pid
                    and alive(lease1["pid"]) and ok):
                recovered = True
                break
            time.sleep(0.5)
        new_pid = int(lease1["pid"]) if lease1 and lease1.get("pid") else None
        if new_pid:
            kernel_pids.append(new_pid)
        result["steps"]["A3_kill1_respawn"] = {
            "ok": recovered, "recoverS": round(time.time() - t2, 2),
            "oldKernelPid": old_pid, "newKernelPid": new_pid,
            "oldLeaseId": old_lease_id, "newLeaseId": (lease1 or {}).get("leaseId"),
            "leaseIdChanged": bool(lease1 and lease1.get("leaseId") != old_lease_id),
            "oldGeneration": old_gen, "newGeneration": (lease1 or {}).get("generation"),
            "generationIncremented": bool(lease1 and int(lease1.get("generation") or 0) > int(old_gen or 0)),
            "health": health_body}
        if not recovered:
            result["verdict"] = "FAIL"
            result["reason"] = "first kernel respawn failed"
            return result

        # ---- A4: kill again (sustained watching) ----
        old2 = int(lease1["pid"])
        old2_lease = lease1.get("leaseId")
        old2_gen = lease1.get("generation")
        kill_exact(old2)
        t3 = time.time()
        lease2 = None
        recovered2 = False
        while time.time() - t3 < 75 and not deadline.expired():
            lease2 = _read_json(paths["lease"])
            ok, health_body2, _s = kernel_health(KPORT)
            if (lease2 and lease2.get("state") == "ready"
                    and lease2.get("pid") and int(lease2["pid"]) != old2
                    and alive(lease2["pid"]) and ok):
                recovered2 = True
                break
            time.sleep(0.5)
        new2 = int(lease2["pid"]) if lease2 and lease2.get("pid") else None
        if new2:
            kernel_pids.append(new2)
        result["steps"]["A4_kill2_respawn"] = {
            "ok": recovered2, "recoverS": round(time.time() - t3, 2),
            "oldKernelPid": old2, "newKernelPid": new2,
            "oldLeaseId": old2_lease, "newLeaseId": (lease2 or {}).get("leaseId"),
            "leaseIdChanged": bool(lease2 and lease2.get("leaseId") != old2_lease),
            "oldGeneration": old2_gen, "newGeneration": (lease2 or {}).get("generation"),
            "health": health_body2}
        if not recovered2:
            result["verdict"] = "FAIL"
            result["reason"] = "second kernel respawn failed"
            return result

        # ---- A5: public schema validation ----
        schema_path = os.path.join(ROOT, "public", "schema", "kernel", "kernel_sidecar.schema.json")
        schema = _read_json(schema_path)
        schema_ok = False
        schema_error = None
        try:
            import jsonschema
            jsonschema.validate(instance=lease2, schema=schema)
            schema_ok = True
        except Exception as exc:  # noqa: BLE001
            schema_error = "%s: %s" % (type(exc).__name__, exc)
        result["steps"]["A5_schema"] = {"ok": schema_ok, "schemaPath": schema_path,
                                        "error": schema_error,
                                        "leaseKeys": sorted((lease2 or {}).keys())}

        # ---- B1: standalone bridge launcher ----
        from 模块0_核适配层 import u0_bridge_standalone as ub
        launch = ub.launch_detached(
            port=BPORT, guard_path=bpaths["guard"], sidecar_path=bpaths["sidecar"],
            log_dir=bpaths["log_dir"], stderr_path=bpaths["stderr"],
            events_path=bpaths["events"],
            env_extra={"EUREKA_KERNEL_BACKEND": "prokaryon",
                       "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % KPORT},
            wait_ready_s=8.0)
        bridge_guard_pid = launch.get("guardPid")
        b_guard = _read_json(bpaths["guard"]) or {}
        t4 = time.time()
        bridge0 = None
        while time.time() - t4 < 35 and not deadline.expired():
            bridge0 = bridge_health(BPORT)
            if bridge0 and bridge0.get("pid"):
                break
            time.sleep(0.5)
        result["steps"]["B1_bridge_launch"] = {
            "ok": bool(bridge0 and bridge0.get("pid")),
            "launch": {k: launch.get(k) for k in ("launched", "reason", "guardPid", "guardPath")},
            "guardPidfile": b_guard,
            "hasPid": bool(b_guard.get("pid")),
            "hasCreateTimeMs": b_guard.get("createTimeMs") is not None,
            "healthz": bridge0,
            "elapsedS": round(time.time() - t4, 2)}
        if not (bridge0 and bridge0.get("pid")):
            result["verdict"] = "FAIL"
            result["reason"] = "bridge not healthy after launch"
            return result
        kernel_base_ok = str(bridge0.get("kernelBaseUrl") or "").rstrip("/") == ("http://127.0.0.1:%d" % KPORT)
        result["steps"]["B1_bridge_launch"]["kernelBaseUrlMatch"] = kernel_base_ok
        bridge_pid = int(bridge0["pid"])

        # ---- B2: kill bridge -> respawn ----
        t5 = time.time()
        kill_exact(bridge_pid)
        new_bridge = None
        while time.time() - t5 < 50 and not deadline.expired():
            bh = bridge_health(BPORT)
            if bh and bh.get("pid") and int(bh["pid"]) != bridge_pid:
                new_bridge = bh
                break
            time.sleep(0.5)
        result["steps"]["B2_kill_bridge"] = {
            "ok": bool(new_bridge), "recoverS": round(time.time() - t5, 2),
            "oldBridgePid": bridge_pid,
            "newBridgePid": (new_bridge or {}).get("pid"),
            "kernelBaseUrl": (new_bridge or {}).get("kernelBaseUrl"),
            "kernelChannel": (new_bridge or {}).get("kernelChannel"),
            "kernelBaseUrlMatch": bool(new_bridge and str(new_bridge.get("kernelBaseUrl") or "").rstrip("/") == ("http://127.0.0.1:%d" % KPORT))}
        if not new_bridge:
            result["verdict"] = "FAIL"
            result["reason"] = "bridge not respawned"
            return result
        stable_bridge_pid = int(new_bridge["pid"])

        # ---- B3: kill kernel under bridge -> guardian respawn + bridge re-attach ----
        cur_lease = _read_json(paths["lease"]) or {}
        old_kernel = int(cur_lease.get("pid") or 0)
        t6 = time.time()
        kill_exact(old_kernel)
        lease3 = None
        kernel_ok = False
        while time.time() - t6 < 75 and not deadline.expired():
            lease3 = _read_json(paths["lease"])
            if (lease3 and lease3.get("state") == "ready" and lease3.get("pid")
                    and int(lease3["pid"]) != old_kernel and alive(lease3["pid"])):
                kernel_ok, _hb, _st = kernel_health(KPORT)
                if kernel_ok:
                    break
            time.sleep(0.5)
        kernel_recover_s = round(time.time() - t6, 2)
        new_kernel = int(lease3["pid"]) if lease3 and lease3.get("pid") else None
        if new_kernel:
            kernel_pids.append(new_kernel)

        t7 = time.time()
        proxy_ok = False
        proxy_status = None
        proxy_body = None
        while time.time() - t7 < 40 and not deadline.expired():
            st, body = http_json("http://127.0.0.1:%d/api/session/status" % BPORT, timeout=3.0)
            if st and 200 <= st < 300:
                proxy_ok = True
                proxy_status = st
                proxy_body = body
                break
            time.sleep(0.5)
        bh_after = bridge_health(BPORT) or {}
        result["steps"]["B3_kill_kernel_under_bridge"] = {
            "ok": bool(kernel_ok and proxy_ok),
            "kernelRecoverS": kernel_recover_s,
            "bridgeProxyReconnectS": round(time.time() - t7, 2),
            "oldKernelPid": old_kernel, "newKernelPid": new_kernel,
            "leaseId": (lease3 or {}).get("leaseId"),
            "leaseGeneration": (lease3 or {}).get("generation"),
            "proxyStatus": proxy_status,
            "proxyBody": proxy_body,
            "bridgePidStable": bh_after.get("pid") == stable_bridge_pid,
            "bridgePid": bh_after.get("pid"),
            "kernelBaseUrl": bh_after.get("kernelBaseUrl"),
            "kernelChannel": bh_after.get("kernelChannel")}
        if not (kernel_ok and proxy_ok):
            result["verdict"] = "FAIL"
            result["reason"] = "kernel-under-bridge recovery/reconnect failed"
            return result

        result["verdict"] = "PASS"
        result["pids"] = {"manualKernel": manual.pid, "guardian": guardian.pid,
                          "bridgeGuard": bridge_guard_pid,
                          "kernelPids": kernel_pids,
                          "kernelDescendants": descendants(new_kernel) if new_kernel else []}
        result["eventsTail"] = _events_tail(paths["events"])
        return result
    finally:
        try:
            cleanup = teardown()
            result["cleanup"] = cleanup
        except Exception as exc:  # noqa: BLE001
            result["cleanup"] = {"error": repr(exc)}
        _write_results("AB", result)


def phase_c(env):
    deadline = Deadline(PHASE_WALL_S)
    base = os.path.join(LIVE, "c")
    os.makedirs(base, exist_ok=True)
    os.makedirs(os.path.join(base, "birth"), exist_ok=True)
    os.makedirs(os.path.join(base, "bridge_logs"), exist_ok=True)
    kp = {
        "lease": os.path.join(base, "kernel_instance.json"),
        "guard": os.path.join(base, "kernel_standalone_guard.json"),
        "lock": os.path.join(base, "kernel_shared.lock"),
        "launch_lock": os.path.join(base, "kernel_launch.lock"),
        "reset": os.path.join(base, "kernel_reset.request"),
        "events": os.path.join(base, "kernel_guardian_events.log"),
        "birth": os.path.join(base, "birth"),
        "stdout": os.path.join(base, "kernel_stdout.log"),
        "stderr": os.path.join(base, "kernel_stderr.log"),
        "guard_out": os.path.join(base, "guard_stdout.log"),
        "guard_err": os.path.join(base, "guard_stderr.log"),
    }
    bp = {
        "guard": os.path.join(base, "bridge_standalone_guard.json"),
        "sidecar": os.path.join(base, "bridge_instance.json"),
        "log_dir": os.path.join(base, "bridge_logs"),
        "stderr": os.path.join(base, "bridge_stderr.log"),
        "events": os.path.join(base, "bridge_standalone_events.log"),
    }
    isokeys = {
        "EUREKA_KERNEL_LEASE_PATH": kp["lease"],
        "EUREKA_KERNEL_STANDALONE_GUARD_PATH": kp["guard"],
        "EUREKA_KERNEL_LOCK_PATH": kp["lock"],
        "EUREKA_KERNEL_LAUNCH_LOCK_PATH": kp["launch_lock"],
        "EUREKA_KERNEL_RESET_FLAG_PATH": kp["reset"],
        "EUREKA_KERNEL_EVENTS_PATH": kp["events"],
        "EUREKA_KERNEL_BIRTH_DIR": kp["birth"],
        "EUREKA_KERNEL_STDOUT_PATH": kp["stdout"],
        "EUREKA_KERNEL_STDERR_PATH": kp["stderr"],
        "EUREKA_KERNEL_GUARD_STDOUT_PATH": kp["guard_out"],
        "EUREKA_KERNEL_GUARD_STDERR_PATH": kp["guard_err"],
        "EUREKA_BRIDGE_STANDALONE_GUARD_PATH": bp["guard"],
        "EUREKA_BRIDGE_STDERR_PATH": bp["stderr"],
        "EUREKA_BRIDGE_LOG_DIR": bp["log_dir"],
        "EUREKA_BRIDGE_STANDALONE_EVENTS": bp["events"],
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % CPORT,
    }
    result = {"phase": "C", "verdict": "UNDECIDABLE", "steps": {}, "envKeys": sorted(isokeys)}
    touched = []

    for name in ("lease", "guard", "lock", "launch_lock", "reset"):
        try:
            os.remove(kp[name])
        except OSError:
            pass

    os.environ.update(isokeys)
    for key in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG"):
        os.environ.pop(key, None)
    env2 = dict(os.environ)
    env2.update(isokeys)
    env2["PYTHONPATH"] = MODULES
    env2["PYTHONUTF8"] = "1"

    try:
        if port_listening(CPORT):
            result["verdict"] = "BLOCKED"
            result["reason"] = "isolated C kernel port occupied before start"
            return result

        # 8871 is OS-blocked on this host (bind => WinError 10013). Probe and,
        # if needed, use a documented isolated substitute port.
        bport = CBPORT
        substitution = None
        if port_listening(bport) or not probe_bindable(bport):
            substitution = {"requestedPort": CBPORT, "rawBindBlocked": True,
                            "error": "WinError 10013 on bind (OS-restricted)"}
            for candidate in CBPORT_FALLBACKS:
                if not port_listening(candidate) and probe_bindable(candidate):
                    bport = candidate
                    substitution["usedPort"] = candidate
                    break
        result["bridgePortActual"] = bport
        result["bridgePortSubstitution"] = substitution
        if port_listening(bport) or not probe_bindable(bport):
            result["verdict"] = "BLOCKED"
            result["reason"] = "no bindable isolated C bridge port"
            return result
        env2["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:%d" % CPORT
        os.environ["EUREKA_KERNEL_BASE_URL"] = env2["EUREKA_KERNEL_BASE_URL"]

        import start_dev

        # ---- C1: ensure_kernel_guardian (guard self-starts kernel) ----
        ens = start_dev.ensure_kernel_guardian(
            env=env2, backend="prokaryon", port=CPORT, truth_db=TRUTH,
            provider_contract=CONTRACT, model_ref=MODEL_REF)
        t0 = time.time()
        lease = None
        ready = False
        while time.time() - t0 < 70 and not deadline.expired():
            lease = _read_json(kp["lease"])
            ok, hb, _s = kernel_health(CPORT)
            if lease and lease.get("state") == "ready" and lease.get("pid") and ok:
                ready = True
                break
            time.sleep(0.5)
        guard_rec = _read_json(kp["guard"]) or {}
        runtime = getattr(start_dev, "RUNTIME", {})
        runtime_keys = sorted(list(runtime.keys()))
        runtime_guard_obj = runtime.get("guardian")
        result["steps"]["C1_ensure_kernel_guardian"] = {
            "ok": bool(ens.get("ok") and ready),
            "ensure": ens, "lease": lease, "guardPidfile": guard_rec,
            "guardRecordExists": os.path.exists(kp["guard"]),
            "kernelReadyS": round(time.time() - t0, 2),
            "RUNTIMEKeys": runtime_keys,
            "RUNTIME_guardian_value_repr": repr(runtime_guard_obj),
            "RUNTIMEHasGuard": runtime_guard_obj is not None,
            "guardRecordBackend": guard_rec.get("backend")}
        if lease and lease.get("pid"):
            touched.append(int(lease["pid"]))
        if guard_rec.get("pid"):
            touched.append(int(guard_rec["pid"]))
        if not (ens.get("ok") and ready):
            result["verdict"] = "FAIL"
            result["reason"] = "ensure_kernel_guardian did not reach ready"
            return result
        if result["steps"]["C1_ensure_kernel_guardian"]["RUNTIMEHasGuard"]:
            result["verdict"] = "FAIL"
            result["reason"] = "start_dev RUNTIME registered guard (should be ensure-only)"
            return result

        # ---- C2: ensure_bridge_standalone ----
        ensb = start_dev.ensure_bridge_standalone(
            env=env2, port=bport, sidecar_path=bp["sidecar"])
        t1 = time.time()
        bh = None
        while time.time() - t1 < 35 and not deadline.expired():
            bh = bridge_health(bport)
            if bh and bh.get("pid"):
                break
            time.sleep(0.5)
        b_guard = _read_json(bp["guard"]) or {}
        base_match = bool(bh and str(bh.get("kernelBaseUrl") or "").rstrip("/") == ("http://127.0.0.1:%d" % CPORT))
        result["steps"]["C2_ensure_bridge_standalone"] = {
            "ok": bool(ensb.get("ok") and bh and bh.get("pid") and base_match),
            "ensure": ensb, "healthz": bh,
            "kernelBaseUrlMatch": base_match,
            "guardPidfile": b_guard}
        if bh and bh.get("pid"):
            touched.append(int(bh["pid"]))
        if b_guard.get("pid"):
            touched.append(int(b_guard["pid"]))
        if not (ensb.get("ok") and bh and bh.get("pid") and base_match):
            result["verdict"] = "FAIL"
            result["reason"] = "ensure_bridge_standalone did not reach healthy target kernel"
            return result

        result["verdict"] = "PASS"
        result["pids"] = {"touched": touched}
        return result
    finally:
        cleanup = {}
        try:
            from 模块0_核适配层 import u0_bridge_standalone as ub
        except Exception:
            ub = None
        try:
            subprocess.run(
                [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
                 "--stop", "--port", str(bport), "--guard-path", bp["guard"],
                 "--sidecar", bp["sidecar"]],
                cwd=ROOT, env=env2, capture_output=True, text=True, timeout=25,
                creationflags=NO_WINDOW)
        except Exception as exc:  # noqa: BLE001
            cleanup["bridgeStopError"] = repr(exc)
        try:
            subprocess.run(
                [sys.executable, "-m", "模块0_核适配层.kernel_guardian",
                 "--stop", "--lease", kp["lease"], "--guard-path", kp["guard"],
                 "--lock", kp["lock"], "--launch-lock", kp["launch_lock"],
                 "--reset-flag", kp["reset"], "--events", kp["events"],
                 "--birth-dir", kp["birth"], "--stdout", kp["stdout"],
                 "--stderr", kp["stderr"], "--guard-stdout", kp["guard_out"],
                 "--guard-stderr", kp["guard_err"]],
                cwd=ROOT, env=env2, capture_output=True, text=True, timeout=25,
                creationflags=NO_WINDOW)
        except Exception as exc:  # noqa: BLE001
            cleanup["kernelStopError"] = repr(exc)
        time.sleep(1.0)
        lease = _read_json(kp["lease"]) or {}
        grec = _read_json(kp["guard"]) or {}
        brec = _read_json(bp["guard"]) or {}
        for pid in ([lease.get("pid"), grec.get("pid"), brec.get("pid")] + touched):
            if alive(pid):
                kill_exact(pid)
                cleanup.setdefault("cleanedPids", []).append(int(pid))
        time.sleep(0.8)
        cleanup["portKernelListening"] = port_listening(CPORT)
        cleanup["portBridgeListening"] = port_listening(bport)
        result["cleanup"] = cleanup
        _write_results("C", result)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("ab", "c"), required=True)
    args = parser.parse_args(argv)
    env = dict(os.environ)
    env["PYTHONPATH"] = MODULES
    env["PYTHONUTF8"] = "1"
    for key in ("EUREKA_KERNEL_BASE_URL", "EUREKA_KERNEL_PORT", "EUREKA_KERNEL_LEASE_PATH",
                "EUREKA_KERNEL_STANDALONE_GUARD_PATH", "EUREKA_SPECTRUM_OFFSET",
                "EUREKA_INSTANCE_TAG", "EUREKA_BRIDGE_PORT", "EUREKA_BRIDGE_BASE_URL"):
        env.pop(key, None)
    if args.phase == "ab":
        result = phase_ab(env)
    else:
        result = phase_c(env)
    print(json.dumps({"phase": result.get("phase"), "verdict": result.get("verdict"),
                      "reason": result.get("reason")}, ensure_ascii=False))
    return 0 if result.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
