"""测试/冒烟共用装配（真实 gateway + 真进程分片 + exec router）。

仅测试使用；不属于产品启动路径（产品入口 = `session/server.py`）。
"""

from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
for _path in (_HERE, _AEP_DIR, _REPO_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from event_port import load_event_port  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService  # noqa: E402

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def start_gateway(db_path: str, token: str | None = None):
    from modules.模块i_EurekaProkaryon.event import WriteGateway

    token = token or f"tok-{uuid.uuid4().hex}"
    gateway = WriteGateway(db_path, token=token)
    gateway.start()
    return gateway, token


def start_exec(*, gateway_url: str, token: str, shards: int = 2, mode: str = "fixed",
               min_shards: int | None = None, max_shards: int | None = None,
               target_sessions_per_shard: int = 16, target_shards: int | None = None,
               turn_steps: int = 1000, turn_step_ms: int = 20,
               scale_cooldown_ms: int = 0, worker_env: dict | None = None) -> dict:
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": str(turn_steps),
        "EUREKA_TURN_STEP_MS": str(turn_step_ms),
        "EUREKA_AEP_CONTROL": "1",
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": f"test-exec-{os.getpid()}",
    })
    cfg.port = 0
    if mode == "fixed":
        pool_cfg = PoolConfig(mode="fixed", min_shards=shards, max_shards=shards)
    else:
        pool_cfg = PoolConfig(mode=mode, min_shards=min_shards or 1,
                              max_shards=max_shards or shards,
                              target_sessions_per_shard=target_sessions_per_shard,
                              target_shards=target_shards if target_shards is not None else shards,
                              scale_cooldown_ms=scale_cooldown_ms,
                              scale_deadband_pct=0.0)
    worker_env_final = {"EUREKA_TURN_STEPS": str(turn_steps),
                        "EUREKA_TURN_STEP_MS": str(turn_step_ms),
                        # 生命周期 / AEP 回归默认走合成事实路径；模型面测试显式覆盖为 active。
                        "EUREKA_MODEL_RUNNER": "legacy"}
    worker_env_final.update(worker_env or {})
    pool = Pool(pool_cfg, manage_processes=True, gateway_url=gateway_url,
                write_token=token, spawn_timeout_s=25.0, worker_env=worker_env_final)
    port = load_event_port(env={"EUREKA_GATEWAY_WRITE_URL": gateway_url,
                               "EUREKA_PROKARYON_WRITE_TOKEN": token})
    controller = AepController(port, executor_id="exec", pool=pool,
                               lease_ttl_ms=cfg.lease_ttl_ms)
    router = RouterService(pool=pool, port=port, config=cfg, controller=controller)
    app = ExecutionApp(service=router, controller=controller, pool=pool, config=cfg)
    server = make_server(app, "127.0.0.1", 0)
    cfg.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02},
                              daemon=True)
    thread.start()
    return {
        "config": cfg, "pool": pool, "port": port, "controller": controller,
        "router": router, "app": app, "server": server, "thread": thread,
        "host": "127.0.0.1", "http_port": cfg.port, "gateway_url": gateway_url,
        "token": token,
    }


def stop_exec(stack: dict) -> None:
    app = stack.get("app")
    server = stack.get("server")
    thread = stack.get("thread")
    try:
        if app is not None:
            app.stop()
    except Exception:  # noqa: BLE001
        pass
    try:
        if server is not None:
            server.shutdown()
            server.server_close()
    except Exception:  # noqa: BLE001
        pass
    if thread is not None:
        thread.join(timeout=5)
    port = stack.get("port")
    if port is not None:
        try:
            port.close()
        except Exception:  # noqa: BLE001
            pass


def http(host: str, port: int, method: str, path: str, body=None, timeout: float = 8.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://{host}:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        return int(exc.code), payload if isinstance(payload, dict) else {}


def wait(predicate, timeout: float = 5.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        return code.value == STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def temp_db(name: str) -> str:
    base = Path(os.environ.get("TEMP", os.getcwd()))
    return str(base / f"{name}_{os.getpid()}_{uuid.uuid4().hex[:8]}.db")
