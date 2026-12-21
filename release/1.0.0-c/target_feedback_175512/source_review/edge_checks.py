# -*- coding: utf-8 -*-
"""Independent source-review edge checks (read-only w.r.t. product source).

Writes nothing except temp dirs under this source_review directory (cleaned up)
and prints JSON-ish lines to stdout. Run with `python -X utf8`.
"""
from __future__ import annotations

import os
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MOD_DIR = os.path.join(ROOT, "modules", "模块0_核适配层")
for p in (os.path.join(ROOT, "modules"), MOD_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import f34_hang_guard as hg  # noqa: E402
import f34_eureka_guard_standalone as f34e  # noqa: E402
import kernel_guardian as kg  # noqa: E402
import u0_kernel_standalone as uk  # noqa: E402


class _Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def now_ms(self) -> int:
        return int(self.t * 1000)

    def monotonic(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        self.t += max(0.0, float(s))


def _f34_config(tmp: str, **kw):
    return hg.Config(
        events_path=os.path.join(tmp, "events.jsonl"),
        heartbeat_path=os.path.join(tmp, "hb.json"),
        pidfile_path=os.path.join(tmp, "pid"),
        log_path=os.path.join(tmp, "log"),
        state_path=os.path.join(tmp, "state.json"),
        **kw,
    )


def checks_f34_zero_disable() -> None:
    for min_mb, avail in ((3072, 3500), (3072, 3072), (3072, 3071), (0, 0), (0, 100)):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            g = hg.HangGuard(
                _f34_config(td, min_avail_mb=min_mb),
                clock=_Clock(),
                rss_probe=lambda: 100,
                avail_probe=lambda a=avail: a,
            )
            print("f34_guard", "min", min_mb, "avail", avail,
                  "stop_reason", repr(g._resource_stop_reason()))

    # F34-E watch backoff with min_avail_mb=0: avail readable vs None
    for avail in (100, None):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            args = f34e.make_args(
                pidfile=os.path.join(td, "g.pid"),
                heartbeat=os.path.join(td, "hb.json"),
                tick_ms=5000,
                stale_factor=3,
                events=os.path.join(td, "events.jsonl"),
                min_avail_mb=0,
                resource_backoff_s=0.05,
                resource_backoff_max_s=0.1,
            )
            class W:
                items = []
                def append(self, item):
                    self.items.append(item)
            w = W()
            clock = _Clock()
            paths = f34e._paths_from_args(args)
            ok = f34e._resource_backoff(
                args, paths, w,
                status_fn=lambda _p: 2,
                avail_probe=lambda a=avail: a,
                sleep_fn=clock.sleep,
                monotonic_fn=clock.monotonic,
                cause="resource_guard:test",
            )
            print("f34e_backoff min=0 avail", avail, "resume", ok,
                  "tail", w.items[-1]["kind"] if w.items else None)
    print("f34_defaults",
          "DEFAULT_MIN_AVAIL_MB", hg.DEFAULT_MIN_AVAIL_MB,
          "RESOURCE_WARN_MB", hg.RESOURCE_WARN_MB,
          "Config", hg.Config().min_avail_mb,
          "EurekaConfig", f34e.guard_mod.EurekaConfig().min_avail_mb)


def checks_launcher_edges() -> None:
    print("kg constants", kg.MIN_AVAIL_MB, kg.MIN_SPAWN_AVAIL_MB,
          kg.RESOURCE_WARN_MB, kg.RESOURCE_POLICY_VERSION)

    orig_cmdline = kg.get_process_cmdline
    try:
        # _looks_like_guard when cmdline not introspectable
        kg.get_process_cmdline = lambda pid: None
        print("_looks_like_guard_unavailable ->", kg._looks_like_guard(12345))
        kg.get_process_cmdline = lambda pid: ["python.exe", "-m", "other.mod"]
        print("_looks_like_guard_other ->", kg._looks_like_guard(12345))
        kg.get_process_cmdline = lambda pid: ["python.exe", "-m", "模块0_核适配层.kernel_guardian"]
        print("_looks_like_guard_guard ->", kg._looks_like_guard(12345))
    finally:
        kg.get_process_cmdline = orig_cmdline

    # Legacy guard stopped, kernel still alive -> must NOT spawn.
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        paths = kg.GuardPaths(
            lease=os.path.join(td, "lease.json"),
            guard_record=os.path.join(td, "guard.json"),
            lock=os.path.join(td, "kernel.lock"),
            launch_lock=os.path.join(td, "launch.lock"),
            reset_flag=os.path.join(td, "reset.flag"),
            events=os.path.join(td, "events.log"),
            birth_dir=os.path.join(td, "birth"),
            stdout=os.path.join(td, "k.out"),
            stderr=os.path.join(td, "k.err"),
            guard_stdout=os.path.join(td, "g.out"),
            guard_stderr=os.path.join(td, "g.err"),
        )
        kg.atomic_write_json(paths.guard_record, {
            "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
            "pid": 7001, "state": "degraded",
        })
        alive = {7001, 7002}  # legacy guard 7001 alive at check; fake stop kills it, kernel 7002 survives
        spawned = []

        class L:
            def acquire(self): return True
            def release(self): return None

        def fake_stop(p, *, pid_alive_fn=None, wait_pid_dead_fn=None):
            alive.discard(7001)
            return {"stopped": True, "guardPid": 7001, "guardKilled": True,
                    "kernelPid": 7002, "kernelKilled": False}

        res = uk.launch_detached(
            paths=paths, replace_stale_policy=True,
            popen_factory=lambda cmd, **kw: spawned.append(cmd) or types.SimpleNamespace(pid=7003),
            lock_factory=lambda path: L(),
            pid_alive_fn=lambda pid: int(pid) in alive,
            stop_flow_fn=fake_stop,
        )
        print("launcher_kernel_still_alive", res["launched"], res["reason"], "spawned", len(spawned))

    # Legacy guard alive + stop reports success but pid still alive -> must NOT spawn.
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        paths = kg.GuardPaths(
            lease=os.path.join(td, "lease.json"),
            guard_record=os.path.join(td, "guard.json"),
            lock=os.path.join(td, "kernel.lock"),
            launch_lock=os.path.join(td, "launch.lock"),
            reset_flag=os.path.join(td, "reset.flag"),
            events=os.path.join(td, "events.log"),
            birth_dir=os.path.join(td, "birth"),
            stdout=os.path.join(td, "k.out"),
            stderr=os.path.join(td, "k.err"),
            guard_stdout=os.path.join(td, "g.out"),
            guard_stderr=os.path.join(td, "g.err"),
        )
        kg.atomic_write_json(paths.guard_record, {
            "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
            "pid": 7101, "state": "degraded",
        })
        alive = {7101}
        spawned = []

        class L:
            def acquire(self): return True
            def release(self): return None

        res = uk.launch_detached(
            paths=paths, replace_stale_policy=True,
            popen_factory=lambda cmd, **kw: spawned.append(cmd),
            lock_factory=lambda path: L(),
            pid_alive_fn=lambda pid: int(pid) in alive,
            stop_flow_fn=lambda p, **kw: {"stopped": True, "guardPid": 7101},
        )
        print("launcher_guard_still_alive", res["launched"], res["reason"], "spawned", len(spawned))

    # Legacy record whose PID is alive but not a guard (cmdline mismatch):
    # launch_detached must not call stop_flow and must spawn fresh guard.
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        paths = kg.GuardPaths(
            lease=os.path.join(td, "lease.json"),
            guard_record=os.path.join(td, "guard.json"),
            lock=os.path.join(td, "kernel.lock"),
            launch_lock=os.path.join(td, "launch.lock"),
            reset_flag=os.path.join(td, "reset.flag"),
            events=os.path.join(td, "events.log"),
            birth_dir=os.path.join(td, "birth"),
            stdout=os.path.join(td, "k.out"),
            stderr=os.path.join(td, "k.err"),
            guard_stdout=os.path.join(td, "g.out"),
            guard_stderr=os.path.join(td, "g.err"),
        )
        kg.atomic_write_json(paths.guard_record, {
            "schemaVersion": "1.0.0", "kind": "kernel_standalone_guard",
            "pid": 7201, "state": "degraded",
        })
        alive = {7201}
        stop_calls = []
        spawned = []

        class L:
            def acquire(self): return True
            def release(self): return None

        kg.get_process_cmdline = lambda pid: ["notepad.exe"]
        try:
            res = uk.launch_detached(
                paths=paths, replace_stale_policy=True,
                popen_factory=lambda cmd, **kw: spawned.append(cmd) or types.SimpleNamespace(pid=7202),
                lock_factory=lambda path: L(),
                pid_alive_fn=lambda pid: int(pid) in alive,
                stop_flow_fn=lambda *a, **k: stop_calls.append((a, k)) or {},
            )
        finally:
            kg.get_process_cmdline = orig_cmdline
        print("launcher_pid_reused_other", res["launched"], res["reason"],
              "stop_calls", len(stop_calls), "spawned", len(spawned))

    # _forward_args never includes --replace-stale-policy
    captured = {}
    orig_launch = uk.launch_detached

    def fake_launch(**kwargs):
        captured.update(kwargs)
        return {"launched": True, "reason": "spawned_detached", "guardPid": 1}

    uk.launch_detached = fake_launch
    try:
        rc = uk.main(["--replace-stale-policy", "--port", "23336"])
    finally:
        uk.launch_detached = orig_launch
    print("cli_replace", "rc", rc,
          "passed", captured.get("replace_stale_policy"),
          "forwarded", captured.get("guard_args"))


if __name__ == "__main__":
    checks_f34_zero_disable()
    checks_launcher_edges()
