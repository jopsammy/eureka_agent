"""f29 WP4 / FC4 · eureka 源配置 mask / 双投影 / compat 的**离线计划层**。

定位
----
把 E6 的生效设置（`u0_eureka_settings`）翻译成一份**可交付给核启动侧的计划**：
哪些路径应进入上下文、哪些应被屏蔽或作为只读投影、需要哪些启动 env、需要哪份显式
eureka 配置，以及这份计划本身是否已经"真正生效"。

边界（诚实边界，不得省略）
--------------------------
- **只读**：不写任何配置文件、不设置任何进程 env、不触核/网络。
- **不是核侧真实屏蔽**：`mask` / `dual_projection` 的 `enforcement` 为
  `requires_launch_env`，真实生效需要核启动侧注入 `OPENCODE_DISABLE_PROJECT_CONFIG=1`
  （+ 显式 eureka 配置）。本模块只产出计划，**不得据此宣称 FC4 已闭合**。
- **加载语义同源**：`loads` / `context_paths` / `masked_paths` / `projection_paths`
  / `token_estimate` 全部来自 `u0_eureka_settings.build_manifest`，本模块**不另造第二套语义**。
- **`.trae` 不是核加载面**：核只读 `.opencode` / 项目 `AGENTS.md` / `config.instructions`；
  对 `.trae` 的 `masked` 只是声明性标记（no-op），计划中以 `warnings` 明示。

用法
----
    from 模块0_核适配层.u0_eureka_mask import resolve_mask, build_mask_plan
    plan = build_mask_plan(project_root=r"D:\\proj")
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

try:  # 包内导入（测试与正常消费路径）
    from .u0_eureka_settings import (
        SOURCES,
        SettingsInvalid,
        build_manifest,
        load_effective,
        validate_settings,
    )
except ImportError:  # pragma: no cover - 直接脚本方式运行时的回退
    from u0_eureka_settings import (  # type: ignore
        SOURCES,
        SettingsInvalid,
        build_manifest,
        load_effective,
        validate_settings,
    )

MASK_MODES = ("mask", "dual_projection", "compat")

ENFORCEMENT_CONFIG_ONLY = "config_only_plan"
ENFORCEMENT_LAUNCH_ENV = "requires_launch_env"
ENFORCEMENT_KERNEL_CHANGE = "requires_kernel_change"

_PROJECT_CONFIG_DISABLE_ENV = "OPENCODE_DISABLE_PROJECT_CONFIG"
_DUAL_PROJECTION_MARKERS = {
    "EUREKA_MASK_MODE": "dual_projection",
    "EUREKA_MASK_SOURCES_READONLY": "1",
}

_EUREKA_CONFIG_REL = os.path.join(".eureka", "config", "opencode.json")
_DEFAULT_EUREKA_INSTRUCTIONS = [".eureka/rules/*.md"]
_DEFAULT_EUREKA_SKILLS_PATHS = [".eureka/skills"]


def _validate_effective(settings: Any, origin: str) -> Dict[str, Any]:
    """对生效设置做结构 + 跨字段校验；非法即 fail-closed（不得静默当 compat）。"""
    if not isinstance(settings, dict):
        raise SettingsInvalid([f"{origin}:not-an-object"])
    errors = validate_settings(settings)
    if errors:
        raise SettingsInvalid([f"{origin}:{e}" for e in errors])

    mask = settings.get("mask") or {}
    migration = settings.get("migration") or {}
    mask_mode = mask.get("mode")
    migration_mode = migration.get("mode")
    if mask_mode not in MASK_MODES:
        raise SettingsInvalid([f"{origin}:mask.mode invalid: {mask_mode!r}"])
    if mask_mode != "compat" and migration_mode != "migrated":
        raise SettingsInvalid(
            [f"{origin}:mask.mode={mask_mode} requires migration.mode=migrated (got {migration_mode!r})"]
        )
    return settings


def resolve_mask(
    project_root: str,
    settings: Optional[Dict[str, Any]] = None,
    global_root: Optional[str] = None,
) -> Dict[str, Any]:
    """解析生效 mask 设置（项目级 > 全局级 > 内置默认）。

    Args:
        project_root: 工程根（其下 `.eureka/config/settings.json`）。
        settings: 已解析的生效设置（如 UI 侧已持有）；缺省从磁盘读取。
        global_root: 全局 `.eureka` 根；缺省 `~/.eureka`。

    Returns:
        {"ok","source","settings","mode","migration_mode","sources","targets",
         "fail_closed","warnings","errors"}

    Raises:
        SettingsInvalid: 生效设置非法（含跨字段约束）或分层读取出现错误。
            绝不静默降级为 compat。
    """
    warnings: List[str] = []

    if settings is None:
        effective = load_effective(project_root, global_root)
        if effective["errors"]:
            raise SettingsInvalid(list(effective["errors"]))
        source = effective["source"]
        settings = effective["settings"]
    else:
        source = "provided"

    _validate_effective(settings, source)

    mask = settings.get("mask") or {}
    migration = settings.get("migration") or {}
    mask_mode = mask.get("mode")
    migration_mode = migration.get("mode", "compat")
    sources = [s for s in migration.get("sources") or list(SOURCES) if s in SOURCES]
    targets = [t for t in mask.get("targets") or [] if t in SOURCES]

    if mask_mode != "compat" and set(targets) != set(sources):
        warnings.append(
            "mask.targets is not consumed by build_manifest; effective source set follows "
            "migration.sources. Keep targets == sources to avoid a false sense of per-source masking."
        )

    return {
        "ok": True,
        "source": source,
        "settings": settings,
        "mode": mask_mode,
        "migration_mode": migration_mode,
        "sources": sources,
        "targets": targets,
        "fail_closed": mask_mode != "compat",
        "warnings": warnings,
        "errors": [],
    }


def _kernel_env(mask_mode: str) -> Dict[str, str]:
    """启动侧应注入的 env（本函数只构建，不设置）。"""
    if mask_mode == "compat":
        return {}
    env = {_PROJECT_CONFIG_DISABLE_ENV: "1"}
    if mask_mode == "dual_projection":
        env.update(_DUAL_PROJECTION_MARKERS)
    return env


def _kernel_config(project_root: str) -> Dict[str, Any]:
    """显式 eureka 配置的预期路径与建议内容（只描述，不写文件）。"""
    path = os.path.join(project_root, _EUREKA_CONFIG_REL)
    return {
        "path": path,
        "exists": os.path.isfile(path),
        "suggested": {
            "instructions": list(_DEFAULT_EUREKA_INSTRUCTIONS),
            "skills": {"paths": list(_DEFAULT_EUREKA_SKILLS_PATHS)},
        },
        "note": (
            "本文件由启动侧/迁移编排决定是否创建；U0 计划层不写文件。"
            "显式配置用于在禁用项目配置后补回 eureka 的 instructions 与 skills。"
        ),
    }


def build_mask_plan(
    project_root: str,
    settings: Optional[Dict[str, Any]] = None,
    global_root: Optional[str] = None,
) -> Dict[str, Any]:
    """构建 mask / 双投影 / compat 的离线计划。

    Returns:
        计划字典；`loads` 等加载语义直接复用 `build_manifest`。
        `enforcement` 表明这份计划能否仅靠配置生效：
        - `compat` -> `config_only_plan`（无需屏蔽）
        - `mask` / `dual_projection` -> `requires_launch_env`（必须启动侧注入 env）
        `enforcement_applied` 恒为 False：本计划未设置 env、未写配置、未触核。

    Raises:
        SettingsInvalid: 同 `resolve_mask`。
    """
    resolved = resolve_mask(project_root, settings=settings, global_root=global_root)
    mask_mode = resolved["mode"]
    settings_doc = resolved["settings"]
    manifest = build_manifest(settings_doc, project_root)

    kernel_env = _kernel_env(mask_mode)
    kernel_config = _kernel_config(project_root)
    enforcement = ENFORCEMENT_CONFIG_ONLY if mask_mode == "compat" else ENFORCEMENT_LAUNCH_ENV

    warnings = list(resolved["warnings"])

    if mask_mode != "compat":
        warnings.append(
            ".trae is not a kernel-loaded surface; its `masked` flags are declarative only. "
            "Only .opencode / project AGENTS.md / config.instructions affect kernel context."
        )
        warnings.append(
            f"{_PROJECT_CONFIG_DISABLE_ENV} also excludes project AGENTS.md/CLAUDE.md and "
            "project .opencode skills; provide eureka instructions via the explicit config."
        )
        warnings.append(
            "Plan is static: no env was applied and no config was written. Real masking requires "
            "launch-side env injection (enforcement=requires_launch_env)."
        )
        if not kernel_config["exists"]:
            warnings.append(f"explicit eureka config not found: {kernel_config['path']}")

    if mask_mode == "dual_projection":
        warnings.append(
            "EUREKA_MASK_MODE / EUREKA_MASK_SOURCES_READONLY are eureka-side markers only; "
            "the kernel does not recognize them. Read-only projection still needs enforcement."
        )

    return {
        "ok": True,
        "mode": mask_mode,
        "migration_mode": resolved["migration_mode"],
        "sources": resolved["sources"],
        "targets": resolved["targets"],
        "source_layer": resolved["source"],
        "loads": manifest["loads"],
        "context_paths": manifest["context_paths"],
        "masked_paths": manifest["masked_paths"],
        "projection_paths": manifest["projection_paths"],
        "missing": manifest["missing"],
        "file_count": manifest["file_count"],
        "char_count": manifest["char_count"],
        "token_estimate": manifest["token_estimate"],
        "kernel_env": kernel_env,
        "kernel_config": kernel_config,
        "enforcement": enforcement,
        "enforcement_applied": False,
        "fail_closed": resolved["fail_closed"],
        "warnings": warnings,
        "errors": [],
    }


__all__ = [
    "MASK_MODES",
    "ENFORCEMENT_CONFIG_ONLY",
    "ENFORCEMENT_LAUNCH_ENV",
    "ENFORCEMENT_KERNEL_CHANGE",
    "resolve_mask",
    "build_mask_plan",
]
