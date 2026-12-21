# -*- coding: utf-8 -*-
"""独立桥看护 launcher（F21 R10 W10-5，2026-10-08）。

定位：把共享桥（默认 8770）的守护从「任一 start_dev 栈内」外置为**独立常驻看护**
（F21×F20 episode B §10.2-3 共识采纳方案 (b)；回退路径 = (a) 栈内 SharedBridgeSupervisor）。
桥进程作为共享基础设施**脱离任一 start_dev 树**：栈下线/重载不再连带全体 attach
实例的 GES 流；本 launcher 常驻守护、桥死亡即经跨进程互斥重起。

复用而非重造（纪律：不另写一套 supervisor）：
- `bridge_guardian.SharedBridgeSupervisor`——healthz 判活 / 跨进程文件锁互斥重起 /
  陈旧 sidecar 清理与收养修正 / 探活窗口，全部复用既有实现；
- `bridge_guardian.make_spawn_fn`——stdout/stderr 合流落盘 + 轮转 + 无窗 spawn。

env 消毒（保 dev-default 发现链，防「从某实例 shell 拉起时把实例偏移族带进来」）：
构造桥子进程 env 时剔除实例偏移族键（`EUREKA_SPECTRUM_OFFSET` / `EUREKA_INSTANCE_TAG` /
`EUREKA_SELF_ITERATION` / `EUREKA_BRIDGE_SIDECAR_PATH` / `EUREKA_BRIDGE_LOG_DIR` /
`EUREKA_BRIDGE_STDERR_PATH` / `EUREKA_RUNTIME_PORTS_FILE` / `EUREKA_LEDGER_PATH` /
`EUREKA_SUBMISSION_LEDGER_PATH` / `EUREKA_DEV_USER_DATA` / `EUREKA_KERNEL_CONFIG_PATH` /
`EUREKA_WATCHER_HOST_ENTRY` / `EUREKA_BRIDGE_BASE_URL` / `EUREKA_BRIDGE_HOST` /
`EUREKA_BRIDGE_PORT` / `EUREKA_BRIDGE_BIND_MODE` / `EUREKA_KERNEL_PORT` /
`EUREKA_KERNEL_PORT_SOURCE`），强制 `EUREKA_BRIDGE_HOST=127.0.0.1`、`EUREKA_BRIDGE_PORT=<期望口>`、
`EUREKA_BRIDGE_BIND_MODE=strict`（fail-fast，禁扫描回退）与 `PYTHONPATH=<modules>`。
剔除后桥的 sidecar **钉回 dev-default 绝对路径**（与桥 `resolve_sidecar_path` 内建缺省
同源：`<模块0>/data/logs/bridge_instance.json`，见 `DEFAULT_SIDECAR_PATH`）——
TS `readBridgeSidecar` / start_dev probe / blackbox 的寻址源不变。
核目标（D15 / f36 W8）：**lease 单源**——读 `kernel_instance.json`（健康校验）→ canonical 4096
单次探测；显式 `EUREKA_KERNEL_BASE_URL`（runbook / `--env`）仅在**活**时作为编排覆盖；
不确定 ⇒ 不注入（absent，桥侧通道呈现 down）。**不扫描区间、不读 runtime_ports 旧值**。

guard pidfile（默认 `runtime/bridge_standalone_guard.json`；env
`EUREKA_BRIDGE_STANDALONE_GUARD_PATH` 或 `--guard-path` 可覆盖）：
记录看护进程 pid / 桥期望口 / sidecar 路径 / 启动时刻。`--status` 只读呈现；
`--stop` **仅在 guard pidfile 存在时**才停（连带停其桥），防误杀他栈桥；杀进程一律
**精确单 PID**（Windows `taskkill /PID` 不带 `/T`），绝不做树杀。

miss_threshold 缺省 2（唯一来源 = `guardian_config.GUARDIAN_THRESHOLDS["bridge"]`，
`EUREKA_BRIDGE_MISS_THRESHOLD` 可覆盖；栈内 legacy supervisor 亦已收敛到同一单点值）：
安全由既有「锁内 healthz 二次确认 + 端口占用保守跳过」双保护兜底（过载假死不重起）。

运行方式（工程根目录，PYTHONPATH=modules 或直接在 modules/ 下可导入处）：
    python -m 模块0_核适配层.u0_bridge_standalone              # 常驻看护（缺省口 8770）
    python -m 模块0_核适配层.u0_bridge_standalone --status     # 只读状态
    python -m 模块0_核适配层.u0_bridge_standalone --stop       # 停看护 + 其桥（精确 PID）

自动化拉起（start_dev / 运维编排）：`launch_detached(...)` —— detached + no-window +
stdin DEVNULL + 日志追加；已有活 guard ⇒ `already_running`，短锁
（`runtime/bridge_launch.lock`）防双启；陈旧 pidfile 先删；失败显式
`spawn_error:*`（不抛）。env 剔除实例偏移族但**保留** `EUREKA_KERNEL_BACKEND` /
`EUREKA_KERNEL_BASE_URL`（核目标由桥自身解析），强制 `PYTHONPATH=<modules>` /
`PYTHONUTF8=1`；`env_extra` 以 `--env K=V` 透传。

测试/运维钩子（缺省不改变生产语义）：
    --port / --guard-path / --sidecar / --log-dir / --stderr / --events /
    --miss-threshold / --poll-interval / --env KEY=VALUE（可重复；消毒后注入，测试隔离用）

变更档：.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md（W10-5）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from typing import Any, Callable, Optional

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)

try:  # 单点定义（W3 收尾）：阈值 / 落点只从 guardian_config 取，不就地再写常量。
    from . import guardian_config as _gc
except ImportError:  # pragma: no cover —— 直接以脚本方式运行时的兜底
    import guardian_config as _gc  # type: ignore

try:  # B7 目录派生 / 隔离语义（与 worker 同源，避免两套规则漂移）
    from . import b7_protocol as _b7_protocol
except ImportError:  # pragma: no cover —— 直接以脚本方式运行时的兜底
    import b7_protocol as _b7_protocol  # type: ignore

_USER_DATA_DIR = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()

DEFAULT_BRIDGE_PORT = 8770
DEFAULT_MISS_THRESHOLD = _gc.bridge_miss_threshold()
DEFAULT_POLL_INTERVAL_S = _gc.GUARDIAN_THRESHOLDS["bridge"]["poll_interval_s"]
DEFAULT_GUARD_PATH = _gc.bridge_paths()["guard_record"]
DEFAULT_STDERR_PATH = (
    os.environ.get("EUREKA_BRIDGE_STDERR_PATH")
    or (_gc.bridge_paths()["stderr"] if _USER_DATA_DIR else None)
    or os.path.join(_ROOT, "runtime", "bridge_stderr.log")
)
DEFAULT_EVENTS_PATH = _gc.bridge_paths()["events"]
# dev-default sidecar 路径（与 u0_http_bridge.resolve_sidecar_path 缺省链一致；
# 单点值见 guardian_config.BRIDGE_PATHS["sidecar"] = <模块0>/data/logs/bridge_instance.json）。
DEFAULT_SIDECAR_PATH = _gc.bridge_paths()["sidecar"]
# launcher 短锁（防并发双启；与 guard 自身跨进程锁叠加，非替代）。
DEFAULT_LAUNCH_LOCK_PATH = (
    os.environ.get("EUREKA_BRIDGE_LAUNCH_LOCK_PATH")
    or (os.path.join(os.path.abspath(os.path.expanduser(_USER_DATA_DIR)),
                     "bridge", "bridge_launch.lock") if _USER_DATA_DIR else None)
    or os.path.join(_ROOT, "runtime", "bridge_launch.lock")
)
# launcher 拉起 guard 时的 stdout 落点（stderr 走 DEFAULT_STDERR_PATH / --stderr）。
DEFAULT_GUARD_STDOUT_PATH = _gc.bridge_paths()["stdout"]
# 打包态（EUREKA_USER_DATA_DIR）下这些键是全局重定向而非实例偏移族：消毒保留。
_RUNTIME_REDIRECT_ENV_KEYS: tuple[str, ...] = (
    "EUREKA_BRIDGE_SIDECAR_PATH",
    "EUREKA_BRIDGE_LOG_DIR",
    "EUREKA_BRIDGE_STDERR_PATH",
    "EUREKA_RUNTIME_PORTS_FILE",
    "EUREKA_LEDGER_PATH",
    "EUREKA_SUBMISSION_LEDGER_PATH",
    "EUREKA_KERNEL_LEASE_PATH",
    "EUREKA_KERNEL_STANDALONE_GUARD_PATH",
)


def _strip_instance_env(env: dict, source: dict) -> None:
    preserve = bool(str(source.get("EUREKA_USER_DATA_DIR") or "").strip())
    for key in INSTANCE_ENV_KEYS:
        if preserve and key in _RUNTIME_REDIRECT_ENV_KEYS:
            continue
        env.pop(key, None)
# launcher → guard 的 env 必须保留的核目标键（**核目标只由桥自身解析**，不在 start_dev 写）。
LAUNCHER_ENV_PRESERVE_KEYS: tuple[str, ...] = (
    "EUREKA_KERNEL_BACKEND",
    "EUREKA_KERNEL_BASE_URL",
)

# 实例偏移族 env 键（从某实例 shell 拉起看护时必须剔除；见模块 docstring）。
INSTANCE_ENV_KEYS: tuple[str, ...] = (
    "EUREKA_SPECTRUM_OFFSET",
    "EUREKA_INSTANCE_TAG",
    "EUREKA_SELF_ITERATION",
    "EUREKA_BRIDGE_SIDECAR_PATH",
    "EUREKA_BRIDGE_LOG_DIR",
    "EUREKA_BRIDGE_STDERR_PATH",
    "EUREKA_BRIDGE_GUARDIAN_EVENTS",
    "EUREKA_RUNTIME_PORTS_FILE",
    "EUREKA_LEDGER_PATH",
    "EUREKA_SUBMISSION_LEDGER_PATH",
    "EUREKA_DEV_USER_DATA",
    "EUREKA_KERNEL_CONFIG_PATH",
    "EUREKA_WATCHER_HOST_ENTRY",
    "EUREKA_BRIDGE_BASE_URL",
    "EUREKA_BRIDGE_HOST",
    "EUREKA_BRIDGE_PORT",
    "EUREKA_BRIDGE_BIND_MODE",
    "EUREKA_KERNEL_PORT",
    "EUREKA_KERNEL_PORT_SOURCE",
)

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
# 全脱离（guard 不属于任何实例控制台 / 进程组 / stdio 管道）。
DETACHED_FLAGS = (
    (subprocess.DETACHED_PROCESS              # 0x00000008
     | subprocess.CREATE_NEW_PROCESS_GROUP    # 0x00000200
     | subprocess.CREATE_NO_WINDOW)           # 0x08000000
    if os.name == "nt" else 0
)


def _log(message: str) -> None:
    """看护日志（stdout 单行带时间戳；测试/运维捕获落盘）。"""
    print("[standalone-guard %s] %s" % (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"), message), flush=True)


# ---- env 消毒（纯函数，供套件矩阵验证） -------------------------------------------


def sanitize_bridge_env(
    base_env: dict,
    port: int,
    host: str = "127.0.0.1",
    extra: Optional[dict] = None,
) -> dict:
    """构造桥子进程 env：剔实例偏移族键 → 注入 extra（测试/运维）→ 强制共享缺省寻址。

    顺序语义：extra 在剔除后注入（可重新加回被剔除键——测试隔离用），但
    host/port/bind_mode/PYTHONPATH 最后强制（保证与 guard 期望口一致，不可被 extra 覆写）。
    """
    env = dict(base_env)
    _strip_instance_env(env, base_env)
    if extra:
        env.update({str(k): str(v) for k, v in extra.items()})
    env["EUREKA_BRIDGE_HOST"] = host
    env["EUREKA_BRIDGE_PORT"] = str(int(port))
    env["EUREKA_BRIDGE_BIND_MODE"] = "strict"
    env["PYTHONPATH"] = _MODULES_DIR
    # 2026-12-04：共享 CUI 数据目录——桥共享 detached 进程只在启动时读一次 env；
    # 缺失时注入共享缺省（单点 guardian_config），保证桥消费面与 CUI producer 同源。
    if not str(env.get("EUREKA_CUI_DATA_DIR") or "").strip():
        try:
            try:
                from . import guardian_config as _gc
            except ImportError:  # 测试 sys.path 形态
                import guardian_config as _gc  # type: ignore
            env["EUREKA_CUI_DATA_DIR"] = _gc.cui_data_dir(os.environ)
        except Exception:  # noqa: BLE001 —— 配置不可用则不注入（消费端另有回落）
            pass
    return env


# ---- guard pidfile（原子写读清；供套件直接验证） ----------------------------------


def read_guard_record(path: str) -> Optional[dict]:
    """读 guard pidfile；缺席/损坏/非对象 → None（不伪造）。"""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def write_guard_record(path: str, payload: dict) -> bool:
    """原子写 guard pidfile（.tmp → os.replace）；失败显式 False。"""
    tmp = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except OSError as exc:
        _log("guard pidfile 写入失败: %s" % exc)
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False


def remove_guard_record(path: str) -> bool:
    """删除 guard pidfile（幂等）。"""
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


# ---- 进程存活 / 精确终止（单 PID，不树杀） ----------------------------------------


def pid_alive(pid: Any) -> bool:
    """进程存活判定（stdlib；Windows OpenProcess+GetExitCodeProcess，POSIX os.kill(0)）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        process_query_limited_information = 0x1000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def stop_pid(pid: Any) -> bool:
    """精确终止单进程（**不带 /T，不做树杀**）；返回是否执行了终止动作。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0 or pid == os.getpid():
        return False
    if os.name == "nt":
        result = subprocess.run(
            ["taskkill", "/PID", str(pid), "/F"],
            capture_output=True, creationflags=_NO_WINDOW,
        )
        return result.returncode == 0
    import signal

    try:
        os.kill(pid, signal.SIGTERM)
        return True
    except OSError:
        return False


def _wait_dead(pid: int, timeout_s: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            return True
        time.sleep(0.1)
    return not pid_alive(pid)


# ---- 进程出生证 / cmdline（launcher 单实例门 + guard pidfile） -----------------------


def get_process_cmdline(pid: Any) -> Optional[list]:
    """取进程 cmdline（psutil；不可得 → None，不伪造）。"""
    try:
        import psutil  # type: ignore
        return [str(part) for part in psutil.Process(int(pid)).cmdline()]
    except Exception:  # noqa: BLE001 —— 缺库/权限/进程消失均按不可得
        return None


def get_process_create_time(pid: Any) -> Optional[float]:
    """取进程创建时刻（epoch 秒；ctypes GetProcessTimes 优先，psutil 兜底；不可得 None）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return None
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
            if handle:
                try:
                    class _FILETIME(ctypes.Structure):
                        _fields_ = [("dwLowDateTime", ctypes.c_ulong),
                                    ("dwHighDateTime", ctypes.c_ulong)]

                    creation, exit_t, kernel_t, user_t = (
                        _FILETIME(), _FILETIME(), _FILETIME(), _FILETIME())
                    ok = kernel32.GetProcessTimes(
                        handle, ctypes.byref(creation), ctypes.byref(exit_t),
                        ctypes.byref(kernel_t), ctypes.byref(user_t))
                    if ok:
                        value = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
                        return value / 1e7 - 11644473600.0
                finally:
                    kernel32.CloseHandle(handle)
        except Exception:  # noqa: BLE001 —— 出生证不可得不阻塞
            pass
    try:
        import psutil  # type: ignore
        return float(psutil.Process(pid).create_time())
    except Exception:  # noqa: BLE001
        return None


def _looks_like_guard(pid: Any) -> bool:
    """pid 复用防线：能取到 cmdline 时必须含 `u0_bridge_standalone`。

    取不到 cmdline 时**不否决**（与 kernel guardian `_looks_like_guard` 同口径：
    保守视为 guard，避免在身份不可判定时重复拉起第二个看护）。
    """
    cmdline = get_process_cmdline(pid)
    if not cmdline:
        return True
    return any("u0_bridge_standalone" in str(part) for part in cmdline)


# ---- detached launcher（start_dev / 运维编排拉起；秒退） ---------------------------


def sanitize_launcher_env(base_env: Optional[dict] = None) -> dict:
    """launcher → guard 的 env：剔实例偏移族，保留核目标键，强制包根与 UTF-8。

    `EUREKA_KERNEL_BACKEND` / `EUREKA_KERNEL_BASE_URL` **保留**——核目标只由桥自身
    `resolve_kernel_endpoint` 解析（含 prokaryon strict 模式），launcher 不改写。

    **D1（2026-11-28）**：本函数（及 `sanitize_bridge_env`）会剥掉账本键（
    `EUREKA_SUBMISSION_LEDGER_PATH` / `EUREKA_LEDGER_PATH` / `EUREKA_INSTANCE_TAG`），
    这本是防「从某实例 shell 拉起共享桥时带入他实例偏移族」的正确设计——但此前
    **剥后无替代落点**，被隔离实例的桥于是回落**隐式全局**账本。补偿通道 =
    `resolve_ledger_env`：`launch_detached` 按隔离语义把账本回注进 `env_extra`
    （经 `--env` 透传，`sanitize_bridge_env` 在剥后应用），使独占桥用本实例账本、
    共享桥用全局账本。**账本只能经 `env_extra` 到达桥子进程，不能靠本函数保留。**
    """
    base = dict(base_env if base_env is not None else os.environ)
    source = {str(k): str(v) for k, v in base.items()}
    preserved = {key: source[key] for key in LAUNCHER_ENV_PRESERVE_KEYS if key in source}
    env = dict(source)
    _strip_instance_env(env, source)
    env.update(preserved)
    env["PYTHONPATH"] = _MODULES_DIR
    env["PYTHONUTF8"] = "1"
    return env


# D1 回注三键：剥后必须按隔离语义回注的账本 / 归属 env（见 resolve_ledger_env）。
LEDGER_REINJECT_KEYS: tuple[str, ...] = (
    "EUREKA_SUBMISSION_LEDGER_PATH",
    "EUREKA_LEDGER_PATH",
    "EUREKA_INSTANCE_TAG",
)


def resolve_ledger_env(base_env: Optional[dict] = None) -> dict:
    """D1（2026-11-28）：按隔离语义解析桥应使用的账本 env 回注（剥后必注，不回落隐式全局）。

    - **独占桥**（`EUREKA_ISOLATION=full` 或 `EUREKA_SELF_ITERATION=1`）：
      回注本实例账本三键（`EUREKA_SUBMISSION_LEDGER_PATH` / `EUREKA_LEDGER_PATH` /
      `EUREKA_INSTANCE_TAG`）——该实例独占桥口（base+offset），单写者写本实例账本。
    - **共享桥**（默认）：返回空 dict，桥回落模块级全局账本（共享作用域 = 全局，
      显式约定）。**严禁**把某实例的每实例账本交给共享桥（否则该桥写某个随机实例账本）。

    回注结果由 `launch_detached` 合并进 `env_extra`（`--env` 透传）→ `sanitize_bridge_env`
    在剥后应用，最终进入桥子进程 env。
    """
    env = base_env if base_env is not None else os.environ
    isolation = str(env.get("EUREKA_ISOLATION") or "shared").strip().lower()
    self_iter = str(env.get("EUREKA_SELF_ITERATION") or "") == "1"
    if not (isolation == "full" or self_iter):
        return {}
    out: dict = {}
    for key in LEDGER_REINJECT_KEYS:
        value = env.get(key)
        if value:
            out[key] = str(value)
    return out



def build_guard_command(
    port: int,
    *,
    guard_path: Optional[str] = None,
    sidecar_path: Optional[str] = None,
    log_dir: Optional[str] = None,
    stderr_path: Optional[str] = None,
    events_path: Optional[str] = None,
    env_extra: Optional[dict] = None,
    python: Optional[str] = None,
) -> list:
    """guard 启动命令：`<python> -m 模块0_核适配层.u0_bridge_standalone <args...>`。"""
    command = [python or sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
               "--port", str(int(port))]
    if guard_path:
        command += ["--guard-path", guard_path]
    if sidecar_path:
        command += ["--sidecar", sidecar_path]
    if log_dir:
        command += ["--log-dir", log_dir]
    if stderr_path:
        command += ["--stderr", stderr_path]
    if events_path:
        command += ["--events", events_path]
    for key, value in (env_extra or {}).items():
        command += ["--env", "%s=%s" % (key, value)]
    return command


def build_detached_popen_kwargs(
    *,
    env: dict,
    stdout_handle,
    stderr_handle,
    cwd: Optional[str] = None,
) -> dict:
    """全脱离 Popen 参数（纯构造，供套件逐项断言）。"""
    return {
        "cwd": cwd or _ROOT,
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": stdout_handle,
        "stderr": stderr_handle,
        "creationflags": DETACHED_FLAGS,
        "close_fds": True,
    }


def _default_lock_factory(path: str):
    """launcher 短锁（复用 bridge_guardian.CrossProcessLock；缺失 fail-loud）。"""
    if _ROOT not in sys.path:
        sys.path.insert(0, _ROOT)
    import bridge_guardian

    return bridge_guardian.CrossProcessLock(path)


def _launch_lock_path() -> str:
    return os.environ.get("EUREKA_BRIDGE_LAUNCH_LOCK_PATH") or DEFAULT_LAUNCH_LOCK_PATH


def resolve_guard_path(
    explicit: Optional[str] = None,
    env: Optional[dict] = None,
) -> str:
    """guard pidfile 解析顺序：CLI/explicit > env > 单点缺省（`--stop`/`--status` 共用）。"""
    source = os.environ if env is None else env
    return (explicit
            or source.get("EUREKA_BRIDGE_STANDALONE_GUARD_PATH")
            or DEFAULT_GUARD_PATH)


# 私有别名（套件兼容旧命名习惯；语义同一函数）。
_resolve_guard_path = resolve_guard_path


def launch_detached(
    *,
    port: int = DEFAULT_BRIDGE_PORT,
    guard_path: Optional[str] = None,
    sidecar_path: Optional[str] = None,
    log_dir: Optional[str] = None,
    stderr_path: Optional[str] = None,
    events_path: Optional[str] = None,
    env_extra: Optional[dict] = None,
    wait_ready_s: float = 0.0,
    python: Optional[str] = None,
    popen_factory: Optional[Callable[..., Any]] = None,
    lock_factory: Optional[Callable[[str], Any]] = None,
    pid_alive_fn: Callable[[Any], bool] = pid_alive,
    now_fn: Callable[[], float] = time.time,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict:
    """detached 拉起独立桥看护，**秒退**（`wait_ready_s>0` 时仅做有界就绪确认）。

    Returns:
        {"launched": bool, "reason": str, "guardPid": int|None,
         "guardPath": str, "command": list}
        reason ∈ {already_running, launch_in_progress, lock_error:*, spawn_error:*,
                  ready, spawned_detached}
    """
    resolved_guard = resolve_guard_path(guard_path)
    resolved_sidecar = sidecar_path or DEFAULT_SIDECAR_PATH
    resolved_stderr = stderr_path or DEFAULT_STDERR_PATH
    # guard stdout 跟随隔离 log_dir（测试/运维），缺省 dev-default。
    resolved_stdout = (os.path.join(log_dir, "bridge_standalone_stdout.log")
                       if log_dir else DEFAULT_GUARD_STDOUT_PATH)
    # D1（2026-11-28）：剥账本后按隔离语义回注（调用方显式 env_extra 优先）。
    # 账本只能经 --env 到达桥子进程——sanitize_launcher_env 与 sanitize_bridge_env
    # 都会剥 INSTANCE_ENV_KEYS，sanitize_bridge_env 在剥后应用 extra。
    effective_extra = dict(env_extra or {})
    for _key, _value in resolve_ledger_env(os.environ).items():
        effective_extra.setdefault(_key, _value)
    # 每实例 B7 目录隔离（仅独占隔离生效）：同时注入 bridge 子进程（--env）与 guard env，
    # 保证 guard / bridge / bridge-hosted worker 读到同一隔离目录。
    for _key, _value in resolve_b7_env(os.environ).items():
        effective_extra.setdefault(_key, _value)
    command = build_guard_command(
        port,
        guard_path=resolved_guard,
        sidecar_path=resolved_sidecar,
        log_dir=log_dir,
        stderr_path=resolved_stderr,
        events_path=events_path,
        env_extra=effective_extra or None,
        python=python,
    )

    record = read_guard_record(resolved_guard)
    if record is not None:
        old_pid = record.get("pid")
        if old_pid and pid_alive_fn(old_pid) and _looks_like_guard(old_pid):
            return {"launched": False, "reason": "already_running",
                    "guardPid": int(old_pid), "guardPath": resolved_guard,
                    "command": command}
        # 陈旧 pidfile（死 pid / pid 复用已非 guard）：先删，缩短双启窗口。
        remove_guard_record(resolved_guard)

    try:
        lock = (lock_factory or _default_lock_factory)(_launch_lock_path())
        acquired = bool(lock.acquire())
    except Exception as exc:  # noqa: BLE001 —— launcher 必须显式失败不抛
        return {"launched": False, "reason": "lock_error:%r" % (exc,),
                "guardPid": None, "guardPath": resolved_guard, "command": command}
    if not acquired:
        return {"launched": False, "reason": "launch_in_progress",
                "guardPid": None, "guardPath": resolved_guard, "command": command}

    try:
        os.makedirs(os.path.dirname(resolved_stdout), exist_ok=True)
        os.makedirs(os.path.dirname(resolved_stderr), exist_ok=True)
        env = sanitize_launcher_env(os.environ)
        # 每实例 B7 目录：guard 进程自身也要看到（sanitize 会剥 tag/offset，故在此回注
        # 已派生的 EUREKA_B7_DIR；隐式共享下 resolve_b7_env 为空、不改变默认）。
        env.update(resolve_b7_env(os.environ))
        out = open(resolved_stdout, "a", encoding="utf-8")
        err = open(resolved_stderr, "a", encoding="utf-8")
        try:
            kwargs = build_detached_popen_kwargs(
                env=env, stdout_handle=out, stderr_handle=err)
            factory = popen_factory or subprocess.Popen
            proc = factory(command, **kwargs)
        finally:
            out.close()
            err.close()
        guard_pid = getattr(proc, "pid", None)
        if guard_pid is None and isinstance(proc, dict):
            guard_pid = proc.get("pid")
        ready = False
        if wait_ready_s > 0 and guard_pid is not None:
            deadline = now_fn() + float(wait_ready_s)
            while now_fn() < deadline:
                rec = read_guard_record(resolved_guard)
                if rec and rec.get("pid") == guard_pid and pid_alive_fn(guard_pid):
                    ready = True
                    break
                sleep_fn(0.2)
        return {
            "launched": True,
            "reason": "ready" if ready else "spawned_detached",
            "guardPid": guard_pid,
            "guardPath": resolved_guard,
            "command": command,
            "guardStdout": resolved_stdout,
            "guardStderr": resolved_stderr,
            "ready": ready,
        }
    except Exception as exc:  # noqa: BLE001 —— 拉起失败显式回报（不抛）
        return {"launched": False, "reason": "spawn_error:%r" % (exc,),
                "guardPid": None, "guardPath": resolved_guard, "command": command}
    finally:
        try:
            lock.release()
        except Exception:  # noqa: BLE001
            pass


# ---- B7 worker guard（f37 W5-02，2026-10-29） --------------------------------------
#
# 定位：在独立桥看护内叠加 **B7 worker 看护**。铁律：
# - **只看** `b7/status.json` / worker CPU / 队列深度（tick 容量 1）；
# - **只重启 worker**（精确单 PID，按 status.pid 或本 guard 记录的 b7WorkerPid）；
# - **绝不杀桥**（桥 pid 来自 sidecar，命中即拒绝动作，仅告警）；
# - 退避 + 重启预算（窗口内次数上限），超限只告警不风暴重启；
# - 子进程一律无窗 + 低于正常优先级（Windows），不产生可见窗。
#
# 默认关闭（P0 不启 dev；P1/P2 集成期以 `EUREKA_B7_GUARD=1` 或 `--b7-guard` 开启）。

DEFAULT_B7_DIR = _b7_protocol.default_b7_dir()
DEFAULT_B7_POLL_INTERVAL_S = 5.0
DEFAULT_B7_MISS_THRESHOLD = 2
DEFAULT_B7_LAG_THRESHOLD_MS = 10_000
DEFAULT_B7_QUEUE_DEPTH_LIMIT = 1
DEFAULT_B7_CPU_ALERT_PCT = 50.0
DEFAULT_B7_CPU_RESTART_PCT = 90.0
DEFAULT_B7_RESTART_BACKOFF_S = 5.0
DEFAULT_B7_RESTART_BACKOFF_MAX_S = 300.0
DEFAULT_B7_RESTART_BUDGET = 5
DEFAULT_B7_RESTART_BUDGET_WINDOW_S = 900.0
DEFAULT_B7_WORKER_WAIT_S = 5.0
DEFAULT_B7_STATUS_MAX_BYTES = 64 * 1024
_BELOW_NORMAL_PRIORITY_CLASS = 0x00004000

B7_STATES = ("idle", "running", "degraded", "failed")


def resolve_b7_dir(explicit: Optional[str] = None, env: Optional[dict] = None) -> str:
    """解析 B7 目录：显式参数 → `EUREKA_B7_DIR` → 隔离实例派生 → `<模块0>/data/b7`。

    派生仅对**独占隔离**实例（`EUREKA_ISOLATION=full` / `EUREKA_SELF_ITERATION=1`）生效，
    按 `EUREKA_INSTANCE_TAG` / `EUREKA_SPECTRUM_OFFSET` 得 `b7-<token>`；默认共享逐字不变。
    """
    env = os.environ if env is None else env
    if explicit:
        return os.path.abspath(explicit)
    configured = env.get("EUREKA_B7_DIR")
    if configured:
        return os.path.abspath(configured)
    if _b7_protocol.instance_isolation_active(env):
        derived = _b7_protocol.instance_b7_dirname(DEFAULT_B7_DIR, env)
        if derived:
            return derived
    return DEFAULT_B7_DIR


def resolve_b7_env(base_env: Optional[dict] = None) -> dict:
    """按隔离语义解析需回注给 guard/bridge 的 `EUREKA_B7_DIR`（缺省 `{}`）。

    - 已有 `EUREKA_B7_DIR` → `{}`（`sanitize_*_env` 不剥该键，原值天然透传）；
    - 非独占隔离（默认共享）→ `{}`（共享作用域 = 同一缺省目录，禁止每实例分叉）；
    - 独占隔离且有 tag/offset → `{"EUREKA_B7_DIR": <b7-token>}`，由 launcher 同时注入
      guard 进程 env 与 `--env`（bridge 子进程），保证 guard / bridge / worker 同目录。
    """
    env = base_env if base_env is not None else os.environ
    if str(env.get("EUREKA_B7_DIR") or "").strip():
        return {}
    if not _b7_protocol.instance_isolation_active(env):
        return {}
    derived = _b7_protocol.instance_b7_dirname(DEFAULT_B7_DIR, env)
    return {"EUREKA_B7_DIR": derived} if derived else {}


def b7_guard_is_enabled(explicit: Optional[bool] = None, env: Optional[dict] = None) -> bool:
    """B7 看护开关：显式布尔优先；否则 env（缺省 **关闭**，P0 安全默认）。"""
    if explicit is not None:
        return bool(explicit)
    env = os.environ if env is None else env
    raw = str(env.get("EUREKA_B7_GUARD", "0")).strip().lower()
    return raw not in ("", "0", "false", "no", "off")


def read_b7_status(path: str) -> Optional[dict]:
    """读 `b7/status.json`（只读；缺失/损坏/超限/非对象 → None，不伪造）。"""
    try:
        if not os.path.isfile(path):
            return None
        if os.path.getsize(path) > DEFAULT_B7_STATUS_MAX_BYTES:
            return None
        with open(path, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def _b7_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def classify_b7_status(
    status: Optional[dict],
    *,
    expected: bool,
    status_present: Optional[bool] = None,
    pid_alive_fn: Callable[[Any], bool] = pid_alive,
    bridge_pid: Optional[int] = None,
    self_pid: Optional[int] = None,
    lag_threshold_ms: int = DEFAULT_B7_LAG_THRESHOLD_MS,
    queue_depth_limit: int = DEFAULT_B7_QUEUE_DEPTH_LIMIT,
) -> dict:
    """把 status 分类为 `{action, needs_restart, immediate, reasons, stale, ...}`。

    纯函数（无 IO/无副作用），单位与阈值显式；**不解释** `reason_code`、
    不定义计数规则（`persistentInconsistencies` 等对 guard 不透明）。
    """
    present = (status is not None) if status_present is None else bool(status_present)
    result = {
        "action": "none",
        "needs_restart": False,
        "immediate": False,
        "reasons": [],
        "stale": False,
        "present": present,
        "workerPid": None,
        "state": None,
        "lagMs": None,
        "queueDepth": None,
        "unsafePid": False,
    }
    reasons = result["reasons"]
    if not present and status is None:
        if expected:
            reasons.append("status_missing")
            result.update(needs_restart=True, stale=True)
        else:
            reasons.append("status_absent")
        return result
    if status is None:
        reasons.append("status_invalid")
        result.update(needs_restart=True, stale=True)
        return result

    result["state"] = status.get("state") if isinstance(status.get("state"), str) else None
    pid = _b7_int(status.get("pid"))
    lag = _b7_int(status.get("lagMs"))
    queue_depth = _b7_int(status.get("queueDepth"))
    result["workerPid"] = pid
    result["lagMs"] = lag
    result["queueDepth"] = queue_depth

    if pid is not None and pid > 0 and pid in (bridge_pid, self_pid):
        reasons.append("unsafe_pid_bridge_or_guard")
        result.update(unsafePid=True, action="alert", stale=True)
        return result
    if pid is None or pid <= 0:
        reasons.append("pid_unknown")
        result.update(needs_restart=True, stale=True)
    elif not pid_alive_fn(pid):
        reasons.append("pid_dead")
        result.update(needs_restart=True, stale=True)

    state = result["state"]
    if state == "failed":
        reasons.append("state_failed")
        result.update(needs_restart=True, immediate=True, stale=True)
    elif state == "degraded":
        reasons.append("degraded")
    elif state is None or state not in B7_STATES:
        reasons.append("state_unknown")
        result.update(needs_restart=True)

    if lag is None:
        reasons.append("status_invalid")
        result["needs_restart"] = True
    elif lag > lag_threshold_ms:
        reasons.append("lag_high")
        result["needs_restart"] = True
    if queue_depth is None:
        reasons.append("status_invalid")
        result["needs_restart"] = True
    elif queue_depth > queue_depth_limit:
        reasons.append("queue_over")
        result["needs_restart"] = True
    if status.get("integrity") == "failed":
        reasons.append("integrity_failed")

    alert_only = ("degraded" in reasons) or ("integrity_failed" in reasons)
    if result["needs_restart"]:
        result["action"] = "restart"
    elif alert_only:
        result["action"] = "alert"
    return result


class B7GuardState:
    """看护状态（miss 计数 / 重启退避 / 窗口预算）；不承载业务状态。"""

    def __init__(self) -> None:
        self.misses = 0
        self.restart_streak = 0
        self.restart_times: list = []
        self.next_restart_at = 0.0
        self.managed_pid: Optional[int] = None
        self.last_reason: Optional[str] = None

    def reset_healthy(self) -> None:
        self.misses = 0
        self.restart_streak = 0
        self.next_restart_at = 0.0

    def record_attempt(
        self,
        now_s: float,
        *,
        backoff_s: float = DEFAULT_B7_RESTART_BACKOFF_S,
        backoff_max_s: float = DEFAULT_B7_RESTART_BACKOFF_MAX_S,
    ) -> float:
        """记录一次重启尝试并推进退避（指数 ×2，封顶）；返回下次最早可重启时刻。"""
        self.misses = 0
        self.restart_streak += 1
        exponent = min(self.restart_streak - 1, 10)
        delay = min(backoff_s * (2 ** exponent), backoff_max_s)
        self.next_restart_at = now_s + delay
        self.restart_times.append(now_s)
        return self.next_restart_at

    def budget_ok(
        self,
        now_s: float,
        *,
        budget: int = DEFAULT_B7_RESTART_BUDGET,
        window_s: float = DEFAULT_B7_RESTART_BUDGET_WINDOW_S,
    ) -> bool:
        """窗口内重启次数是否仍在预算内（超限 → 只告警）。"""
        cutoff = now_s - window_s
        self.restart_times = [t for t in self.restart_times if t >= cutoff]
        return len(self.restart_times) < budget


def b7_spawn_creation_flags() -> int:
    """B7 worker 子进程旗标：无窗（硬约束）+ 低于正常优先级（Windows）。"""
    if os.name == "nt":
        return _NO_WINDOW | _BELOW_NORMAL_PRIORITY_CLASS
    return 0


def sample_process_cpu_pct(pid: Any, interval_s: float = 0.15) -> Optional[float]:
    """采样单进程 CPU 占用百分比（有界：单次两样本，≤0.5 s；不可得返回 None）。

    优先 psutil（跨平台）；缺库时 Windows 用 GetProcessTimes 两样本差分；
    其余平台返回 None（guard 按未知处理，不误杀）。
    """
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return None
    interval_s = max(0.05, min(float(interval_s), 0.5))
    try:
        import psutil  # type: ignore
    except ImportError:
        psutil = None
    if psutil is not None:
        try:
            proc = psutil.Process(pid)
            proc.cpu_percent(None)
            time.sleep(interval_s)
            return float(proc.cpu_percent(None))
        except Exception:  # noqa: BLE001 —— 采样失败按未知
            return None
    if os.name != "nt":
        return None
    import ctypes

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        def _snapshot() -> Optional[tuple]:
            creation = ctypes.c_ulonglong()
            exit_time = ctypes.c_ulonglong()
            kernel = ctypes.c_ulonglong()
            user = ctypes.c_ulonglong()
            ok = kernel32.GetProcessTimes(
                handle, ctypes.byref(creation), ctypes.byref(exit_time),
                ctypes.byref(kernel), ctypes.byref(user))
            if not ok:
                return None
            return kernel.value + user.value, time.monotonic()

        first = _snapshot()
        if first is None:
            return None
        time.sleep(interval_s)
        second = _snapshot()
        if second is None:
            return None
        delta_cpu = max(0, second[0] - first[0])  # 100 ns units
        delta_wall = max(1e-6, second[1] - first[1])
        return round(delta_cpu / 1e7 / delta_wall * 100.0, 2)
    finally:
        kernel32.CloseHandle(handle)


def build_b7_worker_env(
    base_env: dict,
    b7_dir: str,
    extra: Optional[dict] = None,
) -> dict:
    """构造 worker 子进程 env：剔实例偏移族键 → extra → 强制 PYTHONPATH / B7 目录。"""
    env = {str(k): str(v) for k, v in dict(base_env).items()}
    for key in INSTANCE_ENV_KEYS:
        env.pop(key, None)
    if extra:
        env.update({str(k): str(v) for k, v in extra.items()})
    env["PYTHONPATH"] = _MODULES_DIR
    env["EUREKA_B7_DIR"] = os.path.abspath(b7_dir)
    return env


def make_b7_spawn_fn(
    *,
    b7_dir: str,
    log_dir: Optional[str] = None,
    cmd: Optional[list] = None,
    env: Optional[dict] = None,
    max_bytes: Optional[int] = None,
    backup_count: Optional[int] = None,
) -> Callable[[], Optional[int]]:
    """构造 worker 拉起函数（无窗；B7 独立日志；默认命令缺模块时 fail-closed）。"""
    try:
        from . import u0_log_rotation as log_rotation
    except ImportError:  # pragma: no cover —— 脚本方式运行兜底
        import u0_log_rotation as log_rotation  # type: ignore

    default_cmd = cmd is None
    argv = list(cmd) if cmd is not None else [
        sys.executable, "-m", "模块0_核适配层.b7_worker"]
    worker_path = os.path.join(_MODULE_DIR, "b7_worker.py")
    policy = log_rotation.resolve_policy(max_bytes, backup_count)
    log_root = log_dir or os.path.join(b7_dir, "logs")

    def _spawn() -> Optional[int]:
        if default_cmd and not os.path.isfile(worker_path):
            # W3A 未落地：不伪造进程、不报假重启（由调用方转 alert）。
            return None
        log_path = log_rotation.b7_worker_log_path(log_root)
        fh = log_rotation.open_rotated_append(log_path, policy)
        try:
            child_env = build_b7_worker_env(env or os.environ, b7_dir)
            # 宿主死亡看护：worker 以 guard 为 parent，guard 消失后自行退出（防孤儿）。
            child_env["EUREKA_B7_PARENT_PID"] = str(os.getpid())
            proc = subprocess.Popen(
                argv,
                cwd=_MODULE_DIR,
                env=child_env,
                stdout=fh,
                stderr=subprocess.STDOUT,
                creationflags=b7_spawn_creation_flags(),
            )
        finally:
            fh.close()
        return int(proc.pid)

    return _spawn


def _b7_guard_log(message: str, log_dir: Optional[str]) -> None:
    """B7 看护独立日志（轮转；失败只影响日志，不影响看护）。"""
    if not log_dir:
        return
    try:
        from . import u0_log_rotation as log_rotation
    except ImportError:  # pragma: no cover
        import u0_log_rotation as log_rotation  # type: ignore
    try:
        path = log_rotation.b7_guard_log_path(log_dir)
        log_rotation.append_line(path, "[b7-guard %s] %s" % (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), message))
    except Exception:  # noqa: BLE001 —— 日志故障不打断看护
        pass


def _update_guard_b7_record(guard_path: str, **fields: Any) -> bool:
    """把 B7 看护字段追加进既有 guard pidfile（缺失则不伪造新文件）。"""
    if not guard_path:
        return False
    record = read_guard_record(guard_path)
    if record is None:
        return False
    record.update(fields)
    record["b7UpdatedAtMs"] = int(time.time() * 1000)
    return write_guard_record(guard_path, record)


def tick_b7_guard(
    *,
    b7_dir: str,
    guard_path: str = "",
    state: Optional[B7GuardState] = None,
    pid_alive_fn: Callable[[Any], bool] = pid_alive,
    cpu_fn: Optional[Callable[[int], Optional[float]]] = None,
    stop_pid_fn: Callable[[Any], bool] = stop_pid,
    wait_dead_fn: Optional[Callable[[int], bool]] = None,
    spawn_fn: Optional[Callable[[], Optional[int]]] = None,
    bridge_pid: Optional[int] = None,
    self_pid: Optional[int] = None,
    now_s: Optional[float] = None,
    miss_threshold: int = DEFAULT_B7_MISS_THRESHOLD,
    lag_threshold_ms: int = DEFAULT_B7_LAG_THRESHOLD_MS,
    queue_depth_limit: int = DEFAULT_B7_QUEUE_DEPTH_LIMIT,
    cpu_alert_pct: float = DEFAULT_B7_CPU_ALERT_PCT,
    cpu_restart_pct: float = DEFAULT_B7_CPU_RESTART_PCT,
    backoff_s: float = DEFAULT_B7_RESTART_BACKOFF_S,
    backoff_max_s: float = DEFAULT_B7_RESTART_BACKOFF_MAX_S,
    budget: int = DEFAULT_B7_RESTART_BUDGET,
    budget_window_s: float = DEFAULT_B7_RESTART_BUDGET_WINDOW_S,
    worker_wait_s: float = DEFAULT_B7_WORKER_WAIT_S,
    log_fn: Optional[Callable[[str], None]] = None,
    log_dir: Optional[str] = None,
) -> dict:
    """单次看护 tick（有界：无循环、无长阻塞；只重启 worker，绝不杀桥）。

    返回报告：`{action, reasons, workerPid, stoppedPid, newPid, cpuPct, misses,
    stale, present, backoffRemainingS, managedPid}`；`action ∈
    {none, wait, alert, restart}`。
    """
    state = state or B7GuardState()
    now_s = time.monotonic() if now_s is None else float(now_s)
    status_path = os.path.join(b7_dir, "status.json")
    present = os.path.isfile(status_path)
    status = read_b7_status(status_path) if present else None
    record = read_guard_record(guard_path) if guard_path else None
    managed = state.managed_pid
    if managed is None and isinstance(record, dict):
        candidate = record.get("b7WorkerPid")
        managed = candidate if isinstance(candidate, int) else None
    expected = bool(present or managed)

    classified = classify_b7_status(
        status,
        expected=expected,
        status_present=present,
        pid_alive_fn=pid_alive_fn,
        bridge_pid=bridge_pid,
        self_pid=self_pid,
        lag_threshold_ms=lag_threshold_ms,
        queue_depth_limit=queue_depth_limit,
    )
    reasons = list(classified["reasons"])
    worker_pid = classified["workerPid"] if classified["workerPid"] else managed
    needs_restart = bool(classified["needs_restart"])
    immediate = bool(classified["immediate"])

    cpu_pct: Optional[float] = None
    if cpu_fn is not None and worker_pid and pid_alive_fn(worker_pid):
        try:
            cpu_pct = cpu_fn(worker_pid)
        except Exception:  # noqa: BLE001 —— CPU 采样失败按未知（不误杀）
            cpu_pct = None
    if cpu_pct is not None:
        if cpu_pct >= cpu_restart_pct:
            reasons.append("cpu_runaway")
            needs_restart = True
        elif cpu_pct >= cpu_alert_pct:
            reasons.append("cpu_high")

    report = {
        "action": "none",
        "reasons": reasons,
        "workerPid": worker_pid,
        "stoppedPid": None,
        "newPid": None,
        "cpuPct": cpu_pct,
        "misses": state.misses,
        "stale": bool(classified["stale"]),
        "present": present,
        "backoffRemainingS": 0.0,
        "managedPid": managed,
        "state": classified["state"],
        "lagMs": classified["lagMs"],
        "queueDepth": classified["queueDepth"],
    }

    def _emit(message: str) -> None:
        if log_fn is not None:
            try:
                log_fn(message)
            except Exception:  # noqa: BLE001
                pass
        _b7_guard_log(message, log_dir)

    if not needs_restart:
        alert_only = bool(reasons) and (
            classified["action"] == "alert" or "cpu_high" in reasons)
        if alert_only:
            report["action"] = "alert"
            state.misses = 0
        else:
            state.reset_healthy()
        report["misses"] = state.misses
        if report["action"] != "none":
            _emit("action=%s reasons=%s workerPid=%s" % (
                report["action"], ",".join(reasons), worker_pid))
        return report

    state.misses += 1
    if not immediate and state.misses < max(1, miss_threshold):
        report["action"] = "wait"
        report["misses"] = state.misses
        return report

    remaining = max(0.0, state.next_restart_at - now_s)
    if remaining > 0:
        report["action"] = "wait"
        report["backoffRemainingS"] = round(remaining, 3)
        report["misses"] = state.misses
        return report
    if not state.budget_ok(now_s, budget=budget, window_s=budget_window_s):
        report["action"] = "alert"
        reasons.append("restart_budget_exhausted")
        state.misses = 0
        report["misses"] = 0
        _emit("action=alert reasons=%s（预算耗尽，不重启）" % ",".join(reasons))
        return report

    target = worker_pid
    if target and target in (bridge_pid, self_pid):
        report["action"] = "alert"
        reasons.append("refuse_kill_bridge_or_guard")
        _emit("action=alert 拒绝动作：pid=%s 是桥/看护自身" % target)
        return report

    stopped_pid = None
    if target and pid_alive_fn(target):
        if stop_pid_fn(target):
            stopped_pid = int(target)
            waiter = wait_dead_fn or _wait_dead
            try:
                waiter(int(target))
            except Exception:  # noqa: BLE001 —— 等待死亡失败不阻塞重起
                pass
    report["stoppedPid"] = stopped_pid

    new_pid: Optional[int] = None
    spawn_error: Optional[str] = None
    if spawn_fn is not None:
        try:
            new_pid = spawn_fn()
        except Exception as exc:  # noqa: BLE001 —— 拉起失败只告警
            spawn_error = str(exc)
    else:
        spawn_error = "no_spawn_fn"

    if new_pid:
        state.managed_pid = int(new_pid)
        state.record_attempt(now_s, backoff_s=backoff_s, backoff_max_s=backoff_max_s)
        report["action"] = "restart"
        report["newPid"] = int(new_pid)
        report["misses"] = 0
        _update_guard_b7_record(
            guard_path,
            b7WorkerPid=int(new_pid),
            b7Restarts=int((record or {}).get("b7Restarts") or 0) + 1,
            b7LastAction="restart",
            b7LastReason=reasons[0] if reasons else None,
        )
        _emit("action=restart reasons=%s stoppedPid=%s newPid=%s" % (
            ",".join(reasons), stopped_pid, new_pid))
        return report

    # 拉起失败：仍消耗退避（防每 tick 反复 spawn），只告警。
    state.record_attempt(now_s, backoff_s=backoff_s, backoff_max_s=backoff_max_s)
    report["action"] = "alert"
    report["misses"] = 0
    reasons.append("spawn_failed" if spawn_error else "spawn_unavailable")
    _update_guard_b7_record(
        guard_path,
        b7LastAction="alert",
        b7LastReason=reasons[-1],
    )
    _emit("action=alert reasons=%s spawnError=%s" % (
        ",".join(reasons), spawn_error))
    return report


# ---- status / stop（可注入依赖，供套件无副作用验证） -------------------------------


def build_guard_payload(
    port: int,
    sidecar_path: str,
    host: str = "127.0.0.1",
    *,
    events_path: Optional[str] = None,
    create_time_fn: Optional[Callable[[Any], Optional[float]]] = None,
) -> dict:
    """guard pidfile 载荷（字段 = 单人真相源；--status/--stop 共读）。

    `createTime`（ISO）/ `createTimeMs`（int）= 进程出生证（防 pid 复用）；取不到则
    null，**不抛**。`eventsPath`（add-only）呈现事件真实落点（修正 F-8）。
    """
    pid = os.getpid()
    create_fn = create_time_fn or get_process_create_time
    try:
        created = create_fn(pid)
    except Exception:  # noqa: BLE001 —— 出生证失败不阻塞 pidfile
        created = None
    create_time: Optional[str] = None
    create_time_ms: Optional[int] = None
    if created is not None:
        try:
            create_time_ms = int(float(created) * 1000)
            create_time = datetime.fromtimestamp(float(created)).astimezone().isoformat()
        except (TypeError, ValueError, OSError, OverflowError):
            create_time = None
            create_time_ms = None
    payload = {
        "schemaVersion": "1.0.0",
        "kind": "bridge_standalone_guard",
        "pid": pid,
        "bridgeHost": host,
        "bridgePort": int(port),
        "sidecarPath": sidecar_path,
        "startedAtMs": int(time.time() * 1000),
        "asOf": datetime.now().astimezone().isoformat(),
        "createTime": create_time,
        "createTimeMs": create_time_ms,
    }
    if events_path:
        payload["eventsPath"] = events_path
    return payload


def status_report(
    guard_path: str,
    *,
    pid_alive_fn: Callable[[Any], bool] = pid_alive,
    health_fn: Optional[Callable[[], Optional[dict]]] = None,
) -> dict:
    """只读状态：guard 存活 + 桥 healthz + sidecar pid 对账（不触发任何动作）。"""
    record = read_guard_record(guard_path)
    if record is None:
        return {"guardPresent": False, "guardPath": guard_path}
    pid = record.get("pid")
    alive = bool(pid_alive_fn(pid))
    health: Optional[dict] = None
    if health_fn is not None:
        try:
            health = health_fn()
        except Exception:  # noqa: BLE001 —— 探测失败按不健康呈现
            health = None
    # healthz 真实应答经 _send_success 包 {"data": {...}} 外层；解包内层取 pid。
    health_payload = health
    if isinstance(health, dict) and isinstance(health.get("data"), dict):
        health_payload = health["data"]
    sidecar = read_guard_record(record.get("sidecarPath") or "")
    return {
        "guardPresent": True,
        "guardPath": guard_path,
        "eventsPath": record.get("eventsPath"),
        "guard": {"pid": pid, "alive": alive,
                  "startedAtMs": record.get("startedAtMs"),
                  "createTime": record.get("createTime"),
                  "createTimeMs": record.get("createTimeMs")},
        "bridge": {
            "bridgePort": record.get("bridgePort"),
            "healthy": health is not None,
            "healthPid": (health_payload or {}).get("pid") if isinstance(health_payload, dict) else None,
            "sidecarPid": (sidecar or {}).get("pid"),
        },
    }


def stop_flow(
    guard_path: str,
    *,
    pid_alive_fn: Callable[[Any], bool] = pid_alive,
    stop_pid_fn: Callable[[Any], bool] = stop_pid,
    wait_dead_fn: Optional[Callable[[int], bool]] = None,
) -> dict:
    """停止流：**仅在 guard pidfile 存在时**才动作（防误杀他栈桥）。

    停止权（`guardian_config.STOP_AUTHORITY`）：**共享桥只由 bridge standalone
    `--stop` 停止**；`start_dev --stop` 只停本实例自有进程，永不按端口/按名杀桥。
    本函数只停 guard pidfile 里记录的**该 guard 及其自有桥**（sidecar 口一致才停）。

    顺序 = 先停 guard（防其在停桥窗口内经互斥重起把桥拉起）→ 再停其桥
    （pid 取 sidecar 现值；仅当 sidecar 的 bridgePort 与记录一致才停，防拿错件）。
    杀进程全部精确单 PID；guard pidfile 最终清除（幂等）。
    """
    record = read_guard_record(guard_path)
    if record is None:
        return {"stopped": False, "reason": "no guard pidfile", "guardPath": guard_path,
                "guardPid": None, "guardKilled": False, "bridgePid": None,
                "bridgeKilled": False, "pidfileRemoved": False}
    guard_pid = record.get("pid")
    guard_killed = False
    if guard_pid and pid_alive_fn(guard_pid):
        guard_killed = bool(stop_pid_fn(guard_pid))
        if wait_dead_fn is not None:
            wait_dead_fn(int(guard_pid))
    bridge_pid = None
    bridge_killed = False
    sidecar = read_guard_record(record.get("sidecarPath") or "")
    if sidecar is not None:
        sidecar_port = sidecar.get("bridgePort")
        record_port = record.get("bridgePort")
        port_match = (sidecar_port == record_port) or not isinstance(record_port, int)
        candidate = sidecar.get("pid")
        if port_match and candidate and pid_alive_fn(candidate):
            bridge_pid = candidate
            bridge_killed = bool(stop_pid_fn(candidate))
    # f37 W5-02：本 guard 若托管过 B7 worker，按记录的精确 PID 一并停（不杀桥/不树杀）。
    b7_worker_pid = record.get("b7WorkerPid")
    b7_worker_killed = False
    protected = {guard_pid, bridge_pid, sidecar.get("pid") if sidecar else None}
    if (isinstance(b7_worker_pid, int) and b7_worker_pid > 0
            and b7_worker_pid not in protected and pid_alive_fn(b7_worker_pid)):
        b7_worker_killed = bool(stop_pid_fn(b7_worker_pid))
    removed = remove_guard_record(guard_path)
    return {
        "stopped": True, "guardPath": guard_path, "guardPid": guard_pid,
        "guardKilled": guard_killed, "bridgePid": bridge_pid,
        "bridgeKilled": bridge_killed, "pidfileRemoved": removed,
        "b7WorkerPid": b7_worker_pid if isinstance(b7_worker_pid, int) else None,
        "b7WorkerKilled": b7_worker_killed,
    }


# ---- 看护运行（复用 SharedBridgeSupervisor） --------------------------------------


def _parse_port_from_base(base: str) -> Optional[int]:
    try:
        return int(str(base).rstrip("/").rsplit(":", 1)[-1])
    except (TypeError, ValueError):
        return None


def resolve_kernel_endpoint(explicit_base: Optional[str] = None) -> tuple[Optional[str], str]:
    """D15（f36 W8）：桥→核寻址单源解析。

    顺序：显式覆盖（runbook/`--env`，健康才采用）→ lease（健康校验）→ canonical 4096 单次
    探测 → absent。**不扫描区间、不读 runtime_ports 旧值**。
    返回 `(base_url|None, source)`；source ∈ `{explicit, lease, canonical, absent}`。
    """
    try:
        from . import u0_kernel_adapter as kernel_adapter
    except ImportError:  # pragma: no cover —— 直接以脚本方式运行时的兜底
        import u0_kernel_adapter as kernel_adapter  # type: ignore

    # F701 R13.5 P2：strict backend（prokaryon）只认显式 base，**不回落** lease/canonical 4096。
    # 2026-12-15（chatbox/lazy 桥先起、核后起）：显式 base 即使核暂未健康也保留（桥自身
    # fail-closed，核由 prewarm 拉起后按 TTL 重探恢复）；缺显式 base ⇒ absent（不回落）。
    if kernel_adapter.kernel_backend() == "prokaryon":
        strict_base = (explicit_base or "").rstrip("/")
        if strict_base:
            return strict_base, "explicit"
        return None, "absent"

    if explicit_base:
        port = _parse_port_from_base(explicit_base)
        if port and kernel_adapter._sync_health_ok(port):
            return str(explicit_base).rstrip("/"), "explicit"
    port, source = kernel_adapter.resolve_shared_kernel_endpoint()
    if port is not None:
        return f"http://127.0.0.1:{port}", source
    return None, "absent"


def resolve_events_path(explicit: Optional[str] = None) -> str:
    """事件落点：显式 `--events` → 缺省 `DEFAULT_EVENTS_PATH`（修正 F-8）。

    旧行为在未显式 `--events` 时回落到 `bridge_guardian.EVENTS_PATH`
    （`bridge_guardian_events.log`），与文档/runbook 指向的
    `bridge_standalone_events.log` 不符（取证「查无此文件」）。
    """
    return explicit or DEFAULT_EVENTS_PATH


def run_guard(
    *,
    port: int = DEFAULT_BRIDGE_PORT,
    guard_path: str = DEFAULT_GUARD_PATH,
    sidecar_path: str = DEFAULT_SIDECAR_PATH,
    log_dir: Optional[str] = None,
    stderr_path: Optional[str] = None,
    events_path: Optional[str] = None,
    miss_threshold: int = DEFAULT_MISS_THRESHOLD,
    poll_interval_s: float = DEFAULT_POLL_INTERVAL_S,
    env_extra: Optional[dict] = None,
    b7_dir: Optional[str] = None,
    b7_guard_enabled: Optional[bool] = None,
    b7_poll_interval_s: float = DEFAULT_B7_POLL_INTERVAL_S,
    b7_miss_threshold: int = DEFAULT_B7_MISS_THRESHOLD,
) -> int:
    """常驻看护主循环（阻塞；Ctrl+C / 进程终止退出）。

    Returns:
        0 = 正常退出；2 = 首启失败（fail-loud，不做孤儿妥协）；3 = 已在运行（拒绝双看护）。
    """
    if _ROOT not in sys.path:
        sys.path.insert(0, _ROOT)
    import bridge_guardian

    existing = read_guard_record(guard_path)
    if existing is not None:
        old_pid = existing.get("pid")
        if pid_alive(old_pid):
            _log("已有看护在运行 pid=%s（fail-loud，拒绝双看护）" % old_pid)
            return 3
        _log("清理陈旧 guard pidfile（pid=%s 已不在）" % old_pid)
        remove_guard_record(guard_path)

    child_env = sanitize_bridge_env(os.environ, port, extra=env_extra)
    # B7 目录单源：guard 与 bridge 必须读到同一目录（防「guard 派生、bridge 缺省」分叉）。
    # 优先级 = 显式 --b7-dir → env_extra/os.environ 的 EUREKA_B7_DIR → 隔离派生 → 缺省。
    _b7_env_source = dict(os.environ)
    _b7_env_source.update(env_extra or {})
    b7_root = resolve_b7_dir(b7_dir, env=_b7_env_source)
    child_env["EUREKA_B7_DIR"] = b7_root
    # P1a-7（2026-12-01）：桥写合并泵批刷间隔下调 20 -> 10ms（首帧/增量可见量化
    # 收紧约 10ms）。`--env` 显式给定优先；未给则注入本默认。回滚 = 删除本行
    # 并重启看护（回落 u0_capacity_params.py:119 缺省 20ms；亦可 --env 置 20）。
    child_env.setdefault("EUREKA_BRIDGE_COALESCE_FLUSH_MS", "10")
    # D15（f36 W8）：注入核寻址（lease 单源；显式活口优先；absent 不注入、不扫描）。
    kernel_base, kernel_source = resolve_kernel_endpoint(child_env.get("EUREKA_KERNEL_BASE_URL"))
    if kernel_base is not None:
        child_env["EUREKA_KERNEL_BASE_URL"] = kernel_base
        child_env["EUREKA_KERNEL_PORT"] = str(_parse_port_from_base(kernel_base))
    else:
        child_env.pop("EUREKA_KERNEL_BASE_URL", None)
        child_env.pop("EUREKA_KERNEL_PORT", None)
        _log("核地址不可解析（lease/canonical 均不可用）——桥以 absent 启动（不扫描）")
    child_env["EUREKA_KERNEL_PORT_SOURCE"] = kernel_source
    # 显式给定的隔离落点（测试/运维）在消毒后回注；缺省保持 dev-default 发现链。
    if sidecar_path:
        child_env["EUREKA_BRIDGE_SIDECAR_PATH"] = sidecar_path
    if log_dir:
        child_env["EUREKA_BRIDGE_LOG_DIR"] = log_dir
    stderr_target = stderr_path or DEFAULT_STDERR_PATH
    events_target = resolve_events_path(events_path)

    spawn_fn = bridge_guardian.make_spawn_fn(
        cmd=[sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
        cwd=_MODULE_DIR, env=child_env, stderr_path=stderr_target)
    supervisor = bridge_guardian.SharedBridgeSupervisor(
        bridge_port=port,
        spawn_fn=spawn_fn,
        sidecar_path=sidecar_path,
        events_path=events_target,
        log_fn=_log,
        stderr_path=stderr_target,
        miss_threshold=miss_threshold,
        poll_interval_s=poll_interval_s,
    )
    payload = build_guard_payload(port, sidecar_path, events_path=events_target)
    if not write_guard_record(guard_path, payload):
        _log("guard pidfile 不可写——fail-loud 退出")
        return 2
    # f37 W5-02：B7 worker 看护（默认关闭；只看 status/CPU/队列，只重启 worker）。
    b7_active = b7_guard_is_enabled(b7_guard_enabled)
    b7_state = B7GuardState()
    b7_log_dir = log_dir or os.path.join(b7_root, "logs")
    b7_spawn = make_b7_spawn_fn(b7_dir=b7_root, log_dir=b7_log_dir)
    next_b7_tick = time.monotonic()
    code = 0
    try:
        if supervisor.health_fn() is not None:
            supervisor.attach()
            outcome = "attached"
        else:
            outcome = supervisor.spawn_initial()
            if outcome not in ("spawned", "already_healthy"):
                _log("桥首启失败（%s）——fail-loud 退出" % outcome)
                return 2
        _log("独立桥看护就绪 pid=%s port=%s sidecar=%s outcome=%s b7Guard=%s b7Dir=%s"
             % (os.getpid(), port, sidecar_path, outcome, b7_active, b7_root))
        while True:
            time.sleep(1.0)
            if not b7_active or time.monotonic() < next_b7_tick:
                continue
            next_b7_tick = time.monotonic() + max(0.5, float(b7_poll_interval_s))
            try:
                bridge_pid = None
                bridge_sidecar = read_guard_record(sidecar_path)
                if isinstance(bridge_sidecar, dict):
                    candidate = bridge_sidecar.get("pid")
                    bridge_pid = candidate if isinstance(candidate, int) else None
                report = tick_b7_guard(
                    b7_dir=b7_root,
                    guard_path=guard_path,
                    state=b7_state,
                    spawn_fn=b7_spawn,
                    cpu_fn=sample_process_cpu_pct,
                    bridge_pid=bridge_pid,
                    self_pid=os.getpid(),
                    miss_threshold=b7_miss_threshold,
                    log_dir=b7_log_dir,
                )
                if report["action"] not in ("none", "wait"):
                    _log("b7 guard: action=%s reasons=%s workerPid=%s newPid=%s"
                         % (report["action"], ",".join(report["reasons"]),
                            report["workerPid"], report["newPid"]))
            except Exception as exc:  # noqa: BLE001 —— 看护异常不得杀桥/退出
                _log("b7 guard tick 异常（不杀桥、不退出）: %s" % exc)
    except KeyboardInterrupt:
        _log("接收中断，停止看护")
    finally:
        supervisor.request_stop()
        supervisor.terminate_owned_bridge()
        remove_guard_record(guard_path)
        _log("看护退出清理完成")
    return code


# ---- CLI --------------------------------------------------------------------------


def _parse_env_pairs(pairs: list) -> dict:
    env: dict = {}
    for item in pairs or []:
        if "=" not in item:
            raise SystemExit("--env 须为 KEY=VALUE: %r" % item)
        key, value = item.split("=", 1)
        env[key] = value
    return env


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="u0_bridge_standalone",
        description="独立桥看护（F21 R10 W10-5）：桥脱离任一 start_dev 树 + 自动重启 + guard pidfile")
    parser.add_argument("--status", action="store_true", help="只读状态（不触碰任何进程）")
    parser.add_argument("--stop", action="store_true",
                        help="停本看护 + 其桥（仅 guard pidfile 存在时；精确单 PID）。"
                             "停止权：共享桥唯一由本 --stop 停止（START_DEV/他栈永不按端口杀）")
    parser.add_argument("--port", type=int, default=None,
                        help="桥期望口（缺省 EUREKA_BRIDGE_PORT 或 %d）" % DEFAULT_BRIDGE_PORT)
    parser.add_argument("--guard-path", default=None,
                        help="guard pidfile 路径（缺省 EUREKA_BRIDGE_STANDALONE_GUARD_PATH 或 %s）"
                             % DEFAULT_GUARD_PATH)
    parser.add_argument("--sidecar", default=None, help="桥 sidecar 路径（缺省 dev-default 链）")
    parser.add_argument("--log-dir", default=None, help="桥日志目录（测试/隔离）")
    parser.add_argument("--stderr", default=None, help="桥 stderr 合流落盘（缺省 %s）" % DEFAULT_STDERR_PATH)
    parser.add_argument("--events", default=None, help="看护事件落盘（缺省 %s）" % DEFAULT_EVENTS_PATH)
    parser.add_argument("--miss-threshold", type=int, default=None,
                        help="连续 healthz 失败门槛（缺省 %d = 单点 guardian_config；"
                             "env EUREKA_BRIDGE_MISS_THRESHOLD 可覆盖）" % DEFAULT_MISS_THRESHOLD)
    parser.add_argument("--poll-interval", type=float, default=None,
                        help="探活周期秒（缺省 %s）" % DEFAULT_POLL_INTERVAL_S)
    parser.add_argument("--env", action="append", default=[],
                        help="消毒后注入桥子进程的 KEY=VALUE（可重复；测试/运维钩子）")
    parser.add_argument("--b7-dir", default=None,
                        help="B7 目录（status.json 所在；缺省 EUREKA_B7_DIR 或 %s）" % DEFAULT_B7_DIR)
    parser.add_argument("--b7-guard", dest="b7_guard", action="store_true", default=None,
                        help="启用 B7 worker 看护（缺省由 EUREKA_B7_GUARD 决定；默认关）")
    parser.add_argument("--no-b7-guard", dest="b7_guard", action="store_false",
                        help="禁用 B7 worker 看护")
    parser.add_argument("--b7-poll-interval", type=float, default=None,
                        help="B7 看护周期秒（缺省 %s）" % DEFAULT_B7_POLL_INTERVAL_S)
    args = parser.parse_args(argv)

    guard_path = resolve_guard_path(args.guard_path)
    port = (args.port if args.port is not None
            else int(os.environ.get("EUREKA_BRIDGE_PORT", str(DEFAULT_BRIDGE_PORT))))
    env_extra = _parse_env_pairs(args.env)

    if args.status:
        def _health() -> Optional[dict]:
            if _ROOT not in sys.path:
                sys.path.insert(0, _ROOT)
            import bridge_guardian

            return bridge_guardian.default_health_fn(
                "http://127.0.0.1:%d/healthz" % port)

        report = status_report(guard_path, health_fn=_health)
        report.setdefault("bridge", {})["expectPort"] = port
        print(json.dumps(report, ensure_ascii=False))
        return 0

    if args.stop:
        report = stop_flow(guard_path, wait_dead_fn=_wait_dead)
        print(json.dumps(report, ensure_ascii=False))
        return 0

    return run_guard(
        port=port,
        guard_path=guard_path,
        sidecar_path=args.sidecar or DEFAULT_SIDECAR_PATH,
        log_dir=(args.log_dir or os.environ.get("EUREKA_BRIDGE_LOG_DIR")),
        stderr_path=(args.stderr or os.environ.get("EUREKA_BRIDGE_STDERR_PATH")),
        events_path=args.events,
        miss_threshold=(args.miss_threshold if args.miss_threshold is not None
                        else DEFAULT_MISS_THRESHOLD),
        poll_interval_s=(args.poll_interval if args.poll_interval is not None
                         else DEFAULT_POLL_INTERVAL_S),
        env_extra=env_extra,
        b7_dir=args.b7_dir,
        b7_guard_enabled=args.b7_guard,
        b7_poll_interval_s=(args.b7_poll_interval if args.b7_poll_interval is not None
                            else DEFAULT_B7_POLL_INTERVAL_S),
    )


if __name__ == "__main__":
    sys.exit(main())
