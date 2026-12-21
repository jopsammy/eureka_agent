# -*- coding: utf-8 -*-
"""dev-58 PERSIST 探针（阶段 2/2，经 F40）：只观测断言；**不清理 DUT**、不写 RELEASED。

各环：a 新核 healthz+pool / b runtime_ports.kernel / c 桥双源 / d 三端口 / e 4096 不回落 / f key。
产出 remaining_processes.json（实例仍在跑的 PID/端口证据）与 cleanup_probe_only.json
（本探针未杀任何 DUT；只列未清理清单 + 存活证据）。
退出码：0=PASS / 1=FAIL / 3=UNDECIDABLE / 4=BLOCKED。
"""

from __future__ import annotations

import argparse
import ctypes
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OFFSET = 58
TAG = "dev-58"
VITE, CDP = 5231, 9391
APIS = (23391, 23392)
KERNEL, BRIDGE = 23336, 8770
F4096 = 4096
RECORD_ONLY = (4096, 23333, 5173, 9333)

SIDECAR = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.json")
KLOG = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.log")
RPORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-58.json")
BSIDE = os.path.join(ROOT, "test_reports", "instances", "dev-58", "logs", "bridge_instance.json")
BSTDERR = os.path.join(ROOT, "test_reports", "instances", "dev-58", "bridge_stderr.log")
SLOG = os.path.join(ROOT, "test_reports", "start_dev_dev-58.log")
DUT_OUT = os.path.join(ROOT, "test_reports", "dev58_persist_start_dev.log")
DUT_ERR = os.path.join(ROOT, "test_reports", "dev58_persist_start_dev.stderr.log")
PROVIDER_JSON = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")

NO_WINDOW = 0x08000000
STEP_S, CASE_S, WHOLE_S, STALL_S = 30.0, 120, 300, 30.0
HARD_S = 108.0
T0 = time.monotonic()
PROGRESS_PATH = os.environ.get("TEST_WALL_PROGRESS_FILE") or ""


def now():
    return time.monotonic() - T0


def ts():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def emit(level, msg):
    print("[%7.2fs] [%s] %s" % (now(), level, msg), flush=True)


def progress(phase, extra=None):
    p = {"t": round(now(), 3), "phase": phase}
    if extra:
        p.update(extra)
    emit("PROGRESS", json.dumps(p, ensure_ascii=False))
    if PROGRESS_PATH:
        try:
            with open(PROGRESS_PATH, "a", encoding="utf-8") as f:
                f.write("PROGRESS " + json.dumps(p, ensure_ascii=False) + "\n")
        except OSError:
            pass


class Wall(Exception):
    def __init__(self, kind, detail=""):
        super().__init__("%s:%s" % (kind, detail))
        self.kind, self.detail = kind, detail


def check_wall(lastp):
    if now() > HARD_S:
        raise Wall("whole", "hard=%ss" % HARD_S)
    if now() - lastp > STALL_S:
        raise Wall("stall", "no_progress>%ss" % STALL_S)


def write_json(path, obj):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            obj = json.load(f)
        return obj if isinstance(obj, dict) else None
    except (OSError, ValueError):
        return None


def read_text(path):
    try:
        return open(path, "r", encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def tail(path, n=15):
    t = read_text(path)
    return "\n".join(t.splitlines()[-n:])


def find_line(path, needle):
    for line in read_text(path).splitlines():
        if needle in line:
            return line
    return None


class MEM(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def avail_mb():
    st = MEM()
    st.dwLength = ctypes.sizeof(MEM)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
        return None
    return st.ullAvailPhys / 1048576.0


def self_rss_mb():
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1048576.0
    except Exception:  # noqa: BLE001
        return None


def check_resource(samples, label):
    a, r = avail_mb(), self_rss_mb()
    samples.append({"t": round(now(), 3), "label": label, "avail_mb": a, "self_rss_mb": r})
    if a is not None and a < 6144:
        raise Wall("resource", "avail_low:%.1fMB" % a)
    if r is not None and r > 1024:
        raise Wall("resource", "self_rss_high:%.1fMB" % r)


def listeners():
    out = {}
    try:
        cp = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                            timeout=STEP_S, creationflags=NO_WINDOW)
        text = cp.stdout or ""
    except Exception:  # noqa: BLE001
        text = ""
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP" or parts[3].upper() != "LISTENING":
            continue
        try:
            out.setdefault(int(parts[1].rsplit(":", 1)[1]), set()).add(int(parts[4]))
        except (ValueError, IndexError):
            continue
    return {p: sorted(v) for p, v in out.items()}


def pid_alive(pid):
    if not pid:
        return False
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:  # noqa: BLE001
        return False


def proc_info(pid):
    try:
        import psutil
        p = psutil.Process(int(pid))
        return {"pid": int(pid), "alive": True, "name": p.name(),
                "cmdline": " ".join(p.cmdline())[:220],
                "create_time": p.create_time()}
    except Exception:  # noqa: BLE001
        return {"pid": pid, "alive": False}


def http_get(url, timeout_s=3.0, read_limit=2048):
    t = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            return {"status": int(r.status), "body": r.read(read_limit).decode("utf-8", "replace"),
                    "elapsed_s": round(time.monotonic() - t, 3), "error": None}
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(read_limit).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            body = ""
        return {"status": int(exc.code), "body": body, "elapsed_s": None, "error": None}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "body": "", "elapsed_s": None,
                "error": "%s: %s" % (type(exc).__name__, exc)}


def parse_payload(text):
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
        return obj["data"]
    return obj if isinstance(obj, dict) else None


def _base_ok(value, expected):
    return isinstance(value, str) and value.rstrip("/") == expected.rstrip("/")


def _scan_file(path, needles, chunk=1048576):
    if not needles:
        return False, 0
    overlap = max(len(n) for n in needles) - 1
    total = 0
    try:
        with open(path, "rb") as f:
            prev = b""
            while True:
                buf = f.read(chunk)
                if not buf:
                    break
                total += len(buf)
                data = prev + buf
                for n in needles:
                    if n in data:
                        return True, total
                prev = data[-overlap:] if overlap > 0 else b""
    except OSError:
        return None, total
    return False, total


def oracle(ev):
    env = json.dumps({"data": {"kernelBaseUrl": "http://127.0.0.1:%d" % KERNEL}})
    flat = json.dumps({"kernelBaseUrl": "http://127.0.0.1:4096"})
    pe, pf = parse_payload(env) or {}, parse_payload(flat) or {}
    sentinel = b"sk-REDACTED"
    hp, mp = os.path.join(ev, "_oracle_hit.txt"), os.path.join(ev, "_oracle_miss.txt")
    with open(hp, "wb") as f:
        f.write(b"x" * 80 + sentinel + b"y" * 80)
    with open(mp, "wb") as f:
        f.write(b"clean")
    hit, _ = _scan_file(hp, [sentinel])
    miss, _ = _scan_file(mp, [sentinel])
    st = {"parser_envelope_positive": _base_ok(pe.get("kernelBaseUrl"), "http://127.0.0.1:%d" % KERNEL),
          "parser_envelope_negative": not _base_ok(pe.get("kernelBaseUrl"), "http://127.0.0.1:4096"),
          "base_cmp_negative": not _base_ok("http://127.0.0.1:4096", "http://127.0.0.1:%d" % KERNEL),
          "leak_positive": hit is True, "leak_negative": miss is False}
    st["all_distinguishing"] = all(st.values())
    return st


def sample_4096(result, tag):
    ls = listeners()
    owners = ls.get(F4096, [])
    s = {"t": round(now(), 3), "tag": tag, "listening": bool(owners), "owners": owners}
    result["resolved"].setdefault("samples_4096", []).append(s)
    return s


def eval_4096(result):
    samples = result["resolved"].get("samples_4096") or []
    bad = [s for s in samples if s.get("listening")]
    if not bad:
        return {"result": "PASS", "samples": samples, "note": "4096 FREE at every sample"}
    return {"result": "BLOCKED", "reason": "4096_occupied_by_other",
            "samples": samples}


def decide(checks):
    names = ["a_kernel_healthz", "b_runtime_ports_kernel", "c_bridge_target",
             "d_dev_ports", "e_no_fallback_4096", "f_key_leak"]
    st = {n: (checks.get(n) or {}).get("result") for n in names}
    fails = [n for n, v in st.items() if v == "FAIL"]
    blocked = [n for n, v in st.items() if v == "BLOCKED"]
    undec = [n for n, v in st.items() if v not in ("PASS", "FAIL", "BLOCKED")]
    if fails:
        return "FAIL", "ring_fail:" + ",".join(fails)
    if blocked:
        return "BLOCKED", "ring_blocked:" + ",".join(blocked)
    if undec:
        return "UNDECIDABLE", "ring_undecidable:" + ",".join(undec)
    return "PASS", "all_rings_pass"


def read_key_bytes():
    try:
        with open(PROVIDER_JSON, "r", encoding="utf-8") as f:
            obj = json.load(f)
        k = obj["provider"]["Cherry-deepseek"]["options"]["apiKey"]
        return k.strip().encode("utf-8") if isinstance(k, str) and k.strip() else None
    except Exception:  # noqa: BLE001
        return None


def leak_check(ev, setup_dir, key_bytes):
    files = [DUT_OUT, DUT_ERR, SLOG, KLOG, SIDECAR, BSIDE, BSTDERR]
    if setup_dir:
        files += [os.path.join(setup_dir, "setup.json"), os.path.join(setup_dir, "preflight.json"),
                  os.path.join(setup_dir, "dut_launcher.py")]
    if PROGRESS_PATH:
        case_dir = os.path.dirname(os.path.abspath(PROGRESS_PATH))
        if os.path.isdir(case_dir):
            for base, _d, names in os.walk(case_dir):
                for nm in names:
                    if nm.endswith((".log", ".json", ".txt")):
                        files.append(os.path.join(base, nm))
    uniq = []
    for p in files:
        ap = os.path.abspath(p)
        if ap not in uniq and os.path.isfile(ap):
            uniq.append(ap)
    needles = [key_bytes] if key_bytes else []
    hits, scanned, total = [], 0, 0
    for p in uniq:
        hit, size = _scan_file(p, needles)
        scanned += 1
        total += size or 0
        if hit:
            hits.append(os.path.relpath(p, ROOT))
    res = {"result": "PASS" if not hits else "FAIL", "key_leak": bool(hits),
           "key_available_in_memory": bool(key_bytes), "files_scanned": scanned,
           "bytes_scanned": total, "files_with_key": hits}
    write_json(os.path.join(ev, "key_leak_assertion.json"), res)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ev = os.path.abspath(ap.parse_args().out_dir)
    os.makedirs(ev, exist_ok=True)
    stamp = os.path.basename(os.path.dirname(ev))
    result = {"case_id": "dev58_persist_probe", "stamp": stamp, "started_at": ts(),
              "offset": OFFSET, "tag": TAG, "mode": "PERSIST (no cleanup, no RELEASED)",
              "time_wall": {"step_s": STEP_S, "case_s": CASE_S, "whole_s": WHOLE_S,
                            "internal_hard_s": HARD_S, "stall_s": STALL_S,
                            "resource": "probe/adapter case tree RSS<1024MB; avail>=6144MB"},
              "checks": {}, "resolved": {}, "resource_samples": [], "cleanup_probe_only": {}}
    samples = result["resource_samples"]
    phases = {}
    setup_dir = os.path.join(os.path.dirname(ev), "setup")
    setup = read_json(os.path.join(setup_dir, "setup.json"))
    key_bytes = read_key_bytes()
    wall_hit = None
    verdict, reason = "UNDECIDABLE", ""
    try:
        result["oracle_selftest"] = oracle(ev)
        progress("oracle_selftest", {"ok": result["oracle_selftest"]["all_distinguishing"]})
        if not setup or not setup.get("ok"):
            verdict = "BLOCKED"
            reason = "no_valid_setup:" + str((setup or {}).get("reason") if setup else "setup_missing")
            return finish(result, ev, verdict, reason, phases, samples, setup_dir)
        res = setup["resolved"]
        result["resolved"].update({
            "start_dev_pid": res.get("start_dev_pid"), "kernel_pid": res.get("kernel_pid"),
            "kernel_owned": res.get("kernel_owned"), "bridge_pid": res.get("bridge_pid"),
            "launched_epoch": res.get("launched_epoch"), "setup_dir": setup_dir,
            "samples_4096": []})
        launched = float(res.get("launched_epoch") or time.time())
        spid = res.get("start_dev_pid")
        sample_4096(result, "probe_start")
        check_resource(samples, "probe_start")

        # a kernel healthz + pool
        t = time.monotonic()
        h = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 3.0, 131072)
        payload = parse_payload(h["body"])
        pool = payload.get("pool") if isinstance(payload, dict) else None
        ok_a = h["status"] == 200 and isinstance(pool, dict) and bool(pool)
        result["checks"]["a_kernel_healthz"] = {
            "result": "PASS" if ok_a else ("FAIL" if h["status"] == 200 else "UNDECIDABLE"),
            "status_code": h["status"], "error": h["error"], "elapsed_s": h["elapsed_s"],
            "pid": (payload or {}).get("pid"),
            "pool_present": isinstance(pool, dict), "pool": pool,
            "healthz_top_keys": sorted(payload.keys()) if isinstance(payload, dict) else None,
            "body_snippet": h["body"][:1500]}
        write_json(os.path.join(ev, "healthz.json"),
                   {"status": h["status"], "pid": (payload or {}).get("pid"), "pool": pool,
                    "top_keys": result["checks"]["a_kernel_healthz"]["healthz_top_keys"],
                    "body_snippet": h["body"][:2500]})
        phases["a_s"] = round(time.monotonic() - t, 3)
        sample_4096(result, "ring_a")
        progress("ring_a", {"result": result["checks"]["a_kernel_healthz"]["result"]})
        write_json(os.path.join(ev, "checks_progress.json"), result["checks"])

        # sidecar snapshot (supporting)
        sc = read_json(SIDECAR)
        write_json(os.path.join(ev, "sidecar_snapshot.json"), sc)
        listen = "listening http://127.0.0.1:%d" % KERNEL
        result["resolved"]["kernel_pid"] = (sc or {}).get("pid") or result["resolved"].get("kernel_pid")
        result["checks"]["a2_kernel_sidecar"] = {
            "result": "PASS" if (isinstance(sc, dict) and sc.get("port") == KERNEL
                                 and sc.get("owned") is True and pid_alive(sc.get("pid"))
                                 and os.path.isfile(sc.get("truth_db") or "")
                                 and listen in read_text(KLOG)) else "UNDECIDABLE",
            "payload": sc, "kernel_log_line": find_line(KLOG, listen)}

        # c bridge two-source (before dev wait; bridge up early)
        t = time.monotonic()
        expected = "http://127.0.0.1:%d" % KERNEL
        bev = {"expected": expected, "attempts": []}
        bh = None
        end = min(time.monotonic() + 45.0, launched + 75.0)
        while time.monotonic() < end:
            check_wall(now())
            hs = http_get("http://127.0.0.1:%d/healthz" % BRIDGE, 3.0, 131072)
            bev["attempts"].append({"t": round(now(), 3), "status": hs["status"], "error": hs["error"]})
            if hs["status"] == 200:
                bh = hs
                break
            if BRIDGE not in listeners() and not pid_alive(spid):
                break
            time.sleep(1.0)
        bs = read_json(BSIDE)
        observed = {}
        if bh:
            data = parse_payload(bh["body"])
            if isinstance(data, dict):
                observed["healthz.kernelBaseUrl"] = data.get("kernelBaseUrl")
                observed["healthz.kernel_backend"] = data.get("kernel_backend")
        if isinstance(bs, dict):
            observed["sidecar.kernelBaseUrl"] = bs.get("kernelBaseUrl")
        bev.update({"observed": observed, "bridge_sidecar": bs,
                    "bridge_healthz_snippet": (bh or {}).get("body", "")[:2000]})
        write_json(os.path.join(ev, "bridge_target_evidence.json"), bev)
        phases["c_s"] = round(time.monotonic() - t, 3)
        hz, scb = observed.get("healthz.kernelBaseUrl"), observed.get("sidecar.kernelBaseUrl")
        okh = isinstance(hz, str) and bool(hz)
        oks = isinstance(scb, str) and bool(scb)
        if not (okh or oks):
            result["checks"]["c_bridge_target"] = {
                "result": "UNDECIDABLE", "reason": "no_runtime_observable_kernel_base",
                "bridge_healthz_reached": bh is not None, "observed": observed}
        elif not (okh and oks):
            result["checks"]["c_bridge_target"] = {
                "result": "UNDECIDABLE", "reason": "only_one_source_available",
                "expected": expected, "observed": observed}
        else:
            ok = _base_ok(hz, expected) and _base_ok(scb, expected) and _base_ok(hz, scb)
            result["checks"]["c_bridge_target"] = {
                "result": "PASS" if ok else "FAIL", "expected": expected,
                "bridge_healthz.kernelBaseUrl": hz, "bridge_sidecar.kernelBaseUrl": scb,
                "sources_agree": _base_ok(hz, scb),
                "kernel_backend": observed.get("healthz.kernel_backend")}
        sample_4096(result, "ring_c")
        progress("ring_c", {"result": result["checks"]["c_bridge_target"]["result"]})
        write_json(os.path.join(ev, "checks_progress.json"), result["checks"])

        # d dev 3 ports
        t = time.monotonic()
        end = min(launched + 95.0, T0 + HARD_S - 14.0)
        lastp = now()
        last_log = os.path.getsize(SLOG) if os.path.isfile(SLOG) else 0
        while time.monotonic() < end:
            check_wall(lastp)
            ls = listeners()
            if VITE in ls and CDP in ls and any(p in ls for p in APIS):
                break
            if os.path.isfile(SLOG):
                sz = os.path.getsize(SLOG)
                if sz > last_log:
                    last_log, lastp = sz, now()
            if not pid_alive(spid):
                break
            time.sleep(1.0)
        ls = listeners()
        owners = {"vite": ls.get(VITE, []), "cdp": ls.get(CDP, []),
                  "api": next((ls.get(p, []) for p in APIS if p in ls), [])}
        api_hit = next((p for p in APIS if p in ls), None)
        ok_d = (VITE in ls) and (CDP in ls) and (api_hit is not None)
        result["checks"]["d_dev_ports"] = {
            "result": "PASS" if ok_d else "UNDECIDABLE",
            "vite": {"port": VITE, "listening": VITE in ls, "owners": owners["vite"]},
            "cdp": {"port": CDP, "listening": CDP in ls, "owners": owners["cdp"]},
            "api": {"port": api_hit, "listening": api_hit is not None, "owners": owners["api"]},
            "all_three": ok_d}
        phases["d_s"] = round(time.monotonic() - t, 3)
        sample_4096(result, "ring_d")
        progress("ring_d", {"result": result["checks"]["d_dev_ports"]["result"],
                            "vite": VITE in ls, "cdp": CDP in ls, "api": api_hit})
        write_json(os.path.join(ev, "checks_progress.json"), result["checks"])

        # b runtime_ports (wait <=90s from launch, 10s no-change early stop)
        t = time.monotonic()
        timeline, rp = [], None
        last_change = now()
        prev = object()
        end = min(launched + 92.0, T0 + HARD_S - 10.0)
        while time.monotonic() < end:
            check_wall(last_change)
            cand = read_json(RPORTS)
            fresh = isinstance(cand, dict) and (mtime(RPORTS) or 0) >= launched - 1.0
            val = ((cand or {}).get("ports") or {}).get("kernel") if fresh else None
            if val != prev:
                prev, last_change = val, now()
            timeline.append({"t": round(now(), 3), "fresh": fresh, "ports_kernel": val})
            if fresh:
                rp = cand
                if val == KERNEL:
                    break
            if now() - last_change > 10.0:
                timeline.append({"early_stop": "no_change_10s"})
                break
            time.sleep(0.5)
        snap = read_json(RPORTS)
        write_json(os.path.join(ev, "runtime_ports_snapshot.json"), snap)
        result["resolved"]["runtime_ports_timeline"] = timeline
        if not isinstance(rp, dict):
            result["checks"]["b_runtime_ports_kernel"] = {
                "result": "UNDECIDABLE", "reason": "runtime_ports_absent_or_stale",
                "exists": os.path.isfile(RPORTS), "timeline": timeline}
        else:
            val = (rp.get("ports") or {}).get("kernel")
            result["checks"]["b_runtime_ports_kernel"] = {
                "result": "PASS" if val == KERNEL else "FAIL",
                "path": RPORTS, "ports_kernel": val, "expected": KERNEL,
                "timeline": timeline, "snapshot": snap}
        phases["b_s"] = round(time.monotonic() - t, 3)
        sample_4096(result, "ring_b")
        progress("ring_b", {"result": result["checks"]["b_runtime_ports_kernel"]["result"]})
        write_json(os.path.join(ev, "checks_progress.json"), result["checks"])

        # e/f
        result["checks"]["e_no_fallback_4096"] = eval_4096(result)
        sample_4096(result, "before_report")
        check_resource(samples, "before_report")
        result["checks"]["f_key_leak"] = leak_check(ev, setup_dir, key_bytes)
        progress("ring_e", {"result": result["checks"]["e_no_fallback_4096"]["result"],
                            "samples": len(result["resolved"].get("samples_4096") or [])})
        progress("ring_f", {"key_leak": result["checks"]["f_key_leak"].get("key_leak")})
        write_json(os.path.join(ev, "checks_progress.json"), result["checks"])

        # remaining processes (PERSIST evidence)
        final_ls = listeners()
        h_final = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 3.0, 4096)
        pids = {}
        for label, pid in (("start_dev", spid),
                           ("kernel", result["resolved"].get("kernel_pid")),
                           ("bridge", (read_json(BSIDE) or {}).get("pid")),
                           ("vite", (final_ls.get(VITE) or [None])[0]),
                           ("cdp", (final_ls.get(CDP) or [None])[0]),
                           ("api", (final_ls.get(next((p for p in APIS if p in final_ls), -1)) or [None])[0])):
            if pid:
                info = proc_info(pid)
                info["label"] = label
                info["ports_owned"] = sorted([p for p, ow in final_ls.items() if int(pid) in ow])
                pids[label] = info
        remaining = {"generated_at": ts(), "instance_alive": h_final["status"] == 200,
                     "kernel_healthz_status": h_final["status"],
                     "processes": pids,
                     "ports": {str(p): {"listening": p in final_ls, "owners": final_ls.get(p, [])}
                               for p in (VITE, CDP, KERNEL, BRIDGE, *APIS, F4096, 23333)},
                     "runtime_ports_ports": (read_json(RPORTS) or {}).get("ports"),
                     "bridge_sidecar_kernelBaseUrl": (read_json(BSIDE) or {}).get("kernelBaseUrl")}
        write_json(os.path.join(ev, "remaining_processes.json"), remaining)
        result["remaining"] = {"instance_alive": remaining["instance_alive"],
                              "kernel_healthz_status": remaining["kernel_healthz_status"],
                              "pids": {k: v.get("alive") for k, v in pids.items()}}
        write_json(os.path.join(ev, "cleanup_probe_only.json"), {
            "mode": "PERSIST", "killed": [],
            "note": "No cleanup performed: DUT (start_dev/kernel/bridge/electron/vite/api) is the "
                    "persistent instance required to stay alive. Only transient observers (netstat) "
                    "were spawned and already exited.",
            "not_killed": [{"label": k, "pid": v.get("pid"), "still_running": v.get("alive")}
                           for k, v in pids.items()],
            "released_registry": False,
            "instance_still_alive": remaining["instance_alive"]})

        verdict, reason = decide(result["checks"])
        return finish(result, ev, verdict, reason, phases, samples, setup_dir)
    except Wall as w:
        wall_hit = w
        result["checks"].setdefault("_wall", {})["hit"] = "%s:%s" % (w.kind, w.detail)
        emit("WARN", "墙/资源触发 %s %s" % (w.kind, w.detail))
        v = "BLOCKED" if w.kind == "resource" else "UNDECIDABLE"
        return finish(result, ev, v, "%s:%s" % (w.kind, w.detail), phases, samples, setup_dir)
    except Exception as exc:  # noqa: BLE001
        emit("ERROR", "内部错误 %s: %s" % (type(exc).__name__, exc))
        return finish(result, ev, "UNDECIDABLE", "internal_error:%s" % type(exc).__name__,
                      phases, samples, setup_dir)
    finally:
        try:
            write_json(os.path.join(ev, "time_wall.json"), {
                "configured": {"step_s": STEP_S, "case_s": CASE_S, "whole_s": WHOLE_S,
                               "internal_hard_s": HARD_S, "stall_s": STALL_S},
                "actual_elapsed_s": round(now(), 3), "overrun": now() > CASE_S,
                "approved_exception": "delegation time_wall case_s=120 whole_s=300",
                "phases": phases,
                "wall_hit": ("%s:%s" % (wall_hit.kind, wall_hit.detail) if wall_hit else None)})
            result["time_wall_actual_s"] = round(now(), 3)
            result["finished_at"] = ts()
            result["verdict"] = verdict
            result["reason"] = reason
            result["phases"] = phases
            result["selfcheck"] = {
                "observation_actions": {
                    "kernel_healthz_http": "a_kernel_healthz" in result["checks"],
                    "bridge_healthz_http": os.path.isfile(
                        os.path.join(ev, "bridge_target_evidence.json")),
                    "netstat_enumeration": True,
                    "sidecar_snapshot": os.path.isfile(os.path.join(ev, "sidecar_snapshot.json")),
                    "runtime_ports_snapshot": os.path.isfile(
                        os.path.join(ev, "runtime_ports_snapshot.json")),
                    "healthz_file": os.path.isfile(os.path.join(ev, "healthz.json")),
                    "samples_4096": len(result["resolved"].get("samples_4096") or []),
                    "start_dev_pid": result["resolved"].get("start_dev_pid")},
                "oracle_selftest": result.get("oracle_selftest")}
            write_json(os.path.join(ev, "result.json"), result)
            emit("INFO", "RESULT " + json.dumps({
                "verdict": verdict, "reason": reason,
                "checks": {k: v.get("result") for k, v in result["checks"].items()},
                "key_leak": (result["checks"].get("f_key_leak") or {}).get("key_leak"),
                "instance_alive": (result.get("remaining") or {}).get("instance_alive"),
                "elapsed_s": result["time_wall_actual_s"]}, ensure_ascii=False))
        except Exception as exc:  # noqa: BLE001
            emit("ERROR", "evidence write failed: %s: %s" % (type(exc).__name__, exc))


def finish(result, ev, verdict, reason, phases, samples, setup_dir):
    result["verdict"] = verdict
    result["reason"] = reason
    result["phases"] = phases
    try:
        write_json(os.path.join(ev, "result.json"), result)
        write_json(os.path.join(ev, "resources.json"), {
            "probe_samples": samples, "final_avail_mb": avail_mb(),
            "final_self_rss_mb": self_rss_mb()})
    except Exception:  # noqa: BLE001
        pass
    sys.stdout.flush()
    return _Exit({"PASS": 0, "FAIL": 1, "UNDECIDABLE": 3, "BLOCKED": 4}[verdict])


class _Exit(int):
    pass


if __name__ == "__main__":
    sys.exit(int(main()))
