# -*- coding: utf-8 -*-
"""红先证：打包 staging 清单必须随包 模块14_崔判官系统，且 filter 不删 .pyd。

缺陷（RED 先证）：`modules/模块0_核适配层/u0_cui_producer.py` 顶部
`from 模块14_崔判官系统.cui.producer import ...`，但
`cherry-studio-v1.9/scripts/before-pack.js` 的 `RUNTIME_MODULES` 缺 `模块14_崔判官系统`
→ 打包后 `resources/runtime/modules` 不含模块14 → packaged 下 CUI/崔判官 producer 无法 import。

判据：
- `RUNTIME_MODULES` 含全部运行所需模块（含 模块14_崔判官系统）；
- `runtimeModuleFilter` 的字节码删除正则仅命中 .pyc/.pyo，函数体不出现 pyd；
- 用与 JS 逐字对齐的 Python 复刻（port）验证 模块14 运行所需文件全部保留、
  .pyc / test_*.py / data/* 被过滤。

离网、无 spawn、不调 node.exe、不依赖真实模块目录（只读 before-pack.js 文本）。
"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BEFORE_PACK_JS = PROJECT_ROOT / "cherry-studio-v1.9" / "scripts" / "before-pack.js"

REQUIRED_MODULES = [
    "模块0_核适配层",
    "模块1_治理事件日志",
    "模块2_状态投影引擎",
    "模块3_控制面闸门",
    "模块5p_Subagent治理域",
    "模块6_人机信号网关",
    "模块7_档位配置器",
    "模块13_Homura-s-gun锚点契约",
    "模块14_崔判官系统",
    "模块i_EurekaProkaryon",
]


def _read_js() -> str:
    assert BEFORE_PACK_JS.is_file(), f"未找到 {BEFORE_PACK_JS}"
    return BEFORE_PACK_JS.read_text(encoding="utf-8")


def _runtime_modules(js: str):
    m = re.search(r"const\s+RUNTIME_MODULES\s*=\s*\[(.*?)\]", js, re.S)
    assert m is not None, "before-pack.js 未找到 RUNTIME_MODULES 数组"
    return re.findall(r"['\"]([^'\"]+)['\"]", m.group(1))


def _filter_body(js: str) -> str:
    m = re.search(r"function\s+runtimeModuleFilter\s*\(src\)\s*\{(.*?)\n\}", js, re.S)
    assert m is not None, "before-pack.js 未找到 runtimeModuleFilter 函数体"
    return m.group(1)


def _port_filter(rel: str) -> bool:
    """与 JS runtimeModuleFilter 逐字对齐的 Python 复刻（rel 相对仓库根）。"""
    rel = rel.replace("\\", "/")
    parts = rel.split("/")
    if any(seg in {"__pycache__", ".pytest_cache", "_freeze", "-p"} for seg in parts):
        return False
    base = parts[-1]
    if re.search(r"\.(pyc|pyo)$", base, re.I):
        return False
    if re.match(r"^test_.*\.py$", base):
        return False
    if re.search(r"(^|/)data/logs(/|$)", rel):
        return False
    if re.search(r"(^|/)data/[^/]*\.(jsonl|db)$", rel, re.I):
        return False
    # 模块14 Rust 构筑中间产物 target/（~115MB）；原生扩展与 .py 保留
    if re.search(r"(^|/)模块14_崔判官系统/cui/native/target(/|$)", rel):
        return False
    return True


def test_runtime_modules_contains_all_required():
    mods = _runtime_modules(_read_js())
    missing = [m for m in REQUIRED_MODULES if m not in mods]
    assert not missing, f"RUNTIME_MODULES 缺运行所需模块：{missing}"


def test_filter_never_deletes_pyd():
    body = _filter_body(_read_js())
    # 字节码删除正则必须是 .pyc/.pyo，且函数体任何位置都不出现 pyd。
    assert "pyd" not in body.lower(), (
        "runtimeModuleFilter 出现 pyd 匹配，可能误删 native 扩展：\n" + body
    )
    assert re.search(r"\\\.\(pyc\|pyo\)\$", body), "未见预期字节码删除正则 \\.(pyc|pyo)$"


def test_filter_port_keeps_module14_runtime_files():
    # 防 port 与 JS 漂移：JS 函数体里的关键 token 都必须存在于函数体中。
    body = _filter_body(_read_js())
    for token in [
        "__pycache__",
        ".pytest_cache",
        "_freeze",
        "-p",
        "test_",
        r"data\/logs",
        r"jsonl|db",
    ]:
        assert token in body, f"JS filter 与 port 可能漂移：函数体未见 token {token!r}"

    keep = [
        "modules/模块14_崔判官系统/__init__.py",
        "modules/模块14_崔判官系统/cui/producer.py",
        "modules/模块14_崔判官系统/cui/__init__.py",
        "modules/模块14_崔判官系统/cui/native/_cui_native.cp313-win_amd64.pyd",
        "modules/模块14_崔判官系统/cui/native/fallback.py",
        "modules/模块14_崔判官系统/cui/adapters/eurekaagent/events.py",
        "modules/模块14_崔判官系统/cui_calibration.py",
    ]
    drop = [
        "modules/模块14_崔判官系统/cui/__pycache__/producer.cpython-313.pyc",
        "modules/模块14_崔判官系统/cui/producer.pyc",
        "modules/模块14_崔判官系统/tests/test_wp1_host.py",
        "modules/模块14_崔判官系统/data/ledger.jsonl",
        "modules/模块14_崔判官系统/data/logs/y.log",
    ]
    kept = {p: _port_filter(p) for p in keep}
    dropped = {p: _port_filter(p) for p in drop}
    assert all(kept.values()), f"应保留却被过滤：{[p for p, v in kept.items() if not v]}"
    assert not any(dropped.values()), f"应过滤却保留：{[p for p, v in dropped.items() if v]}"


def test_filter_excludes_module14_rust_target():
    """模块14 的 Rust 构筑中间产物 target/ 必须被排（体积 ~115MB）；原生扩展与 .py 必须保留。

    红先证（RED）：在改 runtimeModuleFilter / port 之前，JS 函数体无 target 排除规则，
    port 对 `.../cui/native/target/x.rlib` 返回 True → 本用例失败。
    GREEN：filter 增加精确排除后，target 命中为 False、原生扩展与 cui/core/*.py 保持 True。
    """
    body = _filter_body(_read_js())
    # JS 侧必须含 模块14 cui/native/target 的排除规则（排除面精确到该模块该路径）。
    assert re.search(r"模块14_崔判官系统.*native.*target", body), (
        "runtimeModuleFilter 未见 模块14 cui/native/target 排除规则：\n" + body
    )

    target_rlib = "modules/模块14_崔判官系统/cui/native/target/x.rlib"
    native_ext = (
        "modules/模块14_崔判官系统/cui/native/_cui_native.cp313-win_amd64.pyd"
    )
    core_py = "modules/模块14_崔判官系统/cui/core/checkpoint.py"

    assert _port_filter(target_rlib) is False, "Rust target 中间产物应被排除"
    assert _port_filter(native_ext) is True, "原生扩展（native ext）必须保留"
    assert _port_filter(core_py) is True, "cui/core/*.py 必须保留"
