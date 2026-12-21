# -*- coding: utf-8 -*-
"""Scenario 5: legacy kernel lease actualPort change is not re-read.

For ``--kernel-backend opencode`` the kernel base is derived from the lease's
``actualPort`` ONCE at guardian construction; ``kernel_probe_fn`` closes over that
captured URL. If the kernel restarts/moves to a new port, the guardian keeps probing
the stale port, declares the kernel dead, and kills a healthy ward.
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


class OkHandler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = b'{"ok":true}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), OkHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s5_")
    lease = os.path.join(tmp, "kernel_instance.json")
    paths = C.make_paths(tmp)
    srv_a, port_a = start_server()
    srv_b, port_b = start_server()
    env = {
        "EUREKA_KERNEL_BACKEND": "opencode",
        "EUREKA_KERNEL_LEASE_PATH": lease,
    }
    C.write_json(lease, {"pid": 1, "actualPort": port_a})
    result = {}
    ward_pids = []
    try:
        captured = C.aux.resolve_kernel_base(env)
        result["lease_port_A"] = port_a
        result["lease_port_B"] = port_b
        result["captured_kernel_base"] = captured
        result["captured_is_A"] = captured.endswith(":%d" % port_a)

        threshold = {
            "miss_threshold": 2, "poll_interval_s": 0.1,
            "restart_backoff_s": (0.05,), "max_restarts_per_window": 10,
            "restart_window_s": 60.0, "stable_reset_s": 0.0,
            "ward_startup_grace_s": 0.0,
        }

        def spawn_ward(parent_pid):
            p = C.spawn_sleeper()
            ward_pids.append(p.pid)
            return p

        g = C.aux.AuxGuardian(
            name="cui", paths=paths,
            kernel_base=captured,
            kernel_backend="opencode",
            lease_port_fn=lambda: C.aux.read_lease_actual_port(env),
            lease_refresh_every=12,
            spawn_ward_fn=spawn_ward,
            thresholds=threshold,
            pid_alive_fn=C.pid_alive,
            terminate_ward_fn=C.kill_pid,
            job_factory=lambda: None,
            avail_mb_fn=lambda: 999999, rss_mb_fn=lambda: 1,
        )
        g._setup_orphan_protection()
        for _ in range(4):
            g.poll_once()
            time.sleep(0.1)
        result["ward_alive_before_move"] = bool(ward_pids) and C.pid_alive(ward_pids[-1])

        # Kernel moves: old port dies, lease now points at the healthy new port.
        srv_a.shutdown(); srv_a.server_close()
        C.write_json(lease, {"pid": 1, "actualPort": port_b})
        result["fresh_resolve_now"] = C.aux.resolve_kernel_base(env)
        result["fresh_resolve_points_B"] = str(
            result["fresh_resolve_now"]).endswith(":%d" % port_b)
        result["probe_new_port_B"] = C.aux.probe_kernel_base(
            "http://127.0.0.1:%d" % port_b)

        # Guardian keeps probing the stale A -> declares kernel dead -> kills ward.
        for _ in range(5):
            g.poll_once()
            time.sleep(0.1)
        result["guardian_state"] = g.state
        result["ward_alive_after_move"] = bool(ward_pids) and C.pid_alive(ward_pids[-1])
        result["false_kernel_death"] = (
            g.state == "kernel_dead" and not result["ward_alive_after_move"])
        result["stale_port_not_reread"] = (
            result["captured_is_A"] and result["fresh_resolve_points_B"])
    finally:
        for pid in ward_pids:
            C.kill_pid(pid)
        try:
            srv_a.shutdown(); srv_a.server_close()
        except Exception:
            pass
        try:
            srv_b.shutdown(); srv_b.server_close()
        except Exception:
            pass
        time.sleep(0.2)
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    verdict = "VULNERABLE" if result.get("false_kernel_death") else "SAFE"
    C.emit("S5_legacy_lease_port_stale", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s5_result.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
