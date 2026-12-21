# -*- coding: utf-8 -*-
"""HSG（Homura-s-gun 星轨）独立守护 launcher（2026-12-04）。

把模块13 的 HSG HTTP 服务（``ui/serve.py``）从「实例内临时进程」升级为
**共享 detached 守护 + ward**，守护策略由 ``u0_aux_guardian.AuxGuardian`` 提供
（核跟随 / 无孤儿 / 单实例 / 有界重启），本文件只注入 HSG 的具体语义：

- ward = ``python <serve.py> --port <p> --bridge-url <url> [--parent-pid <pid>]``；
- 端口单点 = ``guardian_config.hsg_port()``（env ``EUREKA_HSG_PORT``，缺省 8779）；
- 健康 = ``GET /api/summary`` 2xx；上游一致性 = ``GET /api/hsg/snapshot`` 的
  ``bridge_url`` 端口与期望桥口一致（不可判定按 adopt，明确不一致按 unavailable，
  绝不劫持他人 HSG）；
- ``--status`` / ``--stop`` / ``--restart`` / ``--foreground`` + 缺省 detached 拉起。
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, Mapping, Optional
from urllib.parse import urlsplit

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)

try:
    from . import guardian_config as _gc
    from . import u0_aux_guardian as _aux
except ImportError:  # pragma: no cover
    import guardian_config as _gc  # type: ignore
    import u0_aux_guardian as _aux  # type: ignore

SERVE_PY = os.path.join(
    _ROOT, "modules", "模块13_Homura-s-gun锚点契约", "ui", "serve.py")
GUARD_MARKER = "u0_hsg_standalone"
DEFAULT_BRIDGE_URL = "http://127.0.0.1:8770"
BRIDGE_URL_ENV = "EUREKA_HSG_BRIDGE_URL"
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_CREATE_SUSPENDED = 0x00000004 if os.name == "nt" else 0


def _open_url(url: str, timeout_s: float) -> Any:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(
        url, method="GET", headers={"Accept": "application/json"})
    return opener.open(req, timeout=timeout_s)


def _read_body(resp: Any) -> Optional[bytes]:
    try:
        return resp.read()
    except Exception:  # noqa: BLE001
        return None


def _close_quietly(resp: Any) -> None:
    try:
        resp.close()
    except Exception:  # noqa: BLE001
        pass


def build_ward_argv(port: int, bridge_url: str,
                    parent_pid: Optional[int],
                    python: Optional[str] = None) -> list:
    argv = [python or sys.executable, SERVE_PY,
            "--port", str(int(port)), "--bridge-url", str(bridge_url)]
    if parent_pid:
        argv += ["--parent-pid", str(int(parent_pid))]
    return argv


def hsg_health_ok(port: int, timeout_s: float = 2.0) -> bool:
    url = "http://127.0.0.1:%d/api/summary" % int(port)
    try:
        resp = _open_url(url, timeout_s)
    except Exception:  # noqa: BLE001
        return False
    try:
        status = int(getattr(resp, "status", 0)
                     or getattr(resp, "code", 0) or 0)
        return 200 <= status < 300
    except Exception:  # noqa: BLE001
        return False
    finally:
        _close_quietly(resp)


def _parse_bridge_port(raw: Any) -> Optional[int]:
    if not isinstance(raw, str) or not raw:
        return None
    try:
        parsed = urlsplit(raw)
        port = parsed.port
    except (ValueError, TypeError):
        return None
    return int(port) if port else None


def _extract_bridge_url(data: Any) -> Any:
    if not isinstance(data, dict):
        return None
    raw = data.get("bridge_url")
    if raw is not None:
        return raw
    nested = data.get("data")
    if isinstance(nested, dict):
        return nested.get("bridge_url")
    return None


def hsg_upstream_bridge_port(port: int,
                             timeout_s: float = 2.0) -> Optional[int]:
    url = "http://127.0.0.1:%d/api/hsg/snapshot" % int(port)
    body: Optional[bytes] = None
    try:
        resp = _open_url(url, timeout_s)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read()
        except Exception:  # noqa: BLE001
            body = None
    except Exception:  # noqa: BLE001
        return None
    else:
        body = _read_body(resp)
        _close_quietly(resp)
    if not body:
        return None
    try:
        text = body.decode("utf-8") if isinstance(body, (bytes, bytearray)) else str(body)
        data = json.loads(text)
    except (ValueError, UnicodeDecodeError):
        return None
    return _parse_bridge_port(_extract_bridge_url(data))


def classify_hsg_port(*, health_ok: bool, port_listening: bool,
                      upstream_port: Optional[int],
                      expected_bridge_port: Optional[int]) -> str:
    if health_ok:
        if upstream_port is None or upstream_port == expected_bridge_port:
            return "adopt"
        return "unavailable"
    if port_listening:
        return "unavailable"
    return "spawn"


def port_listening(port: int, timeout_s: float = 0.3) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", int(port)),
                                      timeout=timeout_s):
            return True
    except OSError:
        return False


def find_port_owner_pid(port: int) -> Optional[int]:
    target = int(port)
    try:
        import psutil  # type: ignore

        for conn in psutil.net_connections(kind="inet"):
            laddr = getattr(conn, "laddr", None)
            if laddr is not None and laddr.port == target and conn.pid:
                return int(conn.pid)
    except Exception:  # noqa: BLE001
        pass
    try:
        kwargs: Dict[str, Any] = {
            "capture_output": True, "text": True, "timeout": 5}
        if os.name == "nt":
            kwargs["creationflags"] = _NO_WINDOW
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], **kwargs)
        for line in (out.stdout or "").splitlines():
            parts = line.split()
            if len(parts) < 5 or parts[0].upper() != "TCP":
                continue
            local = parts[1]
            if local.rsplit(":", 1)[-1] != str(target):
                continue
            try:
                return int(parts[-1])
            except (TypeError, ValueError):
                continue
    except Exception:  # noqa: BLE001
        pass
    return None


def hsg_status_path(port: int) -> str:
    return _gc.hsg_state_path(port)


def _bridge_port_from_url(bridge_url: Optional[str]) -> Optional[int]:
    return _parse_bridge_port(bridge_url)


def _classify_now(port: int, expected_bridge_port: Optional[int]) -> str:
    healthy = hsg_health_ok(port)
    listening = False if healthy else port_listening(port)
    upstream = hsg_upstream_bridge_port(port) if healthy else None
    return classify_hsg_port(
        health_ok=healthy,
        port_listening=listening,
        upstream_port=upstream,
        expected_bridge_port=expected_bridge_port,
    )


def _build_ward_env(base_env: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    env = {str(k): str(v) for k, v in dict(
        base_env if base_env is not None else os.environ).items()}
    env.pop("DEEPSEEK_API_KEY", None)
    env["PYTHONPATH"] = _MODULES_DIR
    env.setdefault("EUREKA_PROJECT_ROOT", _ROOT)
    env["PYTHONUTF8"] = "1"
    return env


def _resolve_bridge_url(explicit: Optional[str] = None,
                        env: Optional[Mapping[str, Any]] = None) -> str:
    if explicit:
        return str(explicit)
    src = env if env is not None else os.environ
    return str(src.get(BRIDGE_URL_ENV) or DEFAULT_BRIDGE_URL)


def build_guardian(*, port: int, bridge_url: str,
                   kernel_url: Optional[str],
                   paths: Optional[_aux.AuxGuardPaths] = None,
                   log_fn: Optional[Callable[[str, str], None]] = None,
                   job_factory: Optional[Callable[[], Any]] = None,
                   poll_interval: Optional[float] = None,
                   miss_threshold: Optional[int] = None) -> "_aux.AuxGuardian":
    if paths is None:
        paths = _aux.AuxGuardPaths.from_name("hsg")
    expected_bridge_port = _bridge_port_from_url(bridge_url)
    ward_env = _build_ward_env()

    def _spawn_ward(parent_pid: Optional[int], suspended: bool = False) -> Any:
        argv = build_ward_argv(port, bridge_url, parent_pid)
        for path in (paths.ward_stdout, paths.ward_stderr):
            parent = os.path.dirname(os.path.abspath(path))
            if parent:
                os.makedirs(parent, exist_ok=True)
        out = open(paths.ward_stdout, "a", encoding="utf-8")
        err = open(paths.ward_stderr, "a", encoding="utf-8")
        try:
            return subprocess.Popen(
                argv,
                cwd=_ROOT,
                env=ward_env,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                creationflags=_NO_WINDOW | (_CREATE_SUSPENDED if suspended else 0),
                close_fds=True,
            )
        finally:
            out.close()
            err.close()

    def _ward_health() -> bool:
        return _classify_now(port, expected_bridge_port) == "adopt"

    def _ward_conflict() -> bool:
        return _classify_now(port, expected_bridge_port) == "unavailable"

    thresholds = _gc.aux_thresholds("hsg")
    if poll_interval is not None:
        thresholds["poll_interval_s"] = float(poll_interval)
    if miss_threshold is not None:
        thresholds["miss_threshold"] = int(miss_threshold)

    return _aux.AuxGuardian(
        name="hsg",
        paths=paths,
        kernel_base=kernel_url,
        spawn_ward_fn=_spawn_ward,
        ward_health_fn=_ward_health,
        ward_conflict_fn=_ward_conflict,
        adopt_pid_fn=lambda: find_port_owner_pid(port),
        terminate_ward_fn=lambda pid: _aux.stop_pid(pid, tree=True),
        thresholds=thresholds,
        job_factory=job_factory,
        log_fn=log_fn,
        backend="hsg",
        ward_port=int(port),
        ward_marker="serve.py",
        enforce_kernel_identity=True,
        kernel_backend=os.environ.get("EUREKA_KERNEL_BACKEND", ""),
        lease_port_fn=lambda: (_aux.read_lease_actual_port()
                               if os.environ.get("EUREKA_KERNEL_BACKEND", "").lower() == "opencode"
                               else None),
    )


def _build_guard_command(port: int, bridge_url: str,
                         kernel_url: Optional[str],
                         poll_interval: Optional[float] = None,
                         miss_threshold: Optional[int] = None) -> list:
    cmd = [sys.executable, "-m", "模块0_核适配层.u0_hsg_standalone",
           "--foreground", "--port", str(int(port)),
           "--bridge-url", str(bridge_url)]
    if kernel_url:
        cmd += ["--kernel-url", str(kernel_url)]
    if poll_interval is not None:
        cmd += ["--poll-interval", str(poll_interval)]
    if miss_threshold is not None:
        cmd += ["--miss-threshold", str(miss_threshold)]
    return cmd


def launch_guardian(*, port: Optional[int] = None,
                    bridge_url: Optional[str] = None,
                    kernel_url: Optional[str] = None,
                    force: bool = False,
                    wait_ready_s: float = 0.0,
                    paths: Optional[_aux.AuxGuardPaths] = None,
                    popen_factory: Optional[Callable[..., Any]] = None,
                    poll_interval: Optional[float] = None,
                    miss_threshold: Optional[int] = None) -> Dict[str, Any]:
    env = os.environ
    if port is None:
        port = _gc.hsg_port(env)
    if bridge_url is None:
        bridge_url = _resolve_bridge_url(None, env)
    resolved_kernel = _aux.resolve_kernel_base(env, kernel_url)
    if paths is None:
        paths = _aux.AuxGuardPaths.from_name("hsg", env=env)
    command = _build_guard_command(port, bridge_url, resolved_kernel,
                                   poll_interval=poll_interval,
                                   miss_threshold=miss_threshold)
    return _aux.launch_detached(
        paths=paths,
        guard_command=command,
        guard_marker=GUARD_MARKER,
        force=force,
        wait_ready_s=wait_ready_s,
        popen_factory=popen_factory,
    )


def _resolve_paths(paths: Optional[_aux.AuxGuardPaths]) -> "_aux.AuxGuardPaths":
    return paths if paths is not None else _aux.AuxGuardPaths.from_name("hsg")


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(prog="u0_hsg_standalone")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--restart", action="store_true")
    parser.add_argument("--foreground", action="store_true")
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--bridge-url", default=None)
    parser.add_argument("--kernel-url", default=None)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--wait-ready", type=float, default=0.0)
    parser.add_argument("--poll-interval", type=float, default=None)
    parser.add_argument("--miss-threshold", type=int, default=None)
    args = parser.parse_args(argv)

    port = args.port if args.port is not None else _gc.hsg_port()
    bridge_url = _resolve_bridge_url(args.bridge_url)
    kernel_url = _aux.resolve_kernel_base(os.environ, args.kernel_url)
    paths = _resolve_paths(None)

    if args.status:
        print(json.dumps(_aux.status_report(paths), ensure_ascii=False))
        return 0

    if args.stop:
        report = _aux.stop_flow(paths, guard_marker=GUARD_MARKER, ward_marker="serve.py")
        print(json.dumps(report, ensure_ascii=False))
        return 0

    if args.foreground:
        guardian = build_guardian(
            port=port, bridge_url=bridge_url, kernel_url=kernel_url,
            paths=paths, poll_interval=args.poll_interval,
            miss_threshold=args.miss_threshold)
        return guardian.run()

    if args.restart:
        _aux.stop_flow(paths, guard_marker=GUARD_MARKER, ward_marker="serve.py")

    result = launch_guardian(
        port=port, bridge_url=bridge_url, kernel_url=args.kernel_url,
        force=args.force, wait_ready_s=args.wait_ready, paths=paths,
        poll_interval=args.poll_interval,
        miss_threshold=args.miss_threshold)
    print(json.dumps(result, ensure_ascii=False))
    if result.get("launched"):
        return 0
    reason = result.get("reason")
    if reason == "already_running":
        return 3
    if reason == "launch_in_progress":
        return 4
    return 2


if __name__ == "__main__":
    sys.exit(main())
