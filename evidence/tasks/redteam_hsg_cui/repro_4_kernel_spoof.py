# -*- coding: utf-8 -*-
"""Scenario 4 (current snapshot): kernel identity spoofing.

``probe_kernel_base`` is still health-only (any 2xx on /healthz is "alive"), but the
current CUI/HSG guardians set ``enforce_kernel_identity=True``, which additionally
requires the port owner's cmdline to contain a kernel marker (and the lease pid to
match). A foreign 200-service is therefore rejected (fail-closed) rather than
mistaken for the kernel.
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
        body = b'{"ok":true,"who":"totally-not-a-eureka-kernel"}'
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), OkHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def drive_guardian(paths, base, *, enforce, ward_pids, ticks=8):
    threshold = {
        "miss_threshold": 2, "poll_interval_s": 0.1,
        "restart_backoff_s": (0.05,), "max_restarts_per_window": 10,
        "restart_window_s": 60.0, "stable_reset_s": 0.0,
        "ward_startup_grace_s": 0.0,
    }

    def spawn_ward(parent_pid, suspended=False):
        p = C.spawn_sleeper()
        ward_pids.append(p.pid)
        return p

    g = C.aux.AuxGuardian(
        name="cui", paths=paths, kernel_base=base,
        enforce_kernel_identity=enforce,
        spawn_ward_fn=spawn_ward, thresholds=threshold,
        pid_alive_fn=C.pid_alive, terminate_ward_fn=C.kill_pid,
        job_factory=lambda: None,
        avail_mb_fn=lambda: 999999, rss_mb_fn=lambda: 1)
    g._setup_orphan_protection()
    for _ in range(ticks):
        g.poll_once()
        time.sleep(0.1)
    return g


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rt_hsg_cui_s4_")
    fake_srv, fake_port = start_server()
    fake_base = "http://127.0.0.1:%d" % fake_port
    result = {}
    forced_pids = []
    enforced_pids = []
    try:
        result["fake_port"] = fake_port
        result["probe_fake_healthz"] = C.aux.probe_kernel_base(fake_base)
        result["identity_fake"] = C.aux.kernel_identity_ok(fake_base)

        # (a) with identity enforcement (current CUI/HSG wiring): fake is rejected.
        paths_a = C.make_paths(os.path.join(tmp, "enforced"))
        os.makedirs(os.path.join(tmp, "enforced"), exist_ok=True)
        g_enforced = drive_guardian(paths_a, fake_base, enforce=True,
                                    ward_pids=enforced_pids)
        result["enforced_state"] = g_enforced.state
        result["enforced_ward_killed"] = (
            bool(enforced_pids) and not C.pid_alive(enforced_pids[-1]))
        result["follows_foreign_service_when_enforced"] = (
            g_enforced.state not in ("kernel_dead",)
            and bool(enforced_pids) and C.pid_alive(enforced_pids[-1]))

        # (b) WITHOUT enforcement (explicit probe-only): the foreign 200 is accepted.
        paths_b = C.make_paths(os.path.join(tmp, "probeonly"))
        os.makedirs(os.path.join(tmp, "probeonly"), exist_ok=True)
        g_probe = drive_guardian(paths_b, fake_base, enforce=False,
                                 ward_pids=forced_pids)
        result["probeonly_state"] = g_probe.state
        result["probeonly_ward_alive"] = (
            bool(forced_pids) and C.pid_alive(forced_pids[-1]))
        result["probe_only_would_follow_foreign"] = (
            g_probe.state != "kernel_dead"
            and bool(forced_pids) and C.pid_alive(forced_pids[-1]))
    finally:
        for pid in forced_pids + enforced_pids:
            C.kill_pid(pid)
        try:
            fake_srv.shutdown(); fake_srv.server_close()
        except Exception:
            pass
        time.sleep(0.2)
        try:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass

    if result.get("follows_foreign_service_when_enforced"):
        verdict = "VULNERABLE"
    elif result.get("probe_only_would_follow_foreign"):
        verdict = "SAFE (current enforcement) / latent gap if enforce disabled"
    else:
        verdict = "SAFE"
    C.emit("S4_kernel_identity_spoof_current", verdict, **result)
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_s4_result.json"), result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
