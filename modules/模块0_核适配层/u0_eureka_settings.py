"""f29 WP5 / E6 · eureka 运行时设置解析器（项目级 > 全局级 > 内置默认）。

定位
----
`settings.json` 契约（`.eureka/config/settings.schema.json` 1.0.0）的**唯一解析入口**：
把分层设置解析成「生效设置 + 加载清单 + token 估算」，供 UI 展示与机测断言使用。

边界
----
- **只读**：不写任何配置文件；不触核、不触网络。
- **整文件生效**：项目级存在即整体采用，否则全局级，否则内置默认；**不做逐键混合**。
- **加载清单 = 决策投影**：描述「按当前设置，哪些配置面应进入上下文」。
  真正的核侧屏蔽（WP4 / FC4）不在本模块内——本模块只回答 E6 的决策结果。

用法
----
    from 模块0_核适配层.u0_eureka_settings import resolve, load_effective, build_manifest
    result = resolve(project_root=r"D:\\proj", global_root=r"C:\\Users\\me\\.eureka")
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

PAIRS: Tuple[str, ...] = ("rules", "skills", "agents", "specs", "config", "documents")
SOURCES: Tuple[str, ...] = ("trae", "opencode")

# guardian 启动侧注入的 dual 投影 marker（WP4 / FC4 消费侧读取；本模块只读不写 env）。
ENV_MASK_MODE = "EUREKA_MASK_MODE"
ENV_MASK_SOURCES_READONLY = "EUREKA_MASK_SOURCES_READONLY"
DUAL_PROJECTION_MODE = "dual_projection"
DUAL_PROJECTION_READONLY = "1"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "schema_version": "1.0.0",
    "scope": "project",
    "eureka": {"initialized": False},
    "migration": {"mode": "compat", "sources": list(SOURCES), "migrated_pairs": []},
    "mask": {"mode": "compat", "targets": list(SOURCES)},
    "anchor_hotload": {"mode": "off", "anchors": []},
    "naming": {"auto": True, "prompt_ref": "config/naming-prompt.md"},
}

TEXT_EXTENSIONS = {
    ".md", ".markdown", ".txt", ".json", ".jsonl", ".yaml", ".yml",
    ".py", ".pyi", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".css",
}
MAX_FILE_BYTES = 2 * 1024 * 1024


class SettingsInvalid(ValueError):
    """设置文件不满足契约（schema / 跨字段约束）。"""

    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def _schema_path() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", ".eureka", "config", "settings.schema.json"))


def read_settings(path: str) -> Optional[Dict[str, Any]]:
    """读取单个 settings 文件；不存在返回 None；解析失败抛 SettingsInvalid。"""
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise SettingsInvalid([f"unreadable:{path}:{exc}"]) from exc
    if not isinstance(data, dict):
        raise SettingsInvalid([f"not-an-object:{path}"])
    return data


def validate_settings(doc: Dict[str, Any]) -> List[str]:
    """按 schema 校验；返回错误列表（空 = 合法）。schema 缺失时退化为结构校验。"""
    errors: List[str] = []
    try:
        import jsonschema  # type: ignore
    except Exception:  # noqa: BLE001 —— 无 jsonschema 时退化
        jsonschema = None

    schema_file = _schema_path()
    if jsonschema is not None and os.path.isfile(schema_file):
        with open(schema_file, "r", encoding="utf-8") as fh:
            schema = json.load(fh)
        for err in sorted(jsonschema.Draft7Validator(schema).iter_errors(doc), key=lambda e: list(e.path)):
            errors.append(f"{'/'.join(str(p) for p in err.path) or '<root>'}: {err.message}")
        return errors

    # 退化结构校验（与契约关键约束一致）
    for key in ("schema_version", "scope", "eureka", "migration", "mask", "anchor_hotload", "naming"):
        if key not in doc:
            errors.append(f"missing:{key}")
    migration = doc.get("migration") or {}
    mask = doc.get("mask") or {}
    if migration.get("mode") not in ("pending", "migrated", "compat"):
        errors.append("migration.mode: invalid")
    if mask.get("mode") not in ("mask", "dual_projection", "compat"):
        errors.append("mask.mode: invalid")
    if mask.get("mode") in ("mask", "dual_projection") and migration.get("mode") != "migrated":
        errors.append("mask.mode: requires migration.mode=migrated")
    if migration.get("mode") == "migrated" and not migration.get("migrated_pairs"):
        errors.append("migration.migrated_pairs: requires non-empty when migrated")
    return errors


def resolve_layers(
    project_doc: Optional[Dict[str, Any]],
    global_doc: Optional[Dict[str, Any]],
    default_doc: Optional[Dict[str, Any]] = None,
) -> Tuple[str, Dict[str, Any]]:
    """整文件优先级：project > global > default。返回 (source, settings)。"""
    if project_doc is not None:
        return "project", project_doc
    if global_doc is not None:
        return "global", global_doc
    return "default", dict(default_doc or DEFAULT_SETTINGS)


def load_effective(project_root: str, global_root: Optional[str] = None) -> Dict[str, Any]:
    """读取并解析两层设置。

    Args:
        project_root: 工程根（其下 `.eureka/config/settings.json`）。
        global_root: 全局 `.eureka` 根（其下 `config/settings.json`）；缺省 `~/.eureka`。

    Returns:
        {"source","settings","errors","layers":{"project":bool,"global":bool},"paths":{...}}
        非法层不参与生效（记录错误），但**不**静默用默认掩盖：`source` 仍按可用层选择。
    """
    project_path = os.path.join(project_root, ".eureka", "config", "settings.json")
    g_root = global_root or os.path.join(os.path.expanduser("~"), ".eureka")
    global_path = os.path.join(g_root, "config", "settings.json")

    errors: List[str] = []
    layers: Dict[str, Optional[Dict[str, Any]]] = {"project": None, "global": None}
    for name, path in (("project", project_path), ("global", global_path)):
        try:
            layers[name] = read_settings(path)
        except SettingsInvalid as exc:
            errors.extend(exc.errors)

    source, settings = resolve_layers(layers["project"], layers["global"], DEFAULT_SETTINGS)
    if source != "default":
        settings_errors = validate_settings(settings)
        if settings_errors:
            errors.extend(f"{source}:{e}" for e in settings_errors)
            source, settings = "default", dict(DEFAULT_SETTINGS)

    return {
        "source": source,
        "settings": settings,
        "errors": errors,
        "layers": {"project": layers["project"] is not None, "global": layers["global"] is not None},
        "paths": {"project": project_path, "global": global_path},
    }


def _walk_text_files(root: str) -> Tuple[int, int]:
    """返回 (file_count, char_count) —— 只统计文本类扩展名且 <= MAX_FILE_BYTES。"""
    files = 0
    chars = 0
    for base, _dirs, names in os.walk(root):
        for name in names:
            ext = os.path.splitext(name)[1].lower()
            if ext not in TEXT_EXTENSIONS:
                continue
            full = os.path.join(base, name)
            try:
                if os.path.getsize(full) > MAX_FILE_BYTES:
                    continue
                with open(full, "r", encoding="utf-8", errors="ignore") as fh:
                    chars += len(fh.read())
                files += 1
            except OSError:
                continue
    return files, chars


def build_manifest(settings: Dict[str, Any], project_root: str) -> Dict[str, Any]:
    """按生效设置计算加载清单与 token 估算（决策投影，非核侧实际加载）。"""
    migration = settings.get("migration") or {}
    mask = settings.get("mask") or {}
    migration_mode = migration.get("mode", "compat")
    mask_mode = mask.get("mode", "compat")
    sources = [s for s in migration.get("sources") or list(SOURCES) if s in SOURCES]
    initialized = bool((settings.get("eureka") or {}).get("initialized"))

    loads: List[Dict[str, Any]] = []
    missing: List[str] = []

    if initialized:
        for pair in PAIRS:
            path = os.path.join(project_root, ".eureka", pair)
            if os.path.isdir(path):
                loads.append({"kind": "eureka", "pair": pair, "path": path, "included": True})
            else:
                missing.append(path)

    for source in sources:
        for pair in PAIRS:
            path = os.path.join(project_root, f".{source}", pair)
            if not os.path.isdir(path):
                missing.append(path)
                continue
            entry: Dict[str, Any] = {
                "kind": "source",
                "source": source,
                "pair": pair,
                "path": path,
                "readable": True,
                "included": False,
                "masked": False,
                "projection": False,
            }
            if mask_mode == "mask":
                entry["masked"] = True
            elif mask_mode == "dual_projection":
                entry["projection"] = True
            else:  # compat
                entry["included"] = True
            loads.append(entry)

    context_paths = [item["path"] for item in loads if item.get("included")]
    file_count = 0
    char_count = 0
    for path in context_paths:
        f, c = _walk_text_files(path)
        file_count += f
        char_count += c

    return {
        "migration_mode": migration_mode,
        "mask_mode": mask_mode,
        "sources": sources,
        "mask_targets": [t for t in mask.get("targets") or [] if t in SOURCES],
        "eureka_initialized": initialized,
        "loads": loads,
        "missing": missing,
        "context_paths": context_paths,
        "masked_paths": [i["path"] for i in loads if i.get("masked")],
        "projection_paths": [i["path"] for i in loads if i.get("projection")],
        "file_count": file_count,
        "char_count": char_count,
        "token_estimate": char_count // 4,
    }


def _collect_paths(loads: List[Dict[str, Any]]) -> Tuple[List[str], List[str], List[str]]:
    """从 loads 派生 (context_paths, masked_paths, projection_paths)。"""
    context_paths = [i["path"] for i in loads if i.get("included")]
    masked_paths = [i["path"] for i in loads if i.get("masked")]
    projection_paths = [i["path"] for i in loads if i.get("projection")]
    return context_paths, masked_paths, projection_paths


def _count_paths(paths: List[str]) -> Tuple[int, int]:
    files = 0
    chars = 0
    for path in paths:
        f, c = _walk_text_files(path)
        files += f
        chars += c
    return files, chars


def apply_env_markers(
    manifest: Dict[str, Any],
    env: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """把 guardian 注入的 mask marker 应用到加载清单（消费侧，只读，不改核）。

     - `EUREKA_MASK_MODE=dual_projection` + `EUREKA_MASK_SOURCES_READONLY=1`
       且 settings `mask.mode=dual_projection` → 源配置**只读投影**：
       每个 `kind == "source"` 条目 `read_only=True` / `projection=True` /
       `included=False` / `masked=False`；`sources_readonly` = `mask.targets` 或
       `sources`；投影单独计 `projection_char_count` / `projection_token_estimate`，
       **不进入** `context_paths` / `token_estimate`。
     - **env 无任何 marker（两个键都缺失）且 settings `mask.mode=dual_projection`** →
       **由 settings 推导**只读投影（D-WP4-1）：语义与上条完全一致，**不 fail-closed**；
       解决 eureka 侧（bridge / renderer）拿不到核子进程 marker 的问题。
     - marker 与 `mask.mode` 不一致（env 声明 dual 但 settings=mask/compat，或 settings=dual
       但 env 只给了半个 marker）→ **fail-closed**：源条目 `masked=True` / `included=False` /
       `projection=False`，`env_mismatch=True`，`projection_mode="mismatch_fail_closed"`。
     - 无 marker 且非 dual（mask / compat / default）→ **原行为不变**（不新增 read_only）。

    `manifest["markers"]["source"]` = `"env" | "settings"`，标明本轮语义来自哪一侧。

    原地修改并返回 `manifest`；派生字段在变更后按 `loads` 重算，保持自洽。
    """
    env = env or {}
    marker_mode = env.get(ENV_MASK_MODE)
    marker_readonly = env.get(ENV_MASK_SOURCES_READONLY)
    has_env_marker = marker_mode is not None or marker_readonly is not None
    manifest["markers"] = {
        ENV_MASK_MODE: marker_mode,
        ENV_MASK_SOURCES_READONLY: marker_readonly,
        "source": "env" if has_env_marker else "settings",
    }

    settings_dual = manifest.get("mask_mode") == DUAL_PROJECTION_MODE
    env_full_dual = (
        marker_mode == DUAL_PROJECTION_MODE and marker_readonly == DUAL_PROJECTION_READONLY
    )
    env_declares_dual = (
        marker_mode == DUAL_PROJECTION_MODE or marker_readonly == DUAL_PROJECTION_READONLY
    )

    loads = manifest.get("loads") or []
    source_items = [i for i in loads if i.get("kind") == "source"]

    if (env_full_dual and settings_dual) or (not has_env_marker and settings_dual):
        # 一致（env 双 marker）或 env 缺失时由 settings 推导 → 只读投影。
        for item in source_items:
            item["read_only"] = True
            item["projection"] = True
            item["included"] = False
            item["masked"] = False
        manifest["projection_mode"] = "read_only"
        manifest["env_mismatch"] = False
        manifest["sources_readonly"] = list(
            manifest.get("mask_targets") or manifest.get("sources") or []
        )
    elif env_declares_dual or settings_dual:
        # 任一侧声明 dual 而另一侧不一致 → fail-closed，绝不静默降级。
        for item in source_items:
            item["read_only"] = False
            item["projection"] = False
            item["included"] = False
            item["masked"] = True
        manifest["projection_mode"] = "mismatch_fail_closed"
        manifest["env_mismatch"] = True
        manifest["sources_readonly"] = []
    else:
        # 无 marker：mask / compat / default 原行为不变。
        return manifest

    context_paths, masked_paths, projection_paths = _collect_paths(loads)
    file_count, char_count = _count_paths(context_paths)
    projection_files, projection_chars = _count_paths(projection_paths)
    manifest["context_paths"] = context_paths
    manifest["masked_paths"] = masked_paths
    manifest["projection_paths"] = projection_paths
    manifest["file_count"] = file_count
    manifest["char_count"] = char_count
    manifest["token_estimate"] = char_count // 4
    manifest["projection_file_count"] = projection_files
    manifest["projection_char_count"] = projection_chars
    manifest["projection_token_estimate"] = projection_chars // 4
    return manifest


def resolve(
    project_root: str,
    global_root: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """端到端解析：分层读取 → 校验 → 生效设置 → 加载清单 → 应用 mask marker。

    Args:
        project_root: 工程根。
        global_root: 全局 `.eureka` 根；缺省 `~/.eureka`。
        env: 读取 marker 的环境映射；缺省 `os.environ`（旧调用 `resolve(root, global)`
            行为兼容，仅多读两个 marker）。

    Returns:
        原字段 + `markers`（读取到的两个 marker 值）+ `manifest`（已应用 marker）。
    """
    effective = load_effective(project_root, global_root)
    manifest = build_manifest(effective["settings"], project_root)
    resolved_env = os.environ if env is None else env
    manifest = apply_env_markers(manifest, resolved_env)
    return {
        "ok": not effective["errors"],
        "errors": effective["errors"],
        "source": effective["source"],
        "settings": effective["settings"],
        "layers": effective["layers"],
        "paths": effective["paths"],
        "markers": manifest.get("markers", {}),
        "manifest": manifest,
    }


__all__ = [
    "PAIRS",
    "SOURCES",
    "DEFAULT_SETTINGS",
    "SettingsInvalid",
    "read_settings",
    "validate_settings",
    "resolve_layers",
    "load_effective",
    "build_manifest",
    "apply_env_markers",
    "resolve",
]
