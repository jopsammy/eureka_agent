# -*- coding: utf-8 -*-
"""M1 模块17 core · 机械化自检脚本（公开导出 / 无生产桩 / 无核内部 import / 工厂）。

运行：python test_reports/anyaforger_full_wiring/M1/verify_m1.py
"""

from __future__ import annotations

import ast
import os
import sys

M1_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(M1_DIR, "..", "..", ".."))
M17_DIR = os.path.join(ROOT, "modules", "模块17_anyaforger-system")
PYI = os.path.join(ROOT, "public", "interface_stub", "anyaforger_api.pyi")

sys.path.insert(0, M17_DIR)

import anyaforger_public as pub  # noqa: E402
import state_envelope as se  # noqa: E402


def pyi_public_names() -> list[str]:
    tree = ast.parse(open(PYI, encoding="utf-8").read())
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.append(node.target.id)
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    names.append(tgt.id)
    return names


def main() -> int:
    problems: list[str] = []

    names = pyi_public_names()
    for name in names:
        if not hasattr(se, name):
            problems.append(f"state_envelope missing pyi export: {name}")
        if not hasattr(pub, name):
            problems.append(f"anyaforger_public missing pyi export: {name}")
    for name in ("create_provider", "AnyAForgerProvider", "build_envelope",
                 "canonical_axes", "decide", "is_exempt", "get_thresholds",
                 "map_transport_health", "get_child_state",
                 "subscribe_child_state", "await_child_outcome"):
        if not hasattr(pub, name):
            problems.append(f"public loader missing {name}")

    forbidden_import_tokens = ("modules.模块0", "模块0_核适配层", "模块i_EurekaProkaryon",
                               "opencode")
    for fname in ("state_envelope.py", "anyaforger_public.py"):
        path = os.path.join(M17_DIR, fname)
        source = open(path, encoding="utf-8").read()
        if "NotImplemented" + "Error" in source:
            problems.append(f"{fname} contains production stub marker")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if any(tok in alias.name for tok in forbidden_import_tokens):
                        problems.append(f"{fname} imports forbidden {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if any(tok in mod for tok in forbidden_import_tokens):
                    problems.append(f"{fname} imports forbidden {mod}")

    provider = pub.create_provider({})
    expected_thresholds = {
        "threshold_version", "lease_ttl_ms", "lease_defer_max_s",
        "safety_progress_timeout_s", "safety_run_wall_clock_s",
        "safety_rss_limit_mb", "safety_avail_floor_mb",
        "safety_check_interval_s", "comm_sample_ttl_ms",
    }
    if set(provider.thresholds()) != expected_thresholds:
        problems.append("provider.thresholds() shape mismatch")
    if provider.threshold_version() != se.DEFAULT_THRESHOLD_VERSION:
        problems.append("provider.threshold_version mismatch")
    if provider.policy_version() != se.DEFAULT_POLICY_VERSION:
        problems.append("provider.policy_version mismatch")

    print(f"pyi public names checked: {len(names)}")
    print(f"factory entry: {pub.create_provider.__module__}.create_provider")
    print(f"threshold_version: {provider.threshold_version()}")
    print(f"policy_version: {provider.policy_version()}")
    print(f"problems: {problems}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
