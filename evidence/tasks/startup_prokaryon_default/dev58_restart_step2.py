# -*- coding: utf-8 -*-
"""dev-58 restart — 阶段 2/2（经 F40）：新实例/全 env 验证 + **ledger 实证** + 4096/key 断言。

前提：阶段 1 已用真实 UI 开 eureka、精确重启并在 case 树外拉起新 DUT（PERSIST）。
本阶段**不清理**任何 DUT 进程、不写 RELEASED；只做观测与证据落盘。
ledger 判据：对比阶段 1 记录的两本账本基线 vs 当前 mtime/size/末行，并检索
`startup-prokaryon-default-20261117-retry1`（由主线程在阶段 1/2 之间经治理通道提交）。
退出码：0=PASS / 1=FAIL / 3=UNDECIDABLE / 4=BLOCKED。
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VITE, CDP = 5231, 9391
APIS = (23391, 23392)
KERNEL, BRIDGE = 23336, 8770
F4096 = 4096
SUB_ID = "startup-prokaryon-default-20261117-retry1"

SIDECAR = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.json")
KLOG = os.path.join(ROOT, "test_reports", "logs", "prokaryon_kernel_dev-58.log")
RPORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-58.json")
BSIDE = os.path.join(ROOT, "test_reports", "instances", "dev-58", "logs", "bridge_instance.json")
SLOG = os.path.join(ROOT, "test_reports", "start_dev_dev-58.log")
LEDGER_DEV = os.path.join(ROOT, "test_reports", "instances", "dev-58", "submission_events.jsonl")
LEDGER_MOD = os.path.join(ROOT, "modules", "模块3_控制面闸门", "data", "submission_events.jsonl")
PROVIDER_JSON = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")

NO_WINDOW = 0x08000000
STEP_S, STALL_S, HARD_S = 30.0, 30.0, 100.0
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


def read_text(path, limit=None):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read(limit) if limit else f.read()
    except OSError:
        return ""


def fstat(path, tail_n=40):
    try:
        st = os.stat(path)
        lines = read_text(path).splitlines()[-tail_n:]
        return {"exists": True, "size": st.st_size, "mtime": st.st_mtime,
                "mtime_iso": datetime.datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(
                    timespec="seconds"),
                "tail_lines": [ln[:300] for ln in lines if ln.strip()][-6:],
                "tail_has_sub_id": any(SUB_ID in ln for ln in lines[-20:])}
    except OSError:
        return {"exists": False, "size": None, "mtime": None, "tail_has_sub_id": False}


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


def http_get(url, timeout_s=3.0, read_limit=8192):
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as r:
            return {"status": int(r.status), "body": r.read(read_limit).decode("utf-8", "replace")}
    except urllib.error.HTTPError as exc:
        return {"status": int(exc.code), "body": ""}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "error": "%s: %s" % (type(exc).__name__, exc), "body": ""}


def parse_payload(text):
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
        return obj["data"]
    return obj if isinstance(obj, dict) else None


def proc_info(pid):
    try:
        import psutil
        p = psutil.Process(int(pid))
        return {"pid": int(pid), "alive": True, "name": p.name(),
                "cmdline": " ".join(p.cmdline())[:200], "create_time": p.create_time()}
    except Exception:  # noqa: BLE001
        return {"pid": pid, "alive": False}


def sample_4096(result, tag):
    ls = listeners()
    owners = ls.get(F4096, [])
    result["samples_4096"].append({"t": round(now(), 3), "tag": tag,
                                   "listening": bool(owners), "owners": owners})


def scan_file(path, needle):
    try:
        data = open(path, "rb").read()
    except OSError:
        return None
    return needle in data


def read_key_bytes():
    try:
        with open(PROVIDER_JSON, "r", encoding="utf-8") as f:
            obj = json.load(f)
        k = obj["provider"]["Cherry-deepseek"]["options"]["apiKey"]
        return k.strip().encode("utf-8") if isinstance(k, str) and k.strip() else None
    except Exception:  # noqa: BLE001
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ev = os.path.abspath(ap.parse_args().out_dir)
    os.makedirs(ev, exist_ok=True)
    stamp = os.path.basename(ev)
    step1 = read_json(os.path.join(ev, "step1_result.json"))
    result = {"phase": "2_verify", "stamp": stamp, "started_at": ts(),
              "samples_4096": [], "checks": {},
              "time_wall": {"step_s": STEP_S, "case_s": 120, "whole_s": 300,
                            "internal_hard_s": HARD_S, "stall_s": STALL_S,
                            "resource": "probe tree RSS<1024MB; avail>=6144MB (DUT excluded)"}}
    verdict, reason = "UNDECIDABLE", ""
    try:
        if not step1 or step1.get("verdict") != "PASS":
            verdict = "BLOCKED"
            reason = "step1_not_pass:" + str((step1 or {}).get("reason") if step1 else "missing")
            return finish(result, ev, verdict, reason, step1)
        new = step1.get("new") or {}
        spid = step1.get("new_start_dev_pid")
        result["pids"] = {"start_dev": spid,
                          "kernel": (new.get("kernel_sidecar") or {}).get("pid"),
                          "bridge": (new.get("bridge_sidecar") or {}).get("pid")}
        result["launched_epoch"] = step1.get("launched_epoch")
        sample_4096(result, "probe_start")

        # --- new instance liveness / sidecar / ports / runtime_ports
        ls = listeners()
        sc = read_json(SIDECAR)
        bs = read_json(BSIDE)
        rp = read_json(RPORTS)
        write_json(os.path.join(ev, "sidecar_snapshot.json"), sc)
        write_json(os.path.join(ev, "runtime_ports_snapshot.json"), rp)
        kh = http_get("http://127.0.0.1:%d/healthz" % KERNEL, 3.0, 65536)
        pool = (parse_payload(kh["body"]) or {}).get("pool")
        owners = {"vite": ls.get(VITE, []), "cdp": ls.get(CDP, []),
                  "api": next((ls.get(p, []) for p in APIS if p in ls), [])}
        result["checks"]["new_instance"] = {
            "result": "PASS" if (pid_alive(spid) and pid_alive(result["pids"]["kernel"])
                                 and pid_alive(result["pids"]["bridge"])
                                 and (VITE in ls) and (CDP in ls)
                                 and any(p in ls for p in APIS)
                                 and kh["status"] == 200) else "FAIL",
            "start_dev_alive": pid_alive(spid),
            "kernel_healthz_status": kh["status"],
            "kernel_sidecar": sc, "kernel_sidecar_port_ok": (sc or {}).get("port") == KERNEL,
            "kernel_owned": (sc or {}).get("owned"),
            "bridge_sidecar": bs,
            "bridge_sidecar_kernelBaseUrl": (bs or {}).get("kernelBaseUrl"),
            "bridge_sidecar_asOf": (bs or {}).get("asOf"),
            "ports": owners,
            "runtime_ports_kernel": (rp or {}).get("ports", {}).get("kernel"),
            "runtime_ports_ports": (rp or {}).get("ports"),
            "pool_summary": {k: (pool or {}).get(k) for k in
                             ("mode", "desired", "current", "n_current", "n_target", "initial_n",
                              "capacity")} if isinstance(pool, dict) else None,
            "kernel_pid": (parse_payload(kh["body"]) or {}).get("pid")}
        sample_4096(result, "after_instance_check")

        # --- madoka state enabled=true (bounded 10s)
        t = time.monotonic()
        mst, enabled = None, False
        while time.monotonic() - t <= 10.0:
            h = http_get("http://127.0.0.1:%d/api/madoka/state" % BRIDGE, 3.0)
            mst = parse_payload(h["body"]) or {"_status": h["status"], "_raw": h["body"][:400]}
            if mst.get("enabled") is True:
                enabled = True
                break
            time.sleep(0.4)
        result["checks"]["madoka_state"] = {
            "result": "PASS" if enabled else "FAIL", "enabled": enabled, "state": mst,
            "took_s": round(time.monotonic() - t, 2)}

        # --- ledger probe (compare stage1 baseline vs now; look for SUB_ID)
        baseline = (new.get("ledger_baseline") or {})
        t = time.monotonic()
        probe = {"submission_id": SUB_ID, "baseline": baseline, "polls": []}
        chosen = None
        while time.monotonic() - t <= 30.0:
            cur = {"dev58": fstat(LEDGER_DEV), "modules": fstat(LEDGER_MOD)}
            probe["polls"].append({"t": round(now(), 3),
                                   "dev58": {k: cur["dev58"].get(k) for k in
                                             ("size", "mtime_iso", "tail_has_sub_id")},
                                   "modules": {k: cur["modules"].get(k) for k in
                                               ("size", "mtime_iso", "tail_has_sub_id")}})
            for name, path in (("dev58", LEDGER_DEV), ("modules", LEDGER_MOD)):
                base = baseline.get(name) or {}
                grew = (cur[name].get("size") or 0) > (base.get("size") or 0)
                newer = (cur[name].get("mtime") or 0) > (base.get("mtime") or 0)
                id_hit = cur[name].get("tail_has_sub_id") or bool(scan_file(path, SUB_ID.encode()))
                if (grew or newer) and id_hit:
                    chosen = {"ledger": name, "path": path, "grew": grew, "newer": newer,
                              "id_in_tail": cur[name].get("tail_has_sub_id"),
                              "stat": {k: cur[name].get(k) for k in ("size", "mtime_iso")}}
                    break
            if chosen:
                break
            time.sleep(1.0)
        probe["chosen"] = chosen
        probe["final"] = {"dev58": fstat(LEDGER_DEV), "modules": fstat(LEDGER_MOD)}
        probe["elapsed_s"] = round(time.monotonic() - t, 2)
        write_json(os.path.join(ev, "ledger_probe.json"), probe)
        if chosen:
            result["checks"]["ledger_probe"] = {"result": "PASS", **chosen,
                                                "detail": "ledger grew/newer AND contains " + SUB_ID}
        else:
            result["checks"]["ledger_probe"] = {
                "result": "UNDECIDABLE", "reason": "no_ledger_delta_with_submission_id",
                "possible_causes": [
                    "治理提交尚未落账（异步 dispatch 延迟）",
                    "新桥仍未使用预期 env（ledger 指向第三处）",
                    "提交被拒（未写入 submission ledger）"],
                "baseline": baseline, "final": probe["final"]}

        # --- 4096 / key leak
        sample_4096(result, "after_ledger_probe")
        sample_4096(result, "before_report")
        bad4096 = [s for s in result["samples_4096"] if s.get("listening")]
        result["checks"]["no_fallback_4096"] = {
            "result": "PASS" if not bad4096 else "BLOCKED",
            "samples": result["samples_4096"]}
        key = read_key_bytes()
        files = [SLOG, KLOG, SIDECAR, BSIDE,
                 os.path.join(ev, "dut", "start_dev.stdout.log"),
                 os.path.join(ev, "dut", "start_dev.stderr.log"),
                 os.path.join(ev, "step1_result.json")]
        if PROGRESS_PATH:
            cd = os.path.dirname(os.path.abspath(PROGRESS_PATH))
            if os.path.isdir(cd):
                for b, _d, names in os.walk(cd):
                    for nm in names:
                        if nm.endswith((".log", ".json", ".txt")):
                            files.append(os.path.join(b, nm))
        uniq = []
        for p in files:
            ap2 = os.path.abspath(p)
            if ap2 not in uniq and os.path.isfile(ap2):
                uniq.append(ap2)
        hits = [os.path.relpath(p, ROOT) for p in uniq if key and scan_file(p, key)]
        leak = {"result": "PASS" if not hits else "FAIL", "key_leak": bool(hits),
                "files_scanned": len(uniq), "files_with_key": hits,
                "key_available_in_memory": bool(key)}
        write_json(os.path.join(ev, "key_leak_assertion.json"), leak)
        result["checks"]["key_leak"] = leak

        # --- remaining processes (PERSIST proof)
        ls = listeners()
        info = {}
        for label, pid in (("start_dev", spid),
                           ("kernel", result["pids"]["kernel"]),
                           ("bridge", result["pids"]["bridge"]),
                           ("vite", (ls.get(VITE) or [None])[0]),
                           ("cdp", (ls.get(CDP) or [None])[0]),
                           ("api", next((ls.get(p, [None])[0] for p in APIS if p in ls), None))):
            if pid:
                d = proc_info(pid)
                d["label"] = label
                d["ports_owned"] = [p for p, ow in ls.items() if int(pid) in ow]
                info[label] = d
        remaining = {"generated_at": ts(), "kernel_healthz": kh["status"],
                     "processes": info,
                     "ports": {str(p): {"listening": p in ls, "owners": ls.get(p, [])}
                               for p in (VITE, CDP, KERNEL, BRIDGE, *APIS, F4096, 23333)},
                     "runtime_ports_ports": (rp or {}).get("ports"),
                     "bridge_sidecar_kernelBaseUrl": (bs or {}).get("kernelBaseUrl"),
                     "madoka_enabled": enabled}
        write_json(os.path.join(ev, "remaining_processes.json"), remaining)
        write_json(os.path.join(ev, "cleanup_probe_only.json"), {
            "mode": "PERSIST", "probe_temp_killed": [], "killed": [],
            "note": "No cleanup: dev-58 (start_dev/kernel/bridge/electron/vite) must stay alive. "
                    "Only transient netstat/taskkill-free observers exited.",
            "remaining_processes": {k: {"pid": v.get("pid"), "alive": v.get("alive")}
                                    for k, v in info.items()},
            "released_registry": False, "instance_alive": remaining["kernel_healthz"] == 200})

        # --- verdict
        st = {k: v.get("result") for k, v in result["checks"].items()}
        fails = [k for k, v in st.items() if v == "FAIL"]
        blocked = [k for k, v in st.items() if v == "BLOCKED"]
        undec = [k for k, v in st.items() if v not in ("PASS", "FAIL", "BLOCKED")]
        if fails:
            verdict, reason = "FAIL", "checks_fail:" + ",".join(fails)
        elif blocked:
            verdict, reason = "BLOCKED", "checks_blocked:" + ",".join(blocked)
        elif undec:
            verdict, reason = "UNDECIDABLE", "checks_undecidable:" + ",".join(undec)
        else:
            verdict, reason = "PASS", "all_checks_pass"
        return finish(result, ev, verdict, reason, step1)
    except Exception as exc:  # noqa: BLE001
        emit("ERROR", "内部错误 %s: %s" % (type(exc).__name__, exc))
        return finish(result, ev, "UNDECIDABLE", "internal_error:%s" % type(exc).__name__, step1)


def finish(result, ev, verdict, reason, step1):
    result["verdict"] = verdict
    result["reason"] = reason
    try:
        write_json(os.path.join(ev, "time_wall.json"), {
            "configured": result["time_wall"], "actual_elapsed_s": round(now(), 3),
            "overrun": now() > 120})
        result["actual_elapsed_s"] = round(now(), 3)
        result["finished_at"] = ts()
        write_json(os.path.join(ev, "result.json"), result)
        emit("INFO", "RESULT " + json.dumps({
            "verdict": verdict, "reason": reason,
            "checks": {k: v.get("result") for k, v in result.get("checks", {}).items()},
            "ledger": ((result.get("checks", {}).get("ledger_probe") or {}).get("ledger")),
            "elapsed_s": result["actual_elapsed_s"]}, ensure_ascii=False))
    except Exception as exc:  # noqa: BLE001
        emit("ERROR", "evidence write failed: %s" % exc)
    sys.stdout.flush()
    return _Exit({"PASS": 0, "FAIL": 1, "UNDECIDABLE": 3, "BLOCKED": 4}[verdict])


class _Exit(int):
    pass


if __name__ == "__main__":
    sys.exit(int(main()))
