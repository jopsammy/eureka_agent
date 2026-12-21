# -*- coding: utf-8 -*-
"""f26 C9：把提示词段栈的当前档位产出落到 eureka 系统提示可读取的文件。

背景（`test_reports/f26/w1/clean_20261103/gate_package.md §二`）：段库
`prompt_segments.collect_segments` 行为正确，但无生产调用方；eureka 系统提示
唯一装配点是 cherry 主进程 `OpenCodeKernelManager.ts`（prompt 内追加
`{file:...active.md}`）。本模块是该装配链的模块0 侧 sink：

- 指挥档 → 写入指挥纪律段；
- 狂奔档（疯狂）→ 写入「指挥档关闭人类干涉版本」的疯狂纪律段（不向人类提问/对齐，
  未闭合前不得终止或暂停）；
- 常规档 → 写空文件（`{file:}` 仍可解析，提示不变）；
- 无命中 / 未知档 → 空文件（不抛错）。

不变量：
- **原子写**：先写同目录临时文件再 ``os.replace``，核读取不会看到半截内容；
- **文件恒存在**：无命中写空文件；``ensure_active_segment_file`` 供启动兜底
  （`opencode` 的 `{file:}` 缺文件会在 config 解析期报错）；
- **不承载状态**：本模块不缓存档位，档位真相仍在模块3/模块7。
"""

from __future__ import annotations

import os
import pathlib
from typing import Iterable

from .prompt_segments import collect_segments

__all__ = [
    "ACTIVE_SEGMENT_PATH",
    "PROMPT_SEGMENT_PATH_ENV",
    "write_active_segment",
    "ensure_active_segment_file",
    "read_active_segment",
]

# 5A：实例隔离覆盖。自迭代/并行实例可经 env 指向本实例段文件，避免把
# 共享 `active.md`（生产 eureka 提示词装配点）写成测试档位段。
PROMPT_SEGMENT_PATH_ENV = "EUREKA_PROMPT_SEGMENT_PATH"

ACTIVE_SEGMENT_PATH = (
    pathlib.Path(__file__).resolve().parent / "data" / "prompt_segments" / "active.md"
)


def _resolve_path(path: pathlib.Path | str | None) -> pathlib.Path:
    """显式 path > env 覆盖 > userData 派生 > 共享默认 `ACTIVE_SEGMENT_PATH`。"""
    if path is not None:
        return pathlib.Path(path)
    override = os.environ.get(PROMPT_SEGMENT_PATH_ENV)
    if override:
        return pathlib.Path(override)
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return (pathlib.Path(user_data).expanduser() / "prompt_segments" / "active.md")
    return ACTIVE_SEGMENT_PATH


def write_active_segment(
    mode_name: str,
    features: Iterable[str] = (),
    path: pathlib.Path | str | None = None,
) -> str:
    """按档位写 active 段文件，返回写入的文本。

    无命中写空文件（不是删除），保证 cherry prompt 的 `{file:}` 始终可解析。
    """
    text = collect_segments(mode_name, features)
    target = _resolve_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.tmp.{os.getpid()}")
    tmp.write_text(text, encoding="utf-8", newline="")
    os.replace(tmp, target)
    return text


def ensure_active_segment_file(path: pathlib.Path | str | None = None) -> pathlib.Path:
    """确保 active 段文件存在（缺则创建空文件），返回路径。"""
    target = _resolve_path(path)
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("", encoding="utf-8", newline="")
    return target


def read_active_segment(path: pathlib.Path | str | None = None) -> str:
    """读取 active 段文件文本（缺文件视为空串，不抛错）。"""
    target = _resolve_path(path)
    try:
        return target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
