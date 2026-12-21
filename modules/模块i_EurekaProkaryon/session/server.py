"""执行面入口（A0-EXEC）：gateway + exec router + N 个真进程分片。

用法：
    python "modules/模块i_EurekaProkaryon/session/server.py" --host 127.0.0.1 --port 23336 [--config cfg.json]

若未提供 `EUREKA_GATEWAY_WRITE_URL`，本入口会在**本进程**启动真相面写通道网关
（`event.WriteGateway`，127.0.0.1 临时端口 + token），随后主进程作为 exec router，
按 pool 配置拉起 `aep.shard_worker` 子进程。事件面不可用 → 除 `/healthz`（503）外全 503。
"""

from __future__ import annotations

import argparse
import atexit
import logging
import logging.handlers
import os
import signal
import sys
import tempfile
import threading
import uuid

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
for _path in (_HERE, _AEP_DIR, _REPO_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig, load_json_config  # noqa: E402
from errors import EventPlaneUnavailable, ExecutionError  # noqa: E402
from event_port import ENV_GATEWAY_WRITE_URL, ENV_WRITE_TOKEN, load_event_port  # noqa: E402
from guards import assert_no_local_sqlite_write  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from activation import record_process_start  # noqa: E402
from router import RouterService  # noqa: E402

from autoscaler import Autoscaler  # noqa: E402
from controller import AepController  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from settings import SettingsService, default_settings_path  # noqa: E402

try:  # f46 P4：启动日志（导入失败不得阻断启动）
    from system_env_hint import log_startup_hint  # noqa: E402
except Exception:  # noqa: BLE001
    try:
        from .system_env_hint import log_startup_hint  # noqa: E402
    except Exception:  # noqa: BLE001

        def log_startup_hint(logger, config):  # noqa: D401 - 降级空实现
            return None


# F6（2026-11-23）：核进程自带日志框架 + RotatingFileHandler，落
# `<db_dir>/logs/kernel.log`（默认 8MB × 3；env 可覆盖）。stdout 打印保持原样
# （不改变既有可观察性；guardian 的 stdout/stderr 重定向继续有效）。
KERNEL_LOG_PATH_ENV = "EUREKA_KERNEL_LOG_PATH"
KERNEL_LOG_MAX_BYTES_ENV = "EUREKA_KERNEL_LOG_MAX_BYTES"
KERNEL_LOG_BACKUP_COUNT_ENV = "EUREKA_KERNEL_LOG_BACKUP_COUNT"
KERNEL_LOG_DEFAULT_MAX_BYTES = 8 * 1024 * 1024
KERNEL_LOG_DEFAULT_BACKUP_COUNT = 3


def _env_int(name: str, default: int, minimum: int) -> int:
    """读正整数 env（缺省/非法/越界一律回落 default，不抛错）。"""
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return default
    return value if value >= minimum else default


def kernel_log_path(db_path: str | None) -> str | None:
    """核日志落点：env 覆盖 > `<db_dir>/logs/kernel.log`；无 db 路径返回 None。"""
    override = (os.environ.get(KERNEL_LOG_PATH_ENV) or "").strip()
    if override:
        return override
    if not db_path:
        return None
    return os.path.join(os.path.dirname(os.path.abspath(str(db_path))), "logs", "kernel.log")


def setup_kernel_logging(db_path: str | None) -> logging.Logger:
    """给核进程挂 RotatingFileHandler（幂等；IO 失败降级为仅 stdout，不阻断启动）。"""
    logger = logging.getLogger("eureka.kernel")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    path = kernel_log_path(db_path)
    if path:
        resolved = os.path.abspath(path)
        already = any(getattr(h, "_eureka_kernel_log", None) == resolved
                      for h in list(logger.handlers))
        if not already:
            try:
                os.makedirs(os.path.dirname(resolved), exist_ok=True)
                handler = logging.handlers.RotatingFileHandler(
                    resolved,
                    maxBytes=_env_int(KERNEL_LOG_MAX_BYTES_ENV,
                                      KERNEL_LOG_DEFAULT_MAX_BYTES, 1),
                    backupCount=_env_int(KERNEL_LOG_BACKUP_COUNT_ENV,
                                         KERNEL_LOG_DEFAULT_BACKUP_COUNT, 0),
                    encoding="utf-8",
                )
                handler.setFormatter(logging.Formatter(
                    "%(asctime)s [%(levelname)s] %(message)s"))
                handler._eureka_kernel_log = resolved
                logger.addHandler(handler)
            except OSError:
                pass
    return logger


def default_truth_db_path() -> str | None:
    """未显式给 DB 时的打包态派生路径；dev 无 env 时返回 None（保持临时库旧行为）。"""
    explicit = (os.environ.get("EUREKA_TRUTH_DB") or "").strip()
    if explicit:
        return explicit
    user_data = (os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)),
                            "kernel", "truth_eureka.db")
    return None


def _start_inline_gateway(db_path: str | None, token: str | None, lease_ttl_ms: int):
    from modules.模块i_EurekaProkaryon.event import WriteGateway

    path = db_path or default_truth_db_path() or os.path.join(
        tempfile.gettempdir(),
        f"eureka_prokaryon_{os.getpid()}_{uuid.uuid4().hex[:8]}.db")
    gateway = WriteGateway(path, token=token, lease_ttl_ms=lease_ttl_ms)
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
            gateway, owns_gateway = _start_inline_gateway(db_path, token, config.lease_ttl_ms)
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

    try:
        pool = Pool(pool_config, manage_processes=True, gateway_url=url, write_token=token,
                    spawn_timeout_s=25.0)
        # 双保险：Pool.__init__ 已 wait-ready；产品入口在返回前必须再确认全部可服务。
        pool.wait_ready(pool_config.ready_timeout_ms)
    except (ExecutionError, OSError, RuntimeError) as exc:
        if owns_gateway and gateway is not None:
            gateway.stop()
        code = getattr(exc, "code", "EUREKA_POOL_NOT_READY")
        reason = f"{code}: {getattr(exc, 'message', exc)}"
        return ExecutionApp(config=config, not_ready_reason=reason), None, None, None
    controller = AepController(port, executor_id="exec", pool=pool,
                               lease_ttl_ms=config.lease_ttl_ms)
    router = RouterService(pool=pool, port=port, config=config, controller=controller)

    autoscaler = Autoscaler(pool, migrator=router.drain)
    pool.autoscaler = autoscaler  # /healthz.pool 暴露 desired/current/last_action/cooldown
    settings = SettingsService(pool=pool, autoscaler=autoscaler, controller=controller,
                               migrator=router.drain, path=default_settings_path(),
                               persist=True)
    settings.load()
    app = ExecutionApp(service=router, controller=controller, pool=pool, config=config,
                       settings=settings, autoscaler=autoscaler)
    if config.autoscale_enabled:
        autoscaler.start(max(0.05, config.autoscale_interval_ms / 1000.0))
    app._gateway = gateway  # type: ignore[attr-defined]
    app._owns_gateway = owns_gateway  # type: ignore[attr-defined]
    return app, router, pool, gateway


def _mount_ui_settings(server, app) -> None:
    """additive：仅追加 ``GET/HEAD /ui/settings`` 静态页；既有路由原样保留。

    动态导入 ``ui.server``（同模块目录）；任何失败都不影响执行面启动。
    """
    if _MODULE_DIR not in sys.path:
        sys.path.insert(0, _MODULE_DIR)
    try:
        from ui.server import install as install_ui
        from ui.server import mount as mount_ui
    except Exception:  # noqa: BLE001 - 设置页缺失不得阻断执行面
        return
    try:
        install_ui(server)
        mount_ui(app)
    except Exception:  # noqa: BLE001
        return


def _resolve_truth_db_path(json_data: dict | None, gateway) -> str | None:
    """解析真相 DB 路径：内联 gateway 的 store 优先，其次配置 / env。"""
    store = getattr(gateway, "store", None)
    path = getattr(store, "db_path", None)
    if path:
        return str(path)
    path = (json_data or {}).get("db_path") or os.environ.get("EUREKA_TRUTH_DB")
    return str(path) if path else None


def _start_cold_plane(json_data: dict | None, gateway):
    """可选冷面旁路：默认 ON（端到端落地）；``EUREKA_COLD_CONSUMER=0`` 关闭（回滚口）。

    失败不阻断执行面：任何异常只打一行结构化日志并返回 ``None``（保持现状语义）。
    """
    try:
        from modules.模块i_EurekaProkaryon.cold.service import (
            ColdPlaneService,
            cold_consumer_enabled,
        )
    except Exception as exc:  # noqa: BLE001 - 冷面不可用不得阻断核启动
        print(f"[cold] unavailable: {type(exc).__name__}: {exc}", flush=True)
        return None
    if not cold_consumer_enabled():
        print("[cold] disabled event=skip reason=EUREKA_COLD_CONSUMER=0", flush=True)
        return None
    db_path = _resolve_truth_db_path(json_data, gateway)
    if not db_path:
        print("[cold] disabled event=skip reason=truth_db_unknown", flush=True)
        return None
    if not os.path.exists(db_path):
        print(f"[cold] disabled event=skip reason=truth_db_missing path={db_path}", flush=True)
        return None
    try:
        # 冷面用独立 outbox 写连接：共享 store 写锁会让每次 outbox UPDATE 串行阻塞
        # append（实测 +86%）；独立连接走 WAL + busy_timeout，仅 +2.3%。
        return ColdPlaneService(db_path).start()
    except Exception as exc:  # noqa: BLE001 - 冷面启动失败不阻断执行面
        print(f"[cold] disabled event=start_failed error={repr(exc)}", flush=True)
        return None


def _kick_startup_orphan_reconcile(router) -> None:
    """模块17 R-1：生产启动即对账（§六-4 never-orphan）。

    daemon 线程异步执行——**不阻塞 `serve_forever`**、失败不阻断启动；幂等（shard 侧对账
    幂等）。仅当 router 暴露 `reconcile_startup_orphans`（生产 RouterService）时生效。
    """
    fn = getattr(router, "reconcile_startup_orphans", None) if router is not None else None
    if not callable(fn):
        return

    def _run() -> None:
        try:
            result = fn()
            print(f"[reconcile] startup orphan reconcile: {result}", flush=True)
        except Exception as exc:  # noqa: BLE001 - 对账失败不得阻断核启动
            print(f"[reconcile] startup orphan reconcile failed: "
                  f"{type(exc).__name__}: {exc}", flush=True)

    threading.Thread(target=_run, name="startup-orphan-reconcile", daemon=True).start()


def _install_shutdown_fallbacks(pool) -> None:
    """兜底：atexit + SIGINT/SIGTERM/SIGBREAK 调 `pool.shutdown()`（幂等、吞异常）。

    job Object 才是根因修复；本兜底只覆盖能跑到 Python 收尾的退出路径，不依赖它
    （`taskkill /F` / 崩溃不会触发）。信号 handler 通过抛 `KeyboardInterrupt`
    保持既有 `serve_forever` 退出语义（走 main 的 except/finally 清理）。
    """
    if pool is None:
        return

    def _shutdown_quietly() -> None:
        try:
            pool.shutdown()
        except Exception:  # noqa: BLE001 - 兜底失败不得上抛
            pass

    try:
        atexit.register(_shutdown_quietly)
    except Exception:  # noqa: BLE001
        pass

    def _signal_handler(signum, frame):  # noqa: ANN001 - 标准 signal 签名
        _shutdown_quietly()
        # 保持既有语义：以 KeyboardInterrupt 走 serve_forever 的 except 分支。
        raise KeyboardInterrupt

    for _name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        _sig = getattr(signal, _name, None)
        if _sig is None:
            continue
        try:
            signal.signal(_sig, _signal_handler)
        except (ValueError, OSError):
            # 非主线程 / 平台不支持 -> 跳过，不影响启动。
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="eureka prokaryon A0 执行面（gateway + exec + shards）")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--config", default=os.environ.get("EUREKA_EXEC_CONFIG"))
    parser.add_argument("--db", default=os.environ.get("EUREKA_TRUTH_DB"))
    parser.add_argument("--write-token", default=os.environ.get(ENV_WRITE_TOKEN))
    args = parser.parse_args(argv)

    # R6 激活/版本握手：登记精确进程启动时刻（供 `/healthz.build.started_at_ms`）。
    record_process_start()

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

    kernel_log = setup_kernel_logging(
        json_data.get("db_path") or os.environ.get("EUREKA_TRUTH_DB")
        or default_truth_db_path())

    try:  # f46 P4：启动路径恰好一次，build_runtime 之前
        log_startup_hint(kernel_log, config)
    except Exception:  # noqa: BLE001 - 启动日志失败不得阻断启动
        pass

    # ---- MCP hub（K2）：build_runtime(pool spawn) 之前启动；shard 继承 os.environ ----
    mcp_hub = None
    try:
        from mcp_hub import mcp_disabled as _mcp_disabled
        from mcp_hub import start_hub as _start_mcp_hub
        if _mcp_disabled():
            print("[mcp] disabled event=skip reason=EUREKA_MCP_DISABLE", flush=True)
        else:
            mcp_hub = _start_mcp_hub(config.repo_root)
            if mcp_hub is not None and mcp_hub.url:
                os.environ["EUREKA_MCP_HUB_URL"] = mcp_hub.url
                print(f"[mcp] hub started url={mcp_hub.url}", flush=True)
    except Exception as exc:  # noqa: BLE001 - hub 失败不阻断内核启动
        print(f"[mcp] disabled event=start_failed error={type(exc).__name__}: {exc}",
              flush=True)
        mcp_hub = None

    app, router, pool, gateway = build_runtime(config, json_data)
    _install_shutdown_fallbacks(pool)
    server = make_server(app, config.host, config.port)
    _mount_ui_settings(server, app)
    # 模块17 R-1：生产启动即对孤儿 run 对账（daemon 线程，不阻塞 serve_forever）。
    _kick_startup_orphan_reconcile(router)
    config.port = int(server.server_address[1])
    state = "ready" if app.not_ready_reason is None else f"not-ready({app.not_ready_reason})"
    shards = 0 if pool is None else len(pool.shards)
    message = f"[exec] listening http://{config.host}:{config.port} shards={shards} state={state}"
    print(message, flush=True)
    kernel_log.info(message)
    cold_plane = (
        _start_cold_plane(json_data, gateway)
        if app.not_ready_reason is None
        else None
    )
    # 冷面接线（人类裁决 2026-12-14）：整会话硬删须连带冷面 physical purge + 墓碑。
    if router is not None and hasattr(router, "set_cold_plane"):
        router.set_cold_plane(cold_plane)
    if app.not_ready_reason is not None:
        print("[cold] disabled event=skip reason=exec_not_ready", flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        # 先摘除冷面引用（purge 不再触碰将停的冷面），再停止冷面。
        if router is not None and hasattr(router, "set_cold_plane"):
            try:
                router.set_cold_plane(None)
            except Exception:  # noqa: BLE001 - 摘除引用失败不阻断收尾
                pass
        if cold_plane is not None:
            try:
                cold_plane.stop()
            except Exception:  # noqa: BLE001 - 冷面停止失败不影响执行面收尾
                pass
        app.stop()
        server.shutdown()
        server.server_close()
        if mcp_hub is not None:
            try:
                mcp_hub.stop()
            except Exception:  # noqa: BLE001 - hub 停止失败不影响执行面收尾
                pass
        if gateway is not None:
            try:
                gateway.stop()
            except Exception:  # noqa: BLE001
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
