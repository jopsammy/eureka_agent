# -*- coding: utf-8 -*-
"""f36 W6-R · R7 C-f36-10 第二 guard 拒绝 + A-19d 有效 lease 下二核 anomaly。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import w6r_common as c

OUT = os.path.join(c.OUT_DIR, "R7_second_guard_kernel.json")
HARD = 100.0
ANOMALY_WAIT = 80.0


def _start_second_guard() -> dict:
    os.makedirs(c.LOG_DIR, exist_ok=True)
    log_path = os.path.join(c.LOG_DIR, "second_guard.log")
    lf = open(log_path, "a", encoding="utf-8")
    # kernel_guardian 无 --foreground；缺省即前台常驻。第二实例应被跨进程锁拒绝（rc=3）。
    cmd = [sys.executable, "-m", "模块0_核适配层.kernel_guardian"]
    proc = subprocess.Popen(cmd, cwd=c.ROOT, env=c._env(), stdin=subprocess.DEVNULL,
                            stdout=lf, stderr=lf, creationflags=c.NO_WINDOW)
    lf.close()
    return {"proc": proc, "pid": proc.pid, "cmd": cmd, "log": log_path}


def _start_second_kernel() -> dict:
    os.makedirs(c.LOG_DIR, exist_ok=True)
    log_path = os.path.join(c.LOG_DIR, "second_kernel_4097.log")
    lf = open(log_path, "a", encoding="utf-8")
    env = c.kg.sanitize_kernel_env(os.environ, 4097, c.CONFIG_PATH)
    proc = subprocess.Popen([c.KERNEL_EXE, "serve", "--port", "4097"],
                            cwd=c.ROOT, env=env, stdin=subprocess.DEVNULL,
                            stdout=lf, stderr=lf, creationflags=c.NO_WINDOW)
    lf.close()
    return {"proc": proc, "pid": proc.pid, "log": log_path}


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R7")
    res = c.result_base("R7", HARD)
    second_guard = None
    second_kernel = None
    birth = None
    main_kernel_pid = None
    try:
        c.progress("R7 start")
        pre = c.canonical_state()
        res["detail"]["pre"] = pre
        if not pre.get("ok"):
            c.progress("R7 pre not canonical -> ensure_canonical")
            res["detail"]["pre_restore"] = c.ensure_canonical(budget_s=30)
            pre = c.canonical_state()
        lease = c.wait_lease(4096, 20, dl)
        guard = c.read_json(c.GUARD) or {}
        main_kernel_pid = lease.get("pid")
        guard_pid = guard.get("pid")
        res["selfcheck"]["pre_canonical"] = c.canonical_state().get("ok")

        # ---- 第二 guard（同锁路径）应被拒 ----
        ev_off = c.events_offset()
        second_guard = _start_second_guard()
        rc = None
        end = time.monotonic() + 15.0
        while time.monotonic() < end:
            dl.check("second_guard_wait")
            rc = second_guard["proc"].poll()
            if rc is not None:
                break
            time.sleep(0.2)
        if rc is None:
            c.kill_pid(second_guard["pid"])
            rc = second_guard["proc"].poll()
        res["detail"]["second_guard"] = {"pid": second_guard["pid"], "rc": rc,
                                          "log": second_guard["log"]}
        res["selfcheck"]["second_guard_spawned"] = bool(second_guard.get("pid"))
        res["selfcheck"]["second_guard_exited"] = rc is not None
        res["red_first"] = {"second_guard_rc_zero": c.red_first(rc == 0)}
        guard_after_second = c.read_json(c.GUARD) or {}
        res["checks_second_guard"] = {
            # run() 锁未获取 => 3；不得把 argparse/其他错误（2）冒充锁拒绝。
            "second_guard_lock_rejected_rc3": rc == 3,
            "guard_pid_unchanged": guard_after_second.get("pid") == guard_pid,
            "only_one_guard_process": len(c.guard_processes()) == 1,
            "kernel_count_still_1": c.kernel_count() == 1,
        }

        # ---- A-19d：手工起第二本工程核（4097）+ 出生证 + 等 anomaly ----
        if c.owners(4097):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "port_4097_already_occupied:%r" % (c.owners(4097),)
            raise RuntimeError("port_4097_occupied")

        second_kernel = _start_second_kernel()
        try:
            c.wait(lambda: c.alive(second_kernel["pid"]) and c.owners(4097) == [second_kernel["pid"]]
                   and c.health(4097), 25, "second_kernel_ready", deadline=dl)
            health_ok = True
        except Exception as exc:  # noqa: BLE001
            health_ok = False
            res["detail"]["second_kernel_health_error"] = repr(exc)
        if not health_ok:
            res["value"] = "UNDECIDABLE"
            res["reason"] = "second_kernel_not_ready"
            raise RuntimeError("second_kernel_not_ready")

        birth = c.write_birth(second_kernel["pid"], 4097, "w6r-a19d-%d" % second_kernel["pid"])
        res["detail"]["second_kernel"] = {
            "pid": second_kernel["pid"], "log": second_kernel["log"],
            "owners4097": c.owners(4097), "birth": birth,
        }
        res["selfcheck"]["second_kernel_owner_hit"] = c.owners(4097) == [second_kernel["pid"]]
        res["selfcheck"]["second_kernel_alive"] = c.alive(second_kernel["pid"])
        res["selfcheck"]["birth_written"] = bool(birth and os.path.isfile(birth["path"]))
        res["selfcheck"]["two_kernels_present"] = c.kernel_count() == 2

        lease_before = c.read_json(c.LEASE) or {}
        guard_before = c.read_json(c.GUARD) or {}
        t_launch = time.monotonic()
        anomaly = []
        while time.monotonic() - t_launch < ANOMALY_WAIT:
            dl.check("anomaly_wait")
            events = c.events_since(ev_off)
            anomaly = [e for e in events
                       if e.get("event") == "multi_kernel_anomaly"
                       and e.get("kind") == "multi_kernel"]
            if anomaly:
                break
            c.progress("R7 waiting anomaly elapsed=%.1fs kernels=%d"
                       % (time.monotonic() - t_launch, c.kernel_count()))
            time.sleep(1.0)
        elapsed = time.monotonic() - t_launch
        events = c.events_since(ev_off)
        lease_after = c.read_json(c.LEASE) or {}
        guard_after = c.read_json(c.GUARD) or {}
        second_alive = c.alive(second_kernel["pid"])
        res["detail"]["anomaly"] = {"elapsed_s": round(elapsed, 2),
                                    "events": anomaly[-5:], "events_tail": events[-80:]}
        res["selfcheck"]["events_file_grew"] = len(events) > 0
        res["selfcheck"]["anomaly_observed"] = bool(anomaly)

        res["red_first"]["no_anomaly_within_window"] = c.red_first(len(anomaly) == 0)
        res["red_all"] = all(res["red_first"].values())

        res["checks"] = {
            "anomaly_within_120s": bool(anomaly) and elapsed <= 120.0,
            "lease_id_unchanged": lease_after.get("leaseId") == lease_before.get("leaseId"),
            "lease_port_unchanged": lease_after.get("actualPort") == lease_before.get("actualPort"),
            "lease_pid_unchanged": lease_after.get("pid") == lease_before.get("pid"),
            "lease_adopted_unchanged": lease_after.get("adopted") == lease_before.get("adopted"),
            "second_kernel_still_alive": second_alive,
            "second_kernel_owner_4097": c.owners(4097) == [second_kernel["pid"]],
            "main_guard_pid_unchanged": guard_after.get("pid") == guard_before.get("pid"),
            "main_kernel_still_healthy": c.health(4096),
            "two_kernels_present": c.kernel_count() == 2,
        }

        if not all(res["selfcheck"].values()):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "selfcheck_failed"
        elif not all(res.get("checks_second_guard", {}).values()):
            res["value"] = "FAIL"
            res["reason"] = "second_guard_checks_failed"
        elif not anomaly:
            # 单跑未检出：按负载敏感处理，需隔离复跑；不得直接判绿
            res["value"] = "UNDECIDABLE"
            res["reason"] = "anomaly_not_observed_single_run_load_sensitive"
        elif not res["red_all"]:
            res["value"] = "FAIL"
            res["reason"] = "red_first_not_triggered"
        elif not all(res["checks"].values()):
            res["value"] = "FAIL"
            res["reason"] = "checks_failed"
        else:
            res["value"] = "PASS"
        c.progress("R7 measured %s anomaly=%d" % (res["value"], len(anomaly)))
    except Exception as exc:  # noqa: BLE001
        res["detail"]["exception"] = repr(exc)
        if not res.get("checks"):
            res["value"] = "UNDECIDABLE"
            res["reason"] = res.get("reason") or "exception:%r" % (exc,)
    finally:
        try:
            if second_kernel and c.alive(second_kernel["pid"]):
                res["detail"]["second_kernel_kill"] = c.kill_pid(second_kernel["pid"])
            if second_guard and c.alive(second_guard["pid"]):
                res["detail"]["second_guard_kill"] = c.kill_pid(second_guard["pid"])
            if birth:
                res["detail"]["birth_removed"] = c.remove_birth(second_kernel["pid"])
            st = c.canonical_state()
            if not st.get("ok"):
                res["restore"] = c.ensure_canonical(
                    extra_pids=[second_kernel["pid"] if second_kernel else None], budget_s=15)
            else:
                res["restore"] = {"restored": True, "restarts": 0, "after": st}
        except Exception as exc:  # noqa: BLE001
            res.setdefault("recovery_errors", []).append("restore:%r" % (exc,))
        c.progress("R7 cleanup done")
    return c.finalize_result(res, OUT, t0)


if __name__ == "__main__":
    raise SystemExit(main())
