# -*- coding: utf-8 -*-
"""F701 probe（阶段 2/2，经 F40 唯一入口）：只做观测断言 + finally 精确清理 DUT。

前置：阶段 1 `dut_setup_default_prokaryon.py` 已在**适配器 case 之外**拉起源（setup.json
记录 start_dev/kernel/bridge PID）。本 case 树只含探针（小），DUT 不属装置负载
（AGENTS §4.16 DUT 例外；RSS 只记录不设门）。

逐环（a~g）+ 四值 + 器械自检；cleanup 按记录 PID（kernel→start_dev 树），禁按名。
退出码：0=PASS / 1=FAIL / 3=UNDECIDABLE / 4=BLOCKED（B-106）。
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
VITE, CDP = 5232, 9392
APIS = (23392, 23393)
KERNEL, BRIDGE = 23336, 8770
F4096 = 4096
RECORD_ONLY = (4096, 23333, 5173, 9333)

REGISTRY = os.path.join(ROOT, "test_reports", "instances", "OFFSET_REGISTRY.md")
SIDECAR = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-59.json")
KLOG = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-59.log")
RPORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-59.json")
BSIDE = os.path.join(ROOT, "test_reports", "instances", "dev-59", "logs", "bridge_instance.json")
BSTDERR = os.path.join(ROOT, "test_reports", "instances", "dev-59", "bridge_stderr.log")
SLOG = os.path.join(ROOT, "test_reports", "start_dev_dev-59.log")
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


# ------------------------------------------------------------- resources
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


def dut_tree_rss_mb(pid):
    """DUT 自身 RSS（记录不设门；§4.16 DUT 例外）。"""
    try:
        import psutil
        p = psutil.Process(int(pid))
        total = p.memory_info().rss
        for c in p.children(recursive=True):
            try:
                total += c.memory_info().rss
            except Exception:  # noqa: BLE001
                pass
        return round(total / 1048576.0, 1)
    except Exception:  # noqa: BLE001
        return None


def check_resource(samples, label):
    a, r = avail_mb(), self_rss_mb()
    samples.append({"t": round(now(), 3), "label": label, "avail_mb": a, "self_rss_mb": r})
    if a is not None and a < 6144:
        raise Wall("resource", "avail_low:%.1fMB" % a)
    if r is not None and r > 1024:
        raise Wall("resource", "self_rss_high:%.1fMB" % r)


# ---------------------------------------------------------------- ports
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
    """桥/核响应可能带 {"data": {...}} 信封（实测）；返回有效载荷 dict。"""
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
        return obj["data"]
    return obj if isinstance(obj, dict) else None


# --------------------------------------------------------- oracle 自检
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
    """parser 红/绿双跑 + 泄漏扫描器双跑（合成 sentinel；不涉及真实 key）。"""
    envelope = json.dumps({"data": {"kernelBaseUrl": "http://127.0.0.1:%d" % KERNEL,
                                    "kernel_backend": {"backend": "prokaryon"}}})
    flat = json.dumps({"kernelBaseUrl": "http://127.0.0.1:4096"})
    pe = parse_payload(envelope) or {}
    pf = parse_payload(flat) or {}
    sentinel = b"sk-REDACTED"
    hp, mp = os.path.join(ev, "_oracle_hit.txt"), os.path.join(ev, "_oracle_miss.txt")
    with open(hp, "wb") as f:
        f.write(b"x" * 80 + sentinel + b"y" * 80)
    with open(mp, "wb") as f:
        f.write(b"clean")
    hit, _ = _scan_file(hp, [sentinel])
    miss, _ = _scan_file(mp, [sentinel])
    st = {
        "parser_envelope_positive": _base_ok(pe.get("kernelBaseUrl"), "http://127.0.0.1:%d" % KERNEL),
        "parser_envelope_negative": _base_ok(pe.get("kernelBaseUrl"), "http://127.0.0.1:4096"),
        "parser_flat_positive": _base_ok(pf.get("kernelBaseUrl"), "http://127.0.0.1:4096"),
        "base_cmp_negative": _base_ok("http://127.0.0.1:4096", "http://127.0.0.1:%d" % KERNEL),
        "leak_positive": hit is True,
        "leak_negative": miss is False,
    }
    st["all_distinguishing"] = all([st["parser_envelope_positive"], not st["parser_envelope_negative"],
                                    st["parser_flat_positive"], not st["base_cmp_negative"],
                                    st["leak_positive"], st["leak_negative"]])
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
    spid = result["resolved"].get("start_dev_pid")
    kpid = result["resolved"].get("kernel_pid")
    attr = []
    for s in bad:
        for o in s.get("owners") or []:
            ours = bool((kpid and int(o) == int(kpid)) or (spid and int(o) == int(spid))
                        or (spid and is_descendant(o, spid)))
            attr.append({"t": s["t"], "tag": s["tag"], "owner": o, "owner_in_dut_tree": ours})
    if any(a["owner_in_dut_tree"] for a in attr):
        return {"result": "FAIL", "reason": "dut_bound_4096", "samples": samples, "attribution": attr}
    return {"result": "BLOCKED", "reason": "foreign_4096_occupied",
            "samples": samples, "attribution": attr}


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


def snapshot(ev, checks):
    try:
        write_json(os.path.join(ev, "checks_progress.json"), checks)
    except Exception:  # noqa: BLE001
        pass


def leak_check(ev, setup_dir, key_bytes):
    files = [KLOG, SLOG, SIDECAR, BSIDE, BSTDERR,
             os.path.join(ev, "probe.stdout.log"), os.path.join(ev, "probe.stderr.log")]
    dut_dir = os.path.join(os.path.dirname(ev), "dut")
    for nm in ("start_dev.stdout.log", "start_dev.stderr.log", "dut_launcher.py"):
        files.append(os.path.join(dut_dir, nm))
    if setup_dir:
        files.append(os.path.join(setup_dir, "setup.json"))
        files.append(os.path.join(setup_dir, "preflight.json"))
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


def read_key_bytes():
    try:
        with open(PROVIDER_JSON, "r", encoding="utf-8") as f:
            obj = json.load(f)
        key = obj["provider"]["Cherry-deepseek"]["options"]["apiKey"]
        return key.strip().encode("utf-8") if isinstance(key, str) and key.strip() else None
    except Exception:  # noqa: BLE001
        return None


def cmdline_residue(marker_pids):
    out = []
    try:
        import psutil
        for p in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                cl = " ".join(p.info.get("cmdline") or [])
            except Exception:  # noqa: BLE001
                continue
            if not cl:
                continue
            if "start_dev.py" in cl or "dev-59" in cl or "EurekaProkaryon" in cl:
                out.append({"pid": p.info.get("pid"), "name": p.info.get("name"),
                            "recorded": p.info.get("pid") in marker_pids,
                            "cmdline": cl[:200]})
    except Exception:  # noqa: BLE001
        return [{"error": "psutil_unavailable"}]
    return out


def kill(pid, label, steps):
    if not pid:
        return
    try:
        cp = subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                            capture_output=True, text=True, timeout=STEP_S,
                            creationflags=NO_WINDOW)
        steps.append({"label": label, "pid": int(pid), "rc": cp.returncode,
                      "out": (cp.stdout or "")[:300], "err": (cp.stderr or "")[:200]})
    except Exception as exc:  # noqa: BLE001
        steps.append({"label": label, "pid": int(pid), "error": str(exc)})


def cleanup(ev, result, pre_listeners):
    info = {"steps": [], "pids": {}, "ports_after": {}, "residue": [], "orphans": []}
    before = listeners()
    info["listeners_before_cleanup"] = {str(p): v for p, v in sorted(before.items())
                                        if p in (VITE, CDP, KERNEL, BRIDGE, *APIS, *RECORD_ONLY)}
    kpid = (read_json(SIDECAR) or {}).get("pid") or result["resolved"].get("kernel_pid")
    kown = (read_json(SIDECAR) or {}).get("owned")
    if kown is None:
        kown = result["resolved"].get("kernel_owned")
    spid = result["resolved"].get("start_dev_pid")
    if kown is True and kpid and pid_alive(kpid):
        kill(kpid, "kernel_owned_self_started", info["steps"])
        info["pids"]["kernel"] = kpid
    elif kown is False:
        info["steps"].append({"label": "kernel_reused_not_killed", "pid": kpid})
    if spid:
        info["dut_rss_before_kill_mb"] = dut_tree_rss_mb(spid)
        kill(spid, "start_dev_tree", info["steps"])
        info["pids"]["start_dev"] = spid
    end = time.monotonic() + 12.0
    while time.monotonic() < end:
        ls = listeners()
        if not any(p in ls for p in (VITE, CDP, KERNEL, *APIS)):
            break
        time.sleep(0.5)
    ls = listeners()
    if BRIDGE in ls and BRIDGE not in pre_listeners:
        bs = read_json(BSIDE) or {}
        bpid = bs.get("pid")
        owners = ls.get(BRIDGE) or []
        if bpid and int(bpid) in [int(o) for o in owners]:
            kill(bpid, "bridge_self_started_sidecar_pid", info["steps"])
            info["pids"]["bridge"] = bpid
            time.sleep(1.0)
    final = listeners()
    info["ports_after"] = {str(p): {"listening": p in final, "owners": final.get(p, [])}
                           for p in (VITE, CDP, KERNEL, BRIDGE, *APIS, *RECORD_ONLY)}
    info["port_4096_after"] = {"listening": F4096 in final, "owners": final.get(F4096, [])}
    for name, pid in info["pids"].items():
        if pid and pid_alive(pid):
            info["orphans"].append({"label": name, "pid": pid})
    for p in (VITE, CDP, KERNEL, *APIS):
        if p in final:
            info["residue"].append("port_%s_still_listening" % p)
    if BRIDGE in final and BRIDGE not in pre_listeners:
        info["residue"].append("port_%s_still_listening" % BRIDGE)
    info["residue_procs"] = cmdline_residue({info["pids"].get("kernel"), info["pids"].get("start_dev"),
                                             info["pids"].get("bridge")})
    info["ok"] = not info["residue"] and not info["orphans"]
    sample_4096(result, "post_cleanup")
    write_json(os.path.join(ev, "cleanup.json"), info)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ev = os.path.abspath(ap.parse_args().out_dir)
    os.makedirs(ev, exist_ok=True)
    stamp = os.path.basename(os.path.dirname(ev))
    result = {"case_id": "startup_prokaryon_default_probe", "stamp": stamp,
              "started_at": ts(), "offset": OFFSET, "tag": TAG,
              "topology": "DUT detached outside adapter case tree; this case = assertions only",
              "time_wall": {"step_s": STEP_S, "case_s": CASE_S, "whole_s": WHOLE_S,
                            "internal_hard_s": HARD_S, "stall_s": STALL_S,
                            "resource": "probe/adapter case tree RSS<1024MB (DUT excluded per "
                                        "AGENTS §4.16 DUT exception); avail>=6144MB",
                            "dut_resource_policy": "DUT RSS recorded only, no gate"},
              "checks": {}, "resolved": {}, "resource_samples": [], "cleanup": {}}
    samples = result["resource_samples"]
    phases = {}
    pre_listeners = listeners()
    setup_dir = os.path.join(os.path.dirname(ev), "setup")
    setup = read_json(os.path.join(setup_dir, "setup.json"))
    key_bytes = read_key_bytes()
    claimed = False
    wall_hit = None
    verdict, reason = "UNDECIDABLE", ""
    try:
        result["oracle_selftest"] = oracle_selftest(ev)
        progress("oracle_selftest", {"ok": result["oracle_selftest"]["all_distinguishing"]})
        if not setup or not setup.get("ok"):
            verdict = "BLOCKED"
            reason = "no_valid_setup:" + (str((setup or {}).get("reason")) if setup else "setup_missing")
            return finish(result, ev, verdict, reason, phases, samples)
        claimed = True
        res = setup["resolved"]
        result["resolved"]["setup"] = {k: res.get(k) for k in (
            "start_dev_pid", "kernel_pid", "kernel_owned", "bridge_pid", "launched_epoch")}
        result["resolved"]["setup_dir"] = setup_dir
        spid = res.get("start_dev_pid")
        result["resolved"]["start_dev_pid"] = spid
        result["resolved"]["kernel_pid"] = res.get("kernel_pid")
        result["resolved"]["kernel_owned"] = res.get("kernel_owned")
        launched = float(res.get("launched_epoch") or time.time())
        result["resolved"]["samples_4096"] = []
        sample_4096(result, "probe_start")
        check_resource(samples, "probe_start")
        result["resolved"]["dut_rss_at_probe_start_mb"] = dut_tree_rss_mb(spid)

        # ---- a
        t = time.monotonic()
        h = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 3.0, 131072)
        phases["a_s"] = round(time.monotonic() - t, 3)
        payload = parse_payload(h["body"])
        pool = payload.get("pool") if isinstance(payload, dict) else None
        ok_a = h["status"] == 200 and isinstance(pool, dict) and bool(pool)
        detail = {"result": "PASS" if ok_a else ("FAIL" if h["status"] == 200 else "UNDECIDABLE"),
                  "url": "http://127.0.0.1:%d/healthz" % KERNEL,
                  "status_code": h["status"], "error": h["error"], "elapsed_s": h["elapsed_s"],
                  "pool_present": isinstance(pool, dict), "pool": pool,
                  "healthz_top_keys": sorted(payload.keys()) if isinstance(payload, dict) else None,
                  "body_snippet": h["body"][:1500]}
        result["checks"]["a_kernel_healthz"] = detail
        write_json(os.path.join(ev, "healthz.json"),
                   {"status": h["status"], "pool": pool, "top_keys": detail["healthz_top_keys"],
                    "body_snippet": h["body"][:2000]})
        sample_4096(result, "ring_a")
        progress("ring_a", {"result": detail["result"]})
        snapshot(ev, result["checks"])

        # ---- b
        t = time.monotonic()
        sc = None
        end = time.monotonic() + 10.0
        while time.monotonic() < end:
            check_wall(now())
            cand = read_json(SIDECAR)
            if cand and (mtime(SIDECAR) or 0) >= launched - 1.0:
                sc = cand
                break
            time.sleep(0.5)
        phases["b_s"] = round(time.monotonic() - t, 3)
        write_json(os.path.join(ev, "sidecar_snapshot.json"), read_json(SIDECAR))
        if not sc:
            result["checks"]["b_kernel_sidecar"] = {
                "result": "UNDECIDABLE", "reason": "sidecar_absent_or_stale", "path": SIDECAR,
                "exists": os.path.isfile(SIDECAR), "kernel_log_tail": tail(KLOG)}
        else:
            kpid = sc.get("pid")
            result["resolved"]["kernel_pid"] = kpid
            result["resolved"]["kernel_owned"] = sc.get("owned")
            listen = "listening http://127.0.0.1:%d" % KERNEL
            ok = (isinstance(sc, dict) and sc.get("port") == KERNEL and sc.get("owned") is True
                  and pid_alive(kpid) and os.path.isfile(sc.get("truth_db") or "")
                  and listen in read_text(KLOG))
            result["checks"]["b_kernel_sidecar"] = {
                "result": "PASS" if ok else "FAIL", "path": SIDECAR, "payload": sc,
                "pid_alive": pid_alive(kpid),
                "truth_db_exists": os.path.isfile(sc.get("truth_db") or ""),
                "truth_db_path": sc.get("truth_db"),
                "kernel_log_has_listen_line": listen in read_text(KLOG),
                "kernel_log_line": find_line(KLOG, listen)}
        sample_4096(result, "ring_b")
        progress("ring_b", {"result": result["checks"]["b_kernel_sidecar"]["result"]})
        snapshot(ev, result["checks"])

        # ---- d
        t = time.monotonic()
        expected = "http://127.0.0.1:%d" % KERNEL
        bev = {"expected": expected, "attempts": []}
        bhealth = None
        end = min(time.monotonic() + 45.0, launched + 70.0)
        while time.monotonic() < end:
            check_wall(now())
            hs = http_get("http://127.0.0.1:%d/healthz" % BRIDGE, 3.0, 131072)
            bev["attempts"].append({"t": round(now(), 3), "status": hs["status"], "error": hs["error"]})
            if hs["status"] == 200:
                bhealth = hs
                break
            if BRIDGE not in listeners() and not pid_alive(spid):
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
        bev["bridge_healthz_snippet"] = (bhealth or {}).get("body", "")[:2000]
        write_json(os.path.join(ev, "bridge_target_evidence.json"), bev)
        phases["d_s"] = round(time.monotonic() - t, 3)
        hz, scb = observed.get("bridge_healthz.kernelBaseUrl"), observed.get("bridge_sidecar.kernelBaseUrl")
        ok_hz = isinstance(hz, str) and bool(hz)
        ok_sc = isinstance(scb, str) and bool(scb)
        if not (ok_hz or ok_sc):
            result["checks"]["d_bridge_target"] = {
                "result": "UNDECIDABLE", "reason": "no_runtime_observable_kernel_base",
                "bridge_healthz_reached": bhealth is not None,
                "bridge_sidecar_exists": isinstance(bs, dict), "observed": observed}
        elif not (ok_hz and ok_sc):
            result["checks"]["d_bridge_target"] = {
                "result": "UNDECIDABLE", "reason": "only_one_source_available",
                "expected": expected, "observed": observed,
                "sources_present": {"healthz": ok_hz, "sidecar": ok_sc}}
        else:
            agree = _base_ok(hz, scb)
            ok = agree and _base_ok(hz, expected) and _base_ok(scb, expected)
            result["checks"]["d_bridge_target"] = {
                "result": "PASS" if ok else "FAIL", "expected": expected,
                "bridge_healthz.kernelBaseUrl": hz, "bridge_sidecar.kernelBaseUrl": scb,
                "sources_agree": agree,
                "kernel_backend": observed.get("bridge_healthz.kernel_backend")}
        sample_4096(result, "ring_d")
        progress("ring_d", {"result": result["checks"]["d_bridge_target"]["result"]})
        snapshot(ev, result["checks"])

        # ---- e (dev ports; wait dev ready <= launched+95s)
        t = time.monotonic()
        end = min(launched + 95.0, T0 + HARD_S - 14.0)
        lastp = now()
        last_log = os.path.getsize(SLOG) if os.path.isfile(SLOG) else 0
        while time.monotonic() < end:
            check_wall(lastp)
            ls = listeners()
            if VITE in ls and any(p in ls for p in APIS):
                break
            if os.path.isfile(SLOG):
                sz = os.path.getsize(SLOG)
                if sz > last_log:
                    last_log, lastp = sz, now()
            if not pid_alive(spid):
                break
            time.sleep(1.0)
        ls = listeners()
        ok_vite = VITE in ls
        api_hit = next((p for p in APIS if p in ls), None)
        ok_cdp = CDP in ls
        phases["e_s"] = round(time.monotonic() - t, 3)
        result["checks"]["e_dev_ports"] = {
            "result": "PASS" if (ok_vite and api_hit) else "UNDECIDABLE",
            "vite": {"port": VITE, "listening": ok_vite, "owners": ls.get(VITE, [])},
            "api": {"port": api_hit, "listening": api_hit is not None,
                    "owners": ls.get(api_hit or -1, [])},
            "cdp": {"port": CDP, "listening": ok_cdp, "owners": ls.get(CDP, []),
                    "note": None if ok_cdp else "UNDECIDABLE(cdp not observed listening)"},
            "start_dev_alive": pid_alive(spid)}
        sample_4096(result, "ring_e")
        progress("ring_e", {"result": result["checks"]["e_dev_ports"]["result"],
                            "vite": ok_vite, "api": api_hit, "cdp": ok_cdp})
        snapshot(ev, result["checks"])

        # ---- c (runtime_ports; <=90s from launch, 10s no-change early stop)
        t = time.monotonic()
        timeline = []
        rp = None
        last_change = now()
        prev_val = object()
        end = min(launched + 92.0, T0 + HARD_S - 10.0)
        while time.monotonic() < end:
            check_wall(last_change)
            cand = read_json(RPORTS)
            fresh = isinstance(cand, dict) and (mtime(RPORTS) or 0) >= launched - 1.0
            val = ((cand or {}).get("ports") or {}).get("kernel") if fresh else None
            if val != prev_val:
                prev_val, last_change = val, now()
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
        phases["c_s"] = round(time.monotonic() - t, 3)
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
        sample_4096(result, "ring_c")
        progress("ring_c", {"result": result["checks"]["c_runtime_ports_kernel"]["result"]})
        snapshot(ev, result["checks"])

        # ---- f (4096 no-fallback)
        result["checks"]["f_no_fallback_4096"] = eval_4096(result)
        sample_4096(result, "pre_cleanup")
        progress("ring_f", {"result": result["checks"]["f_no_fallback_4096"]["result"],
                            "samples": len(result["resolved"].get("samples_4096") or [])})
        snapshot(ev, result["checks"])

        # ---- g (key leak)
        t = time.monotonic()
        result["checks"]["g_key_leak"] = leak_check(ev, setup_dir, key_bytes)
        phases["g_s"] = round(time.monotonic() - t, 3)
        progress("ring_g", {"key_leak": result["checks"]["g_key_leak"].get("key_leak")})
        snapshot(ev, result["checks"])

        verdict, reason = decide(result["checks"])
        return finish(result, ev, verdict, reason, phases, samples)
    except Wall as w:
        wall_hit = w
        result["checks"].setdefault("_wall", {})["hit"] = "%s:%s" % (w.kind, w.detail)
        emit("WARN", "时间墙/资源触发 %s %s" % (w.kind, w.detail))
        v = "BLOCKED" if w.kind == "resource" else "UNDECIDABLE"
        return finish(result, ev, v, "%s:%s" % (w.kind, w.detail), phases, samples)
    except Exception as exc:  # noqa: BLE001
        emit("ERROR", "内部错误 %s: %s" % (type(exc).__name__, exc))
        return finish(result, ev, "UNDECIDABLE", "internal_error:%s" % type(exc).__name__,
                      phases, samples)
    finally:
        t = time.monotonic()
        cl = cleanup(ev, result, pre_listeners)
        phases["cleanup_s"] = round(time.monotonic() - t, 3)
        result["cleanup"] = cl
        f = eval_4096(result)
        result["checks"]["f_no_fallback_4096"] = f
        if f.get("result") == "FAIL":
            verdict, reason = "FAIL", "ring_fail:f_no_fallback_4096:%s" % f.get("reason")
        elif f.get("result") == "BLOCKED" and verdict != "FAIL":
            verdict, reason = "BLOCKED", "ring_blocked:f_no_fallback_4096:%s" % f.get("reason")
        if claimed:
            try:
                with open(REGISTRY, "a", encoding="utf-8") as fh:
                    fh.write("\n| 59 (startup prokaryon default smoke %s) RELEASED | dev isolated "
                             "instance (tag=dev-59) | 独立验证叶 | **RELEASED** | %s | %s | exact "
                             "taskkill /T /F kernel_pid=%s (owned=%s) + start_dev_pid=%s (NOT by name); "
                             "ports_after=%s; 4096_after=%s; residue=%s; residue_procs=%s; cleanup_ok=%s; "
                             "evidence test_reports/startup_prokaryon_default/%s/** |\n"
                             % (stamp, ts(), ts(), result["resolved"].get("kernel_pid"),
                                result["resolved"].get("kernel_owned"),
                                result["resolved"].get("start_dev_pid"),
                                cl.get("ports_after"), cl.get("port_4096_after"),
                                cl.get("residue"), cl.get("residue_procs"), cl.get("ok"), stamp))
            except OSError as exc:
                emit("ERROR", "registry release append failed: %s" % exc)
        try:
            write_json(os.path.join(ev, "resources.json"), {
                "probe_samples": samples, "final_avail_mb": avail_mb(),
                "final_self_rss_mb": self_rss_mb(),
                "dut_rss_mb_recorded_only": cl.get("dut_rss_before_kill_mb"),
                "dut_resource_policy": "record-only (AGENTS §4.16 DUT exception)"})
            write_json(os.path.join(ev, "time_wall.json"), {
                "configured": {"step_s": STEP_S, "case_s": CASE_S, "whole_s": WHOLE_S,
                               "internal_hard_s": HARD_S, "stall_s": STALL_S},
                "actual_elapsed_s": round(now(), 3), "overrun": now() > CASE_S,
                "approved_exception": "delegation time_wall case_s=120 whole_s=300",
                "phases": phases,
                "wall_hit": ("%s:%s" % (wall_hit.kind, wall_hit.detail) if wall_hit else None)})
            write_json(os.path.join(ev, "orphans.json"), {"orphans": cl.get("orphans", [])})
            result["time_wall_actual_s"] = round(now(), 3)
            result["finished_at"] = ts()
            result["verdict"] = verdict
            result["reason"] = reason
            result["phases"] = phases
            result["selfcheck"] = {
                "observation_actions": {
                    "kernel_healthz_http": "a_kernel_healthz" in result["checks"],
                    "bridge_healthz_http": os.path.isfile(os.path.join(ev, "bridge_target_evidence.json")),
                    "netstat_enumeration": True,
                    "sidecar_file_read": os.path.isfile(os.path.join(ev, "sidecar_snapshot.json")),
                    "runtime_ports_file_read": os.path.isfile(os.path.join(ev, "runtime_ports_snapshot.json")),
                    "healthz_file_written": os.path.isfile(os.path.join(ev, "healthz.json")),
                    "samples_4096": len(result["resolved"].get("samples_4096") or []),
                    "start_dev_pid": result["resolved"].get("start_dev_pid")},
                "oracle_selftest": result.get("oracle_selftest")}
            write_json(os.path.join(ev, "result.json"), result)
            emit("INFO", "RESULT " + json.dumps({
                "verdict": verdict, "reason": reason,
                "checks": {k: v.get("result") for k, v in result["checks"].items()},
                "key_leak": (result["checks"].get("g_key_leak") or {}).get("key_leak"),
                "cleanup_ok": cl.get("ok"), "elapsed_s": result["time_wall_actual_s"]},
                ensure_ascii=False))
        except Exception as exc:  # noqa: BLE001
            emit("ERROR", "evidence write failed: %s: %s" % (type(exc).__name__, exc))


def finish(result, ev, verdict, reason, phases, samples):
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
