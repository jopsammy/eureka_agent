"""AEP 执行分片（独立 OS 子进程）。

拉起方式（主进程 `aep/pool.py`）：``python -m aep.shard_worker --shard-id shard-N``
（cwd = 模块根；`127.0.0.1:0` 随机端口，无窗）。就绪后向 stdout 打一行 JSON：

    {"event":"ready","shard_id":"shard-1","pid":12345,"port":51234}

职责：持有分配给它的 session、运行 turn、经 gateway 追加事实（带 fencing token）。
账本与 lease 全部经 `session/event_port.py` → gateway（本进程不打开 DB）。
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import threading
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_SESSION_DIR = os.path.join(_MODULE_DIR, "session")
for _path in (_HERE, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from event_port import load_event_port  # noqa: E402
from execution import ExecutionService  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from model_runner import ModelRunner  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

LEGACY_MODEL_MODES = ("legacy", "off", "0", "none", "disabled")
ENV_PROVIDER_CONTRACT = "EUREKA_PROVIDER_CONTRACT"
ENV_MODEL_REF = "EUREKA_MODEL_REF"
DEFAULT_MODEL_REF = "deepseek/deepseek-v4-flash"


def _emit_runner_startup(runner: ModelRunner | None, *, model_ref: str | None,
                         skipped: bool) -> None:
    """启动日志（stderr 单行 JSON）：只打 provider/model/model_ref/base_url/skipped。

    **绝不打 key**：不读取 ``runner._api_key``，也不序列化任何 env。
    """
    payload = {
        "event": "model_runner",
        "provider": (getattr(runner, "provider", "") or None) if runner else None,
        "model": getattr(runner, "model", None) if runner else None,
        "model_ref": model_ref,
        "base_url": getattr(runner, "base_url", None) if runner else None,
        "skipped": bool(skipped),
    }
    sys.stderr.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stderr.flush()


def build_runner(env: dict | None = None) -> ModelRunner | None:
    """``EUREKA_MODEL_RUNNER`` 默认 ``active``（生产）；``legacy`` 仅供生命周期测试。

    ``EUREKA_PROVIDER_CONTRACT`` 存在 → 走显式 provider 契约
    （``EUREKA_MODEL_REF`` 缺省 ``deepseek/deepseek-v4-flash``）；
    否则原 ``from_env`` 路径逐字不变。
    """
    import os

    env = dict(os.environ if env is None else env)
    mode = str(env.get("EUREKA_MODEL_RUNNER", "active")).strip().lower()
    if mode in LEGACY_MODEL_MODES:
        return None
    contract_path = str(env.get(ENV_PROVIDER_CONTRACT) or "").strip()
    if contract_path:
        model_ref = str(env.get(ENV_MODEL_REF) or "").strip() or DEFAULT_MODEL_REF
        runner = ModelRunner.from_provider_contract(contract_path, model_ref, env)
        _emit_runner_startup(runner, model_ref=model_ref, skipped=False)
        return runner
    runner = ModelRunner.from_env(env)
    _emit_runner_startup(runner, model_ref=None, skipped=True)
    return runner


def build_runtime(shard_id: str, config: ExecConfig, runner: ModelRunner | None = None):
    port = load_event_port()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False, shard_ids=[shard_id])
    controller = AepController(port, executor_id="exec", pool=pool,
                               lease_ttl_ms=config.lease_ttl_ms)
    service = ExecutionService(port=port, pool=pool, controller=controller, config=config,
                              runner=runner)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config,
                       role="shard")
    return app, pool, service


def _health_ok(port: int, timeout_s: float = 0.5) -> bool:
    import http.client

    conn = None
    try:
        conn = http.client.HTTPConnection("127.0.0.1", int(port), timeout=timeout_s)
        conn.request("GET", "/healthz", headers={"Connection": "close"})
        response = conn.getresponse()
        response.read()
        return 200 <= int(response.status) < 300
    except Exception:  # noqa: BLE001 - 探测失败 = 尚未可服务
        return False
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="eureka prokaryon AEP shard worker")
    parser.add_argument("--shard-id", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args(argv)

    config = ExecConfig.from_env()
    config.host = args.host
    config.port = int(args.port)
    config.aep_control = False
    if not config.instance_id or config.instance_id.startswith("inst-"):
        config.instance_id = f"{args.shard_id}-{os.getpid()}"

    app, pool, service = build_runtime(args.shard_id, config, build_runner())
    server = make_server(app, config.host, config.port)
    actual_port = int(server.server_address[1])
    config.port = actual_port
    pool.set_local_port(args.shard_id, actual_port)

    stop_event = threading.Event()

    def _stop(_signum=None, _frame=None):
        stop_event.set()

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, _stop)
        except (ValueError, OSError):  # pragma: no cover - 非主线程/平台差异
            pass

    # 先起服务线程，再自检 /healthz：只有**真正可服务**才向父进程报 ready
    # （旧实现先打印 ready 再起线程，父进程会把启动竞态记成 SHARD_DOWN）。
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                              name=f"shard-{args.shard_id}", daemon=True)
    thread.start()
    deadline = time.monotonic() + 10.0
    while not _health_ok(actual_port):
        if time.monotonic() >= deadline:
            print(json.dumps({"event": "not_ready", "shard_id": args.shard_id,
                              "pid": os.getpid(), "port": actual_port}), flush=True)
            app.stop()
            server.shutdown()
            server.server_close()
            return 3
        time.sleep(0.02)

    print(json.dumps({"event": "ready", "shard_id": args.shard_id,
                      "pid": os.getpid(), "port": actual_port}), flush=True)

    try:
        while not stop_event.wait(0.2):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        app.stop()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
