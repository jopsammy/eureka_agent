"""执行面入口（A0-EXEC）：gateway + exec router + N 个真进程分片。

用法：
    python "modules/模块i_EurekaProkaryon/session/server.py" --host 127.0.0.1 --port 23336 [--config cfg.json]

若未提供 `EUREKA_GATEWAY_WRITE_URL`，本入口会在**本进程**启动真相面写通道网关
（`event.WriteGateway`，127.0.0.1 临时端口 + token），随后主进程作为 exec router，
按 pool 配置拉起 `aep.shard_worker` 子进程。事件面不可用 → 除 `/healthz`（503）外全 503。
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import uuid

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
for _path in (_HERE, _AEP_DIR, _REPO_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig, load_json_config  # noqa: E402
from errors import EventPlaneUnavailable  # noqa: E402
from event_port import ENV_GATEWAY_WRITE_URL, ENV_WRITE_TOKEN, load_event_port  # noqa: E402
from guards import assert_no_local_sqlite_write  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from router import RouterService  # noqa: E402

from controller import AepController  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


def _start_inline_gateway(db_path: str | None, token: str | None):
    from modules.模块i_EurekaProkaryon.event import WriteGateway

    path = db_path or os.path.join(tempfile.gettempdir(),
                                   f"eureka_prokaryon_{os.getpid()}_{uuid.uuid4().hex[:8]}.db")
    gateway = WriteGateway(path, token=token)
    gateway.start()
    return gateway, True


def build_runtime(config: ExecConfig, json_data: dict | None = None):
    """返回 (app, router, pool, gateway_or_none)。事件面不可用 → not_ready app。"""
    assert_no_local_sqlite_write()
    pool_config = PoolConfig.from_env(json_data=json_data)
    url = os.environ.get(ENV_GATEWAY_WRITE_URL, "")
    token = os.environ.get(ENV_WRITE_TOKEN, "")
    gateway = None
    owns_gateway = False
    if not url or not token:
        token = token or f"tok-{uuid.uuid4().hex}"
        db_path = (json_data or {}).get("db_path") or os.environ.get("EUREKA_TRUTH_DB")
        try:
            gateway, owns_gateway = _start_inline_gateway(db_path, token)
        except Exception as exc:  # noqa: BLE001
            reason = f"真相面网关不可用: {type(exc).__name__}: {exc}"
            return ExecutionApp(config=config, not_ready_reason=reason), None, None, None
        url = gateway.write_url
        os.environ[ENV_GATEWAY_WRITE_URL] = url
        os.environ[ENV_WRITE_TOKEN] = token
    try:
        port = load_event_port()
    except EventPlaneUnavailable as exc:
        if owns_gateway and gateway is not None:
            gateway.stop()
        return ExecutionApp(config=config, not_ready_reason=str(exc)), None, None, None

    pool = Pool(pool_config, manage_processes=True, gateway_url=url, write_token=token,
                spawn_timeout_s=25.0)
    controller = AepController(port, executor_id="exec", pool=pool,
                               lease_ttl_ms=config.lease_ttl_ms)
    router = RouterService(pool=pool, port=port, config=config, controller=controller)
    app = ExecutionApp(service=router, controller=controller, pool=pool, config=config)
    app._gateway = gateway  # type: ignore[attr-defined]
    app._owns_gateway = owns_gateway  # type: ignore[attr-defined]
    return app, router, pool, gateway


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="eureka prokaryon A0 执行面（gateway + exec + shards）")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--config", default=os.environ.get("EUREKA_EXEC_CONFIG"))
    parser.add_argument("--db", default=os.environ.get("EUREKA_TRUTH_DB"))
    parser.add_argument("--write-token", default=os.environ.get(ENV_WRITE_TOKEN))
    args = parser.parse_args(argv)

    json_data = load_json_config(args.config)
    if args.db:
        json_data["db_path"] = args.db
    config = ExecConfig.from_env(json_data=json_data)
    if args.host:
        config.host = args.host
    if args.port is not None:
        config.port = args.port
    if args.write_token:
        os.environ[ENV_WRITE_TOKEN] = args.write_token

    app, router, pool, gateway = build_runtime(config, json_data)
    server = make_server(app, config.host, config.port)
    config.port = int(server.server_address[1])
    state = "ready" if app.not_ready_reason is None else f"not-ready({app.not_ready_reason})"
    shards = 0 if pool is None else len(pool.shards)
    print(f"[exec] listening http://{config.host}:{config.port} shards={shards} state={state}",
          flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        app.stop()
        server.shutdown()
        server.server_close()
        if gateway is not None:
            try:
                gateway.stop()
            except Exception:  # noqa: BLE001
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
