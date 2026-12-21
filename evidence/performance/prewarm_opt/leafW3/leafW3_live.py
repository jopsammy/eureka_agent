# -*- coding: utf-8 -*-
"""叶 W3 隔离 live 验证：全隔离 offset 实例的 guardian 泄漏修复。

判据（W3）：
  1) 冷启 prewarm 的 kernel guardian 把记录写到**实例** guard 路径
     （test_reports/instances/<tag>/kernel/kernel_standalone_guard.json），
     不再写 root test_reports/kernel_standalone_guard.json。
  2) `start_dev --stop` 后本实例 kernel/guard 在窗口内退出，**无 respawn**。
  3) 下一轮能**真正冷启**（kernel 步骤非 ~14ms attach）。

安全：只按本实例 tag(dev-<offset>) + 本实例私有端口定位；绝不触碰共享核 23336 /
共享桥 8770 / root guardian；清理仅按自身 PID 树。

输出：每轮一段 JSON 追加到 --out；证据文件写 <evdir>/。单次运行内部 hard deadline ≤280s。
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
NO_WINDOW = 0x08000000
PY = sys.executable


def free_mb():
    import psutil
    return float(psutil.virtual_memory().available) / (1024.0 * 1024.0)


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def port_open(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.25)
    try:
        return s.connect_ex(("127.0.0.1", int(port))) == 0
    finally:
        s.close()


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def read_json(p):
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def read_jsonl(p):
    out = []
    try:
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def guard_pid(path):
    d = read_json(path)
    if not isinstance(d, dict) or d.get("kind") != "kernel_standalone_guard":
        return None
    pid = d.get("pid")
    return pid if isinstance(pid, int) and pid > 0 else None


def run_stop(env, timeout=90):
    try:
        p = subprocess.run([PY, "start_dev.py", "--stop"], cwd=str(ROOT), env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, creationflags=NO_WINDOW)
        return {"rc": p.returncode, "tail": (p.stdout or "")[-600:]}
    except subprocess.TimeoutExpired:
        return {"rc": "timeout", "tail": ""}
    except Exception as e:  # noqa: BLE001
        return {"rc": "error", "tail": "%s: %s" % (type(e).__name__, e)}


def own_procs(tag, private_ports):
    """本实例进程：cmdline 含 tag，或占用本实例私有端口。绝不返回共享核/root guard。"""
    import psutil
    tag_lc = tag.lower()
    found = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.status == psutil.CONN_LISTEN and c.laddr.port in private_ports and c.pid:
            found[c.pid] = "port:%d" % c.laddr.port
    for pr in psutil.process_iter(["pid", "cmdline"]):
        try:
            cmd = " ".join(pr.info.get("cmdline") or []).lower()
        except Exception:
            continue
        if tag_lc in cmd:
            found.setdefault(pr.info["pid"], "cmdline")
    # 去掉共享核（cmdline 明确 port 23336 且不含 tag）
    out = {}
    for pid, why in found.items():
        try:
            cmd = " ".join(psutil.Process(pid).cmdline()).lower()
        except Exception:
            cmd = ""
        if "23336" in cmd and tag_lc not in cmd and "8770" not in cmd:
            continue
        out[pid] = why
    return out


def kill_own(tag, private_ports):
    """精确清理本实例自身进程（tag 或私有端口），返回被终止 pid 列表。"""
    import psutil
    killed = []
    procs = own_procs(tag, private_ports)
    roots = []
    for pid in procs:
        try:
            p = psutil.Process(pid)
            # climb to highest own ancestor (e.g. guardian) to kill whole tree once
            top = p
            cur = p
            for _ in range(6):
                try:
                    par = cur.parent()
                except Exception:
                    par = None
                if par is None:
                    break
                try:
                    pcmd = " ".join(par.cmdline()).lower()
                except Exception:
                    pcmd = ""
                if tag.lower() in pcmd:
                    top = par
                    cur = par
                else:
                    break
            if top.pid not in [r.pid for r in roots]:
                roots.append(top)
        except Exception:
            continue
    for top in roots:
        try:
            tree = top.children(recursive=True)
        except Exception:
            tree = []
        for c in tree:
            try:
                c.terminate()
            except Exception:
                pass
        for c in tree:
            try:
                c.wait(timeout=5)
            except Exception:
                try:
                    c.kill()
                except Exception:
                    pass
        try:
            top.terminate(); top.wait(timeout=8)
        except Exception:
            try:
                top.kill()
            except Exception:
                pass
        killed.append(top.pid)
    return killed


def analyze_events(events):
    events = sorted(events, key=lambda e: e.get("seq") or 0)
    def find(pred):
        for e in events:
            if pred(e):
                return e
        return None
    started = find(lambda e: e.get("event") == "prewarm_started")
    done = find(lambda e: e.get("event") == "prewarm_done")
    degraded = find(lambda e: e.get("event") == "prewarm_degraded")
    skipped = find(lambda e: e.get("event") == "prewarm_skipped")
    k = find(lambda e: e.get("event") == "prewarm_step" and e.get("step") == "kernel")
    b = find(lambda e: e.get("event") == "prewarm_step" and e.get("step") == "bridge")
    total = None
    if started and done:
        total = int(done.get("elapsed_ms")) - int(started.get("elapsed_ms"))
    return {
        "event_count": len(events),
        "kernel_status": (k or {}).get("status"),
        "kernel_duration_ms": (k or {}).get("duration_ms"),
        "kernel_error_code": (k or {}).get("error_code"),
        "bridge_status": (b or {}).get("status"),
        "bridge_duration_ms": (b or {}).get("duration_ms"),
        "prewarm_total_ms": total,
        "prewarm_done": bool(done),
        "prewarm_degraded": bool(degraded),
        "prewarm_skipped": bool(skipped),
    }


def do_round(row, env, tag, offset, evdir, round_name, deadline, avail_floor):
    ports = {"vite": 5173 + offset, "cdp": 9333 + offset, "api": 23333 + offset,
             "kernel": 23336 + offset, "bridge": 8770 + offset, "hsg": 8779 + offset}
    private_ports = set(ports.values())
    runtime_dir = ROOT / "test_reports" / "instances" / tag / "runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    env = dict(env)
    env["EUREKA_RUNTIME_EVENT_DIR"] = str(runtime_dir)

    inst_guard = ROOT / "test_reports" / "instances" / tag / "kernel" / "kernel_standalone_guard.json"
    inst_lease = ROOT / "test_reports" / "instances" / tag / "kernel" / "kernel_instance.json"
    root_guard = ROOT / "test_reports" / "kernel_standalone_guard.json"

    r = {"phase": round_name, "ts": now_iso(), "tag": tag, "offset": offset,
         "avail_mb_before": round(free_mb(), 1),
         "root_guard_pid_before": guard_pid(str(root_guard)),
         "inst_guard_pid_before": guard_pid(str(inst_guard))}

    if r["avail_mb_before"] < avail_floor:
        r.update({"verdict": "BLOCKED", "reason": "avail_lt_floor"})
        row.update(r); return r
    busy = [k for k in ("vite", "cdp", "kernel", "bridge", "hsg") if not port_free(ports[k])]
    if busy:
        r.update({"verdict": "BLOCKED", "reason": "private_ports_busy:" + ",".join(busy)})
        row.update(r); return r

    before = {p.name for p in runtime_dir.glob("*.jsonl")}
    t0 = time.monotonic()
    parent = subprocess.Popen([PY, "start_dev.py", "--json", "--target", "chatbox"],
                              cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace",
                              creationflags=NO_WINDOW)
    events = []
    target_file = None
    parent_out = ""
    try:
        while time.monotonic() < deadline:
            cur = {p.name for p in runtime_dir.glob("*.jsonl")}
            # 扫描所有新文件（prewarm 事件在 main@*.jsonl；dev-<tag>@*.jsonl 是会话/渲染事件）
            terminal = None
            scanned = []
            for n in sorted(cur - before):
                evs = read_jsonl(runtime_dir / n)
                scanned.append((runtime_dir / n, evs))
                if any(e.get("event") in ("prewarm_done", "prewarm_degraded", "prewarm_skipped") for e in evs):
                    terminal = (runtime_dir / n, evs)
                    break
            if terminal is not None:
                target_file, events = terminal
                break
            # 记录已扫描到的（含 prewarm_started）作为候选，但不据此提前退出
            for tf, evs in scanned:
                if any(e.get("event") == "prewarm_started" for e in evs):
                    target_file, events = tf, evs
                    break
            time.sleep(0.3)
    finally:
        try:
            parent_out, _ = parent.communicate(timeout=5)
        except Exception:
            parent_out = ""
        if parent.poll() is None:
            try:
                parent.kill()
            except Exception:
                pass

    r["boot_to_prewarm_wall_ms"] = int((time.monotonic() - t0) * 1000)
    r["observed_events"] = analyze_events(events)
    r["inst_guard_exists"] = inst_guard.exists()
    r["inst_guard_pid"] = guard_pid(str(inst_guard))
    r["inst_lease_exists"] = inst_lease.exists()
    r["root_guard_pid_after_run"] = guard_pid(str(root_guard))
    if target_file is not None:
        (evdir / ("runtime_%s.jsonl" % round_name)).write_text(
            target_file.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    (evdir / ("parent_%s.txt" % round_name)).write_text(parent_out or "", encoding="utf-8")

    # stop + no-respawn window（受 deadline 约束，保证单次运行 ≤ hard deadline）
    remaining = max(8.0, deadline - time.monotonic())
    stop = run_stop(env, timeout=int(min(60, remaining)))
    r["stop"] = stop
    poll_s = int(max(5.0, min(30.0, deadline - time.monotonic())))
    r["respawn_poll_s"] = poll_s
    reopened = []
    sd = time.monotonic() + poll_s
    t = time.monotonic()
    while time.monotonic() < sd:
        if port_open(ports["kernel"]):
            reopened.append(round(time.monotonic() - t, 1))
        time.sleep(0.5)
    r["post_stop_kernel_port_reopened_at_s"] = reopened
    r["post_stop_kernel_port_open_now"] = port_open(ports["kernel"])
    r["post_stop_own_procs"] = sorted(own_procs(tag, private_ports))
    r["root_guard_pid_after_stop"] = guard_pid(str(root_guard))
    r["inst_guard_pid_after_stop"] = guard_pid(str(inst_guard))
    r["avail_mb_after"] = round(free_mb(), 1)
    row.update(r)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--evdir", required=True)
    ap.add_argument("--avail-floor-mb", type=float, default=6144.0)
    ap.add_argument("--hard-deadline-s", type=float, default=280.0)
    a = ap.parse_args()

    tag = "dev-%d" % a.offset
    evdir = Path(a.evdir).resolve(); evdir.mkdir(parents=True, exist_ok=True)
    overall_start = time.monotonic()
    row = {"schema": "leafW3-live/v1", "tag": tag, "offset": a.offset, "start_ts": now_iso(),
           "hard_deadline_s": a.hard_deadline_s}

    env = os.environ.copy()
    env["EUREKA_LAZY_RUNTIME"] = "1"
    env["EUREKA_PREWARM"] = "1"
    env["EUREKA_TARGET"] = "chatbox"
    env["EUREKA_SPECTRUM_OFFSET"] = str(a.offset)
    env["EUREKA_INSTANCE_TAG"] = tag
    env["EUREKA_ISOLATION"] = "full"
    env.pop("EUREKA_RENDERER", None)

    # 预清理：仅本实例自身
    pre_stop = run_stop(env)
    kill_own(tag, {5173 + a.offset, 9333 + a.offset, 23333 + a.offset,
                   23336 + a.offset, 8770 + a.offset, 8779 + a.offset})
    time.sleep(1.0)
    row["preclean"] = {"stop": pre_stop}

    deadline = overall_start + a.hard_deadline_s
    rounds = []
    try:
        r1 = do_round(row, env, tag, a.offset, evdir, "round1",
                      min(deadline, time.monotonic() + 185), a.avail_floor_mb)
        rounds.append(r1)
        if r1.get("verdict") != "BLOCKED":
            # round2 立即启动，验证“下一轮真冷启”
            r2 = do_round(row, env, tag, a.offset, evdir, "round2",
                          deadline, a.avail_floor_mb)
            rounds.append(r2)
    finally:
        cleanup_pids = kill_own(tag, {5173 + a.offset, 9333 + a.offset, 23333 + a.offset,
                                      23336 + a.offset, 8770 + a.offset, 8779 + a.offset})
        row["final_cleanup_pids"] = cleanup_pids
        row["end_ts"] = now_iso()

    # 判定（不声称通道B/MDLT；仅本叶隔离 live 证据）
    def verdict():
        if not rounds or any(x.get("verdict") == "BLOCKED" for x in rounds):
            return "BLOCKED", "round_blocked_or_resource"
        reasons = []
        ok = True
        for x in rounds:
            ev = x.get("observed_events") or {}
            kd = ev.get("kernel_duration_ms")
            if ev.get("kernel_status") != "ok":
                ok = False; reasons.append("%s:kernel_status=%s" % (x["phase"], ev.get("kernel_status")))
            if kd is None or int(kd) < 2000:
                ok = False; reasons.append("%s:kernel_not_cold(dur=%s)" % (x["phase"], kd))
            if not x.get("inst_guard_exists"):
                ok = False; reasons.append("%s:inst_guard_missing" % x["phase"])
            if x.get("post_stop_kernel_port_reopened_at_s"):
                ok = False; reasons.append("%s:kernel_respawned%s" % (x["phase"], x["post_stop_kernel_port_reopened_at_s"]))
            if x.get("post_stop_kernel_port_open_now"):
                ok = False; reasons.append("%s:kernel_port_open_after_stop" % x["phase"])
            if x.get("post_stop_own_procs"):
                ok = False; reasons.append("%s:own_procs_after_stop%s" % (x["phase"], x["post_stop_own_procs"]))
        # root guard 必须仍归共享（pid 不变）
        root_before = rounds[0].get("root_guard_pid_before")
        root_after = rounds[-1].get("root_guard_pid_after_stop")
        if root_before is not None and root_after is not None and root_before != root_after:
            ok = False; reasons.append("root_guard_pid_changed:%s->%s" % (root_before, root_after))
        if ok:
            return "PASS", None
        return "FAIL", "; ".join(reasons)

    v, reason = verdict()
    row["verdict"] = v
    row["reason"] = reason
    row["rounds"] = rounds
    with open(a.out, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("W3 live verdict=%s reason=%s rounds=%s" % (v, reason, [(x.get("phase")) for x in rounds]))
    for x in rounds:
        ev = x.get("observed_events") or {}
        print("  %s: kernel_dur=%s kernel_status=%s inst_guard=%s(root_before=%s root_after=%s) respawn=%s" % (
            x.get("phase"), ev.get("kernel_duration_ms"), ev.get("kernel_status"),
            x.get("inst_guard_pid"), x.get("root_guard_pid_before"), x.get("root_guard_pid_after_stop"),
            x.get("post_stop_kernel_port_reopened_at_s")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
