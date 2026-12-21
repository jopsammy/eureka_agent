"""F701 E0-REAL-ARM · 基线臂真实 provider 装配（DeepSeek；**只读 auth.json，不复制密钥**）。

与 ``arm_env.start_baseline`` 的差异**只有 provider 面**：

  - 不起本地 fake provider；opencode serve 使用真实 ``deepseek/deepseek-flash``（AGENTS v47 模型纪律）；
  - 密钥从 ``~/.local/share/opencode/auth.json`` 的 ``["deepseek"]["key"]`` **只读进内存**，
    仅通过 opencode 子进程 env ``DEEPSEEK_API_KEY`` 注入（不写任何副本/凭据文件）；
  - 把公开目录缓存 ``~/.cache/opencode/models.json`` 复制进隔离 ``XDG_CACHE_HOME``
    （否则 catalog 拉不到 → ``ProviderModelNotFoundError``）；
  - 其余（mirror 5ms 轮询 / baseline_adapter canonical 前端 / 清理）**完全复用既有实现**，
    不改其语义。

返回形状与 ``arm_env.start_baseline`` 对齐（``base_url`` / ``db``=mirror ``arm.db`` /
``opencode_pid`` / ``adapter_pid`` / ``ports`` / ``root``），另加 ``provider="real"``。

纪律：所有子进程无窗（``creationflags=0x08000000``）；``stop()`` 直接复用
``arm_env.stop``（只按记录 PID 精确终止 + 端口释放断言）。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from typing import Any

from arm_env import (
    NOWIN,
    _candidate_ports,
    _cleanup_files,
    _terminate_pid,
    _wait_http_ok,
    _wait_port,
    opencode_exe,
    stop as arm_stop,
)

HERE = os.path.dirname(os.path.abspath(__file__))
AUTH_PATH = os.path.expanduser("~/.local/share/opencode/auth.json")
CATALOG_PATH = os.path.expanduser("~/.cache/opencode/models.json")

DEFAULT_MODEL = "deepseek/deepseek-flash"
DEFAULT_SMALL_MODEL = "deepseek/deepseek-flash"

DENY_PERMISSION = {
    "bash": "deny",
    "edit": "deny",
    "write": "deny",
    "webfetch": "deny",
    "task": "deny",
}


# ------------------------------------------------------------------ secrets
def read_deepseek_key() -> str:
    """只读 auth.json 内存取值；不打印、不落盘、不返回给任何证据文件。"""
    with open(AUTH_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    entry = data.get("deepseek") or {}
    if entry.get("type") != "api":
        return ""
    return str(entry.get("key") or "")


def _iter_files(root: str):
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            yield os.path.join(dirpath, name)


def secret_disk_check(root: str, key: str, max_bytes: int = 32 * 1024 * 1024) -> dict[str, Any]:
    """断言隔离 root 内无 auth.json 副本，且无密钥子串落盘（只报计数/路径，不报内容）。"""
    auth_files: list[str] = []
    key_hits: list[str] = []
    scanned = 0
    skipped = 0
    needle = key.encode("utf-8") if key else b""
    for path in _iter_files(root):
        if os.path.basename(path).lower() == "auth.json":
            auth_files.append(path)
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        if size > max_bytes:
            skipped += 1
            continue
        if not needle:
            continue
        try:
            with open(path, "rb") as fh:
                blob = fh.read()
        except OSError:
            continue
        scanned += 1
        if needle in blob:
            key_hits.append(path)
    return {
        "root": root,
        "auth_json_files": auth_files,
        "auth_json_copy_count": len(auth_files),
        "key_substring_hits": key_hits,
        "files_scanned": scanned,
        "files_skipped_oversize": skipped,
        "ok": not auth_files and not key_hits,
    }


# ----------------------------------------------------------------- baseline
def start_baseline_real(
    run_dir: str,
    offset: int = 49,
    model: str = DEFAULT_MODEL,
    port: int = 0,
    small_model: str = DEFAULT_SMALL_MODEL,
) -> dict[str, Any]:
    """起真实 provider 基线臂：隔离 XDG opencode serve(real) + adapter + mirror。"""
    run_dir = os.path.abspath(run_dir)
    os.makedirs(run_dir, exist_ok=True)
    root = os.path.join(run_dir, "baseline_root")
    for sub in ("data", "config", "state", "cache", "work"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    cfg_dir = os.path.join(root, "config", "opencode")
    os.makedirs(cfg_dir, exist_ok=True)

    key = read_deepseek_key()
    if not key:
        raise RuntimeError("deepseek_api_key_missing_in_auth_json")
    if not os.path.isfile(CATALOG_PATH):
        raise RuntimeError(f"models_catalog_missing: {CATALOG_PATH}")

    oc_proc = None
    mirror = None
    adapter = None
    log_handles: list[Any] = []
    try:
        # 1) 公开目录缓存 seed（非密钥；避免隔离 cache 下 catalog 拉取失败）
        os.makedirs(os.path.join(root, "cache", "opencode"), exist_ok=True)
        shutil.copyfile(CATALOG_PATH, os.path.join(root, "cache", "opencode", "models.json"))

        # 2) 隔离 XDG + 真实 provider 配置（密钥不写进配置；仅 env 注入）
        cfg = {
            "$schema": "https://opencode.ai/config.json",
            "model": model,
            "small_model": small_model,
            "permission": dict(DENY_PERMISSION),
        }
        if os.environ.get("F701_DISABLE_TITLE", "1") == "1":
            cfg["agent"] = {"title": {"disable": True}}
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
            "OPENCODE_DISABLE_PROJECT_CONFIG": "true",
            # 内存 key → 子进程 env；不落盘、不写 auth.json 副本
            "DEEPSEEK_API_KEY": key,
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
            if _wait_port(candidate, 45.0) and _wait_http_ok(
                f"http://127.0.0.1:{candidate}/session", 20.0,
                predicate=lambda body: isinstance(body, list),
            ):
                oc_port = candidate
                break
            _terminate_pid(oc_proc.pid, 5.0)
            oc_proc = None
        if oc_proc is None or oc_port is None:
            raise RuntimeError("opencode_not_ready")

        # 4) mirror（5ms 轮询 opencode DB → sidecar；既有实现，不改语义）
        from mirror import Mirror

        source_db = os.path.join(root, "data", "opencode", "opencode.db")
        sidecar_db = os.path.join(run_dir, "arm.db")
        mirror = Mirror(source_db, sidecar_db).start()

        # 5) canonical adapter（既有实现，不改语义）
        from baseline_adapter import BaselineAdapter

        adapter = BaselineAdapter(
            opencode_base_url=f"http://127.0.0.1:{oc_port}",
            mirror=mirror,
            offset=int(offset) if offset is not None else None,
            opencode_pid=oc_proc.pid,
            opencode_port=oc_port,
        ).start()
        mirror.resolver = adapter.canonical_of_opencode

        health = _wait_http_ok(f"{adapter.base_url}/healthz", 15.0,
                               predicate=lambda body: isinstance(body, dict) and body.get("ok") is True)
        if health is None:
            raise RuntimeError("baseline_adapter_not_ready")

        return {
            "kind": "baseline",
            "arm": "baseline",
            "provider": "real",
            "model": model,
            "small_model": small_model,
            "root": root,
            "base_url": adapter.base_url,
            "db": sidecar_db,
            "source_db": source_db,
            "offset": int(offset) if offset is not None else None,
            "ports": {
                "adapter": adapter.port,
                "opencode": oc_port,
            },
            "pids": {
                "opencode": oc_proc.pid,
                "adapter": os.getpid(),
            },
            "opencode_pid": oc_proc.pid,
            "adapter_pid": os.getpid(),
            "_handles": {
                "oc_proc": oc_proc,
                "mirror": mirror,
                "adapter": adapter,
                "logs": log_handles,
            },
        }
    except Exception:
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
        if oc_proc is not None:
            _terminate_pid(oc_proc.pid, 5.0)
        _cleanup_files(log_handles)
        raise


def stop(state: dict[str, Any] | None) -> dict[str, Any]:
    """复用 arm_env.stop（只按记录 PID 精确清理；幂等）。"""
    return arm_stop(state)
