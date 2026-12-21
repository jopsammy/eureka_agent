# -*- coding: utf-8 -*-
"""独立 live 冒烟（F701）：start_dev.py 默认核后端 = prokaryon。

角色：叶（独立验证闭合所有者）。只做有界 live 冒烟 + 取证；不改产品代码。
被验证声明：默认 prokaryon；新核 23336（EUREKA_PROKARYON_PORT 优先）；口空闲则
hidden 自起 session/server.py 并等 GET /healthz；侧车/日志/truth_db；runtime_ports
ports.kernel 合并写；桥目标 = 23336（bridge /healthz + bridge sidecar 两源）；key 不落盘。

时间墙（代码级）：step 30s / case 120s / whole 300s / stall 30s；脚本内部硬上限
HARD_S=100s（< adapter case 120s，留 finally 清理余量）。资源：self RSS<1024MB、
avail>=6144MB。（dev 冷启的子进程树 RSS 由 F40 适配器门控，脚本不替代。）

退出码：0=PASS / 1=FAIL / 3=UNDECIDABLE / 4=BLOCKED（B-106：以脚本 result.json 为准）。
"""

from __future__ import annotations

import argparse
import ctypes
import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OFFSET = 59
TAG = "dev-59"
VITE = 5232
CDP = 9392
APIS = (23392, 23393)
KERNEL = 23336
BRIDGE = 8770
F4096 = 4096
RECORD_ONLY = (4096, 23333, 5173, 9333)

REGISTRY = os.path.join(ROOT, "test_reports", "instances", "OFFSET_REGISTRY.md")
SIDECAR = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-59.json")
KLOG = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-59.log")
RPORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-59.json")
BSIDE = os.path.join(ROOT, "test_reports", "instances", "dev-59", "logs", "bridge_instance.json")
BSTDERR = os.path.join(ROOT, "test_reports", "instances", "dev-59", "bridge_stderr.log")
SLOG = os.path.join(ROOT, "test_reports", "start_dev_dev-59.log")
SERVER_PY = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", "server.py")
CONTRACT = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
TRUTH_DB = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "data", "truth_eureka.db")
PROVIDER_JSON = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")

STEP_S, CASE_S, WHOLE_S, STALL_S = 30.0, 120, 300, 30.0
HARD_S = 100.0
NO_WINDOW = 0x08000000
T0 = time.monotonic()
PROGRESS_PATH = os.environ.get("TEST_WALL_PROGRESS_FILE") or ""


def now():
    return time.monotonic() - T0


def ts():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


class Wall(Exception):
    def __init__(self, kind, detail=""):
        super().__init__("%s:%s" % (kind, detail))
        self.kind, self.detail = kind, detail


class ResGuard(Exception):
    pass


def emit(level, msg):
    print("[%7.2fs] [%s] %s" % (now(), level, msg), flush=True)


def progress(phase, extra=None):
    payload = {"t": round(now(), 3), "phase": phase}
    if extra:
        payload.update(extra)
    emit("PROGRESS", json.dumps(payload, ensure_ascii=False))
    if PROGRESS_PATH:
        try:
            with open(PROGRESS_PATH, "a", encoding="utf-8") as f:
                f.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
        except OSError:
            pass


def check_wall(last_progress):
    if now() > HARD_S:
        raise Wall("whole", "hard_deadline=%ss" % HARD_S)
    if now() - last_progress > STALL_S:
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
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def tail(path, n=15):
    t = read_text(path)
    return "\n".join(t.splitlines()[-n:])


def find_line(path, needle):
    for line in read_text(path).splitlines():
        if needle in line:
            return line
    return None


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


# ---------------------------------------------------------------- resources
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
        raise ResGuard("avail_low:%.1fMB" % a)
    if r is not None and r > 1024:
        raise ResGuard("self_rss_high:%.1fMB" % r)


# ------------------------------------------------------------------- ports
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
            port = int(parts[1].rsplit(":", 1)[1])
            pid = int(parts[4])
        except (ValueError, IndexError):
            continue
        out.setdefault(port, set()).add(pid)
    return {p: sorted(v) for p, v in out.items()}


def pid_alive(pid):
    if not pid:
        return False
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:  # noqa: BLE001
        return False


def is_descendant(pid, ancestor):
    if not pid or not ancestor:
        return False
    try:
        import psutil
        p = psutil.Process(int(pid))
        for _ in range(16):
            pp = p.ppid()
            if pp == int(ancestor):
                return True
            if not pp or pp <= 0:
                return False
            p = psutil.Process(pp)
    except Exception:  # noqa: BLE001
        return False
    return False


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
        return {"status": int(exc.code), "body": body,
                "elapsed_s": round(time.monotonic() - t, 3), "error": None}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "body": "", "elapsed_s": round(time.monotonic() - t, 3),
                "error": "%s: %s" % (type(exc).__name__, exc)}


def parse_payload(text):
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
        return obj["data"]
    return obj if isinstance(obj, dict) else None


# ------------------------------------------------------------- oracle 自检
def _port_ok(payload, expected):
    return isinstance(payload, dict) and payload.get("port") == expected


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


def oracle_selftest(ev):
    sentinel = b"sk-REDACTED"
    hit_p = os.path.join(ev, "_oracle_hit.txt")
    miss_p = os.path.join(ev, "_oracle_miss.txt")
    with open(hit_p, "wb") as f:
        f.write(b"x" * 80 + sentinel + b"y" * 80)
    with open(miss_p, "wb") as f:
        f.write(b"clean")
    hit, _ = _scan_file(hit_p, [sentinel])
    miss, _ = _scan_file(miss_p, [sentinel])
    st = {
        "port_cmp_positive": _port_ok({"port": KERNEL}, KERNEL),
        "port_cmp_negative": _port_ok({"port": KERNEL + 1}, KERNEL),
        "base_cmp_positive": _base_ok("http://127.0.0.1:%d" % KERNEL, "http://127.0.0.1:%d" % KERNEL),
        "base_cmp_negative": _base_ok("http://127.0.0.1:4096", "http://127.0.0.1:%d" % KERNEL),
        "leak_positive": hit is True,
        "leak_negative": miss is False,
    }
    st["all_distinguishing"] = all(st.values())
    return st


# ---------------------------------------------------------------- preflight
def registry_rows():
    rows = []
    try:
        with open(REGISTRY, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if re.match(r"^\|\s*59\b", line):
                    rows.append(line.rstrip("\n"))
    except OSError:
        return None
    return rows


def provider_info():
    try:
        with open(PROVIDER_JSON, "r", encoding="utf-8") as f:
            obj = json.load(f)
    except (OSError, ValueError) as exc:
        return {"readable": False, "error": type(exc).__name__,
                "api_key_present": False, "base_url_present": False}, None
    prov = obj.get("provider") if isinstance(obj, dict) else None
    entry = prov.get("Cherry-deepseek") if isinstance(prov, dict) else None
    opts = entry.get("options") if isinstance(entry, dict) else None
    key = opts.get("apiKey") if isinstance(opts, dict) else None
    base = opts.get("baseURL") if isinstance(opts, dict) else None
    info = {"readable": True,
            "api_key_present": isinstance(key, str) and bool(key.strip()),
            "base_url_present": isinstance(base, str) and bool(base.strip()), "error": None}
    return info, (key.strip().encode("utf-8") if info["api_key_present"] else None)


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
    lp = result["resolved"].get("launcher_pid")
    kp = result["resolved"].get("kernel_pid")
    attr = []
    for s in bad:
        for o in s.get("owners") or []:
            ours = bool((kp and int(o) == int(kp)) or (lp and int(o) == int(lp))
                        or (lp and is_descendant(o, lp)))
            attr.append({"t": s["t"], "tag": s["tag"], "owner": o, "owner_in_our_tree": ours})
    if any(a["owner_in_our_tree"] for a in attr):
        return {"result": "FAIL", "reason": "product_or_our_tree_bound_4096",
                "samples": samples, "attribution": attr}
    return {"result": "BLOCKED", "reason": "foreign_4096_occupied",
            "samples": samples, "attribution": attr}


def preflight(ev):
    pf = {"checked_at": ts()}
    ls = listeners()
    pf["listeners_snapshot"] = {str(p): v for p, v in sorted(ls.items())
                                if p in (VITE, CDP, KERNEL, BRIDGE, *APIS, *RECORD_ONLY)}
    need = [VITE, CDP, KERNEL, BRIDGE, *APIS]
    pf["must_free"] = {str(p): {"free": p not in ls, "owners": ls.get(p, [])} for p in need}
    pf["port_4096"] = {"free": F4096 not in ls, "owners": ls.get(F4096, [])}
    pf["record_only"] = {str(p): {"listening": p in ls, "owners": ls.get(p, [])}
                         for p in RECORD_ONLY}
    rows = registry_rows()
    pf["registry_rows_59"] = None if rows is None else len(rows)
    pf["registry_open"] = bool(rows) and ("IN USE" in rows[-1] and "RELEASED" not in rows[-1])
    pf["dev59_dir"] = os.path.isdir(os.path.join(ROOT, "test_reports", "instances", "dev-59"))
    pf["preexisting"] = {k: os.path.isfile(v) for k, v in (
        ("sidecar", SIDECAR), ("kernel_log", KLOG), ("runtime_ports", RPORTS),
        ("bridge_sidecar", BSIDE), ("truth_db", TRUTH_DB))}
    pf["files"] = {"server_py": os.path.isfile(SERVER_PY), "contract": os.path.isfile(CONTRACT)}
    pf["avail_mb"], pf["self_rss_mb"] = avail_mb(), self_rss_mb()
    pinfo, _ = provider_info()
    pf["provider"] = pinfo
    reasons = []
    if pf["registry_rows_59"] is None:
        reasons.append("registry_unreadable")
    elif pf["registry_open"]:
        reasons.append("offset_59_in_use")
    for p, v in pf["must_free"].items():
        if not v["free"]:
            reasons.append("port_%s_occupied" % p)
    if not pf["port_4096"]["free"]:
        reasons.append("port_4096_occupied_foreign")
    if pf["avail_mb"] is None or pf["avail_mb"] < 6144:
        reasons.append("avail_below_6144mb")
    if pf["self_rss_mb"] is not None and pf["self_rss_mb"] > 1024:
        reasons.append("self_rss_above_1gb")
    if not pinfo.get("api_key_present"):
        reasons.append("provider_api_key_absent")
    if not pinfo.get("base_url_present"):
        reasons.append("provider_base_url_absent")
    if not pf["files"]["server_py"]:
        reasons.append("prokaryon_server_missing")
    if not pf["files"]["contract"]:
        reasons.append("provider_contract_missing")
    pf["reasons"] = reasons
    pf["ok"] = not reasons
    write_json(os.path.join(ev, "preflight.json"), pf)
    return pf


def append_registry(line):
    with open(REGISTRY, "a", encoding="utf-8") as f:
        f.write("\n" + line + "\n")


def decide(checks):
    names = ["a_kernel_healthz", "b_kernel_sidecar", "c_runtime_ports_kernel",
             "d_bridge_target", "e_dev_ports", "f_no_fallback_4096", "g_key_leak"]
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


def snapshot_checks(ev, checks):
    try:
        write_json(os.path.join(ev, "checks_progress.json"), checks)
    except Exception:  # noqa: BLE001
        pass


# -------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ev = os.path.abspath(ap.parse_args().out_dir)
    os.makedirs(ev, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    result = {"case_id": "startup_prokaryon_default_live", "stamp": stamp,
              "started_at": ts(), "offset": OFFSET, "tag": TAG,
              "time_wall": {"step_s": STEP_S, "case_s": CASE_S, "whole_s": WHOLE_S,
                            "internal_hard_s": HARD_S, "stall_s": STALL_S,
                            "resource": "self_rss<1024MB; avail>=6144MB",
                            "cleanup": "finally; exact PIDs (kernel only if owned; launcher tree); no by-name kill"},
              "checks": {}, "resolved": {}, "resource_samples": [], "cleanup": {}, "notes": []}
    samples = result["resource_samples"]
    phases = {}
    launcher = None
    spawn_t = None
    kernel_pid = None
    kernel_owned = None
    claimed = False
    key_bytes = None
    pre_listeners = {}
    out_h = err_h = None
    wall_hit = None
    verdict, reason = "UNDECIDABLE", ""
    try:
        result["oracle_selftest"] = oracle_selftest(ev)
        t = time.monotonic()
        pf = preflight(ev)
        result["resolved"]["preflight"] = {k: pf[k] for k in ("ok", "reasons", "avail_mb")}
        result["resolved"]["samples_4096"] = []
        sample_4096(result, "preflight")
        pre_listeners = listeners()
        check_resource(samples, "preflight")
        phases["preflight_s"] = round(time.monotonic() - t, 3)
        progress("preflight", {"ok": pf["ok"], "reasons": pf["reasons"]})
        if not pf["ok"]:
            verdict, reason = "BLOCKED", "preflight:" + ",".join(pf["reasons"])
            return finish(result, ev, verdict, reason, phases, samples)
        _pi, key_bytes = provider_info()
        result["resolved"]["provider_key_present"] = key_bytes is not None

        t = time.monotonic()
        append_registry(
            "| 59 (startup prokaryon default smoke %s) | dev isolated instance "
            "(tag=dev-59; start_dev default kernel-backend=prokaryon, no flags) | 独立验证叶 | "
            "**IN USE** | %s | - | preflight FREE vite %s / cdp %s / api %s,%s / prokaryon kernel %s "
            "/ bridge %s; 4096 FREE; 23333 untouched; evidence "
            "test_reports/startup_prokaryon_default/%s/** |"
            % (stamp, ts(), VITE, CDP, APIS[0], APIS[1], KERNEL, BRIDGE, stamp))
        claimed = True
        phases["claim_s"] = round(time.monotonic() - t, 3)
        progress("claimed", {"offset": OFFSET})

        t = time.monotonic()
        env = dict(os.environ)
        env["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
        env["PYTHONUNBUFFERED"] = "1"
        cmd = [sys.executable, os.path.join(ROOT, "start_dev.py"), "--no-kill"]
        write_json(os.path.join(ev, "cmd.json"), {
            "cmd": cmd, "cwd": ROOT, "env_overrides": {"EUREKA_SPECTRUM_OFFSET": str(OFFSET)},
            "note": "no --kernel-backend / no --legacy-kernel (default prokaryon path)",
            "redirect": "stdout/stderr -> files (no PIPE)"})
        out_h = open(os.path.join(ev, "start_dev.stdout.log"), "w", encoding="utf-8")
        err_h = open(os.path.join(ev, "start_dev.stderr.log"), "w", encoding="utf-8")
        launcher = subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                                    stdout=out_h, stderr=err_h, creationflags=NO_WINDOW)
        spawn_t = time.monotonic()
        result["resolved"]["launcher_pid"] = launcher.pid
        result["resolved"]["spawn_at"] = ts()
        sample_4096(result, "after_spawn")
        phases["spawn_s"] = round(time.monotonic() - t, 3)
        progress("spawned", {"launcher_pid": launcher.pid})

        # ---- ring a
        t = time.monotonic()
        lastp = now()
        last_size = os.path.getsize(KLOG) if os.path.isfile(KLOG) else 0
        budget = spawn_t + 55.0
        health = None
        exited = None
        last = {"status": None, "error": None}
        while time.monotonic() < budget:
            check_wall(lastp)
            h = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 3.0, 65536)
            last = {"status": h["status"], "error": h["error"]}
            if h["status"] is not None:
                lastp = now()
            if h["status"] == 200:
                health = h
                break
            if os.path.isfile(KLOG):
                sz = os.path.getsize(KLOG)
                if sz > last_size:
                    last_size, lastp = sz, now()
            exited = launcher.poll()
            if exited is not None:
                break
            time.sleep(1.0)
        check_resource(samples, "ring_a")
        sample_4096(result, "ring_a")
        phases["ring_a_s"] = round(time.monotonic() - t, 3)
        if health:
            payload = parse_payload(health["body"])
            pool = payload.get("pool") if isinstance(payload, dict) else None
            ok = isinstance(pool, dict) and bool(pool)
            result["checks"]["a_kernel_healthz"] = {
                "result": "PASS" if ok else "FAIL",
                "url": "http://127.0.0.1:%d/healthz" % KERNEL,
                "status_code": health["status"], "elapsed_s": health["elapsed_s"],
                "pool_present": isinstance(pool, dict), "pool": pool,
                "healthz_top_keys": sorted(payload.keys()) if isinstance(payload, dict) else None,
                "body_snippet": health["body"][:800]}
        elif exited is not None:
            result["checks"]["a_kernel_healthz"] = {
                "result": "FAIL", "reason": "start_dev_exit_before_kernel_healthz rc=%s" % exited,
                "stderr_tail": tail(os.path.join(ev, "start_dev.stderr.log")),
                "stdout_tail": tail(os.path.join(ev, "start_dev.stdout.log"))}
        else:
            result["checks"]["a_kernel_healthz"] = {
                "result": "UNDECIDABLE", "reason": "no_2xx_within_budget", "last": last,
                "kernel_log_exists": os.path.isfile(KLOG), "kernel_log_tail": tail(KLOG)}
        progress("ring_a", {"result": result["checks"]["a_kernel_healthz"]["result"]})
        snapshot_checks(ev, result["checks"])

        # ---- ring b
        t = time.monotonic()
        sidecar = None
        end = time.monotonic() + 10.0
        while time.monotonic() < end:
            check_wall(now())
            sc = read_json(SIDECAR)
            if sc and (mtime(SIDECAR) or 0) >= spawn_t - 1.0:
                sidecar = sc
                break
            time.sleep(0.5)
        check_resource(samples, "ring_b")
        sample_4096(result, "ring_b")
        write_json(os.path.join(ev, "sidecar_snapshot.json"), read_json(SIDECAR))
        phases["ring_b_s"] = round(time.monotonic() - t, 3)
        if not sidecar:
            result["checks"]["b_kernel_sidecar"] = {
                "result": "UNDECIDABLE", "reason": "sidecar_absent_or_stale", "path": SIDECAR,
                "exists": os.path.isfile(SIDECAR), "kernel_log_tail": tail(KLOG)}
        else:
            kernel_pid = sidecar.get("pid")
            kernel_owned = sidecar.get("owned")
            result["resolved"]["kernel_pid"] = kernel_pid
            result["resolved"]["kernel_owned"] = kernel_owned
            listen = "listening http://127.0.0.1:%d" % KERNEL
            ok = (_port_ok(sidecar, KERNEL) and sidecar.get("owned") is True
                  and pid_alive(kernel_pid)
                  and os.path.isfile(sidecar.get("truth_db") or "")
                  and listen in read_text(KLOG))
            result["checks"]["b_kernel_sidecar"] = {
                "result": "PASS" if ok else "FAIL", "path": SIDECAR, "payload": sidecar,
                "pid_alive": pid_alive(kernel_pid),
                "truth_db_exists": os.path.isfile(sidecar.get("truth_db") or ""),
                "truth_db_path": sidecar.get("truth_db"),
                "kernel_log_has_listen_line": listen in read_text(KLOG),
                "kernel_log_line": find_line(KLOG, listen)}
        progress("ring_b", {"result": result["checks"]["b_kernel_sidecar"]["result"]})
        snapshot_checks(ev, result["checks"])

        # ---- ring d (bridge -> kernel, two sources)
        t = time.monotonic()
        expected = "http://127.0.0.1:%d" % KERNEL
        bev = {"expected": expected, "attempts": []}
        bhealth = None
        end = min(time.monotonic() + 40.0, spawn_t + 85.0)
        while time.monotonic() < end:
            check_wall(now())
            hs = http_get("http://127.0.0.1:%d/healthz" % BRIDGE, 3.0, 65536)
            bev["attempts"].append({"t": round(now(), 3), "status": hs["status"], "error": hs["error"]})
            if hs["status"] == 200:
                bhealth = hs
                break
            if BRIDGE not in listeners() and launcher.poll() is not None:
                break
            time.sleep(1.0)
        bs = read_json(BSIDE)
        observed = {}
        if bhealth:
            data = parse_payload(bhealth["body"])
            if isinstance(data, dict):
                observed["bridge_healthz.kernelBaseUrl"] = data.get("kernelBaseUrl")
                observed["bridge_healthz.kernel_backend"] = data.get("kernel_backend")
        if isinstance(bs, dict):
            observed["bridge_sidecar.kernelBaseUrl"] = bs.get("kernelBaseUrl")
        bev["observed"] = observed
        bev["bridge_sidecar_snapshot"] = bs
        bev["bridge_healthz_snippet"] = (bhealth or {}).get("body", "")[:1500]
        write_json(os.path.join(ev, "bridge_target_evidence.json"), bev)
        check_resource(samples, "ring_d")
        sample_4096(result, "ring_d")
        phases["ring_d_s"] = round(time.monotonic() - t, 3)
        hz = observed.get("bridge_healthz.kernelBaseUrl")
        scb = observed.get("bridge_sidecar.kernelBaseUrl")
        hz_ok = isinstance(hz, str) and bool(hz)
        sc_ok = isinstance(scb, str) and bool(scb)
        if not (hz_ok or sc_ok):
            result["checks"]["d_bridge_target"] = {
                "result": "UNDECIDABLE", "reason": "no_runtime_observable_kernel_base",
                "bridge_healthz_reached": bhealth is not None,
                "bridge_sidecar_exists": isinstance(bs, dict), "observed": observed}
        elif not (hz_ok and sc_ok):
            result["checks"]["d_bridge_target"] = {
                "result": "UNDECIDABLE", "reason": "only_one_source_available",
                "expected": expected, "observed": observed,
                "sources_present": {"healthz": hz_ok, "sidecar": sc_ok}}
        else:
            agree = _base_ok(hz, scb)
            ok = agree and _base_ok(hz, expected) and _base_ok(scb, expected)
            result["checks"]["d_bridge_target"] = {
                "result": "PASS" if ok else "FAIL", "expected": expected,
                "bridge_healthz.kernelBaseUrl": hz, "bridge_sidecar.kernelBaseUrl": scb,
                "sources_agree": agree,
                "kernel_backend": observed.get("bridge_healthz.kernel_backend")}
        progress("ring_d", {"result": result["checks"]["d_bridge_target"]["result"]})
        snapshot_checks(ev, result["checks"])

        # ---- ring e (dev ports)
        t = time.monotonic()
        end = min(spawn_t + 92.0, T0 + HARD_S - 12.0)
        lastp = now()
        last_log = os.path.getsize(SLOG) if os.path.isfile(SLOG) else 0
        api_hit = None
        while time.monotonic() < end:
            check_wall(lastp)
            ls = listeners()
            if VITE in ls and any(p in ls for p in APIS):
                break
            if os.path.isfile(SLOG):
                sz = os.path.getsize(SLOG)
                if sz > last_log:
                    last_log, lastp = sz, now()
            if launcher.poll() is not None:
                break
            time.sleep(1.0)
        check_resource(samples, "ring_e")
        sample_4096(result, "ring_e")
        ls = listeners()
        ok_vite = VITE in ls
        api_hit = next((p for p in APIS if p in ls), None)
        ok_api = api_hit is not None
        ok_cdp = CDP in ls
        phases["ring_e_s"] = round(time.monotonic() - t, 3)
        result["checks"]["e_dev_ports"] = {
            "result": "PASS" if (ok_vite and ok_api) else "UNDECIDABLE",
            "vite": {"port": VITE, "listening": ok_vite, "owners": ls.get(VITE, [])},
            "api": {"port": api_hit, "listening": ok_api, "owners": ls.get(api_hit or -1, [])},
            "cdp": {"port": CDP, "listening": ok_cdp, "owners": ls.get(CDP, []),
                    "note": None if ok_cdp else "UNDECIDABLE(cdp not observed within budget)"},
            "launcher_rc": launcher.poll()}
        progress("ring_e", {"result": result["checks"]["e_dev_ports"]["result"],
                            "vite": ok_vite, "api": ok_api, "cdp": ok_cdp})
        snapshot_checks(ev, result["checks"])

        # ---- ring c (runtime_ports kernel)
        t = time.monotonic()
        timeline = []
        rp = None
        end = time.monotonic() + 15.0
        while time.monotonic() < end:
            check_wall(now())
            cand = read_json(RPORTS)
            fresh = isinstance(cand, dict) and (mtime(RPORTS) or 0) >= spawn_t - 1.0
            val = ((cand or {}).get("ports") or {}).get("kernel") if fresh else None
            timeline.append({"t": round(now(), 3), "fresh": fresh, "ports_kernel": val})
            if fresh:
                rp = cand
                if val == KERNEL:
                    break
            time.sleep(0.5)
        snap = read_json(RPORTS)
        write_json(os.path.join(ev, "runtime_ports_snapshot.json"), snap)
        result["resolved"]["runtime_ports_timeline"] = timeline
        sample_4096(result, "ring_c")
        phases["ring_c_s"] = round(time.monotonic() - t, 3)
        if not isinstance(rp, dict):
            result["checks"]["c_runtime_ports_kernel"] = {
                "result": "UNDECIDABLE", "reason": "runtime_ports_absent_or_stale",
                "path": RPORTS, "exists": os.path.isfile(RPORTS), "timeline": timeline}
        else:
            val = (rp.get("ports") or {}).get("kernel")
            result["checks"]["c_runtime_ports_kernel"] = {
                "result": "PASS" if val == KERNEL else "FAIL",
                "path": RPORTS, "ports_kernel": val, "expected": KERNEL,
                "timeline": timeline, "snapshot": snap}
        progress("ring_c", {"result": result["checks"]["c_runtime_ports_kernel"]["result"]})
        snapshot_checks(ev, result["checks"])

        # ---- ring f (4096 no-fallback)
        sample_4096(result, "pre_cleanup")
        result["checks"]["f_no_fallback_4096"] = eval_4096(result)
        progress("ring_f", {"result": result["checks"]["f_no_fallback_4096"]["result"],
                            "samples": len(result["resolved"].get("samples_4096") or [])})
        snapshot_checks(ev, result["checks"])

        # ---- ring g (key leak)
        t = time.monotonic()
        result["checks"]["g_key_leak"] = leak_check(ev, key_bytes)
        check_resource(samples, "ring_g")
        phases["ring_g_s"] = round(time.monotonic() - t, 3)
        progress("ring_g", {"key_leak": result["checks"]["g_key_leak"].get("key_leak")})
        snapshot_checks(ev, result["checks"])

        verdict, reason = decide(result["checks"])
        return finish(result, ev, verdict, reason, phases, samples)
    except Wall as w:
        wall_hit = w
        result["checks"].setdefault("_wall", {})["hit"] = "%s:%s" % (w.kind, w.detail)
        emit("WARN", "时间墙触发 %s %s" % (w.kind, w.detail))
        return finish(result, ev, "UNDECIDABLE", "wall:%s" % w.kind, phases, samples)
    except ResGuard as rg:
        emit("ERROR", "资源门触发 %s" % rg)
        return finish(result, ev, "BLOCKED", "resource:%s" % rg, phases, samples)
    except Exception as exc:  # noqa: BLE001
        emit("ERROR", "内部错误 %s: %s" % (type(exc).__name__, exc))
        return finish(result, ev, "UNDECIDABLE", "internal_error:%s" % type(exc).__name__,
                      phases, samples)
    finally:
        t = time.monotonic()
        for h in (out_h, err_h):
            try:
                if h:
                    h.flush()
            except OSError:
                pass
        cleanup = cleanup_all(ev, launcher, spawn_t, kernel_pid, kernel_owned, pre_listeners, result)
        phases["cleanup_s"] = round(time.monotonic() - t, 3)
        result["cleanup"] = cleanup
        if result["resolved"].get("samples_4096"):
            f = eval_4096(result)
            result["checks"]["f_no_fallback_4096"] = f
            if f.get("result") == "FAIL":
                verdict, reason = "FAIL", "ring_fail:f_no_fallback_4096:%s" % f.get("reason")
            elif f.get("result") == "BLOCKED" and verdict != "FAIL":
                verdict, reason = "BLOCKED", "ring_blocked:f_no_fallback_4096:%s" % f.get("reason")
        if claimed:
            try:
                append_registry(
                    "| 59 (startup prokaryon default smoke %s) RELEASED | dev isolated instance "
                    "(tag=dev-59) | 独立验证叶 | **RELEASED** | %s | %s | exact taskkill /T /F "
                    "kernel_pid=%s (owned=%s) + launcher_pid=%s (NOT by name); ports_after=%s; "
                    "residue=%s; cleanup_ok=%s; evidence "
                    "test_reports/startup_prokaryon_default/%s/** |"
                    % (stamp, ts(), ts(), kernel_pid, kernel_owned,
                       getattr(launcher, "pid", None), cleanup.get("ports_after"),
                       cleanup.get("residue"), cleanup.get("ok"), stamp))
            except OSError as exc:
                emit("ERROR", "registry release append failed: %s" % exc)
        for h in (out_h, err_h):
            try:
                if h:
                    h.close()
            except OSError:
                pass
        try:
            write_json(os.path.join(ev, "resources.json"), {
                "samples": samples, "final_avail_mb": avail_mb(),
                "final_self_rss_mb": self_rss_mb()})
            write_json(os.path.join(ev, "time_wall.json"), {
                "configured": {"step_s": STEP_S, "case_s": CASE_S, "whole_s": WHOLE_S,
                               "internal_hard_s": HARD_S, "stall_s": STALL_S},
                "actual_elapsed_s": round(now(), 3), "overrun": now() > CASE_S,
                "approved_exception": "delegation time_wall case_s=120 whole_s=300",
                "phases": phases,
                "wall_hit": ("%s:%s" % (wall_hit.kind, wall_hit.detail) if wall_hit else None)})
            write_json(os.path.join(ev, "orphans.json"), {"orphans": cleanup.get("orphans", [])})
            if "f_no_fallback_4096" not in result["checks"] and result["resolved"].get("samples_4096"):
                result["checks"]["f_no_fallback_4096"] = eval_4096(result)
            result["time_wall_actual_s"] = round(now(), 3)
            result["finished_at"] = ts()
            result["verdict"] = verdict
            result["reason"] = reason
            result["phases"] = phases
            result["selfcheck"] = {
                "observation_actions": {
                    "kernel_healthz_attempted": "a_kernel_healthz" in result["checks"],
                    "bridge_healthz_evidence": os.path.isfile(os.path.join(ev, "bridge_target_evidence.json")),
                    "netstat_port_enumeration": True,
                    "sidecar_snapshot": os.path.isfile(os.path.join(ev, "sidecar_snapshot.json")),
                    "runtime_ports_snapshot": os.path.isfile(os.path.join(ev, "runtime_ports_snapshot.json")),
                    "launcher_pid": result["resolved"].get("launcher_pid"),
                    "samples_4096": len(result["resolved"].get("samples_4096") or [])},
                "oracle_selftest": result.get("oracle_selftest")}
            write_json(os.path.join(ev, "result.json"), result)
            emit("INFO", "RESULT " + json.dumps({
                "verdict": verdict, "reason": reason,
                "checks": {k: v.get("result") for k, v in result["checks"].items()},
                "key_leak": (result["checks"].get("g_key_leak") or {}).get("key_leak"),
                "cleanup_ok": cleanup.get("ok"),
                "elapsed_s": result["time_wall_actual_s"]}, ensure_ascii=False))
        except Exception as exc:  # noqa: BLE001
            emit("ERROR", "evidence write failed: %s: %s" % (type(exc).__name__, exc))


def finish(result, ev, verdict, reason, phases, samples):
    result["verdict"] = verdict
    result["reason"] = reason
    result["phases"] = phases
    try:
        if ("f_no_fallback_4096" not in result["checks"]
                and result["resolved"].get("samples_4096")):
            result["checks"]["f_no_fallback_4096"] = eval_4096(result)
        write_json(os.path.join(ev, "result.json"), result)
        write_json(os.path.join(ev, "resources.json"), {
            "samples": samples, "final_avail_mb": avail_mb(), "final_self_rss_mb": self_rss_mb()})
    except Exception:  # noqa: BLE001
        pass
    sys.stdout.flush()
    return _Exit({"PASS": 0, "FAIL": 1, "UNDECIDABLE": 3, "BLOCKED": 4}[verdict])


class _Exit(int):
    pass


def leak_check(ev, key_bytes):
    files = [KLOG, SLOG, SIDECAR, BSIDE, BSTDERR,
             os.path.join(ev, "start_dev.stdout.log"), os.path.join(ev, "start_dev.stderr.log")]
    if PROGRESS_PATH:
        case_dir = os.path.dirname(os.path.abspath(PROGRESS_PATH))
        if os.path.isdir(case_dir):
            for base, _dirs, names in os.walk(case_dir):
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


def cleanup_all(ev, launcher, spawn_t, kernel_pid, kernel_owned, pre_listeners, result):
    info = {"steps": [], "pids": {}, "ports_after": {}, "residue": [], "orphans": []}
    ls0 = listeners()
    info["listeners_before_cleanup"] = {str(p): v for p, v in sorted(ls0.items())
                                        if p in (VITE, CDP, KERNEL, BRIDGE, *APIS, *RECORD_ONLY)}

    def kill(pid, label):
        if not pid:
            return
        try:
            cp = subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                                capture_output=True, text=True, timeout=STEP_S,
                                creationflags=NO_WINDOW)
            info["steps"].append({"label": label, "pid": int(pid), "rc": cp.returncode,
                                  "out": (cp.stdout or "")[:300], "err": (cp.stderr or "")[:300]})
        except Exception as exc:  # noqa: BLE001
            info["steps"].append({"label": label, "pid": int(pid),
                                  "error": "%s: %s" % (type(exc).__name__, exc)})

    try:
        if kernel_owned is True and kernel_pid and pid_alive(kernel_pid):
            kill(kernel_pid, "kernel_owned_self_started")
            info["pids"]["kernel"] = kernel_pid
        elif kernel_owned is False:
            info["steps"].append({"label": "kernel_reused_not_killed", "pid": kernel_pid})
        lpid = getattr(launcher, "pid", None)
        if lpid:
            kill(lpid, "start_dev_launcher_tree")
            info["pids"]["launcher"] = lpid
            try:
                launcher.wait(timeout=8)
            except Exception:  # noqa: BLE001
                pass
        end = time.monotonic() + 12.0
        while time.monotonic() < end:
            ls = listeners()
            if not any(p in ls for p in (VITE, CDP, KERNEL, *APIS)):
                break
            time.sleep(0.5)
        ls = listeners()
        if spawn_t is not None and BRIDGE in ls and BRIDGE not in pre_listeners:
            bs = read_json(BSIDE) or {}
            bpid = bs.get("pid")
            owners = ls.get(BRIDGE) or []
            if bpid and int(bpid) in [int(o) for o in owners]:
                kill(bpid, "bridge_self_started_sidecar_pid")
                info["pids"]["bridge"] = bpid
                time.sleep(1.0)
                ls = listeners()
            else:
                info["steps"].append({"label": "bridge_residual_unowned",
                                      "owners": owners})
        final = listeners()
        info["ports_after"] = {str(p): {"listening": p in final, "owners": final.get(p, [])}
                               for p in (VITE, CDP, KERNEL, BRIDGE, *APIS, *RECORD_ONLY)}
        info["port_4096_after"] = {"listening": F4096 in final, "owners": final.get(F4096, [])}
        for name, pid in info["pids"].items():
            if pid and pid_alive(pid):
                info["orphans"].append({"label": name, "pid": pid})
        for p in (VITE, CDP, KERNEL, *APIS):
            if spawn_t is not None and p in final:
                info["residue"].append("port_%s_still_listening" % p)
        if spawn_t is not None and BRIDGE in final and BRIDGE not in pre_listeners:
            info["residue"].append("port_%s_still_listening" % BRIDGE)
        info["ok"] = not info["residue"] and not info["orphans"]
        if result is not None:
            sample_4096(result, "post_cleanup")
    except Exception as exc:  # noqa: BLE001
        info["error"] = "%s: %s" % (type(exc).__name__, exc)
        info["ok"] = False
    write_json(os.path.join(ev, "cleanup.json"), info)
    return info


if __name__ == "__main__":
    ret = main()
    sys.exit(int(ret) if isinstance(ret, int) else 3)
