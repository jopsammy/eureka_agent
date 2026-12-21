"""F701 E0-ARM-HARNESS · 臂启动/停止装配（基线 = opencode；处理臂 = Prokaryon 模块）。

基线臂拓扑：

    [run_case.py 进程]
      ├─ fake provider        (子进程, 无窗, stdout/stderr → 文件)
      ├─ opencode serve       (子进程, 隔离 XDG, 无窗, 日志 → 文件)
      ├─ mirror 线程          (5ms 轮询 opencode DB → <run-dir>/arm.db)
      └─ baseline_adapter     (本进程内 ThreadingHTTPServer, canonical 前端)

处理臂拓扑（只读引用 ``modules/模块i_EurekaProkaryon``，不改模块）：

    [run_case.py 进程]
      ├─ WriteGateway         (本进程内线程；SQLite = <run-dir>/treatment.db)
      ├─ ExecutionApp/router  (本进程内 ThreadingHTTPServer)
      └─ N × shard_worker     (模块自管子进程)

纪律：一切子进程 ``creationflags=0x08000000``（无窗）；``stop()`` 只按**记录的 PID**
精确终止（先 terminate，超时 kill），并断言端口释放；不按进程名/端口模糊杀。
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))))  # D:\eureka_agent
MODULE_DIR = os.path.join(REPO_ROOT, "modules", "模块i_EurekaProkaryon")
SESSION_DIR = os.path.join(MODULE_DIR, "session")
AEP_DIR = os.path.join(MODULE_DIR, "aep")
FAKE_SERVER = os.path.join(HERE, "fake_openai_server.py")
NOWIN = 0x08000000 if os.name == "nt" else 0


def opencode_exe() -> str:
    override = os.environ.get("F701_OPENCODE_EXE") or os.environ.get("OPENCODE_EXE")
    if override:
        return override
    return os.path.join(
        os.environ.get("APPDATA", ""), "npm", "node_global", "node_modules",
        "opencode-ai", "bin", "opencode.exe",
    )


# ---------------------------------------------------------------- small utils
def _free_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])
    finally:
        sock.close()


def _candidate_ports(offset: int | None) -> list[int]:
    ports: list[int] = []
    if offset == 49:
        ports.append(23382)
    elif offset == 50:
        ports.append(23383)
    for _ in range(6):
        port = _free_port()
        if port not in ports:
            ports.append(port)
    return ports


def _wait_port(port: int, timeout_s: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", int(port)), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.05)
    return False


def _wait_http_ok(url: str, timeout_s: float = 30.0, predicate=None) -> dict[str, Any] | None:
    import urllib.error
    import urllib.request

    deadline = time.monotonic() + timeout_s
    last: Any = None
    while time.monotonic() < deadline:
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                raw = resp.read().decode("utf-8", "replace")
                status = int(resp.status)
        except urllib.error.HTTPError as exc:
            status = int(exc.code)
            raw = exc.read().decode("utf-8", "replace") if exc.fp else ""
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last = f"{type(exc).__name__}: {exc}"
            time.sleep(0.1)
            continue
        try:
            body = json.loads(raw or "null")
        except json.JSONDecodeError:
            body = None
        if 200 <= status < 300 and (predicate is None or predicate(body)):
            return {"status": status, "body": body}
        last = {"status": status, "body": body}
        time.sleep(0.1)
    return None if last is not None else None


def _read_json_line(path: str, timeout_s: float = 20.0) -> dict[str, Any] | None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                line = fh.readline().strip()
            if line:
                return json.loads(line)
        except (OSError, json.JSONDecodeError):
            pass
        time.sleep(0.05)
    return None


def _pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        import psutil  # type: ignore
        return bool(psutil.pid_exists(int(pid))) and psutil.Process(int(pid)).is_running()
    except Exception:  # noqa: BLE001
        return False


def _terminate_pid(pid: int | None, timeout_s: float = 5.0) -> dict[str, Any]:
    """只按记录的 PID 精确终止；先 terminate，超时 kill。"""
    result: dict[str, Any] = {"pid": pid, "ok": False, "method": None}
    if not pid:
        result["ok"] = True
        return result
    try:
        import psutil  # type: ignore
        proc = psutil.Process(int(pid))
        result["method"] = "psutil.terminate"
        proc.terminate()
        try:
            proc.wait(timeout=timeout_s)
        except Exception:  # noqa: BLE001
            result["method"] = "psutil.kill"
            proc.kill()
            try:
                proc.wait(timeout=timeout_s)
            except Exception:  # noqa: BLE001
                pass
        result["ok"] = not proc.is_running()
        return result
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"{type(exc).__name__}: {exc}"
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid))], capture_output=True,
                       timeout=timeout_s, creationflags=NOWIN, check=False)
        result["method"] = result["method"] or "taskkill"
        result["ok"] = not _pid_alive(int(pid))
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def port_owner_pids(port: int) -> set[int]:
    try:
        import psutil  # type: ignore
        owners: set[int] = set()
        for conn in psutil.net_connections(kind="tcp"):
            if conn.laddr and int(conn.laddr.port) == int(port) and conn.pid:
                owners.add(int(conn.pid))
        return owners
    except Exception:  # noqa: BLE001
        return set()


def _assert_ports_released(ports: list[int], timeout_s: float = 6.0) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_s
    pending = {int(p) for p in ports if p}
    released: dict[str, Any] = {}
    while time.monotonic() < deadline:
        for port in list(pending):
            owners = port_owner_pids(port)
            if not owners:
                released[str(port)] = {"released": True, "owners": []}
                pending.discard(port)
        if not pending:
            break
        time.sleep(0.1)
    for port in pending:
        released[str(port)] = {"released": False, "owners": sorted(port_owner_pids(port))}
    return released


def _cleanup_files(handles: list[Any]) -> None:
    for handle in handles:
        try:
            handle.close()
        except Exception:  # noqa: BLE001
            pass


# ------------------------------------------------------------------- baseline
def start_baseline(
    run_dir: str,
    offset: int = 49,
    port: int = 0,
    fake_chunks: int = 15,
    fake_chunk_delay_ms: int = 60,
) -> dict[str, Any]:
    """起基线臂：fake provider + 隔离 XDG opencode serve + adapter + mirror。"""
    run_dir = os.path.abspath(run_dir)
    os.makedirs(run_dir, exist_ok=True)
    root = os.path.join(run_dir, "baseline_root")
    for sub in ("data", "config", "state", "cache", "work"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    cfg_dir = os.path.join(root, "config", "opencode")
    os.makedirs(cfg_dir, exist_ok=True)

    fake_proc = None
    oc_proc = None
    mirror = None
    adapter = None
    log_handles: list[Any] = []
    try:
        # 1) fake provider（无密钥；确定性 SSE）
        env_fake = dict(os.environ)
        env_fake.update({
            "FAKE_PORT": "0",
            "FAKE_CHUNKS": str(int(fake_chunks)),
            "FAKE_CHUNK_DELAY_MS": str(int(fake_chunk_delay_ms)),
        })
        fake_out = os.path.join(root, "fake.out.log")
        fake_err = os.path.join(root, "fake.err.log")
        fh_out = open(fake_out, "w", encoding="utf-8")
        fh_err = open(fake_err, "w", encoding="utf-8")
        log_handles.extend([fh_out, fh_err])
        fake_proc = subprocess.Popen(
            [sys.executable, FAKE_SERVER], env=env_fake, cwd=root,
            stdin=subprocess.DEVNULL, stdout=fh_out, stderr=fh_err,
            creationflags=NOWIN,
        )
        fake_info = _read_json_line(fake_out, 20.0)
        if not fake_info or not fake_info.get("port"):
            raise RuntimeError("fake_provider_not_ready")

        # 2) 隔离 XDG + 只含 fake provider 的 opencode.json
        cfg = {
            "$schema": "https://opencode.ai/config.json",
            "model": "f701-fake/fake-1",
            "small_model": "f701-fake/fake-title",
            "provider": {
                "f701-fake": {
                    "npm": "@ai-sdk/openai-compatible",
                    "name": "F701 Fake",
                    "options": {"baseURL": fake_info["base_url"], "apiKey": "f701-local-no-secret"},
                    "models": {
                        "fake-1": {"name": "fake-1"},
                        "fake-title": {"name": "fake-title"},
                    },
                }
            },
            "permission": {"bash": "deny", "edit": "deny", "write": "deny",
                           "webfetch": "deny", "task": "deny"},
        }
        with open(os.path.join(cfg_dir, "opencode.json"), "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)

        # 3) opencode serve（多候选端口；随机优先避开共享面）
        exe = opencode_exe()
        if not os.path.isfile(exe):
            raise RuntimeError(f"opencode_exe_missing: {exe}")
        env_oc = dict(os.environ)
        env_oc.update({
            "XDG_DATA_HOME": os.path.join(root, "data"),
            "XDG_CONFIG_HOME": os.path.join(root, "config"),
            "XDG_STATE_HOME": os.path.join(root, "state"),
            "XDG_CACHE_HOME": os.path.join(root, "cache"),
            # 本臂 run_dir 可能位于 repo 内 → 禁用项目级配置发现（否则会加载
            # D:\eureka_agent\.opencode\**（插件/agents/MCP），实测使 title 流在 abort 后卡死）。
            "OPENCODE_DISABLE_PROJECT_CONFIG": "true",
        })
        oc_port = int(port) if port else None
        candidates = [oc_port] if oc_port else _candidate_ports(offset)
        oc_out = os.path.join(root, "opencode.out.log")
        oc_err = os.path.join(root, "opencode.err.log")
        oc_fh_out = open(oc_out, "w", encoding="utf-8")
        oc_fh_err = open(oc_err, "w", encoding="utf-8")
        log_handles.extend([oc_fh_out, oc_fh_err])
        for candidate in candidates:
            oc_proc = subprocess.Popen(
                [exe, "serve", "--port", str(candidate), "--hostname", "127.0.0.1", "--pure"],
                env=env_oc, cwd=os.path.join(root, "work"),
                stdin=subprocess.DEVNULL, stdout=oc_fh_out, stderr=oc_fh_err,
                creationflags=NOWIN,
            )
            if _wait_port(candidate, 30.0) and _wait_http_ok(
                f"http://127.0.0.1:{candidate}/session", 15.0,
                predicate=lambda body: isinstance(body, list),
            ):
                oc_port = candidate
                break
            _terminate_pid(oc_proc.pid, 5.0)
            oc_proc = None
        if oc_proc is None or oc_port is None:
            raise RuntimeError("opencode_not_ready")

        # 4) mirror（5ms 轮询 opencode DB → sidecar）
        from mirror import Mirror

        source_db = os.path.join(root, "data", "opencode", "opencode.db")
        sidecar_db = os.path.join(run_dir, "arm.db")
        mirror = Mirror(source_db, sidecar_db).start()

        # 5) canonical adapter（本进程内）
        from baseline_adapter import BaselineAdapter

        adapter = BaselineAdapter(
            opencode_base_url=f"http://127.0.0.1:{oc_port}",
            mirror=mirror,
            offset=int(offset) if offset is not None else None,
            opencode_pid=oc_proc.pid,
            opencode_port=oc_port,
        ).start()
        # 探针按 canonical session_id 查询 sidecar → 镜像时把 opencode aggregate 重映射
        mirror.resolver = adapter.canonical_of_opencode

        health = _wait_http_ok(f"{adapter.base_url}/healthz", 15.0,
                               predicate=lambda body: isinstance(body, dict) and body.get("ok") is True)
        if health is None:
            raise RuntimeError("baseline_adapter_not_ready")

        return {
            "kind": "baseline",
            "arm": "baseline",
            "root": root,
            "base_url": adapter.base_url,
            "db": sidecar_db,
            "source_db": source_db,
            "offset": int(offset) if offset is not None else None,
            "ports": {
                "adapter": adapter.port,
                "opencode": oc_port,
                "fake": int(fake_info["port"]),
            },
            "pids": {
                "opencode": oc_proc.pid,
                "fake": fake_proc.pid,
                "adapter": os.getpid(),
            },
            "opencode_pid": oc_proc.pid,
            "fake_pid": fake_proc.pid,
            "adapter_pid": os.getpid(),
            "fake_chunks": int(fake_chunks),
            "fake_chunk_delay_ms": int(fake_chunk_delay_ms),
            "_handles": {
                "fake_proc": fake_proc,
                "oc_proc": oc_proc,
                "mirror": mirror,
                "adapter": adapter,
                "logs": log_handles,
            },
        }
    except Exception:
        # 起臂失败也要清场（只清自己已记录的 PID）
        try:
            if adapter is not None:
                adapter.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            if mirror is not None:
                mirror.stop()
        except Exception:  # noqa: BLE001
            pass
        for proc in (oc_proc, fake_proc):
            if proc is not None:
                _terminate_pid(proc.pid, 5.0)
        _cleanup_files(log_handles)
        raise


# ------------------------------------------------------------------ treatment
def _import_module_runtime() -> dict[str, Any]:
    for path in (SESSION_DIR, AEP_DIR, REPO_ROOT):
        if path not in sys.path:
            sys.path.insert(0, path)
    import importlib

    return {
        "ExecConfig": importlib.import_module("config").ExecConfig,
        "ExecutionApp": importlib.import_module("http_api").ExecutionApp,
        "make_server": importlib.import_module("http_api").make_server,
        "RouterService": importlib.import_module("router").RouterService,
        "AepController": importlib.import_module("controller").AepController,
        "Pool": importlib.import_module("pool").Pool,
        "PoolConfig": importlib.import_module("pool").PoolConfig,
        "load_event_port": importlib.import_module("event_port").load_event_port,
        "WriteGateway": importlib.import_module("modules.模块i_EurekaProkaryon.event").WriteGateway,
    }


def _declared_n_from_run(run_dir: str) -> int | None:
    """启动路径：从 run_dir/shard_capacity.json 读取声明的并发 N（缺省 None）。"""
    raw = os.environ.get("EUREKA_N")
    if raw is not None and str(raw).strip() != "":
        try:
            value = int(raw)
        except ValueError:
            value = 0
        if value > 0:
            return value
    try:
        with open(os.path.join(run_dir, "shard_capacity.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None
    value = data.get("n") if isinstance(data, dict) else None
    return int(value) if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


def start_treatment(
    run_dir: str,
    offset: int = 49,
    mode: str = "fixed",
    n_shards: int = 2,
) -> dict[str, Any]:
    """起处理臂：WriteGateway + ExecutionApp(router) + Pool（只读引用模块）。"""
    import uuid

    run_dir = os.path.abspath(run_dir)
    os.makedirs(run_dir, exist_ok=True)
    rt = _import_module_runtime()

    db_path = os.path.join(run_dir, "treatment.db")
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(db_path + suffix)
        except OSError:
            pass

    gateway = None
    pool = None
    server = None
    app = None
    event_port = None
    try:
        token = f"tok-{uuid.uuid4().hex}"
        gateway = rt["WriteGateway"](db_path, token=token)
        gateway.start()

        cfg = rt["ExecConfig"].from_env(env={
            "EUREKA_INSTANCE_ID": f"f701-arm-{os.getpid()}",
            "EUREKA_SPECTRUM_OFFSET": str(int(offset)),
            "EUREKA_TURN_STEPS": "20",
            "EUREKA_TURN_STEP_MS": "20",
            "EUREKA_AEP_CONTROL": "1",
            "EUREKA_SSE_HEARTBEAT_MS": "200",
        })
        cfg.port = 0

        declared_n = _declared_n_from_run(run_dir)
        if str(mode).lower() == "fixed":
            # 产品语义：fixed 的分片数由声明的 N 派生（ceil(N/每片上限)），
            # 不再由夹具传入的 n_shards 直接钉死；拿不到 N 时退回夹具显式值。
            if declared_n is not None:
                pool_config = rt["PoolConfig"](
                    mode="fixed", min_shards=1, max_shards=max(2, int(n_shards)),
                    target_sessions_per_shard=16, declared_n=declared_n,
                )
            else:
                pool_config = rt["PoolConfig"](
                    mode="fixed", min_shards=int(n_shards), max_shards=int(n_shards),
                    target_sessions_per_shard=16,
                )
        else:
            pool_config = rt["PoolConfig"](
                mode="adaptive", min_shards=1, max_shards=max(2, int(n_shards)),
                target_sessions_per_shard=16,
                declared_n=declared_n,
            )
        pool = rt["Pool"](
            pool_config, manage_processes=True,
            gateway_url=gateway.write_url, write_token=token, spawn_timeout_s=25.0,
        )
        # FULL/P1: 开窗前等全部 shard 可服务（产品同口径；baseline 无 pool 不适用）
        try:
            _ready = pool.wait_ready(int(os.environ.get("EUREKA_POOL_READY_TIMEOUT_MS", "30000")))
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError("EUREKA_POOL_NOT_READY: %s" % (exc,))


        event_port = rt["load_event_port"](env={
            "EUREKA_GATEWAY_WRITE_URL": gateway.write_url,
            "EUREKA_PROKARYON_WRITE_TOKEN": token,
        })
        controller = rt["AepController"](event_port, executor_id="exec", pool=pool,
                                         lease_ttl_ms=cfg.lease_ttl_ms)
        router = rt["RouterService"](pool=pool, port=event_port, config=cfg, controller=controller)
        app = rt["ExecutionApp"](service=router, controller=controller, pool=pool, config=cfg)
        server = rt["make_server"](app, "127.0.0.1", 0)
        cfg.port = int(server.server_address[1])

        # 探针 lib 读 instance.ports.http（execution_contract@0 的 canonical 形状）；
        # 模块 healthz 只给 instance.http_port → 在 harness 侧补投影，不改模块。
        original_healthz = router.healthz

        def healthz_with_ports():  # noqa: ANN001
            body = original_healthz()
            if isinstance(body, dict):
                inst = body.setdefault("instance", {})
                if isinstance(inst, dict):
                    inst.setdefault("ports", {})
                    if isinstance(inst["ports"], dict):
                        inst["ports"]["http"] = int(cfg.port)
            return body

        router.healthz = healthz_with_ports  # type: ignore[method-assign]

        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": 0.02},
                                  name="f701-treatment-http", daemon=True)
        thread.start()

        base_url = f"http://127.0.0.1:{cfg.port}"
        health = _wait_http_ok(
            base_url + "/healthz", 40.0,
            predicate=lambda body: isinstance(body, dict) and body.get("ok") is True
            and body.get("ready") is True,
        )
        if health is None:
            raise RuntimeError("treatment_not_ready")

        shards = list(pool.shards)
        shard_pids = [int(s.pid) for s in shards]
        return {
            "kind": "treatment",
            "arm": str(mode).lower(),
            "root": run_dir,
            "base_url": base_url,
            "gateway_url": str(gateway.write_url),
            "db": db_path,
            "offset": int(offset),
            # E0c-AEP 夹具：write token 只在**内存 state** 中暴露给 run_case（注入探针 env /
            # 直连 gateway lease 注入），由 sanitized_state() 显式剔除，**不落盘**。
            "write_token": token,
            "ports": {
                "http": int(cfg.port),
                "gateway": int(gateway.port),
                "shards": {s.shard_id: int(s.port) for s in shards},
            },
            "pids": {
                "gateway": os.getpid(),
                "exec": os.getpid(),
                "shards": shard_pids,
            },
            "shard_pids": shard_pids,
            "_handles": {
                "gateway": gateway,
                "pool": pool,
                "app": app,
                "server": server,
                "event_port": event_port,
                "thread": thread,
                "router": router,
            },
        }
    except Exception:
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
        try:
            if pool is not None:
                pool.shutdown()
        except Exception:  # noqa: BLE001
            pass
        try:
            if gateway is not None:
                gateway.stop()
        except Exception:  # noqa: BLE001
            pass
        raise


# ---------------------------------------------------------------------- stop
def stop(state: dict[str, Any] | None) -> dict[str, Any]:
    """精确清理本实例（只按记录的 PID；断言端口释放）。幂等。"""
    if not state:
        return {"stopped": False, "reason": "no_state"}
    handles = state.get("_handles") or {}
    cleanup: dict[str, Any] = {
        "kind": state.get("kind"),
        "kills": [],
        "alive_after": [],
        "ports_released": {},
    }
    ports: list[int] = []
    if state.get("kind") == "baseline":
        adapter = handles.get("adapter")
        mirror = handles.get("mirror")
        try:
            if adapter is not None:
                adapter.stop()
        except Exception as exc:  # noqa: BLE001
            cleanup.setdefault("errors", []).append(f"adapter_stop:{exc}")
        try:
            if mirror is not None:
                mirror.stop()
        except Exception as exc:  # noqa: BLE001
            cleanup.setdefault("errors", []).append(f"mirror_stop:{exc}")
        for key in ("oc_proc", "fake_proc"):
            proc = handles.get(key)
            if proc is not None:
                cleanup["kills"].append(_terminate_pid(proc.pid, 8.0))
        _cleanup_files(handles.get("logs") or [])
        ports.extend(int(p) for p in (state.get("ports") or {}).values() if p)
        recorded = [state.get("opencode_pid"), state.get("fake_pid")]
    else:
        pool = handles.get("pool")
        for pid in state.get("shard_pids") or []:
            cleanup["kills"].append(_terminate_pid(int(pid), 5.0))
        try:
            if pool is not None:
                pool.shutdown()
        except Exception as exc:  # noqa: BLE001
            cleanup.setdefault("errors", []).append(f"pool_shutdown:{exc}")
        try:
            app = handles.get("app")
            if app is not None:
                app.stop()
        except Exception as exc:  # noqa: BLE001
            cleanup.setdefault("errors", []).append(f"app_stop:{exc}")
        try:
            server = handles.get("server")
            if server is not None:
                server.shutdown()
                server.server_close()
        except Exception as exc:  # noqa: BLE001
            cleanup.setdefault("errors", []).append(f"server_close:{exc}")
        try:
            event_port = handles.get("event_port")
            if event_port is not None:
                event_port.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            gateway = handles.get("gateway")
            if gateway is not None:
                gateway.stop()
        except Exception as exc:  # noqa: BLE001
            cleanup.setdefault("errors", []).append(f"gateway_stop:{exc}")
        ports.extend(
            int(p) for p in (state.get("ports") or {}).values()
            if isinstance(p, (int, float)) and p
        )
        recorded = list(state.get("shard_pids") or [])

    cleanup["ports_released"] = _assert_ports_released(ports)
    cleanup["alive_after"] = [
        {"pid": pid, "alive": _pid_alive(pid)} for pid in recorded if pid
    ]
    cleanup["stopped"] = True
    return cleanup


DROP_FROM_DISK = frozenset({"write_token"})


def sanitized_state(state: dict[str, Any]) -> dict[str, Any]:
    """可落盘的状态（去掉不可序列化的句柄 + 敏感凭据）。"""
    out = {
        k: v for k, v in state.items()
        if not k.startswith("_") and k not in DROP_FROM_DISK
    }
    return out
