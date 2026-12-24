"""ripgrep 内容搜索快路（可选加速层）。

本模块只负责「探测 rg + 跑一次 rg 搜索 + 结构化返回」；**不做权限校验**，
权限（``_search_path_allowed`` / ``_search_within`` 等）由调用方
（``builtin_tools.grep``）在把 ``base`` 交进来之前完成。

契约（冻结）：

- ``detect_rg() -> str | None``
- ``rg_search(...) -> dict``

任何异常 / rg 缺失 / 输出不可解析 / 超时都必须收敛为
``{"engine": "unavailable", "reason": ...}``，**绝不向调用方抛出**，以便上层
无缝回退到既有纯 Python walk。
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

__all__ = ["detect_rg", "rg_search"]

# Windows 捆绑 rg 候选的 LOCALAPPDATA 缺省回退（仅在 os.name == "nt" 下使用）。
_WIN_LOCALAPPDATA_FALLBACK = r"C:\Users\Default\AppData\Local"

# Windows 捆绑 rg 候选的产品目录名（Trae CN / Microsoft VS Code）。
_WIN_RG_PRODUCT_DIRS: tuple[str, ...] = ("Trae CN", "Microsoft VS Code")


def _win_candidates() -> tuple[str, ...]:
    """返回 Windows 专属的捆绑 rg 候选路径（存在才用；不硬编码为唯一依赖）。

    平台感知单点：仅在 ``os.name == "nt"`` 下拼装 LOCALAPPDATA 下的
    Trae CN / VS Code 路径；非 Windows 返回空元组——不制造 Windows-only
    路径，交由 ``detect_rg`` 的 ``EUREKA_RG_PATH`` / ``shutil.which('rg')``
    （PATH）探测。
    """
    if os.name != "nt":
        return ()
    local_app_data = os.environ.get("LOCALAPPDATA") or _WIN_LOCALAPPDATA_FALLBACK
    return tuple(
        os.path.join(
            local_app_data,
            "Programs",
            product,
            "resources",
            "app",
            "node_modules",
            "@vscode",
            "ripgrep",
            "bin",
            "rg.exe",
        )
        for product in _WIN_RG_PRODUCT_DIRS
    )


# 已知捆绑 rg 候选（平台感知取值，仅作候选，存在才返回）。
_RG_CANDIDATE_PATHS: tuple[str, ...] = _win_candidates()

# stdout 累计读取上限（命中即早停的第二道闸，防止巨量输出撑爆内存）。
_MAX_STDOUT_BYTES = 200 * 1024

_NO_WINDOW = 0x08000000


def _is_file(path: str | None) -> bool:
    return bool(path) and os.path.isfile(path)


def detect_rg() -> str | None:
    """探测可用的 rg 可执行文件。

    顺序：``EUREKA_RG_PATH``（存在且为文件）-> ``shutil.which('rg')`` ->
    已知捆绑候选路径（存在才返回）。全部不存在返回 ``None``。
    """
    env_path = os.environ.get("EUREKA_RG_PATH")
    if _is_file(env_path):
        return env_path

    which = shutil.which("rg")
    if which:
        return which

    for candidate in _RG_CANDIDATE_PATHS:
        if _is_file(candidate):
            return candidate

    return None


def _abs_path(root: Path, path_text: str) -> str:
    if os.path.isabs(path_text):
        return os.path.abspath(path_text)
    return os.path.abspath(os.path.join(str(root), path_text))


def _decode_event(raw: bytes) -> dict[str, Any] | None:
    try:
        text = raw.decode("utf-8", errors="replace").strip()
    except Exception:
        return None
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        return None


def _kill(proc: "subprocess.Popen[bytes]") -> None:
    try:
        if proc.poll() is None:
            proc.kill()
    except Exception:
        pass
    try:
        proc.wait(timeout=5)
    except Exception:
        pass


def _build_cmd(
    rg: str,
    *,
    pattern: str,
    include: str | None,
    exclude: tuple = (),
    max_results: int,
    max_file_bytes: int,
    base: Path,
) -> list[str]:
    cmd = [
        rg,
        "--no-config",
        "--no-ignore",
        "--hidden",
        "--line-number",
        "--no-heading",
        "--color=never",
        "--with-filename",
        "--json",
        "--max-filesize",
        str(max_file_bytes),
        "--max-count",
        str(max_results),
        "-e",
        pattern,
    ]
    for name in exclude:
        cmd.extend(["--glob", "!**/%s/**" % name])
        cmd.extend(["--glob", "!**/%s" % name])
    if include:
        cmd.extend(["--glob", include])
    cmd.append(str(base))
    return cmd


def rg_search(
    root,
    base,
    *,
    pattern: str,
    include: str | None,
    max_results: int,
    max_file_bytes: int,
    timeout_s: float,
    exclude: tuple = (),
) -> dict[str, Any]:
    """用 rg 搜索 ``base`` 下的内容；失败一律返回 ``unavailable``，不抛。"""
    rg = detect_rg()
    if not rg:
        return {"engine": "unavailable", "reason": "rg_not_found"}

    root_path = Path(root)
    base_path = Path(base)

    try:
        cmd = _build_cmd(
            rg,
            pattern=pattern,
            include=include,
            exclude=tuple(exclude),
            max_results=max_results,
            max_file_bytes=max_file_bytes,
            base=base_path,
        )
    except Exception as exc:  # 极端参数问题也不外泄
        return {"engine": "unavailable", "reason": f"bad_args:{type(exc).__name__}"}

    creationflags = _NO_WINDOW if os.name == "nt" else 0
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(root_path),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            shell=False,
            creationflags=creationflags,
        )
    except Exception as exc:
        return {"engine": "unavailable", "reason": f"spawn_failed:{type(exc).__name__}"}

    line_q: "queue.Queue[bytes | None]" = queue.Queue()

    def _reader() -> None:
        try:
            assert proc.stdout is not None
            for raw in iter(proc.stdout.readline, b""):
                line_q.put(raw)
        except Exception:
            pass
        finally:
            try:
                if proc.stdout is not None:
                    proc.stdout.close()
            except Exception:
                pass
            line_q.put(None)

    reader = threading.Thread(target=_reader, daemon=True)
    reader.start()

    matches: list[dict[str, Any]] = []
    scanned_files = 0
    truncated = False
    truncate_reason: str | None = None
    stdout_bytes = 0
    finished = False
    timed_out = False
    deadline = time.monotonic() + max(0.001, float(timeout_s))

    try:
        while True:
            if max_results > 0 and len(matches) >= max_results:
                truncated = True
                truncate_reason = truncate_reason or "max_results"
                break
            if stdout_bytes >= _MAX_STDOUT_BYTES:
                truncated = True
                truncate_reason = truncate_reason or "bytes"
                break

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                if matches:
                    truncated = True
                    truncate_reason = truncate_reason or "timeout"
                break

            try:
                raw = line_q.get(timeout=min(remaining, 0.1))
            except queue.Empty:
                continue

            if raw is None:
                finished = True
                break

            stdout_bytes += len(raw)
            event = _decode_event(raw)
            if event is None:
                continue

            etype = event.get("type")
            if etype == "begin":
                scanned_files += 1
            elif etype == "match":
                data = event.get("data") or {}
                path_text = (data.get("path") or {}).get("text")
                line_number = data.get("line_number")
                if path_text is None or line_number is None:
                    continue
                lines_text = (data.get("lines") or {}).get("text", "")
                matches.append(
                    {
                        "abs": _abs_path(root_path, path_text),
                        "line": int(line_number),
                        "text": lines_text.rstrip("\r\n"),
                    }
                )
                if max_results > 0 and len(matches) >= max_results:
                    truncated = True
                    truncate_reason = truncate_reason or "max_results"
                    break

            if stdout_bytes >= _MAX_STDOUT_BYTES:
                truncated = True
                truncate_reason = truncate_reason or "bytes"
                break
    except Exception as exc:
        _kill(proc)
        return {"engine": "unavailable", "reason": f"exception:{type(exc).__name__}"}

    _kill(proc)

    if not matches:
        if timed_out:
            return {"engine": "unavailable", "reason": "timeout"}
        rc = proc.returncode
        if rc is not None and rc != 0:
            return {"engine": "unavailable", "reason": f"rg_rc_{rc}"}
        if not finished and not timed_out:
            return {"engine": "unavailable", "reason": "no_output"}
        return {
            "engine": "rg",
            "matches": [],
            "truncated": False,
            "truncate_reason": None,
            "scanned_files": scanned_files,
        }

    return {
        "engine": "rg",
        "matches": matches,
        "truncated": truncated,
        "truncate_reason": truncate_reason,
        "scanned_files": scanned_files,
    }
