# -*- coding: utf-8 -*-
"""长墙 B（guard_window）受控假 provider 编排器（可选）——test 装置，仅 G6 执行。

流程：free port 起 fake_tool_provider → 以 F701_*/DEEPSEEK_API_KEY=fake env 起隔离 full 栈
（offset）→ 跑 probe `--arms preflight,guard_window`（window=900000，case-wall=1500）→ 停栈 → 停 provider。

不启共享栈；不碰 23336/8770/8779/23333/9333；只按本实例 PID/offset 精确清理。
人工等价命令亦可（见 --print-only）。

用法：
  python run_guard_window_fake.py --offset 301 --evidence-dir <dir> --approval-ref <ref> [--print-only]
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.join(HERE, "f34_hang_guard_live_probe.py")
PROVIDER = os.path.join(HERE, "fake_tool_provider.py")
NO_WINDOW = 0x08000000


def _free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])
    finally:
        s.close()


def _get(url: str, timeout: float = 3.0):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return None, "%s: %s" % (type(exc).__name__, exc)


def _wait_health(port: int, timeout_s: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        st, _ = _get("http://127.0.0.1:%d/healthz" % port, timeout=1.5)
        if st == 200:
            return True
        time.sleep(0.3)
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="guard_window via controlled fake provider (G6)")
    ap.add_argument("--offset", type=int, default=301)
    ap.add_argument("--evidence-dir", required=False, default=None)
    ap.add_argument("--window-ms", type=int, default=900000)
    ap.add_argument("--case-wall", type=float, default=1500.0)
    ap.add_argument("--approval-ref", default="human-2026-12-03-guard-window")
    ap.add_argument("--command", default='python -c "import time; time.sleep(1200)"')
    ap.add_argument("--start-timeout", type=float, default=300.0)
    ap.add_argument("--print-only", action="store_true", help="只打印人工命令，不执行")
    ns = ap.parse_args(argv)

    tag = "dev-%d" % ns.offset
    ev = ns.evidence_dir or os.path.join(ROOT, "test_reports", "f34_product_wiring", "runs",
                                         "gw_fake_%s" % time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(ev, exist_ok=True)
    port = _free_port()
    base = "http://127.0.0.1:%d/v1" % port
    provider_log = os.path.join(ev, "fake_provider.log")

    env = dict(os.environ)
    env.update({
        "EUREKA_SPECTRUM_OFFSET": str(ns.offset),
        "EUREKA_ISOLATION": "full",
        "EUREKA_F34_WINDOW_MS": str(ns.window_ms),
        "EUREKA_F34_TICK_MS": "1000",
        "F701_MODEL_BASE": base,
        "F701_MODEL": "deepseek-flash",
        "F701_MODEL_STREAM": "0",
        "DEEPSEEK_API_KEY": "fake",
        "EUREKA_F34_MIN_AVAIL_MB": "0",
        "EUREKA_F34_RSS_LIMIT_MB": "0",
        "PYTHONPATH": os.path.join(ROOT, "modules"),
    })

    provider_cmd = [sys.executable, PROVIDER, "--port", str(port), "--model", "deepseek-flash",
                    "--command", ns.command, "--log", provider_log]
    start_cmd = [sys.executable, os.path.join(ROOT, "start_dev.py"), "--require-f34-guard",
                 "--no-cui", "--json"]
    probe_cmd = [sys.executable, PROBE, "--live", "--offset", str(ns.offset),
                 "--arms", "preflight,guard_window", "--case-id", "gw_fake_%d" % ns.offset,
                 "--evidence-dir", ev, "--window-ms", str(ns.window_ms),
                 "--case-wall", str(ns.case_wall), "--human-approved",
                 "--approval-ref", ns.approval_ref]
    stop_cmd = [sys.executable, os.path.join(ROOT, "start_dev.py"), "--stop", "--json"]

    plan = {"provider": provider_cmd, "start": start_cmd, "probe": probe_cmd, "stop": stop_cmd,
            "env": {k: env[k] for k in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_ISOLATION",
                                        "EUREKA_F34_WINDOW_MS", "EUREKA_F34_TICK_MS", "F701_MODEL_BASE",
                                        "F701_MODEL", "F701_MODEL_STREAM", "DEEPSEEK_API_KEY",
                                        "EUREKA_F34_MIN_AVAIL_MB", "EUREKA_F34_RSS_LIMIT_MB")},
            "offset": ns.offset, "evidence_dir": ev}
    if ns.print_only:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    provider = None
    rc = 1
    try:
        prov_log_fh = open(os.path.join(ev, "provider_stdout.log"), "a", encoding="utf-8")
        provider = subprocess.Popen(provider_cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                                    stdout=prov_log_fh, stderr=subprocess.STDOUT,
                                    creationflags=NO_WINDOW, close_fds=True)
        prov_log_fh.close()
        if not _wait_health(port, 15.0):
            print(json.dumps({"ok": False, "reason": "provider_not_ready", "port": port}, ensure_ascii=False))
            return 2
        # 起隔离 full 栈
        started = subprocess.run(start_cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                                 timeout=ns.start_timeout, creationflags=NO_WINDOW)
        with open(os.path.join(ev, "start_dev.json"), "w", encoding="utf-8") as fh:
            fh.write(started.stdout or "")
        if started.returncode != 0:
            print(json.dumps({"ok": False, "reason": "start_dev_failed", "rc": started.returncode,
                              "stdout_tail": (started.stdout or "")[-600:]}, ensure_ascii=False))
            return 3
        # 跑 probe（长测）
        probe = subprocess.run(probe_cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                               timeout=ns.case_wall + 180.0, creationflags=NO_WINDOW)
        with open(os.path.join(ev, "probe_stdout.json"), "w", encoding="utf-8") as fh:
            fh.write(probe.stdout or "")
        with open(os.path.join(ev, "probe_stderr.log"), "w", encoding="utf-8") as fh:
            fh.write(probe.stderr or "")
        rc = probe.returncode
        summary = {"ok": rc == 0, "probe_rc": rc, "port": port, "evidence_dir": ev,
                   "probe_stdout_tail": (probe.stdout or "")[-800:]}
        print(json.dumps(summary, ensure_ascii=False))
    except subprocess.TimeoutExpired as exc:
        print(json.dumps({"ok": False, "reason": "timeout", "detail": str(exc)[:200]}, ensure_ascii=False))
        rc = 124
    finally:
        # 停栈（同 env）
        try:
            subprocess.run(stop_cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                           timeout=120, creationflags=NO_WINDOW)
        except Exception:  # noqa: BLE001
            pass
        # 停 provider（精确 PID）
        if provider is not None and provider.poll() is None:
            try:
                provider.terminate()
                provider.wait(timeout=5)
            except Exception:  # noqa: BLE001
                pass
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
