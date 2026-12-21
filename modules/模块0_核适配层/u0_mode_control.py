# -*- coding: utf-8 -*-
"""F3-A：档位切换的机器令牌与最简审计。

定位
    UI 拨动是**唯一**模式调整通道。桥的 `POST /api/governance/mode` 必须携带
    `X-Eureka-Mode-Token`；令牌由桥在启动时装载（env 优先，否则生成）并写入
    受限权限文件，主进程只读该文件、只驻内存，渲染层不接触令牌。

不变量
    - 令牌**不得写日志、不得进 sidecar 明文**（sidecar 只记路径）。
    - 令牌文件创建/变更后收紧权限：Windows `icacls <file> /inheritance:r
      /grant:r "<user>":(R,W,D)`（保留 DELETE 以允许既有受限目标原子轮换）；
      POSIX `chmod 0600`。限权失败记 WARNING；seed 失败记 ERROR。
    - **落盘时序**：先 `os.replace(tmp, target)` 原子替换，再对 `target` 收紧权限；
      不得先对 tmp 收紧（Windows 去掉 DELETE/WRITE 后 `os.replace` 抛 WinError 5）。
    - **持久化失败即抛**（`ensure_token` 记 ERROR 后向上抛）：进程内不保留可用令牌，
      `verify_token` 捕获异常一律返回 False（403），绝不冒泡成 500。
      桥启动 seed 失败可感知；UI 读不到令牌文件 → fail-closed。
    - 审计 append-only：每成功切换一行 JSON（`ts/from/to/actor`；可选 `instance`）。
    - 审计写失败 = 不放行（由调用方回滚档位并返回 500）。
    - 档位持久化：`{mode, updated_at}` 原子写 `bridge_mode.json`；桥重启时回放，
      使 GET / 审计 `from` / UI 启动同步三处一致。

诚实边界
    同一用户下的高级进程仍可能读取令牌文件；绝对隔离需要 C/OS 级通道。
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import secrets
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

__all__ = [
    "TOKEN_ENV",
    "TOKEN_PATH_ENV",
    "AUDIT_PATH_ENV",
    "MODE_STATE_ENV",
    "resolve_token_path",
    "resolve_audit_path",
    "resolve_mode_state_path",
    "load_persisted_mode",
    "persist_mode",
    "ensure_token",
    "verify_token",
    "append_mode_switch_audit",
    "reset_for_test",
]

TOKEN_ENV = "EUREKA_MODE_CONTROL_TOKEN"
TOKEN_PATH_ENV = "EUREKA_MODE_TOKEN_PATH"
AUDIT_PATH_ENV = "EUREKA_MODE_AUDIT_PATH"
MODE_STATE_ENV = "EUREKA_MODE_STATE_PATH"

_MODULE_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _MODULE_DIR.parent.parent
_DEFAULT_TOKEN_PATH = _MODULE_DIR / "data" / "logs" / "bridge_mode_token"
_DEFAULT_AUDIT_PATH = _PROJECT_ROOT / ".eureka" / "config" / "mode_switch.jsonl"
_DEFAULT_MODE_STATE_PATH = _MODULE_DIR / "data" / "logs" / "bridge_mode.json"

_lock = threading.Lock()
_token: Optional[str] = None


def _user_data_dir() -> Optional[Path]:
    raw = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    return Path(raw).expanduser() if raw else None


def resolve_token_path() -> str:
    """令牌文件路径：env 覆盖 > userData 派生 > `<模块0>/data/logs/bridge_mode_token`。"""
    override = os.environ.get(TOKEN_PATH_ENV)
    if override:
        return str(Path(override))
    user_data = _user_data_dir()
    if user_data is not None:
        return str(user_data / "mode" / "bridge_mode_token")
    return str(_DEFAULT_TOKEN_PATH)


def resolve_audit_path() -> str:
    """审计路径：env 覆盖 > userData 派生 > `<工程根>/.eureka/config/mode_switch.jsonl`。"""
    override = os.environ.get(AUDIT_PATH_ENV)
    if override:
        return str(Path(override))
    user_data = _user_data_dir()
    if user_data is not None:
        return str(user_data / "mode" / "mode_switch.jsonl")
    return str(_DEFAULT_AUDIT_PATH)


def resolve_mode_state_path() -> str:
    """档位持久化路径：env 覆盖 > userData 派生 > `<模块0>/data/logs/bridge_mode.json`。"""
    override = os.environ.get(MODE_STATE_ENV)
    if override:
        return str(Path(override))
    user_data = _user_data_dir()
    if user_data is not None:
        return str(user_data / "mode" / "bridge_mode.json")
    return str(_DEFAULT_MODE_STATE_PATH)


def load_persisted_mode() -> Optional[str]:
    """读取持久化档位（重启回放真值源）；缺失/损坏 → None（调用方回默认档）。"""
    try:
        raw = Path(resolve_mode_state_path()).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    mode = data.get("mode") if isinstance(data, dict) else None
    if isinstance(mode, str) and mode.strip():
        return mode.strip()
    return None


def persist_mode(mode: str) -> str:
    """原子持久化当前档位 `{mode, updated_at}`；失败向上抛 OSError（调用方回滚）。"""
    target = Path(resolve_mode_state_path())
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.tmp.{os.getpid()}")
    payload = {
        "mode": mode,
        "updated_at": datetime.now().astimezone().isoformat(),
    }
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8", newline="")
    try:
        os.replace(tmp, target)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    return str(target)


def _read_token_file(path: str) -> Optional[str]:
    try:
        text = Path(path).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return None
    return text or None


def _restrict_permissions(path: str) -> None:
    """收紧令牌文件权限（失败升 WARNING，不泄露令牌内容）。

    Windows 授予 owner `(R,W,D)`：去继承 + 仅本人可读/写/删除。保留 DELETE 是
    为了让**既有受限目标**能被后续 `os.replace` 原子轮换（旧 `(R)` 无 DELETE 会
    让轮换报 WinError 5）。同用户边界不变；仍阻止其他用户与继承扩散。
    """
    try:
        if os.name == "nt":
            user = os.environ.get("USERNAME") or ""
            if not user:
                return
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.run(
                ["icacls", path, "/inheritance:r", "/grant:r", f"{user}:(R,W,D)"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                timeout=10,
                check=False,
            )
            if proc.returncode != 0:
                logger.warning(
                    "[WARN] mode control token ACL restriction returned rc=%s (path=%s)",
                    proc.returncode,
                    path,
                )
        else:
            os.chmod(path, 0o600)
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning(
            "[WARN] mode control token ACL restriction failed (path=%s, type=%s)",
            path,
            type(exc).__name__,
        )


def _persist_token(path: str, token: str) -> None:
    """原子落盘令牌：**先 replace 再限权**，失败清理 tmp 并向上抛 OSError。

    轮换兼容：既有目标若仍是旧 `(R)` ACL（缺 DELETE），`os.replace` 会抛
    PermissionError；此时对目标做一次 `_restrict_permissions`（新 `(R,W,D)` 含
    DELETE）后重试一次。正常路径仍保持「先 replace、后限权」（P0 不变式）。
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.tmp.{os.getpid()}")
    # tmp 用继承权限写入，不在 replace 前收紧（Windows 去继承+去 WRITE/DELETE
    # 会使 os.replace 抛 WinError 5，令牌文件永远落不了地）。
    tmp.write_text(token, encoding="utf-8", newline="")
    try:
        os.replace(tmp, target)
    except OSError:
        if not target.is_file():
            try:
                tmp.unlink()
            except OSError:
                pass
            raise
        # 既有受限目标（旧 ACL 无 DELETE）→ 放宽为 (R,W,D) 后重试一次。
        _restrict_permissions(str(target))
        try:
            os.replace(tmp, target)
        except OSError:
            try:
                tmp.unlink()
            except OSError:
                pass
            raise
    _restrict_permissions(str(target))


def _sweep_stale_temp_tokens(path: str) -> None:
    """启动时有界清理同目录陈旧令牌 tmp（仅 `<name>.tmp.*` 前缀，不碰主令牌）。

    失败只记 WARNING（不阻断启动）：残留 tmp 只扩大读取面，不影响主令牌可用性。
    """
    target = Path(path)
    try:
        parent = target.parent
        if not parent.is_dir():
            return
        for stale in parent.glob(f"{target.name}.tmp.*"):
            try:
                stale.unlink()
            except OSError:
                # 历史遗留 tmp 可能仍被旧 `(R)` ACL 收紧（无 DELETE/WRITE），
                # sweep 自身也会被拒绝；放宽 ACL 后重试一次（仅本令牌前缀）。
                _restrict_permissions(str(stale))
                try:
                    stale.unlink()
                except OSError as exc:
                    logger.warning(
                        "[WARN] stale token tmp cleanup failed (path=%s, type=%s)",
                        stale,
                        type(exc).__name__,
                    )
    except OSError as exc:
        logger.warning(
            "[WARN] stale token tmp sweep failed (dir=%s, type=%s)",
            target.parent,
            type(exc).__name__,
        )


def ensure_token(force: bool = False) -> str:
    """装载/生成令牌并确保落盘（返回内存令牌；不写日志）。

    持久化失败**不吞掉**：记录 ERROR（仅路径/异常类型，不含令牌）后向上抛
    OSError；进程内不留可用令牌 → 校验侧一律拒绝（fail-closed）。

    ACL 显式升级（12A）：即使令牌内容未变（重启场景不会触发 `_persist_token`），
    也执行一次 `_restrict_permissions`，把历史 `(R)` 收紧为 Windows `(R,W,D)`。
    """
    global _token
    with _lock:
        if _token and not force:
            return _token
        env_token = os.environ.get(TOKEN_ENV)
        token = env_token.strip() if env_token and env_token.strip() else None
        path = resolve_token_path()
        # 启动 sweep：清理历史进程遗留的令牌 tmp（仅本令牌前缀）。
        _sweep_stale_temp_tokens(path)
        if token is None:
            token = _read_token_file(path)
        if token is None:
            token = secrets.token_urlsafe(32)
        if _read_token_file(path) != token:
            try:
                _persist_token(path, token)
            except OSError as exc:
                logger.error(
                    "[ERROR] mode control token persist failed "
                    "(path=%s, type=%s); failing closed",
                    path,
                    type(exc).__name__,
                )
                raise
        else:
            # 12A：内容未变也显式收紧 ACL（重启不触发 persist 时仍升级 (R,W,D)）。
            _restrict_permissions(path)
        _token = token
        return token


def verify_token(provided: Optional[str]) -> bool:
    """恒定时间比较请求头令牌；缺失/非字符串/空串/装载失败一律 False。"""
    if not isinstance(provided, str) or not provided:
        return False
    try:
        token = ensure_token()
        return hmac.compare_digest(provided, token)
    except Exception as exc:  # noqa: BLE001 - 任何装载/持久化失败都不得冒泡成 500
        logger.error(
            "[ERROR] mode control token verify failed (type=%s); denying request",
            type(exc).__name__,
        )
        return False


def append_mode_switch_audit(
    from_mode: Optional[str],
    to_mode: str,
    actor: str = "ui",
    path: Optional[str] = None,
    instance: Optional[str] = None,
) -> str:
    """append-only 写一行切换审计；写失败向上抛（调用方回滚）。

    最简字段恒为 `ts/from/to/actor`；`instance` 为**可选**归属字段（多开时便于
    归因），缺省不写，保持既有证据形状不变。
    """
    target = Path(path) if path else Path(resolve_audit_path())
    target.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": datetime.now().astimezone().isoformat(),
        "from": from_mode,
        "to": to_mode,
        "actor": actor,
    }
    if instance:
        record["instance"] = instance
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    with open(target, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    return str(target)


def reset_for_test() -> None:
    """清空进程内令牌缓存（仅测试使用）。"""
    global _token
    with _lock:
        _token = None
