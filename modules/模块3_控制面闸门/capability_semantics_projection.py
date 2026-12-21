# -*- coding: utf-8 -*-
"""f28 I4 · 能力语义投影生产者（模块3 → public 契约形状）。

定位
    模块3 仍是能力语义的**唯一权威源**。本文件只做一件事：把权威语义表
    （``capability_semantics.all_capabilities()``）序列化为符合
    ``public/schema/capability/capability_semantics.schema.json`` 的 JSON 投影，
    供模块0（核适配层）读取/校验。它**不包含**第二套能力清单或第二套幂等分类。

边界
    - 只读 ``capability_semantics`` / ``capability_keys``（同模块内）；不 import 模块0。
    - 输出前强制 ``validate_semantics()``（fail-closed）；语义表与 keys 不一致即拒绝生成。
    - 纯函数 + 原子写（tmp -> os.replace）；无网络、无进程、无状态。
    - 生成物 = 派生投影，不是第二真相源；由契约测试对机制层做漂移门禁。

用法
    ``python -m 模块3_控制面闸门.capability_semantics_projection --out <path>``
    ``python -m 模块3_控制面闸门.capability_semantics_projection --out <path> --check``
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from typing import Any, Dict, Optional

#: 本投影遵循的公共契约结构版本（= public schema 的 schemaVersion）。
CONTRACT_SCHEMA_VERSION = "1.0.0"

#: 生成物默认落位（模块3 自有 data 目录；模块0 以 env 覆盖或读此默认）。
DEFAULT_PROJECTION_REL = os.path.join(
    "modules", "模块3_控制面闸门", "data", "capability_semantics.projection.json"
)


def _find_repo_root(start: str) -> str:
    current = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(current, "modules")) and os.path.isdir(
            os.path.join(current, "public")
        ):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return os.path.abspath(start)
        current = parent


_REPO_ROOT = _find_repo_root(os.path.dirname(__file__))


def default_projection_path() -> str:
    """默认发布位置（仓库根下模块3 data；模块0 侧以 env 覆盖或读此默认）。"""
    return os.path.join(_REPO_ROOT, DEFAULT_PROJECTION_REL)


def _load_semantics_module():
    """优先包内相对导入；以文件方式加载时回退到 package-qualified 导入。"""
    try:  # 生产形态：作为 模块3_控制面闸门 子模块导入
        from . import capability_semantics as sem  # type: ignore

        return sem
    except Exception:
        modules_dir = os.path.join(_REPO_ROOT, "modules")
        if modules_dir not in sys.path:
            sys.path.insert(0, modules_dir)
        import 模块3_控制面闸门.capability_semantics as sem  # type: ignore

        return sem


def build_projection(semantics_module: Optional[Any] = None) -> Dict[str, Any]:
    """把权威语义表序列化为公共契约形状（纯函数，调用前强制校验）。"""
    sem = semantics_module if semantics_module is not None else _load_semantics_module()

    # fail-closed：语义表与 capability_keys 不一致时拒绝生成。
    sem.validate_semantics()

    items = sem.all_capabilities()
    return {
        "schemaVersion": CONTRACT_SCHEMA_VERSION,
        "semanticVersion": sem.SEMANTIC_VERSION,
        "keySource": sem.KEY_SOURCE,
        "count": len(items),
        "capabilities": [
            {
                "capability": item.capability,
                "idempotency": item.idempotency,
                "requiresTarget": item.requires_target,
                "eurekaSemantic": item.eureka_semantic,
            }
            for item in items
        ],
    }


def render_projection(payload: Dict[str, Any]) -> str:
    """稳定序列化：UTF-8 / 2 空格缩进 / 保留生产者顺序 / 末尾换行。"""
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def write_projection(path: str, semantics_module: Optional[Any] = None) -> str:
    """原子写入投影文件；返回最终路径。"""
    payload = build_projection(semantics_module)
    text = render_projection(payload)
    target = os.path.abspath(path)
    directory = os.path.dirname(target) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".cap_sem_", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return target


def check_projection(path: str, semantics_module: Optional[Any] = None) -> None:
    """漂移门禁：磁盘投影必须与当前权威语义逐字段一致，否则 AssertionError。"""
    expected = build_projection(semantics_module)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            actual = json.load(handle)
    except FileNotFoundError:
        raise AssertionError(
            "能力语义投影不存在：%s（请运行 producer --out 重新生成）。" % os.path.abspath(path)
        ) from None
    except json.JSONDecodeError as exc:
        raise AssertionError(
            "能力语义投影不是合法 JSON：%s（%s）" % (os.path.abspath(path), exc)
        ) from exc
    if actual != expected:
        raise AssertionError(
            "能力语义投影已过期（磁盘 != 机制层权威）：请重跑 producer --out 重新生成。"
        )


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="生成 / 校验 f28 能力语义投影")
    parser.add_argument("--out", default=default_projection_path(), help="投影输出路径（JSON）")
    parser.add_argument(
        "--check",
        action="store_true",
        help="只校验 --out 是否与当前机制层一致（不写盘）",
    )
    args = parser.parse_args(argv)

    if args.check:
        try:
            check_projection(args.out)
        except AssertionError as exc:
            print("DRIFT: %s" % exc)
            return 2
        print("OK capability semantics projection is fresh")
        return 0

    final = write_projection(args.out)
    print(f"wrote {final}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
